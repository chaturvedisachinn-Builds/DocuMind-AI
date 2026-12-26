# Architecture

```text
React + Vite  --HTTP-->  FastAPI  -->  SQLite (documents, pages, chunks, spans, events)
                            |------->  Chroma (optional chunk vectors)
                            |------->  Gemini (optional generation)
```
The frontend and backend are separate folders. Data stays local, except that the question and selected evidence are sent to Google when Gemini is configured.

The workspace highlights evidence rectangles on the rendered page. Rotated pages may misalign.

## Ingestion
1. The upload is streamed to a temporary file and size-checked.
2. Under a single processing lock, the file hash is checked. Ready or processing duplicates are rejected; failed ones are retried under the same ID.
3. Text, tables, OCR text and word positions are extracted per page.
4. Pages are split into chunks with evidence spans, saved to SQLite and indexed.

On startup, documents left in `processing` by an interrupted run are marked `failed`. This assumes one backend process.

## Question answering
1. Only chunks of `ready` documents are searched, optionally limited to chosen documents or a page named in the question.
2. BM25 and, if enabled, semantic search run and are merged by reciprocal rank fusion.
3. Optional cross-encoder reranking.
4. Sentence, bullet or table-row evidence is selected (`top_k`, or 20 for full-table requests).
5. Largest revenue-expense gap questions are calculated from one table without Gemini.
Supported calculation questions are then computed in code from up to 60 evidence items.
6. Otherwise Gemini answers as JSON. Unknown or missing citation IDs are rejected.
7. If there is no validated answer, the response is an abstention.

Citation validation checks that cited IDs were supplied. It does not prove that each sentence of an answer follows from them.

## Multi-document questions
Each selected document is searched, reranked and sampled separately, then evidence is interleaved. Documents with no matching evidence are named in the response note. Each evidence item sent to Gemini carries its filename and page. Claim-by-claim attribution is requested from the model, not verified.
