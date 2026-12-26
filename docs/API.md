# API

Base URL: `http://127.0.0.1:8001`. Interactive reference: `/docs`.

| Method and path | Purpose |
|---|---|
| `GET /health` | Service, semantic search and Gemini configuration state |
| `GET /api/v1/documents` | List documents |
| `POST /api/v1/documents/upload` | Upload a PDF (multipart field `file`) |
| `GET /api/v1/documents/{id}` | Document detail and counts |
| `GET /api/v1/documents/{id}/file` | Original PDF |
| `GET /api/v1/documents/{id}/pages/{n}` | Page text and word positions |
| `DELETE /api/v1/documents/{id}` | Delete (409 while processing) |
| `POST /api/v1/chat/query` | Ask a question |
| `GET /api/v1/analytics/overview` | Document counts |
| `GET /api/v1/analytics/query-activity?days=7` | Queries and latency, 1 to 90 days |
| `GET /api/v1/analytics/evaluation` | Saved evaluation reports, if any |

## Query
```json
{"question": "What is the stipend?", "document_ids": null, "top_k": 5}
```
The response has `answer`, `answer_mode` (`gemini`, `extractive`, `abstained`), `abstained`, `evidence`, `cited_evidence_ids`, `query_latency_ms` and `note`. Each evidence item includes the document, page number, snippet and highlight rectangles.

## Upload errors
`409` duplicate or another upload running, `413` too large, `415` not a PDF, `422` processing failed.
