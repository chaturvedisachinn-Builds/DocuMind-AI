"""Upload, query and delete one temporary PDF against a running backend."""
import uuid

import fitz
import httpx

api = httpx.Client(base_url='http://127.0.0.1:8001', timeout=120)
print('health', api.get('/health').json())
doc = fitz.open()
doc.new_page().insert_text((72, 72), f'Smoke {uuid.uuid4()}. For v = 1 the gain is -5 dB. For v = 2 the gain is -8 dB.')
up = api.post('/api/v1/documents/upload', files={'file': ('smoke.pdf', doc.tobytes(), 'application/pdf')})
print('upload', up.status_code)
key = up.json()['id']
try:
    r = api.post('/api/v1/chat/query', json={'question': 'Difference in gain between v=1 and v=2?', 'document_ids': [key]}).json()
    print('query', r['answer'])
    assert '3 dB' in r['answer']
    print('pdf', api.get(f'/api/v1/documents/{key}/file').status_code)
finally:
    print('delete', api.delete(f'/api/v1/documents/{key}').status_code)
