
"""Reprocess one existing PDF with OCR and rebuild its indexed content."""

import argparse
import json
import sqlite3
from pathlib import Path

from app.config import settings
from app.processing import parse_pdf, structured_chunks_from_blocks
from app.storage import Storage
from app.vectors import vector_index


# Require an explicit document ID to prevent accidental reprocessing.
parser = argparse.ArgumentParser(
    description="Reprocess an existing DocuMind AI PDF."
)
parser.add_argument(
    "document_id",
    help="The exact document ID to reprocess.",
)
args = parser.parse_args()

DOCUMENT_ID = args.document_id

storage = Storage(settings.sqlite_path)

# 1. Verify the document exists.
document = storage.document(DOCUMENT_ID)

if not document:
    raise RuntimeError(f"Document not found: {DOCUMENT_ID}")

pdf_path = Path(document["stored_path"])

if not pdf_path.is_file():
    raise RuntimeError(f"Original PDF is missing: {pdf_path}")

print(f"Reprocessing: {document['filename']}")
print(f"Document ID: {DOCUMENT_ID}")
print(f"PDF path: {pdf_path}")

# 2. Run PDF extraction and OCR.
parsed_pages = parse_pdf(pdf_path)

if not parsed_pages:
    raise RuntimeError("No PDF pages were extracted.")

for page in parsed_pages:
    print(
        f"Page {page.page_number}: "
        f"OCR={page.ocr_used}, "
        f"words={len(page.text.split())}, "
        f"error={page.ocr_error}"
    )

    if page.ocr_error:
        raise RuntimeError(
            f"OCR failed on page {page.page_number}: {page.ocr_error}"
        )

# 3. Convert extracted pages into database format.
page_data = [
    {
        "page_number": page.page_number,
        "text": page.text,
        "ocr_used": int(page.ocr_used),
        "ocr_error": page.ocr_error,
        "image_count": page.image_count,
        "table_count": page.table_count,
        "text_blocks": page.text_blocks,
    }
    for page in parsed_pages
]

# 4. Generate structure-aware chunks and evidence spans.
chunks, spans = structured_chunks_from_blocks(
    DOCUMENT_ID,
    page_data,
)

if not chunks or not spans:
    raise RuntimeError(
        "No chunks or evidence spans generated. "
        "Existing database content has not been replaced."
    )

print(f"Generated chunks: {len(chunks)}")
print(f"Generated evidence spans: {len(spans)}")

# 5. Archive old chunks and replace document content.
# All SQLite changes happen in one transaction.
with sqlite3.connect(settings.sqlite_path) as db:
    db.execute("PRAGMA foreign_keys = ON")

    db.execute("""
        CREATE TABLE IF NOT EXISTS chunks_legacy (
            migration_id TEXT NOT NULL,
            id TEXT,
            document_id TEXT,
            page_number INTEGER,
            content TEXT,
            token_count INTEGER,
            archived_at TEXT NOT NULL
        )
    """)

    db.execute(
        """
        INSERT INTO chunks_legacy
        SELECT lower(hex(randomblob(16))),
               id, document_id, page_number, content,
               token_count, datetime('now')
        FROM chunks
        WHERE document_id = ?
        """,
        (DOCUMENT_ID,),
    )

    db.execute(
        "DELETE FROM chunk_spans WHERE document_id = ?",
        (DOCUMENT_ID,),
    )

    db.execute(
        "DELETE FROM chunks WHERE document_id = ?",
        (DOCUMENT_ID,),
    )

    db.execute(
        "DELETE FROM pages WHERE document_id = ?",
        (DOCUMENT_ID,),
    )

    db.executemany(
        """
        INSERT INTO pages (
            document_id, page_number, text, ocr_used,
            ocr_error, image_count, table_count, text_blocks
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                DOCUMENT_ID,
                page["page_number"],
                page["text"],
                page["ocr_used"],
                page["ocr_error"],
                page["image_count"],
                page["table_count"],
                json.dumps(
                    page["text_blocks"],
                    ensure_ascii=False,
                ),
            )
            for page in page_data
        ],
    )

    db.executemany(
        """
        INSERT INTO chunks (
            id, document_id, page_number, content, token_count
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        chunks,
    )

    db.executemany(
        """
        INSERT INTO chunk_spans (
            chunk_id, document_id, page_number,
            start_word_index, end_word_index,
            text, heading, kind
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        spans,
    )

    db.execute(
        """
        UPDATE documents
        SET status = 'ready',
            page_count = ?,
            error = NULL
        WHERE id = ?
        """,
        (len(parsed_pages), DOCUMENT_ID),
    )

    db.commit()

print("Database pages, chunks, and evidence spans updated.")

# 6. Synchronize only this document's semantic vectors.
if vector_index.enabled:
    synced = vector_index.sync_document(DOCUMENT_ID, chunks)

    if not synced:
        print(
            "WARNING: Database updated, but vector synchronization "
            f"failed: {vector_index.error}"
        )
    else:
        print("Document vectors successfully synchronized.")
else:
    print("Semantic embeddings are disabled in configuration.")

# 7. Verify actual database counts.
with sqlite3.connect(settings.sqlite_path) as db:
    actual_chunks = db.execute(
        "SELECT COUNT(*) FROM chunks WHERE document_id = ?",
        (DOCUMENT_ID,),
    ).fetchone()[0]

    actual_pages = db.execute(
        "SELECT COUNT(*) FROM pages WHERE document_id = ?",
        (DOCUMENT_ID,),
    ).fetchone()[0]

    actual_ocr_pages = db.execute(
        """
        SELECT COUNT(*) FROM pages
        WHERE document_id = ? AND ocr_used = 1
        """,
        (DOCUMENT_ID,),
    ).fetchone()[0]

    actual_spans = db.execute(
        "SELECT COUNT(*) FROM chunk_spans WHERE document_id = ?",
        (DOCUMENT_ID,),
    ).fetchone()[0]

print("\nREPROCESSING COMPLETE")
print(f"Document: {document['filename']}")
print(f"Pages: {actual_pages}")
print(f"Chunks: {actual_chunks}")
print(f"OCR pages: {actual_ocr_pages}")
print(f"Evidence spans: {actual_spans}")
print(f"Document ID preserved: {DOCUMENT_ID}")
