
from dataclasses import dataclass
from pathlib import Path
from io import BytesIO
import hashlib
import json
import re
import uuid


@dataclass
class ParsedPage:
    page_number: int
    text: str
    ocr_used: bool
    ocr_error: str | None
    image_count: int
    table_count: int
    text_blocks: list[dict]
    native_text: str = ""
    table_text: str = ""



@dataclass
class ExtractedImage:
    """A unique image asset and the PDF page locations where it appears."""
    image_id: str
    document_id: str
    file_path: str
    sha256: str
    width: int
    height: int
    extension: str
    occurrences: list[dict]


def extract_pdf_images(
    pdf_path: Path,
    document_id: str,
    output_dir: Path,
) -> list[dict]:
    """Extract embedded PDF images once and write a page-aware manifest.

    Duplicate image bytes are stored once per document; every occurrence keeps
    its own page number and PDF-coordinate bounding box. This is deliberately
    independent of OCR/text extraction and does not alter the SQLite schema.
    """
    try:
        import fitz
    except ImportError as error:
        raise RuntimeError("Image extraction requires PyMuPDF.") from error

    output_dir.mkdir(parents=True, exist_ok=True)
    assets: dict[str, dict] = {}
    pdf = fitz.open(pdf_path)
    try:
        for page_index, page in enumerate(pdf, start=1):
            for image_info in page.get_images(full=True):
                xref = int(image_info[0])
                extracted = pdf.extract_image(xref)
                image_bytes = extracted.get("image", b"")
                if not image_bytes:
                    continue

                digest = hashlib.sha256(image_bytes).hexdigest()
                extension = re.sub(
                    r"[^a-zA-Z0-9]", "", extracted.get("ext", "png")
                ).lower() or "png"
                image_id = f"img_{digest[:16]}"
                asset = assets.get(digest)
                if asset is None:
                    filename = f"{image_id}.{extension}"
                    target = output_dir / filename
                    if not target.exists():
                        target.write_bytes(image_bytes)
                    asset = {
                        "image_id": image_id,
                        "document_id": document_id,
                        "file_path": str(target),
                        "sha256": digest,
                        "width": int(extracted.get("width", 0)),
                        "height": int(extracted.get("height", 0)),
                        "extension": extension,
                        "occurrences": [],
                    }
                    assets[digest] = asset

                try:
                    rectangles = page.get_image_rects(xref, transform=False)
                except Exception:
                    rectangles = []
                for rect in rectangles:
                    asset["occurrences"].append({
                        "page_number": page_index,
                        "bbox": [
                            round(float(rect.x0), 3),
                            round(float(rect.y0), 3),
                            round(float(rect.x1), 3),
                            round(float(rect.y1), 3),
                        ],
                        "xref": xref,
                    })
    finally:
        pdf.close()

    result = list(assets.values())
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return result

def sha256(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def _extract_word_coordinates(page: object) -> list[dict]:
    """Extract word-level text and bounding boxes from a PDF page."""
    words = []

    for item in page.get_text("words", sort=True):
        x0, y0, x1, y1, word = item[:5]
        word = _normalize_currency_text(word)

        if not word.strip():
            continue

        words.append({
            "text": word,
            "x0": round(float(x0), 3),
            "y0": round(float(y0), 3),
            "x1": round(float(x1), 3),
            "y1": round(float(y1), 3),
        })

    return words


def _ocr(page: object) -> tuple[str, str | None, list[dict]]:
    """Run OCR and convert image coordinates into PDF page coordinates."""
    try:
        import pytesseract
        import fitz
        from PIL import Image
        from app.config import settings

        if settings.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd

        pixels = page.get_pixmap(
            matrix=fitz.Matrix(2, 2),
            alpha=False,
        )

        image = Image.open(BytesIO(pixels.tobytes("png")))

        ocr_data = pytesseract.image_to_data(
            image,
            output_type=pytesseract.Output.DICT,
        )

        scale_x = page.rect.width / image.width
        scale_y = page.rect.height / image.height

        words = []
        text_parts = []

        for index, raw_word in enumerate(ocr_data["text"]):
            word = _normalize_currency_text(raw_word.strip())

            if not word:
                continue

            try:
                confidence = float(ocr_data["conf"][index])
            except (ValueError, TypeError):
                confidence = -1

            if confidence < 0:
                continue

            left = ocr_data["left"][index]
            top = ocr_data["top"][index]
            width = ocr_data["width"][index]
            height = ocr_data["height"][index]

            x0 = left * scale_x
            y0 = top * scale_y
            x1 = (left + width) * scale_x
            y1 = (top + height) * scale_y

            words.append({
                "text": word,
                "x0": round(float(x0), 3),
                "y0": round(float(y0), 3),
                "x1": round(float(x1), 3),
                "y1": round(float(y1), 3),
            })

            text_parts.append(word)

        return " ".join(text_parts), None, words

    except Exception as error:
        return "", str(error), []


def _normalize_currency_text(value: str) -> str:
    """Restore ₹ when PDF font encoding extracts it as uppercase I."""
    if not value:
        return value

    # Only repair an uppercase I immediately before a numeric amount.
    # Ordinary words and standalone capital-I characters remain untouched.
    return re.sub(r"(?<![A-Za-z])I(?=\s*\d)", "₹", value)


def _clean_cell(value: object) -> str:
    """Normalize a table cell without losing meaningful text."""
    if value is None:
        return ""

    cleaned = re.sub(r"\s+", " ", str(value)).strip()
    return _normalize_currency_text(cleaned)


def _tables_to_searchable_text(
    tables: list,
    page_number: int,
) -> str:
    """Convert extracted tables into searchable, self-contained rows."""
    sections: list[str] = []
    table_number = 0

    for raw_table in tables or []:
        rows = [
            [_clean_cell(cell) for cell in row]
            for row in (raw_table or [])
            if row and any(_clean_cell(cell) for cell in row)
        ]

        if len(rows) < 2:
            continue

        width = max(len(row) for row in rows)

        rows = [
            row + [""] * (width - len(row))
            for row in rows
        ]

        while width > 1 and all(
            not row[width - 1] for row in rows
        ):
            width -= 1
            rows = [row[:width] for row in rows]

        headers = rows[0]

        if not any(headers):
            headers = [
                f"Column {index + 1}"
                for index in range(width)
            ]
            data_rows = rows
        else:
            headers = [
                value or f"Column {index + 1}"
                for index, value in enumerate(headers)
            ]
            data_rows = rows[1:]

        table_number += 1

        lines = [
            f"Table {table_number} on page {page_number}. "
            f"Column headers: " + " | ".join(headers)
        ]

        for row_index, row in enumerate(data_rows, start=1):
            pairs = [
                f"{headers[index]}: {row[index]}"
                for index in range(width)
                if row[index]
            ]

            if pairs:
                lines.append(
                    f"Table {table_number}, row {row_index}: "
                    + " | ".join(pairs)
                )

        if len(lines) > 1:
            sections.append("\n".join(lines))

    return "\n\n".join(sections)


def parse_pdf(path: Path) -> list[ParsedPage]:
    """Extract page text, tables, OCR text, and word coordinates."""
    try:
        import fitz
        import pdfplumber
    except ImportError as error:
        raise RuntimeError(
            "PDF processing dependencies are unavailable. "
            "Install PyMuPDF and pdfplumber from requirements.txt."
        ) from error

    document = fitz.open(path)

    table_text_by_page: dict[int, str] = {}
    table_counts: dict[int, int] = {}

    try:
        with pdfplumber.open(path) as pdf:
            for number, pdf_page in enumerate(pdf.pages, 1):
                try:
                    extracted_tables = pdf_page.extract_tables() or []
                except Exception:
                    extracted_tables = []

                table_counts[number] = sum(
                    1
                    for table in extracted_tables
                    if table and any(
                        any(_clean_cell(cell) for cell in row)
                        for row in table if row
                    )
                )

                table_text_by_page[number] = (
                    _tables_to_searchable_text(
                        extracted_tables,
                        number,
                    )
                )

    except Exception:
        table_counts = {}
        table_text_by_page = {}

    pages: list[ParsedPage] = []

    try:
        for index, page in enumerate(document, 1):
            native_text = page.get_text(
                "text",
                sort=True,
            ).strip()
            native_text = _normalize_currency_text(native_text)

            ocr_used = False
            ocr_error = None

            text_blocks = _extract_word_coordinates(page)

            if len(native_text) < 24:
                ocr_text, ocr_error, ocr_blocks = _ocr(page)

                if ocr_text.strip():
                    native_text = _normalize_currency_text(ocr_text.strip())
                    text_blocks = ocr_blocks
                    ocr_used = True

            table_text = table_text_by_page.get(
                index,
                "",
            ).strip()

            text_parts = [
                part
                for part in (native_text, table_text)
                if part
            ]

            combined_text = "\n\n".join(text_parts)

            pages.append(
                ParsedPage(
                    page_number=index,
                    text=combined_text,
                    ocr_used=ocr_used,
                    ocr_error=ocr_error,
                    image_count=len(page.get_images(full=True)),
                    table_count=table_counts.get(index, 0),
                    text_blocks=text_blocks,
                    native_text=native_text,
                    table_text=table_text,
                )
            )

    finally:
        document.close()

    return pages


def chunk_pages(
    document_id: str,
    pages: list[ParsedPage],
    chunk_size: int,
    overlap: int,
) -> list[tuple[str, str, int, str, int]]:
    """Create page-local chunks from narrative text and table rows."""
    chunks = []

    safe_chunk_size = max(1, int(chunk_size))
    safe_overlap = max(
        0,
        min(int(overlap), safe_chunk_size - 1),
    )

    stride = safe_chunk_size - safe_overlap

    for page in pages:
        words = re.findall(r"\S+", page.text)
        start = 0

        while start < len(words):
            selected = words[start:start + safe_chunk_size]

            if not selected:
                break

            content = " ".join(selected)

            chunks.append((
                str(uuid.uuid4()),
                document_id,
                page.page_number,
                content,
                len(selected),
            ))

            if start + safe_chunk_size >= len(words):
                break

            start += stride

    return chunks


def chunk_spans_for_chunks(
    document_id: str,
    pages: list[ParsedPage],
    chunks: list[tuple],
    chunk_size: int,
    overlap: int,
) -> list[tuple]:
    """
    Generate evidence spans for the exact chunks created by chunk_pages.

    Span tuple:
    (
        chunk_id,
        document_id,
        page_number,
        start_word_index,
        end_word_index,
        text,
        heading,
        kind,
    )

    Narrative indexes map to text_blocks only when the token count
    matches the coordinate block count. Otherwise, indexes are placed
    outside the coordinate range to avoid incorrect PDF highlights.

    Table evidence is searchable but deliberately has no fabricated
    coordinate rectangles.
    """
    safe_chunk_size = max(1, int(chunk_size))
    safe_overlap = max(
        0,
        min(int(overlap), safe_chunk_size - 1),
    )

    stride = safe_chunk_size - safe_overlap
    spans = []

    chunks_by_page: dict[int, list[tuple]] = {}

    for chunk in chunks:
        if len(chunk) < 5:
            raise ValueError("Invalid chunk record.")

        chunk_id, chunk_doc_id, page_number, content, token_count = chunk

        if chunk_doc_id != document_id:
            raise ValueError(
                "Chunk document ID does not match span document ID."
            )

        chunks_by_page.setdefault(page_number, []).append(chunk)

    pages_by_number = {
        page.page_number: page
        for page in pages
    }

    for page_number, page_chunks in chunks_by_page.items():
        page = pages_by_number.get(page_number)

        if page is None:
            raise ValueError(
                f"Page {page_number} was not found while building spans."
            )

        all_words = re.findall(r"\S+", page.text)
        native_words = re.findall(r"\S+", page.native_text or "")
        table_words = re.findall(r"\S+", page.table_text or "")

        native_count = len(native_words)
        table_count = len(table_words)

        if native_count + table_count != len(all_words):
            raise ValueError(
                f"Token alignment failed on page {page_number}. "
                "Refusing to create potentially incorrect evidence spans."
            )

        coordinate_mapping_valid = (
            native_count == len(page.text_blocks)
        )

        # Reproduce the exact chunk start positions used by chunk_pages.
        # Do not advance by token_count: overlapping chunks share tokens.
        chunk_start = 0

        for chunk in page_chunks:
            chunk_id, _, _, content, token_count = chunk

            if not isinstance(token_count, int) or token_count < 0:
                raise ValueError(
                    f"Invalid token count in chunk {chunk_id}."
                )

            chunk_words = re.findall(r"\S+", content)

            if len(chunk_words) != token_count:
                raise ValueError(
                    f"Stored token count does not match content for {chunk_id}."
                )

            chunk_end = chunk_start + token_count
            expected_words = all_words[chunk_start:chunk_end]

            if chunk_words != expected_words:
                raise ValueError(
                    f"Chunk token alignment failed on page {page_number}, "
                    f"chunk {chunk_id}, starting at word {chunk_start}."
                )

            # Narrative portion of this chunk.
            narrative_start = chunk_start
            narrative_end = min(chunk_end, native_count)

            if narrative_start < narrative_end:
                narrative_text = " ".join(
                    all_words[narrative_start:narrative_end]
                )

                if coordinate_mapping_valid:
                    span_start = narrative_start
                    span_end = narrative_end - 1
                else:
                    # Preserve evidence text without creating false highlights.
                    span_start = (
                        len(page.text_blocks) + 1 + narrative_start
                    )
                    span_end = (
                        len(page.text_blocks) + 1 + narrative_end - 1
                    )

                spans.append((
                    chunk_id,
                    document_id,
                    page_number,
                    span_start,
                    span_end,
                    narrative_text,
                    None,
                    "text",
                ))

            # Table portion of this chunk.
            table_part_start = max(chunk_start, native_count)
            table_part_end = min(chunk_end, native_count + table_count)

            if table_part_start < table_part_end:
                table_text = " ".join(
                    all_words[table_part_start:table_part_end]
                )

                # Table indexes are deliberately outside text_blocks.
                # This retains searchable evidence without fake rectangles.
                table_local_start = table_part_start - native_count
                table_local_end = table_part_end - native_count - 1

                synthetic_base = (
                    len(page.text_blocks) + 1 + native_count + 1
                )

                table_index_start = synthetic_base + table_local_start
                table_index_end = synthetic_base + table_local_end

                spans.append((
                    chunk_id,
                    document_id,
                    page_number,
                    table_index_start,
                    table_index_end,
                    table_text,
                    None,
                    "table",
                ))

            # Advance by the same stride as chunk_pages().
            chunk_start += stride

        # Validate that all page content was covered by the generated chunks.
        if page_chunks and chunk_start - stride < len(all_words):
            last_chunk = page_chunks[-1]
            last_chunk_count = last_chunk[4]

            covered_until = (
                chunk_start - stride + last_chunk_count
            )

            if covered_until < len(all_words):
                raise ValueError(
                    f"Not all page tokens were mapped on page {page_number}."
                )

    if len(spans) == 0 and len(chunks) > 0:
        raise ValueError(
            "Chunks were generated, but no evidence spans were created."
        )

    return spans
