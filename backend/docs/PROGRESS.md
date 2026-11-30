# Development progress

## Milestone 1 — foundation

Implemented: FastAPI app, versioned document and chat routes, CORS for the existing Vite frontend, SQLite schema, safe local file storage, health endpoint, and config separation.

## Milestone 2 — document intelligence

Implemented: PDF validation, upload-size limit, SHA-256 duplicate detection, PyMuPDF page text/image metadata, pdfplumber table counts, text-sparse-page OCR attempt with honest unavailable-Tesseract reporting, document-aware chunks, and deletion cleanup.

## Milestone 3 — retrieval and evidence

Implemented: real in-process BM25 over persisted chunks, extractive evidence-backed response, retrieved-page citations, and evidence-insufficient abstention.

## Remaining milestones

MiniLM/Chroma semantic retrieval, RRF, reranking, Gemini provider and vision, evaluation runs, tests, real frontend/API integration, and PDF rendering remain unimplemented. Do not claim their success before tests and integration are completed.

## Milestone 4 — frontend API seam

Implemented: the existing frontend API client now calls the versioned backend when `VITE_USE_MOCK=false`. PDF uploads, document deletion, health status, and evidence-backed chat requests no longer use simulated responses in HTTP mode. The frontend production build passed after this change.

Still pending: initial server-side document hydration on page load, `pdfjs-dist` page rendering, citation highlights, measured analytics, and user-facing handling of upload errors. The visual workspace preview remains a demonstration document until the renderer milestone is completed.

## Test record

- Python source compilation: passed.
- BM25 deterministic smoke test: passed.
- Frontend production build: passed.
- Pytest/API test suite: not run. The local virtual environment still lacks pytest and FastAPI because package download/install did not complete in the command window.
