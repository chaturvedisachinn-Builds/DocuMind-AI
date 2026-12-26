# Verification (2026-12-26, Linux, Python 3.12)

## Run
- 48 backend tests passed, including four source-coverage cases.
- Live API smoke test: health, upload, calculation, PDF download and delete passed; CORS allowed localhost:5173. Embeddings and Chroma were off.
- Frontend TypeScript check and production build passed.

## Not run
- Windows 11 and `start.ps1`
- Installing the exact versions in `requirements.txt`
- Browser interaction and highlight alignment
- Live Gemini, semantic search, Chroma, hybrid fusion with real models, reranking, OCR
- Multi-document answer quality; the resume plus report, two technical PDF, overlapping-term and numerical scenarios with real documents
