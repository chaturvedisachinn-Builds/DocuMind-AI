# DocuMind AI

A local-first document question-answering application for PDFs. Answers are tied to retrieved page evidence, and the app abstains when it has no validated answer.

## Features
- PDF upload with duplicate detection (by file hash) and retry of failed uploads
- Text, table and OCR extraction (OCR needs Tesseract)
- BM25 retrieval, with optional semantic search (MiniLM + Chroma), rank fusion and cross-encoder reranking
- Gemini answers that must cite supplied evidence IDs
- Code-based calculations over retrieved values (see Features)
- Six sections: Overview, Library, Workspace, AI Research (multi-document questions), Analytics, Settings
- Evidence highlighting on the PDF page

Image and chart questions are not supported.

## Stack
Python 3.11, FastAPI, SQLite, Chroma, sentence-transformers, PyMuPDF, pdfplumber, Google Gemini; React, TypeScript, Vite, Tailwind CSS, PDF.js.

## Run V2 (Windows 11)
Needs Python 3.11 and Node.js. From the repository root:
```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```
Frontend: http://localhost:5174. Backend: http://127.0.0.1:8002. The startup script creates environment files from the examples if missing. Set `GEMINI_API_KEY` in `backend\.env` for Gemini generation.

Data lives in `data\`. Do not copy the original project's `.env` without removing any storage path settings.

## Troubleshooting
- Port in use: check whether another process is using port 8002 (backend) or 5174 (frontend).
- Slow first start or first upload: packages and search models are being downloaded.
- Semantic search not ready: check Settings and `/health`; keyword search still works.
- Scanned pages have no text: install Tesseract and set `TESSERACT_CMD`.

## Tests
From `backend`: `.\.venv\Scripts\python.exe -m pytest tests -q`. With the backend running: `.\.venv\Scripts\python.exe ..\scripts\smoke_test.py`.

## Documentation
- [Architecture and RAG pipeline](docs/ARCHITECTURE.md)
- [API](docs/API.md)
- [Features and calculation limits](docs/FEATURES.md)
- [Demo guide](docs/DEMO.md)
- [Verification report](VERIFICATION.md)
- [Project status](PROJECT_STATUS.md)
