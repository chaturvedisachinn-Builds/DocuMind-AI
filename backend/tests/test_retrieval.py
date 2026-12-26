from app.retrieval import (
    bm25,
    filter_chunks_by_page,
    requested_page_number,
)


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


def test_explicit_page_reference_filters_competing_evidence():
    chunks = [
        {'id': 'page-2', 'page_number': 2, 'content': 'Exact calculation of path loss.'},
        {'id': 'page-3', 'page_number': 3, 'content': 'Exact calculation of path loss described here.'},
    ]
    page = requested_page_number(
        'What is the result of the exact calculation of path loss on page 3?'
    )
    assert page == 3
    filtered = filter_chunks_by_page(chunks, page)
    assert [chunk['id'] for chunk in filtered] == ['page-3']
    assert bm25('exact calculation of path loss', filtered)[0][0]['id'] == 'page-3'


def test_requested_page_absent_returns_no_candidates():
    chunks = [{'id': 'page-2', 'page_number': 2, 'content': 'Path loss.'}]
    assert filter_chunks_by_page(chunks, requested_page_number('from page 5')) == []


def test_numeric_question_without_page_language_is_not_a_page_constraint():
    question = 'What is the value at 3 GHz?'
    assert requested_page_number(question) is None
