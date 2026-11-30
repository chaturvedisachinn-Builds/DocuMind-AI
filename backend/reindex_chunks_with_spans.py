"""Rebuild structure-aware chunks for existing documents without deleting PDFs/pages."""
import json
from app.processing import structured_chunks_from_blocks
from app.storage import Storage
from app.config import settings

storage = Storage(settings.sqlite_path)
for document in storage.list_documents():
    pages = []
    for row in storage.pages_for_reindex(document['id']):
        pages.append({'page_number': row['page_number'], 'text_blocks': json.loads(row['text_blocks'] or '[]')})
    chunks, spans = structured_chunks_from_blocks(document['id'], pages)
    if not chunks or not spans:
        raise RuntimeError(f"Refusing to replace chunks for {document['id']}: no mapped spans generated.")
    storage.replace_chunks_with_spans(document['id'], chunks, spans)
    print(f"{document['filename']}: {len(chunks)} chunks, {len(spans)} mapped spans")
