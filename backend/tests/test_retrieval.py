from app.retrieval import bm25


def test_bm25_ranks_matching_chunk_first():
    chunks = [
        {'content': 'Revenue increased because enterprise subscriptions expanded.'},
        {'content': 'The company opened a new headquarters.'},
    ]
    ranked = bm25('What increased revenue?', chunks)
    assert ranked[0][0]['content'].startswith('Revenue')
    assert ranked[0][1] > 0


def test_bm25_returns_no_evidence_for_unmatched_query():
    assert bm25('volcanic lava', [{'content': 'enterprise subscription revenue'}]) == []


def test_bm25_boosts_numeric_payment_evidence():
    chunks = [
        {'content': 'Traineeship Program: 6 months; payment of INR 20,000 per month.'},
        {'content': 'The primary Europe shift runs from noon to 10 pm.'},
    ]
    ranked = bm25('What is the duration and monthly payment of the traineeship?', chunks)
    assert ranked[0][0]['content'].startswith('Traineeship Program')
