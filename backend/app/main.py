
import json
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from time import perf_counter
import threading
import uuid

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import settings
from .processing import (
    chunk_pages,
    chunk_spans_for_chunks,
    parse_pdf,
    sha256,
)
from .retrieval import (
    bm25,
    filter_chunks_by_page,
    reciprocal_rank_fusion,
    requested_page_number,
)
from .vectors import vector_index
from .rerank import reranker
from .gemini import generate as generate_gemini, validate as validate_gemini
from .evidence import select as select_evidence, compose_exact_evidence
from .response_policy import generation_unavailable_response
from .schemas import (
    DocumentDetail,
    DocumentSummary,
    PageEvidence,
    QueryRequest,
    QueryResponse,
)
from .storage import Storage
from .uploads import UploadTooLarge, stream_to_temporary_file
from .multi_document import balanced_evidence
from .calculations import calculate, operation
from .table_answers import revenue_expense_gap_answer


settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.upload_dir.mkdir(parents=True, exist_ok=True)

storage = Storage(settings.sqlite_path)
processing_lock = threading.Lock()
logger = logging.getLogger(__name__)

app = FastAPI(title='DocuMind AI API', version='0.2.0')

# CORS: allow the local Vite frontend on ports 5173 and 5174.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        'http://localhost:5173',
        'http://localhost:5174',
        'http://127.0.0.1:5173',
        'http://127.0.0.1:5174',
    ],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)



def summary(row) -> DocumentSummary:
    return DocumentSummary(
        id=row['id'],
        filename=row['filename'],
        size_bytes=row['size_bytes'],
        page_count=row['page_count'],
        status=row['status'],
        created_at=row['created_at'],
        error=row['error'],
    )


@app.on_event('startup')
def recover_interrupted_uploads() -> None:
    """Mark uploads cut off by a crash or restart as failed so they can be retried.

    Assumes a single backend process, which is how the app runs locally.
    """
    with storage.connection() as db:
        db.execute(
            "UPDATE documents SET status='failed', error=? WHERE status='processing'",
            ('Processing was interrupted. Upload the file again.',),
        )


@app.get('/')
def root():
    return {'name': 'DocuMind AI API', 'docs': '/docs'}


@app.get('/health')
def health():
    return {
        'status': 'ok',
        'storage': str(settings.sqlite_path),
        'embeddings_enabled': settings.enable_embeddings,
        'chroma_enabled': settings.enable_chroma,
        'semantic_ready': vector_index.enabled and vector_index.error is None,
        'semantic_error': vector_index.error,
        'gemini_configured': bool(settings.gemini_api_key),
    }


@app.get('/api/v1/documents', response_model=list[DocumentSummary])
def documents():
    return [summary(row) for row in storage.list_documents()]


@app.post(
    '/api/v1/documents/upload',
    response_model=DocumentDetail,
    status_code=201,
)
def upload_document(file: UploadFile = File(...)):
    if (
        file.content_type not in {'application/pdf', 'application/x-pdf'}
        and not (file.filename or '').lower().endswith('.pdf')
    ):
        raise HTTPException(415, 'Only PDF files are supported.')

    document_id = str(uuid.uuid4())
    safe_name = Path(file.filename or 'document.pdf').name

    try:
        temporary_path, size_bytes = stream_to_temporary_file(
            file.file,
            settings.upload_dir,
            settings.max_upload_bytes,
        )
    except UploadTooLarge:
        raise HTTPException(
            413,
            f'Upload exceeds {settings.max_upload_bytes // 1024 // 1024} MB limit.',
        )
    except Exception:
        logger.exception('Upload streaming failed for %s', safe_name)
        raise HTTPException(400, 'Unable to read the uploaded file.')

    # Lock BEFORE the duplicate lookup so status checks and writes cannot
    # interleave. A busy request changes no database row and no stored file.
    if not processing_lock.acquire(blocking=False):
        temporary_path.unlink(missing_ok=True)
        raise HTTPException(
            409,
            'Another document is being processed. Retry when it finishes.',
        )

    try:
        return _ingest(temporary_path, safe_name, size_bytes, document_id)
    finally:
        temporary_path.unlink(missing_ok=True)
        processing_lock.release()


def _ingest(temporary_path, safe_name, size_bytes, document_id) -> DocumentDetail:
    """Store and index one upload. The caller must hold processing_lock."""
    digest = sha256(temporary_path)
    existing = storage.document_by_sha256(digest)

    if existing and existing['status'] != 'failed':
        raise HTTPException(
            409,
            detail={
                'message': 'Duplicate document',
                'document_id': existing['id'],
            },
        )

    if existing:
        document_id = existing['id']
        stored_path = Path(existing['stored_path'])
    else:
        stored_path = settings.upload_dir / f'{document_id}.pdf'

    try:
        temporary_path.replace(stored_path)
    except Exception:
        logger.exception('Upload finalization failed for %s', safe_name)
        raise HTTPException(500, 'Unable to store the uploaded file.')

    if existing:
        storage.retry_document(document_id, safe_name, str(stored_path), size_bytes)
    else:
        storage.insert_document((
            document_id,
            safe_name,
            str(stored_path),
            digest,
            size_bytes,
            None,
            'processing',
            datetime.now(timezone.utc).isoformat(),
            None,
        ))

    try:
        pages = parse_pdf(stored_path)

        chunks = chunk_pages(
            document_id,
            pages,
            settings.chunk_size,
            settings.chunk_overlap,
        )

        page_rows = [
            (
                document_id,
                page.page_number,
                page.text,
                int(page.ocr_used),
                page.ocr_error,
                page.image_count,
                page.table_count,
                page.text_blocks,
            )
            for page in pages
        ]

        # Build precise evidence spans for every stored chunk.
        spans = chunk_spans_for_chunks(
            document_id,
            pages,
            chunks,
            settings.chunk_size,
            settings.chunk_overlap,
        )

        # Save pages, chunks, and evidence spans together.
        storage.replace_content(
            document_id,
            page_rows,
            chunks,
            spans,
        )

        vector_index.add(chunks)

        storage.update_document(
            document_id,
            'ready',
            page_count=len(pages),
        )

    except Exception:
        logger.exception('PDF processing failed for document %s', document_id)
        storage.update_document(
            document_id,
            'failed',
            error='PDF processing failed. Review server logs for details.',
        )
        raise HTTPException(
            422,
            'Unable to process this PDF. Verify it is a valid, supported PDF and try again.',
        )

    row = storage.document(document_id)
    counts = storage.counts(document_id)

    return DocumentDetail(
        **summary(row).model_dump(),
        **counts,
    )


@app.get('/api/v1/documents/{document_id}', response_model=DocumentDetail)
def document(document_id: str):
    row = storage.document(document_id)

    if not row:
        raise HTTPException(404, 'Document not found.')

    return DocumentDetail(
        **summary(row).model_dump(),
        **storage.counts(document_id),
    )


@app.get('/api/v1/documents/{document_id}/file')
def document_file(document_id: str):
    """Serve the original PDF to the frontend PDF.js viewer."""
    row = storage.document(document_id)

    if not row:
        raise HTTPException(404, 'Document not found.')

    stored_path = Path(row['stored_path'])

    if not stored_path.is_file():
        raise HTTPException(404, 'Original PDF file is unavailable.')

    return FileResponse(
        path=stored_path,
        media_type='application/pdf',
        filename=row['filename'],
        content_disposition_type='inline',
    )


@app.get('/api/v1/documents/{document_id}/pages/{page_number}')
def page(document_id: str, page_number: int):
    result = storage.page(document_id, page_number)

    if not result:
        raise HTTPException(404, 'Page not found.')

    page_data = dict(result)

    try:
        page_data['text_blocks'] = json.loads(
            page_data.get('text_blocks') or '[]'
        )
    except (TypeError, json.JSONDecodeError):
        page_data['text_blocks'] = []

    return page_data


@app.delete('/api/v1/documents/{document_id}', status_code=204)
def delete_document(document_id: str):
    row = storage.document(document_id)

    if not row:
        raise HTTPException(404, 'Document not found.')

    if row['status'] == 'processing':
        raise HTTPException(409, 'This document is still being processed.')

    Path(row['stored_path']).unlink(missing_ok=True)

    vector_index.delete_document(document_id)
    storage.delete_document(document_id)


@app.post('/api/v1/chat/query', response_model=QueryResponse)
def query(request: QueryRequest):
    started = perf_counter()
    timings = {}

    coverage: list[str] = []

    def tracked_response(**values):
        if coverage:
            values['note'] = f"{values.get('note') or ''} No evidence found in: {', '.join(coverage)}.".strip()
        # Includes all work performed before the response, including Gemini.
        elapsed_ms = (perf_counter() - started) * 1000
        timings['total_ms'] = round(elapsed_ms, 2)
        values['query_latency_ms'] = elapsed_ms
        app.state.last_query_timings = dict(timings)
        print('DocuMind query timings: ' + json.dumps(timings, sort_keys=True))

        try:
            with storage.connection() as db:
                db.execute(
                    '''
                    INSERT INTO events (kind, duration_ms, created_at)
                    VALUES (?, ?, ?)
                    ''',
                    (
                        'query',
                        elapsed_ms,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
        except Exception as error:
            print(f'Query activity logging failed: {error}')

        return QueryResponse(**values)

    stage_started = perf_counter()
    requested_page = requested_page_number(request.question)
    available_chunks = storage.chunks(
        request.document_ids,
        page_number=requested_page,
    )
    # Keep the pure helper in the request path as a defensive guard for
    # alternative storage implementations and future candidate sources.
    available_chunks = filter_chunks_by_page(available_chunks, requested_page)
    timings['load_chunks_ms'] = round((perf_counter() - stage_started) * 1000, 2)

    if requested_page is not None and not available_chunks:
        return tracked_response(
            answer='I cannot answer that from the requested page because it has no indexed document evidence.',
            answer_mode='abstained',
            abstained=True,
            evidence=[],
            note=f'No indexed evidence was found on page {requested_page}.',
        )

    stage_started = perf_counter()
    lexical = bm25(request.question, available_chunks)[:30]
    timings['bm25_ms'] = round((perf_counter() - stage_started) * 1000, 2)

    stage_started = perf_counter()
    semantic = vector_index.search(
        request.question,
        request.document_ids,
        30,
        page_number=requested_page,
    )
    timings['vector_search_ms'] = round((perf_counter() - stage_started) * 1000, 2)

    stage_started = perf_counter()
    rows = {row['id']: row for row in available_chunks}

    if semantic:
        fused = reciprocal_rank_fusion([
            [row['id'] for row, _ in lexical],
            [hit.chunk_id for hit in semantic],
        ])[:20]

        ranked = [
            (rows[chunk_id], score, 'hybrid')
            for chunk_id, score in fused
            if chunk_id in rows
        ]
    else:
        ranked = [
            (row, score, 'bm25')
            for row, score in lexical[:20]
        ]

    bm25_diagnostics = {
        row['id']: {'rank': index, 'score': score}
        for index, (row, score) in enumerate(lexical, 1)
    }

    semantic_diagnostics = {
        hit.chunk_id: {'rank': index, 'score': hit.score}
        for index, hit in enumerate(semantic, 1)
    }

    fused_diagnostics = {
        row['id']: score
        for row, score, _ in ranked
    }
    timings['fusion_diagnostics_ms'] = round((perf_counter() - stage_started) * 1000, 2)

    stage_started = perf_counter()
    reranked = reranker.rank_scored(request.question, ranked)

    # Keep a wider candidate pool for span-level evidence selection.
    # Truncating to top_k here can discard supporting passages before the
    # section-aware selector has a chance to inspect them.
    evidence_candidate_limit = max(request.top_k * 4, 20)
    ranked = [
        item
        for item, _ in reranked[:evidence_candidate_limit]
    ]
    timings['reranking_ms'] = round((perf_counter() - stage_started) * 1000, 2)

    app.state.last_retrieval_diagnostics = {
        'semantic_status': (
            'available'
            if semantic
            else ('unavailable' if vector_index.error else 'no_hits')
        ),
        'semantic_error': vector_index.error,
        'candidates': [
            {
                'chunk_id': row['id'],
                'bm25': bm25_diagnostics.get(row['id']),
                'semantic': semantic_diagnostics.get(row['id']),
                'rrf_score': fused_diagnostics.get(row['id']),
                'reranker_score': rerank_score,
                'final_rank': index,
            }
            for index, ((row, _, _), rerank_score)
            in enumerate(reranked[:request.top_k], 1)
        ],
    }

    stage_started = perf_counter()
    broad_evidence = [
        PageEvidence(
            chunk_id=row['id'],
            document_id=row['document_id'],
            filename=row['filename'],
            page_number=row['page_number'],
            snippet=row['content'][:700],
            score=round(score, 5),
            retrieval=mode,
        )
        for row, score, mode in ranked
    ]

    span_rows = storage.spans_for_chunks(
        [row['id'] for row, _, _ in ranked]
    )

    question_lower = request.question.lower()

    full_table_request = (
        any(
            phrase in question_lower
            for phrase in (
                "list all",
                "all rows",
                "every row",
                "every value",
                "all values",
                "complete table",
                "entire table",
                "full table",
                "all entries",
            )
        )
        or (
            "all" in question_lower.split()
            and any(
                term in question_lower
                for term in ("table", "values", "rows", "entries", "corresponding")
            )
        )
    )

    # Full-table questions need enough room for every extracted table row.
    # Keep the caller's normal top_k limit for ordinary questions.
    evidence_limit = 60 if operation(request.question) else 20 if full_table_request else request.top_k

    selected = select_evidence(
        request.question,
        span_rows,
        maximum=evidence_limit,
    )

    evidence = compose_exact_evidence(broad_evidence, selected)
    timings['evidence_selection_ms'] = round((perf_counter() - stage_started) * 1000, 2)


    if request.document_ids and len(set(request.document_ids)) > 1:
        balanced = balanced_evidence(
            request.question,
            request.document_ids,
            max(2, request.top_k // 2),
            storage=storage,
            vector_index=vector_index,
            reranker=reranker,
            page=requested_page,
        )

        # Preserve evidence from the main retrieval pipeline.
        # Add balanced multi-document evidence without replacing it.
        combined_evidence = {}

        for item in evidence + balanced:
            key = item.evidence_id or (
                f"{item.document_id}:{item.chunk_id}:"
                f"{item.page_number}:{item.snippet}"
            )
            if key not in combined_evidence:
                combined_evidence[key] = item

        evidence = list(combined_evidence.values())

        silent = set(request.document_ids) - {
            item.document_id for item in evidence
        }

        coverage.extend(
            row['filename']
            for row in storage.list_documents()
            if row['id'] in silent
        )


    if not evidence:
        return tracked_response(
            answer='I cannot answer that from the indexed document evidence.',
            answer_mode='abstained',
            abstained=True,
            evidence=[],
            note='No relevant lexical evidence was retrieved.',
        )

    grounded_evidence = [
        item for item in evidence if item.evidence_id
    ]

    # Resolve arithmetic comparisons directly from retrieved table rows.
    # This avoids unnecessary LLM abstention when the source contains
    # all values required for a transparent calculation.
    table_answer = revenue_expense_gap_answer(
        request.question,
        grounded_evidence,
    )
    if table_answer:
        return tracked_response(
            answer=table_answer["answer"],
            answer_mode="extractive",
            abstained=False,
            evidence=evidence,
            note="Calculated directly from retrieved table rows.",
            cited_evidence_ids=table_answer["cited_evidence_ids"],
        )

    stage_started = perf_counter()
    computed = calculate(request.question, grounded_evidence)
    if computed:
        cited = computed.get('cited_evidence_ids', [])
        abstained = 'abstain' in computed
        return tracked_response(
            answer=computed.get('abstain') or computed['answer'],
            answer_mode='abstained' if abstained else 'extractive',
            abstained=abstained,
            evidence=[item for item in evidence if abstained or item.evidence_id in cited],
            note='Calculated in code from values in the cited evidence.',
            cited_evidence_ids=cited,
        )

    generated, provider_note = generate_gemini(
        request.question,
        grounded_evidence,
    )
    timings['gemini_generation_ms'] = round((perf_counter() - stage_started) * 1000, 2)

    stage_started = perf_counter()
    answer, citations, model_abstained, validation_note = validate_gemini(
        generated,
        {item.evidence_id for item in grounded_evidence},
    )
    timings['answer_validation_ms'] = round((perf_counter() - stage_started) * 1000, 2)

    if model_abstained:
        return tracked_response(
            answer='I cannot answer that from the selected document evidence.',
            answer_mode='abstained',
            abstained=True,
            evidence=evidence,
            note='Gemini abstained after reviewing selected evidence.',
        )

    if answer:
        return tracked_response(
            answer=answer,
            answer_mode='gemini',
            abstained=False,
            evidence=evidence,
            note='Gemini answer grounded in validated selected evidence.',
            cited_evidence_ids=citations,
        )

    return tracked_response(
        evidence=evidence,
        **generation_unavailable_response(provider_note, validation_note),
    )


@app.get('/api/v1/analytics/overview')
def analytics_overview():
    rows = storage.list_documents()

    return {
        'documents': len(rows),
        'ready_documents': sum(row['status'] == 'ready' for row in rows),
        'processing_documents': sum(row['status'] == 'processing' for row in rows),
        'failed_documents': sum(row['status'] == 'failed' for row in rows),
        'measured': True,
    }


@app.get('/api/v1/analytics/query-activity')
def analytics_query_activity(days: int = 7):
    if days < 1 or days > 90:
        raise HTTPException(
            400,
            'Days must be between 1 and 90.',
        )

    today = datetime.now(timezone.utc).date()
    start_date = today - timedelta(days=days - 1)

    with storage.connection() as db:
        rows = db.execute(
            '''
            SELECT
                date(created_at) AS activity_date,
                COUNT(*) AS queries,
                AVG(duration_ms) AS average_latency_ms
            FROM events
            WHERE kind = ?
              AND date(created_at) >= ?
              AND date(created_at) <= ?
            GROUP BY date(created_at)
            ORDER BY activity_date
            ''',
            ('query', start_date.isoformat(), today.isoformat()),
        ).fetchall()

    measured_by_date = {
        row['activity_date']: {
            'queries': row['queries'],
            'average_latency_ms': round(
                row['average_latency_ms'] or 0,
                2,
            ),
        }
        for row in rows
    }

    activity = []

    for offset in range(days):
        activity_date = start_date + timedelta(days=offset)
        date_key = activity_date.isoformat()
        day_data = measured_by_date.get(date_key, {})

        activity.append({
            'date': date_key,
            'queries': day_data.get('queries', 0),
            'average_latency_ms': day_data.get('average_latency_ms', 0),
        })

    return {
        'days': days,
        'total_queries': sum(item['queries'] for item in activity),
        'activity': activity,
        'measured': True,
    }


@app.get('/api/v1/analytics/evaluation')
def analytics_evaluation():
    evaluation_dir = settings.data_dir / 'evaluation'

    def read_report(filename):
        report_path = evaluation_dir / filename

        if not report_path.exists():
            return None, 'not_found'

        try:
            with report_path.open('r', encoding='utf-8') as report_file:
                report = json.load(report_file)

            if not isinstance(report, dict):
                return None, 'invalid_structure'

            return report, 'available'

        except (OSError, json.JSONDecodeError):
            return None, 'read_error'

    retrieval, retrieval_status = read_report('latest_run.json')
    generation, generation_status = read_report(
        'latest_generation_run.json'
    )
    quality, quality_status = read_report('latest_quality_run.json')

    retrieval_aggregate = (
        retrieval.get('aggregate')
        if isinstance(retrieval, dict)
        else None
    )

    required_metrics = [
        'total_questions',
        'recall_at_k',
        'precision_at_k',
        'mrr',
        'citation_precision',
        'citation_recall',
        'abstention_accuracy',
        'answerable_questions',
        'unanswerable_questions',
        'average_latency_ms',
    ]

    if (
        not isinstance(retrieval_aggregate, dict)
        or not all(
            metric in retrieval_aggregate
            for metric in required_metrics
        )
    ):
        retrieval = None
        retrieval_status = (
            'invalid_structure'
            if retrieval_status == 'available'
            else retrieval_status
        )

    runs = []

    if retrieval is not None:
        runs.append({
            'run_at': retrieval.get('run_at'),
            'evaluation_type': retrieval.get(
                'evaluation_type',
                'retrieval_only',
            ),
            'top_k': retrieval.get('top_k', 5),
            'gemini_used': retrieval.get('gemini_used', False),
            'total_questions': retrieval.get('total_questions', 0),
            'aggregate': retrieval_aggregate,
            'notes': retrieval.get('notes', []),
        })

    reports = {
        'retrieval': retrieval,
        'generation': generation,
        'quality': quality,
    }

    statuses = {
        'retrieval': retrieval_status,
        'generation': generation_status,
        'quality': quality_status,
    }

    measured = any(
        status == 'available'
        for status in statuses.values()
    )

    return {
        # Backward-compatible fields for the existing frontend.
        'runs': runs,
        'measured': measured,

        # Full evaluation reports for the expanded analytics dashboard.
        'reports': reports,
        'report_status': statuses,

        'note': (
            'Evaluation reports loaded independently. '
            'Missing reports must be evaluated separately.'
            if measured
            else (
                'No valid evaluation reports found. '
                'Run the evaluation suites first.'
            )
        ),
    }
