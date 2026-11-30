
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator


class Storage:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.initialize()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row

        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connection() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    stored_path TEXT NOT NULL,
                    sha256 TEXT NOT NULL UNIQUE,
                    size_bytes INTEGER NOT NULL,
                    page_count INTEGER,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    error TEXT
                );

                CREATE TABLE IF NOT EXISTS pages (
                    document_id TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    ocr_used INTEGER NOT NULL DEFAULT 0,
                    ocr_error TEXT,
                    image_count INTEGER NOT NULL DEFAULT 0,
                    table_count INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY(document_id, page_number)
                );

                CREATE TABLE IF NOT EXISTS chunks (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    token_count INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    duration_ms REAL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chunk_spans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chunk_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    start_word_index INTEGER NOT NULL,
                    end_word_index INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    heading TEXT,
                    kind TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_chunk_spans_chunk
                ON chunk_spans(chunk_id);

                CREATE TABLE IF NOT EXISTS visual_assets (
                    image_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    file_path TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    width INTEGER NOT NULL DEFAULT 0,
                    height INTEGER NOT NULL DEFAULT 0,
                    description TEXT,
                    bbox_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (image_id, page_number)
                );

                CREATE INDEX IF NOT EXISTS idx_visual_assets_document
                ON visual_assets(document_id);
            ''')

            columns = {
                row['name']
                for row in db.execute(
                    'PRAGMA table_info(pages)'
                ).fetchall()
            }

            if 'text_blocks' not in columns:
                db.execute("""
                    ALTER TABLE pages
                    ADD COLUMN text_blocks TEXT NOT NULL DEFAULT '[]'
                """)

    # ---------------------------------------------------------
    # Query activity tracking
    # ---------------------------------------------------------

    def record_event(
        self,
        kind: str,
        duration_ms: float | None = None,
    ) -> None:
        """Record a real application event."""
        created_at = datetime.now(timezone.utc).isoformat()

        with self.connection() as db:
            db.execute(
                '''
                INSERT INTO events(kind, duration_ms, created_at)
                VALUES (?, ?, ?)
                ''',
                (kind, duration_ms, created_at),
            )

    def query_activity(self, days: int = 7) -> list[dict]:
        """Return daily query counts for the requested period."""
        days = max(1, min(days, 90))

        today = datetime.now(timezone.utc).date()
        start_date = today - timedelta(days=days - 1)

        with self.connection() as db:
            rows = db.execute(
                '''
                SELECT
                    date(created_at) AS activity_date,
                    COUNT(*) AS query_count
                FROM events
                WHERE kind = 'query'
                  AND date(created_at) >= ?
                  AND date(created_at) <= ?
                GROUP BY date(created_at)
                ORDER BY activity_date
                ''',
                (start_date.isoformat(), today.isoformat()),
            ).fetchall()

        counts = {
            row['activity_date']: row['query_count']
            for row in rows
        }

        return [
            {
                'date': (
                    start_date + timedelta(days=offset)
                ).isoformat(),
                'queries': counts.get(
                    (
                        start_date + timedelta(days=offset)
                    ).isoformat(),
                    0,
                ),
            }
            for offset in range(days)
        ]

    # ---------------------------------------------------------
    # Document and page storage
    # ---------------------------------------------------------

    def pages_for_reindex(self, document_id: str):
        with self.connection() as db:
            return db.execute(
                '''
                SELECT document_id, page_number, text_blocks
                FROM pages
                WHERE document_id=?
                ORDER BY page_number
                ''',
                (document_id,),
            ).fetchall()

    def replace_chunks_with_spans(
        self,
        document_id: str,
        chunks: list[tuple],
        spans: list[tuple],
    ) -> None:
        """Atomically archive old chunks before replacing them."""
        with self.connection() as db:
            db.execute('''
                CREATE TABLE IF NOT EXISTS chunks_legacy (
                    migration_id TEXT NOT NULL,
                    id TEXT,
                    document_id TEXT,
                    page_number INTEGER,
                    content TEXT,
                    token_count INTEGER,
                    archived_at TEXT NOT NULL
                )
            ''')

            db.execute(
                '''
                INSERT INTO chunks_legacy
                SELECT
                    hex(randomblob(16)),
                    id,
                    document_id,
                    page_number,
                    content,
                    token_count,
                    datetime('now')
                FROM chunks
                WHERE document_id=?
                ''',
                (document_id,),
            )

            db.execute(
                'DELETE FROM chunk_spans WHERE document_id=?',
                (document_id,),
            )

            db.execute(
                'DELETE FROM chunks WHERE document_id=?',
                (document_id,),
            )

            db.executemany(
                '''
                INSERT INTO chunks(
                    id, document_id, page_number, content, token_count
                )
                VALUES(?,?,?,?,?)
                ''',
                chunks,
            )

            db.executemany(
                '''
                INSERT INTO chunk_spans(
                    chunk_id, document_id, page_number,
                    start_word_index, end_word_index,
                    text, heading, kind
                )
                VALUES(?,?,?,?,?,?,?,?)
                ''',
                spans,
            )

    def list_documents(self):
        with self.connection() as db:
            return db.execute(
                'SELECT * FROM documents ORDER BY created_at DESC'
            ).fetchall()

    def document(self, document_id: str):
        with self.connection() as db:
            return db.execute(
                'SELECT * FROM documents WHERE id = ?',
                (document_id,),
            ).fetchone()

    def insert_document(self, values: tuple) -> None:
        with self.connection() as db:
            db.execute(
                '''
                INSERT INTO documents(
                    id, filename, stored_path, sha256, size_bytes,
                    page_count, status, created_at, error
                )
                VALUES(?,?,?,?,?,?,?,?,?)
                ''',
                values,
            )

    def update_document(
        self,
        document_id: str,
        status: str,
        page_count: int | None = None,
        error: str | None = None,
    ) -> None:
        with self.connection() as db:
            db.execute(
                '''
                UPDATE documents
                SET status=?,
                    page_count=COALESCE(?, page_count),
                    error=?
                WHERE id=?
                ''',
                (status, page_count, error, document_id),
            )

    # ---------------------------------------------------------
    # Atomic content replacement
    # ---------------------------------------------------------

    def replace_content(
        self,
        document_id: str,
        pages: list[tuple],
        chunks: list[tuple],
        spans: list[tuple] | None = None,
    ) -> None:
        """
        Replace pages, chunks and evidence spans atomically.

        Page records:
            7 fields: document_id, page_number, text, ocr_used,
                      ocr_error, image_count, table_count

            8 fields: same fields plus text_blocks

        Chunk records:
            id, document_id, page_number, content, token_count

        Span records:
            chunk_id, document_id, page_number,
            start_word_index, end_word_index,
            text, heading, kind
        """
        spans = spans or []

        # Validate document ownership before writing anything.
        for chunk in chunks:
            if len(chunk) != 5 or chunk[1] != document_id:
                raise ValueError(
                    'Invalid chunk record or document ID mismatch.'
                )

        for span in spans:
            if len(span) != 8 or span[1] != document_id:
                raise ValueError(
                    'Invalid span record or document ID mismatch.'
                )

        chunk_ids = {chunk[0] for chunk in chunks}

        for span in spans:
            if span[0] not in chunk_ids:
                raise ValueError(
                    f'Span references an unknown chunk: {span[0]}'
                )

        page_rows = []

        for page in pages:
            if len(page) == 7:
                page_rows.append((*page, '[]'))

            elif len(page) == 8:
                text_blocks = page[7]

                if not isinstance(text_blocks, str):
                    text_blocks = json.dumps(
                        text_blocks,
                        ensure_ascii=False,
                    )

                page_rows.append((*page[:7], text_blocks))

            else:
                raise ValueError(
                    'Page record must contain 7 or 8 fields.'
                )

        with self.connection() as db:
            db.execute(
                'DELETE FROM chunk_spans WHERE document_id=?',
                (document_id,),
            )

            db.execute(
                'DELETE FROM chunks WHERE document_id=?',
                (document_id,),
            )

            db.execute(
                'DELETE FROM pages WHERE document_id=?',
                (document_id,),
            )

            db.executemany(
                '''
                INSERT INTO pages(
                    document_id, page_number, text, ocr_used,
                    ocr_error, image_count, table_count, text_blocks
                )
                VALUES(?,?,?,?,?,?,?,?)
                ''',
                page_rows,
            )

            db.executemany(
                '''
                INSERT INTO chunks(
                    id, document_id, page_number, content, token_count
                )
                VALUES(?,?,?,?,?)
                ''',
                chunks,
            )

            if spans:
                db.executemany(
                    '''
                    INSERT INTO chunk_spans(
                        chunk_id, document_id, page_number,
                        start_word_index, end_word_index,
                        text, heading, kind
                    )
                    VALUES(?,?,?,?,?,?,?,?)
                    ''',
                    spans,
                )

    # ---------------------------------------------------------
    # Page and chunk retrieval
    # ---------------------------------------------------------

    def page(self, document_id: str, page_number: int):
        with self.connection() as db:
            return db.execute(
                '''
                SELECT *
                FROM pages
                WHERE document_id=? AND page_number=?
                ''',
                (document_id, page_number),
            ).fetchone()

    def chunks(self, document_ids: list[str] | None = None):
        query = '''
            SELECT chunks.*, documents.filename
            FROM chunks
            JOIN documents ON chunks.document_id=documents.id
            WHERE documents.status='ready'
        '''

        params: list[str] = []

        if document_ids:
            query += (
                ' AND chunks.document_id IN '
                f"({','.join('?' * len(document_ids))})"
            )

            params.extend(document_ids)

        with self.connection() as db:
            return db.execute(query, params).fetchall()

    def spans_for_chunks(self, chunk_ids: list[str]):
        if not chunk_ids:
            return []

        placeholders = ','.join('?' * len(chunk_ids))

        query = f'''
            SELECT s.*, p.text_blocks
            FROM chunk_spans s
            JOIN pages p
              ON p.document_id=s.document_id
             AND p.page_number=s.page_number
            WHERE s.chunk_id IN ({placeholders})
            ORDER BY s.chunk_id, s.id
        '''

        with self.connection() as db:
            return db.execute(query, chunk_ids).fetchall()

    # ---------------------------------------------------------
    # Document statistics
    # ---------------------------------------------------------

    def counts(self, document_id: str) -> dict[str, int]:
        with self.connection() as db:
            row = db.execute(
                '''
                SELECT
                    (
                        SELECT COUNT(*)
                        FROM chunks
                        WHERE document_id=?
                    ) AS chunk_count,
                    COALESCE(SUM(ocr_used),0) AS ocr_pages,
                    COALESCE(SUM(table_count),0) AS table_count,
                    COALESCE(SUM(image_count),0) AS image_count,
                    COUNT(*) AS text_pages
                FROM pages
                WHERE document_id=?
                ''',
                (document_id, document_id),
            ).fetchone()

            return dict(row)

    # ---------------------------------------------------------
    # Document deletion
    # ---------------------------------------------------------

    def delete_document(self, document_id: str) -> None:
        with self.connection() as db:
            db.execute(
                'DELETE FROM chunk_spans WHERE document_id=?',
                (document_id,),
            )

            db.execute(
                'DELETE FROM chunks WHERE document_id=?',
                (document_id,),
            )

            db.execute(
                'DELETE FROM pages WHERE document_id=?',
                (document_id,),
            )

            db.execute(
                'DELETE FROM visual_assets WHERE document_id=?',
                (document_id,),
            )

            db.execute(
                'DELETE FROM documents WHERE id=?',
                (document_id,),
            )

    # ---------------------------------------------------------
    # Visual asset storage
    # ---------------------------------------------------------

    def replace_visual_assets(
        self,
        document_id: str,
        assets: list[dict],
    ) -> None:
        """Replace visual asset records for one document."""

        created_at = datetime.now(timezone.utc).isoformat()
        rows = []

        for asset in assets:
            if asset.get("document_id") != document_id:
                raise ValueError("Visual asset document ID mismatch.")

            for occurrence in asset.get("occurrences") or []:
                page_number = int(occurrence["page_number"])
                rows.append((
                    asset["image_id"],
                    document_id,
                    page_number,
                    asset["file_path"],
                    asset["sha256"],
                    int(asset.get("width", 0)),
                    int(asset.get("height", 0)),
                    asset.get("description"),
                    json.dumps(
                        occurrence.get("bbox", []),
                        ensure_ascii=False,
                    ),
                    created_at,
                ))

        with self.connection() as db:
            db.execute(
                "DELETE FROM visual_assets WHERE document_id=?",
                (document_id,),
            )

            if rows:
                db.executemany(
                    """
                    INSERT INTO visual_assets (
                        image_id, document_id, page_number, file_path,
                        sha256, width, height, description, bbox_json,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )

    def visual_assets(
        self,
        document_ids: list[str] | None = None,
    ) -> list:
        """Retrieve visual assets, optionally for selected documents."""

        query = "SELECT * FROM visual_assets WHERE 1=1"
        params = []

        if document_ids:
            placeholders = ",".join("?" for _ in document_ids)
            query += f" AND document_id IN ({placeholders})"
            params.extend(document_ids)

        query += " ORDER BY document_id, page_number"

        with self.connection() as db:
            return db.execute(query, params).fetchall()
