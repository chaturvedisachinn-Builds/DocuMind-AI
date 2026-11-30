# DocuMind AI backend

CPU-first FastAPI backend for the existing React frontend. It persists documents, page metadata, chunks, and retrieval evidence in SQLite. The architecture includes optional lazy MiniLM/Chroma semantic retrieval, RRF hybrid retrieval, CPU Cross-Encoder reranking, and a backend-only Gemini provider.

## Run

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000/docs` for the API contract. The implemented baseline provides synchronous one-at-a-time ingestion, duplicate detection, persistent documents/pages/chunks, BM25 retrieval, verified evidence references, extractive grounded answers, and abstention.

Run tests with:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

## Windows OCR setup

Install **Tesseract OCR** for Windows, then add its installation directory (commonly `C:\Program Files\Tesseract-OCR`) to `PATH`. Restart PowerShell and verify with `tesseract --version`. DocuMind only records OCR text when Tesseract actually succeeds; otherwise each affected page stores an engine error.

## Honest status

`pytest tests -q` currently passes two deterministic BM25 tests. PyMuPDF/pdfplumber, MiniLM/ChromaDB, Cross-Encoder, and Gemini dependencies are declared but cannot be installed in the current environment because DNS resolution for `pypi.org` fails. Consequently PDF ingestion, semantic indexing, reranking, Gemini generation/vision, and end-to-end acceptance tests are **not verified**. See `PROJECT_STATUS.md` for the exact dependency diagnosis and status.
