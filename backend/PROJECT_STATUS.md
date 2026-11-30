# DocuMind AI — project status

Last verified: 2026-11-24

## Verified working

- FastAPI source compiles under Python 3.11.
- SQLite-backed PDF upload metadata, safe storage, duplicate detection, parsing status, page records, chunks, and deletion cleanup are implemented.
- PyMuPDF text extraction, image counts, pdfplumber table counts, and text-sparse OCR attempts are implemented.
- BM25 retrieval over persisted chunks, evidence records, extractive grounded responses, and insufficient-evidence abstention are implemented.
- The frontend production build passes.
- In `VITE_USE_MOCK=false` mode, the frontend client targets the versioned backend health, upload, deletion, and chat endpoints.

## Incomplete / blocked

- FastAPI, pytest, HTTPX, python-multipart, and python-dotenv are installed in the project virtual environment. PyMuPDF, pdfplumber, Pillow, pytesseract, sentence-transformers, ChromaDB, and google-genai remain unavailable because this environment cannot resolve PyPI.
- Tesseract is not installed or discoverable on this Windows machine. OCR is therefore designed to report an unavailable-engine error per page and cannot be acceptance-tested.
- MiniLM/Chroma installation and indexing cannot yet be verified because their packages are not installed. A lazy CPU-only adapter and RRF hybrid path are implemented; they remain disabled unless both `DOCUMIND_ENABLE_EMBEDDINGS=true` and `DOCUMIND_ENABLE_CHROMA=true` are set after dependency installation.
- Cross-Encoder reranking, Gemini generation/vision, evaluation execution, and `pdfjs-dist` rendering are not implemented.
- The frontend does not hydrate server documents on load or render actual PDF pages yet.

## Verified commands

```powershell
py -3.11 -m compileall -q app tests
.\.venv\Scripts\python.exe -c "from app.retrieval import bm25; ..."
npm run build
```

## Next implementation order

1. Finish Python requirements installation and run API tests.
2. Add lazy MiniLM/Chroma adapters, semantic retrieval, and RRF without breaking BM25-only mode.
3. Add optional Gemini provider and mocked tests.
4. Add frontend document hydration and `pdfjs-dist` rendering.
5. Add evaluation dataset/scripts and run final acceptance tests.

## Latest verified change

- Added `app/vectors.py`: lazy, singleton CPU-only `sentence-transformers/all-MiniLM-L6-v2` and persistent Chroma adapter, with configured batch size 8.
- Added RRF to combine BM25 and semantic ranking only when semantic search returns actual Chroma hits. BM25-only evidence remains the fallback.
- `pytest tests -q`: **2 passed** after this change.

## Dependency diagnosis — verified

- Python 3.11.2, project virtual environment, pip 26.3, default pip configuration, and 262 GB free disk are healthy.
- `fastapi`, `pytest`, `httpx`, `python-multipart`, and `python-dotenv` are installed and importable.
- A bounded binary-wheel install attempt for PyMuPDF failed with `NameResolutionError`: this environment cannot resolve `pypi.org`. This is a DNS/network blocker, not a package-version conflict. No further large-package retries were made.
- Added lazy optional Cross-Encoder reranking and a backend-only Gemini provider. Neither is enabled or claimed functional without their package/API-key prerequisites.

## Stage 3 — retrieval upgrade

- BM25 now adds real phrase, numeric, and query-intent keyword boosts while retaining its original BM25 score calculation.
- BM25 and semantic pools are capped at 30 candidates; RRF produces a 20-candidate reranker pool; only then is the final `top_k` selected.
- Reranker scores, BM25 rank/score, semantic rank/score, RRF score, and final rank are retained internally in `app.state.last_retrieval_diagnostics`; the existing evidence response contract is unchanged.
- Unit tests: **3 passed**, including a numeric traineeship-payment ranking test.
- Semantic indexing is not verified: ChromaDB and sentence-transformers import, but MiniLM is absent from the local Hugging Face cache and `huggingface.co` DNS resolution fails. No semantic score is fabricated and no existing chunks/spans were modified.

## Semantic model validation update

- The configured `sentence-transformers/all-MiniLM-L6-v2` model was found in `C:\Users\Sachin\.cache\huggingface` and passes `local_files_only=True` CPU loading.
- Vector loading now uses offline/local-only mode, preventing failed Hugging Face metadata checks from masquerading as empty semantic retrieval.
- Chroma was synchronized to the approved current index and contains 15 chunk IDs.
- Real semantic query results were returned for the responsibilities, duration/payment, and eligibility questions; duration/payment ranked its supporting Page 2 chunk first.
- Hybrid validation: the responsibilities evidence is present, duration/payment ranks first, and the eligibility chunk appears third. The eligibility ranking is not yet sufficient for final acceptance without the optional Cross-Encoder; that remains a later-stage tuning/validation item.
- `pytest tests -q`: **3 passed**.

## Stage 4 — precise evidence mapping

- Added sentence/bullet candidate selection over existing `chunk_spans`; selected ranges resolve directly to the existing `pages.text_blocks` word coordinates.
- `PageEvidence` remains backward compatible and now optionally includes stable `evidence_id`, heading, start/end word indexes, exact highlight rectangles, and selection score.
- The three target selections were verified: Page 2 responsibility bullets (words 80–128), Page 2 traineeship duration/payment (131–145), and Page 3 eligibility (41–91).
- `pytest tests -q`: **4 passed**. No Gemini provider, frontend, PDF viewer, document, page-coordinate, or chunking changes were made.

## Stage 5 — grounded Gemini and extractive fallback

- Gemini now receives only selected sentence/bullet evidence with stable IDs, pages, and exact snippets, and is required to return JSON containing `answer`, `cited_evidence_ids`, and `abstained`.
- Unknown/fabricated IDs, malformed output, and uncited factual output are rejected. Existing response fields remain and `cited_evidence_ids` was added compatibly.
- Gemini unavailability/failure now returns the highest-ranked selected evidence span as an extractive answer with its exact evidence ID; no broad chunk-prefix fallback remains.
- Unsupported founder-name validation produced no selected evidence and therefore follows the abstention path.
- `pytest tests -q`: **8 passed**. Gemini was not invoked against the external service during validation.

## Stage 6 — final automated validation

- Backend regression suite: **8 passed**.
- SQLite: `PRAGMA integrity_check` returned `ok`; preserved data contains 1 document, 3 pages, 15 chunks, 56 chunk spans, and 620 positioned page words.
- Frontend production build: `npm run build` passed. The only build observation is Vite's non-fatal bundle-size warning for the PDF worker/application chunk.
- Browser-level verification of click-to-highlight, live Gemini output, upload UI, and PDF viewer interaction remains a manual check; it is not claimed from automated backend/build validation alone.

## Runtime evidence merge fix

- Fixed `PageEvidence` construction when broad retrieval evidence and exact span evidence share fields. The dictionaries are now merged first, with exact span fields overriding defaults, then `PageEvidence` is instantiated once.
- Overlapping fields covered: chunk/document/page IDs, snippet, evidence ID, heading, word indexes, highlight rectangles, and selection score.
- Regression suite: **9 passed**, including the duplicate-key scenario with an exact stable evidence ID and highlight rectangle.
- An isolated TestClient endpoint smoke process did not return within the command window even with Gemini and semantic search monkeypatched; it is not counted as a verified endpoint smoke result. No database records were modified.

## Focused evidence accuracy correction

- Evidence responses now include only exact selected spans, in selection-score order; broad retrieved chunks that have no exact selected span are excluded from the ledger and Gemini context.
- A factual-anchor guard prevents company-name-only passages from serving as evidence for founder/CEO/owner questions. Unsupported founder validation now selects no evidence, enabling an empty-ledger abstention.
- Regression suite: **11 passed**. Responsibilities select the Page 2 `What You Will Do` bullets; duration/payment selects the Page 2 6-month/INR 20,000 span; founder selection is empty. No documents, chunks, coordinates, vectors, frontend files, or Gemini configuration changed.
