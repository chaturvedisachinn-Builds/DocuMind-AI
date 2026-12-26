"""Deterministic answers derived solely from retrieved structured table rows."""

import re


def _number(value: str) -> float | None:
    match = re.search(r"-?[\d,]+(?:\.\d+)?", value)
    return float(match.group(0).replace(",", "")) if match else None


def _format_number(value: float, sample: str) -> str:
    currency = next((mark for mark in "₹$€£" if mark in sample), "")
    rendered = f"{value:,.2f}".rstrip("0").rstrip(".")
    return f"{currency}{rendered}"


def _is_amount(label: str, word: str) -> bool:
    lower = label.lower()
    return word in lower and not re.search(r"%|growth|ratio|margin", lower)


def revenue_expense_gap_answer(question: str, evidence):
    """Calculate the largest gap from retrieved generic table rows only."""
    lower_question = question.lower()
    # Only "largest gap" questions are computed here. Anything narrower
    # (smallest, a named period, exclusions, ranking) goes to generation.
    asks_gap = bool(
        re.search(r"\b(largest|biggest|highest|greatest|widest|maximum)\b", lower_question)
        and re.search(r"\b(gap|difference|spread)\b", lower_question)
    ) and not re.search(
        r"\b(smallest|lowest|second|third|excluding|except|without|after|before|between \w+ and (?!expense)\w+|"
        r"percent|percentage|jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|june?|july?|aug(ust)?|"
        r"sep(tember)?|oct(ober)?|nov(ember)?|dec(ember)?|q[1-4]|(19|20)\d\d)\b",
        lower_question,
    )
    if not (asks_gap and "revenue" in lower_question and "expense" in lower_question):
        return None

    rows = []
    cited_ids = []
    tables = {}
    row_pattern = re.compile(
        r"Table\s+(\d+)\s*,\s*row\s+(\d+)\s*:\s*(.*?)(?=Table\s+\d+\s*,\s*row\s+\d+\s*:|$)",
        re.IGNORECASE | re.DOTALL,
    )
    pair_pattern = re.compile(r"(?:^|\|)\s*([^:|]+?)\s*:\s*([^|]+)")

    for item in evidence:
        for table_number, row_number, row_text in row_pattern.findall(getattr(item, "snippet", "") or ""):
            pairs = [(label.strip(), value.strip()) for label, value in pair_pattern.findall(row_text)]
            revenue = next(((label, value) for label, value in pairs if _is_amount(label, "revenue")), None)
            expense = next(((label, value) for label, value in pairs if _is_amount(label, "expense")), None)
            period = next(
                (value for label, value in pairs
                 if label.lower() in {"month", "quarter", "period", "date", "year"}),
                pairs[0][1] if pairs else "This row",
            )
            key = (getattr(item, "document_id", None), getattr(item, "page_number", None), table_number)
            tables.setdefault(key, set()).add(int(row_number))
            if re.search(r"total|average", period, re.I):
                continue
            if not revenue or not expense:
                continue
            revenue_value = _number(revenue[1])
            expense_value = _number(expense[1])
            if revenue_value is None or expense_value is None:
                continue
            rows.append({
                "period": period,
                "revenue_label": revenue[0],
                "revenue_raw": revenue[1],
                "expense_label": expense[0],
                "expense_raw": expense[1],
                "gap": revenue_value - expense_value,
            })
            if item.evidence_id:
                cited_ids.append(item.evidence_id)

    # One table only, with no holes in its row numbers.
    if len(rows) < 2 or len(tables) != 1:
        return None
    numbers = next(iter(tables.values()))
    if numbers != set(range(1, max(numbers) + 1)):
        return None

    largest = max(rows, key=lambda row: row["gap"])
    if largest["gap"] < 0:
        return None
    unit = " lakh" if (
        "lakh" in largest["revenue_label"].lower()
        and "lakh" in largest["expense_label"].lower()
    ) else ""
    return {
        "answer": (
            f"{largest['period']} has the largest revenue-expense gap: "
            f"{_format_number(largest['gap'], largest['revenue_raw'])}{unit} "
            f"({largest['revenue_label']}: {largest['revenue_raw']}; "
            f"{largest['expense_label']}: {largest['expense_raw']})."
        ),
        "cited_evidence_ids": list(dict.fromkeys(cited_ids)),
    }
