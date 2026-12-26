"""Source coverage across documents. Gemini is stubbed: this does not test answer quality."""
import pytest

from test_completion import _pdf, client  # noqa: F401

DOCS = {
    'resume': 'Asha Rao built a Python FastAPI retrieval project.',
    'report': 'The diffraction experiment measured antenna loss at 900 MHz.',
    'noise': 'Python python python is a snake. Loss of habitat affects the python.',
}


@pytest.mark.parametrize('names,question,expected', [
    (('resume', 'report'), 'Which Python project and which antenna experiment are described?', {'resume', 'report'}),
    (('resume', 'report'), 'What did the diffraction experiment measure?', {'report'}),
    (('resume', 'noise'), 'What Python FastAPI retrieval project was built?', {'resume', 'noise'}),
    (('resume', 'report'), 'What is the boiling point of mercury?', set()),
])
def test_sources(client, names, question, expected):
    ids = {}
    for name in names:
        r = client.post('/api/v1/documents/upload', files={'file': (f'{name}.pdf', _pdf(DOCS[name]), 'application/pdf')})
        assert r.status_code == 201, r.text
        ids[r.json()['id']] = name
    body = client.post('/api/v1/chat/query', json={'question': question, 'document_ids': list(ids)}).json()
    assert {ids[e['document_id']] for e in body['evidence']} == expected, body
    assert body['abstained']
