from types import SimpleNamespace as N

from app.calculations import calculate


def ev(text, i='e1', page=3, doc='d'):
    return N(snippet=text, evidence_id=i, page_number=page, document_id=doc)


def test_difference_from_inline_values():
    r = calculate('What is the difference in loss between v=1 and v=4?',
                  [ev('For v = 1 the gain is -14.272 dB'), ev('For v = 4 the gain is -24.998 dB', 'e2', 4)])
    assert 'Difference: 10.726 dB' in r['answer'] and r['cited_evidence_ids'] == ['e1', 'e2']


def test_difference_from_table_rows():
    r = calculate('Difference between v=1 and 4?',
                  [ev('Table 1, row 1: v: 1 | Gain (dB): -14.272 Table 1, row 2: v: 4 | Gain (dB): -24.998')])
    assert 'Difference: 10.726 dB' in r['answer']


def test_conflict_abstains_and_missing_value_is_not_invented():
    q = 'difference between v=1 and v=4'
    assert 'abstain' in calculate(q, [ev('v = 1 gives -14 dB. v = 4 gives -24 dB'), ev('v = 1 gives -15 dB')])
    assert calculate(q, [ev('v = 1 gives -14 dB')]) is None


def test_table_aggregates_skip_totals_and_need_one_table():
    rows = 'Table 1, row 1: City: A | Sales: 10 Table 1, row 2: City: B | Sales: 25 Table 1, row 3: City: Total | Sales: 35'
    assert 'Average: 17.5' in calculate('average sales', [ev(rows)])['answer']
    assert 'B (25)' in calculate('which city has the highest sales', [ev(rows)])['answer']
    assert 'A (10)' in calculate('sales closest to 12', [ev(rows)])['answer']
    assert calculate('average sales', [ev(rows), ev(rows, doc='other')]) is None
    assert calculate('total sales for A and B', [ev(rows)]) is None
