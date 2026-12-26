"""API and calculation regression tests. Uses a temporary data directory."""
import os
import tempfile
from dataclasses import replace
from types import SimpleNamespace

os.environ.setdefault('DOCUMIND_DATA_DIR', tempfile.mkdtemp(prefix='documind-test-'))

import fitz
import pytest
from fastapi.testclient import TestClient

from app import main
from app.storage import Storage
from app.table_answers import revenue_expense_gap_answer

QUESTION = 'Which month has the largest gap between revenue and expenses?'


@pytest.fixture
def client(tmp_path, monkeypatch):
    settings = replace(main.settings, data_dir=tmp_path)
    settings.upload_dir.mkdir(parents=True)
    monkeypatch.setattr(main, 'settings', settings)
    monkeypatch.setattr(main, 'storage', Storage(settings.sqlite_path))
    for name in ('add', 'delete_document'):
        monkeypatch.setattr(main.vector_index, name, lambda *a, **k: None)
    monkeypatch.setattr(main.vector_index, 'search', lambda *a, **k: [])
    monkeypatch.setattr(main, 'generate_gemini', lambda *a, **k: (None, 'Gemini is not configured.'))
    return TestClient(main.app)


def _pdf(text='The traineeship stipend is paid monthly.'):
    document = fitz.open()
    document.new_page().insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data


def _upload(client, data):
    return client.post('/api/v1/documents/upload', files={'file': ('a.pdf', data, 'application/pdf')})


def test_failed_upload_can_be_retried_and_ready_is_protected(client, monkeypatch):
    data, real_parse = _pdf(), main.parse_pdf

    def broken(path):
        raise RuntimeError('boom')

    monkeypatch.setattr(main, 'parse_pdf', broken)
    assert _upload(client, data).status_code == 422
    failed_id = main.storage.list_documents()[0]['id']

    monkeypatch.setattr(main, 'parse_pdf', real_parse)
    retried = _upload(client, data)
    assert retried.status_code == 201
    assert retried.json()['id'] == failed_id

    duplicate = _upload(client, data)
    assert duplicate.status_code == 409
    assert duplicate.json()['detail']['document_id'] == failed_id


def test_busy_upload_changes_nothing(client):
    assert main.processing_lock.acquire(blocking=False)
    try:
        assert _upload(client, _pdf()).status_code == 409
    finally:
        main.processing_lock.release()
    assert list(main.storage.list_documents()) == []
    assert list(main.settings.upload_dir.iterdir()) == []


def test_interrupted_processing_is_recovered(client):
    main.storage.insert_document(('x', 'a.pdf', 'none.pdf', 'h', 1, None, 'processing', '2026', None))
    main.recover_interrupted_uploads()
    assert main.storage.document('x')['status'] == 'failed'


def test_disabled_gemini_abstains(client):
    assert _upload(client, _pdf()).status_code == 201
    body = client.post('/api/v1/chat/query', json={'question': 'Is the traineeship stipend paid monthly?'}).json()
    assert body['abstained'] is True
    assert body['answer_mode'] == 'abstained'
    assert body['cited_evidence_ids'] == []


def _row(number, month, revenue, expense, table=1):
    return (f'Table {table}, row {number}: Month: {month} | '
            f'Revenue (in lakh): {revenue} | Expenses (in lakh): {expense}')


def _ask(question, *rows):
    return revenue_expense_gap_answer(question, [SimpleNamespace(snippet=' '.join(rows), evidence_id='e1')])


def test_largest_gap_is_calculated():
    result = _ask(QUESTION, _row(1, 'Jan', 50, 30), _row(2, 'Feb', 90, 30))
    assert 'Feb' in result['answer'] and '60 lakh' in result['answer']


@pytest.mark.parametrize('question', [
    'Which month has the smallest revenue and expense gap?',
    'What is the gap between revenue and expenses in Jan?',
    'What is the profit margin percentage from revenue and expenses?',
    'Excluding Feb, which month has the largest revenue expense gap?',
])
def test_other_questions_are_not_answered_with_the_largest_gap(question):
    assert _ask(question, _row(1, 'Jan', 50, 30), _row(2, 'Feb', 90, 30)) is None


def test_total_rows_are_ignored():
    result = _ask(QUESTION, _row(1, 'Jan', 50, 30), _row(2, 'Feb', 55, 30), _row(3, 'Total', 105, 60))
    assert result['answer'].startswith('Feb')


def test_mixed_tables_and_missing_rows_are_refused():
    assert _ask(QUESTION, _row(1, 'Jan', 50, 30), _row(1, 'Jan', 900, 100, table=2)) is None
    assert _ask(QUESTION, _row(1, 'Jan', 50, 30), _row(3, 'Mar', 90, 30)) is None


def test_growth_column_is_not_revenue():
    result = _ask(
        QUESTION,
        'Table 1, row 1: Month: Jan | Revenue Growth %: 900 | Revenue: 50 | Expenses: 30',
        'Table 1, row 2: Month: Feb | Revenue Growth %: 5 | Revenue: 90 | Expenses: 30',
    )
    assert result['answer'].startswith('Feb')


def test_calculation_through_the_api(client):
    assert _upload(client, _pdf('For v = 1 the gain is -14.272 dB.\nFor v = 4 the gain is -24.998 dB.')).status_code == 201
    body = client.post('/api/v1/chat/query', json={'question': 'What is the difference in gain between v=1 and v=4?'}).json()
    assert '10.726 dB' in body['answer'], body
    assert body['cited_evidence_ids']
