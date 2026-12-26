"""Deterministic arithmetic over values found verbatim in retrieved evidence."""
import re
from decimal import Decimal

NUM = r'[-−]?\d[\d,]*(?:\.\d+)?'
UNIT = r'(?:dBm|dB|%|GHz|MHz|kHz|Hz|km|cm|mm|ms|kg|lakh|crore|m|s)(?![A-Za-z])'
ROW = re.compile(r'Table\s+(\d+),\s*row\s+(\d+):\s*(.*?)(?=Table\s+\d+,\s*row\s+\d+:|$)', re.I | re.S)
OPS = (('percent', r'percent(age)? (change|increase|decrease)|growth'), ('diff', r'difference|subtract|how much (more|less|higher|lower)'),
       ('avg', r'average|\bmean\b'), ('sum', r'\bsum\b|\btotal\b|\badd\b'), ('closest', r'closest to'),
       ('min', r'\bminimum\b|\blowest\b|\bsmallest\b'), ('max', r'\bmaximum\b|\bhighest\b|\blargest\b'))


def operation(question):
    q = question.lower()
    return next((name for name, pattern in OPS if re.search(pattern, q)), None)


def _dec(text):
    return Decimal(text.replace(',', '').replace('−', '-'))


def _fmt(value):
    text = f'{value:.6f}' if value != value.to_integral() else f'{value:f}'
    return text.rstrip('0').rstrip('.') if '.' in text else text


def _cell(text):
    """A cell that is one number, with optional currency and unit."""
    m = re.fullmatch(rf'\s*[₹$€£]?\s*({NUM})\s*({UNIT})?\s*', text)
    return (_dec(m[1]), m[2] or '') if m else None


def _rows(evidence):
    rows = {}
    for item in evidence:
        for table, number, body in ROW.findall(item.snippet):
            cells = [tuple(x.strip() for x in part.split(':', 1)) for part in body.split('|') if ':' in part]
            if cells:
                key = (getattr(item, 'document_id', None), getattr(item, 'page_number', None), table)
                rows[key + (int(number),)] = (cells, item)
    return rows


def _column(cells, question):
    """The single numeric column the question names, or the only one."""
    numeric = [(label, *_cell(v)) for label, v in cells[1:] if _cell(v)]
    words = set(re.findall(r'[a-z]{3,}', question.lower()))
    named = [c for c in numeric if words & set(re.findall(r'[a-z]{3,}', c[0].lower()))]
    chosen = named or numeric
    if len(chosen) != 1:
        return None
    label, value, unit = chosen[0]
    header_unit = re.search(rf'\(\s*(?:in\s+)?({UNIT})\s*\)', label)
    return label, value, unit or (header_unit[1] if header_unit else '')


def _lookup(name, wanted, evidence, rows, question):
    """Every value the evidence gives for name=wanted."""
    found = []
    for cells, item in rows.values():
        if any(l.lower() == name.lower() and _cell(v) and _cell(v)[0] == _dec(wanted) for l, v in cells):
            rest = [(l, v) for l, v in cells if l.lower() != name.lower()]
            column = _column([('', '')] + rest, question)
            if column:
                found.append((column[1], column[2], item))
    inline = re.compile(rf'\b{re.escape(name)}\s*=\s*{re.escape(wanted)}(?![\d.])[^;\n]{{0,60}}?(?<![\w.])({NUM})\s*({UNIT})', re.I)
    for item in evidence:
        for m in inline.finditer(item.snippet):
            if not re.search(rf'\b{re.escape(name)}\s*=', m[0][len(name) + 1:], re.I):
                found.append((_dec(m[1]), m[2], item))
    return found


def calculate(question, evidence):
    """Return an answer dict, an abstention dict, or None if not applicable."""
    op = operation(question)
    if not op:
        return None
    rows = _rows(evidence)
    keys = re.findall(rf'\b([A-Za-z]\w*)\s*=\s*({NUM})', question)
    if not keys:
        listed = re.search(rf'\b([A-Za-z]\w*)\s*=\s*({NUM})\s*(?:and|,)\s*({NUM})', question)
        keys = [(listed[1], listed[2]), (listed[1], listed[3])] if listed else []
    elif len(keys) == 1:
        extra = re.search(rf'=\s*{re.escape(keys[0][1])}\s*(?:and|,)\s*({NUM})', question)
        if extra:
            keys.append((keys[0][0], extra[1]))

    operands = []  # (label, value, unit, evidence item)
    if keys:
        for name, wanted in keys:
            found = _lookup(name, wanted, evidence, rows, question)
            if not found:
                return None
            if len({(v, u.lower()) for v, u, _ in found}) > 1:
                return {'abstain': f'The evidence gives different values for {name}={wanted}.'}
            operands.append((f'{name}={wanted}', *found[0]))
    else:
        # Whole-table aggregate: one table, rows 1..n with no holes.
        if op not in ('avg', 'sum', 'min', 'max', 'closest') or len({k[:3] for k in rows}) != 1:
            return None
        numbers = {k[3] for k in rows}
        if numbers != set(range(1, max(numbers) + 1)) or re.search(r'\b(excluding|except|without|between|first|last|second|q[1-4])\b', question, re.I):
            return None
        for key in sorted(rows):
            cells, item = rows[key]
            if re.search(r'total|average', cells[0][1], re.I):
                continue
            if re.search(rf'\b{re.escape(cells[0][1])}\b', question, re.I):
                return None  # a named subset: leave it to generation
            column = _column(cells, question)
            if not column:
                return None
            operands.append((cells[0][1], column[1], column[2], item))

    if len(operands) < 2:
        return None
    if len({u.lower() for _, _, u, _ in operands}) > 1:
        return {'abstain': 'The values use different units, so they were not combined.'}
    values = [v for _, v, _, _ in operands]
    unit = operands[0][2]
    suffix = f' {unit}' if unit else ''
    used = operands
    shown = [f'({_fmt(v)})' if v < 0 else _fmt(v) for v in values]
    if op in ('diff', 'percent'):
        if len(values) != 2:
            return None
        a, b = values
        if op == 'diff':
            text = f'Difference: {_fmt(abs(a - b))}{suffix}. Formula: |{shown[0]} − {shown[1]}|'
        elif a == 0:
            return {'abstain': 'Percentage change from zero is undefined.'}
        else:
            text = f'Change: {_fmt((b - a) / abs(a) * 100)}%. Formula: ({shown[1]} − {shown[0]}) / |{shown[0]}| × 100'
    elif op in ('sum', 'avg'):
        total = sum(values)
        result = total / len(values) if op == 'avg' else total
        formula = ' + '.join(shown) + (f', divided by {len(values)}' if op == 'avg' else '')
        text = f'{"Average" if op == "avg" else "Total"}: {_fmt(result)}{suffix}. Formula: {formula}'
    else:
        target = re.search(rf'closest to\s*({NUM})', question, re.I)
        if op == 'closest' and not target:
            return None
        rank = (lambda o: abs(o[1] - _dec(target[1]))) if op == 'closest' else (lambda o: o[1])
        best = rank(max(operands, key=rank) if op == 'max' else min(operands, key=rank))
        used = [o for o in operands if rank(o) == best]
        text = f'{op.title()}: ' + ', '.join(f'{o[0]} ({_fmt(o[1])}{suffix})' for o in used)
    sources = '; '.join(f'{o[0]}: {_fmt(o[1])}{suffix} (page {getattr(o[3], "page_number", "?")})' for o in used)
    return {'answer': f'{text}. Values used: {sources}.',
            'cited_evidence_ids': list(dict.fromkeys(o[3].evidence_id for o in operands))}
