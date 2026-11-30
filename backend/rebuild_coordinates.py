import json
import sqlite3
from pathlib import Path

from app.config import settings
from app.processing import parse_pdf

document_id = "99b5947a-802f-4790-8c5d-48373a399e2d"
pdf_path = Path(settings.upload_dir) / f"{document_id}.pdf"

if not pdf_path.is_file():
    raise FileNotFoundError(pdf_path)

pages = parse_pdf(pdf_path)

if len(pages) != 3:
    raise RuntimeError(f"Expected 3 pages, found {len(pages)}. Database unchanged.")

db_path = settings.sqlite_path

with sqlite3.connect(db_path) as db:
    existing = db.execute(
        "SELECT COUNT(*) FROM pages WHERE document_id=?",
        (document_id,)
    ).fetchone()[0]

    if existing != len(pages):
        raise RuntimeError(
            f"Database has {existing} pages but PDF has {len(pages)}. Database unchanged."
        )

    for page in pages:
        db.execute(
            """UPDATE pages SET text_blocks=?
               WHERE document_id=? AND page_number=?""",
            (
                json.dumps(page.text_blocks, ensure_ascii=False),
                document_id,
                page.page_number
            )
        )

    db.commit()

print("COORDINATE REGENERATION SUCCESSFUL")
for page in pages:
    print(
        f"Page {page.page_number}: "
        f"{len(page.text_blocks)} positioned words; "
        f"OCR used: {page.ocr_used}"
    )
