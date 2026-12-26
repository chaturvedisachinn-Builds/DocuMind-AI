from pathlib import Path

from app.response_policy import generation_unavailable_response
from app.storage import Storage
from app.table_answers import revenue_expense_gap_answer


class _Evidence:
    def __init__(self, snippet: str, evidence_id: str):
        self.snippet = snippet
        self.evidence_id = evidence_id


def test_revenue_expense_answer_uses_retrieved_rows_not_fixed_values():
    evidence = _Evidence(
        'Table 7, row 1: Month: April | Revenue (in lakh): ₹40 | Expenses (in lakh): ₹12 '
        'Table 7, row 2: Month: May | Revenue (in lakh): ₹55 | Expenses (in lakh): ₹20',
        'ev_table',
    )
    result = revenue_expense_gap_answer(
        'Which month has the largest revenue and expenses gap?', [evidence]
    )
    assert result is not None
    assert 'May' in result['answer']
    assert '₹35 lakh' in result['answer']
    assert result['cited_evidence_ids'] == ['ev_table']
    assert 'June' not in result['answer']


def _document_values(document_id: str, digest: str, status: str):
    return (
        document_id, 'source.pdf', f'C:/temporary/{document_id}.pdf', digest,
        10, None, status, '2026-01-01T00:00:00+00:00', 'previous failure',
    )


def test_failed_document_can_be_retried_with_same_hash(tmp_path):
    storage = Storage(Path(tmp_path) / 'test.sqlite3')
    storage.insert_document(_document_values('failed-id', 'digest-a', 'failed'))

    storage.retry_document('failed-id', 'retry.pdf', 'C:/temporary/retry.pdf', 20)

    row = storage.document_by_sha256('digest-a')
    assert row['id'] == 'failed-id'
    assert row['status'] == 'processing'
    assert row['filename'] == 'retry.pdf'
    assert row['error'] is None


def test_successful_duplicate_remains_distinguishable_from_failed_retry(tmp_path):
    storage = Storage(Path(tmp_path) / 'test.sqlite3')
    storage.insert_document(_document_values('ready-id', 'digest-ready', 'ready'))

    storage.retry_document('ready-id', 'replacement.pdf', 'C:/temporary/replacement.pdf', 20)
    row = storage.document_by_sha256('digest-ready')

    assert row['status'] == 'ready'
    assert row['id'] == 'ready-id'
    assert row['filename'] == 'source.pdf'


def test_unvalidated_generation_is_abstained_not_promoted_to_evidence_text():
    response = generation_unavailable_response('Gemini is not configured.', None)
    assert response['answer_mode'] == 'abstained'
    assert response['abstained'] is True
    assert response['cited_evidence_ids'] == []
    assert 'Gemini is not configured.' == response['note']
