"""Retrieve from each selected document separately, then interleave."""
import logging
from itertools import zip_longest

from .evidence import compose_exact_evidence, select
from .retrieval import bm25, reciprocal_rank_fusion
from .schemas import PageEvidence

logger = logging.getLogger(__name__)


def balanced_evidence(
    question,
    document_ids,
    per_document,
    *,
    storage,
    vector_index,
    reranker,
    page=None,
):
    groups = []

    for document_id in dict.fromkeys(document_ids):
        rows = {
            row['id']: row
            for row in storage.chunks(
                [document_id],
                page_number=page,
            )
        }

        if not rows:
            logger.warning(
                "MULTI_DOC_DIAG document=%s chunks=0",
                document_id,
            )
            continue

        lexical = bm25(question, list(rows.values()))[:30]

        semantic = vector_index.search(
            question,
            [document_id],
            30,
            page_number=page,
        )

        if semantic:
            fused = reciprocal_rank_fusion([
                [r['id'] for r, _ in lexical],
                [h.chunk_id for h in semantic],
            ])

            ranked = [
                (rows[i], score, 'hybrid')
                for i, score in fused
                if i in rows
            ]
        else:
            ranked = [
                (row, score, 'bm25')
                for row, score in lexical
            ]

        before_rerank = len(ranked)

        ranked = [
            item
            for item, _ in reranker.rank_scored(
                question,
                ranked[:20],
            )
        ]

        span_rows = storage.spans_for_chunks([
            r['id']
            for r, _, _ in ranked
        ])

        chosen = select(
            question,
            span_rows,
            maximum=per_document,
        )

        broad = [
            PageEvidence(
                chunk_id=r['id'],
                document_id=r['document_id'],
                filename=r['filename'],
                page_number=r['page_number'],
                snippet=r['content'][:700],
                score=float(s),
                retrieval=mode,
            )
            for r, s, mode in ranked
        ]

        final_group = compose_exact_evidence(
            broad,
            chosen,
        )[:per_document]

        logger.warning(
            "MULTI_DOC_DIAG document=%s chunks=%s lexical=%s "
            "semantic=%s ranked_before_rerank=%s "
            "ranked_after_rerank=%s spans=%s selected=%s final=%s",
            document_id,
            len(rows),
            len(lexical),
            len(semantic),
            before_rerank,
            len(ranked),
            len(span_rows),
            len(chosen),
            len(final_group),
        )

        groups.append(final_group)

    result = [
        item
        for turn in zip_longest(*groups)
        for item in turn
        if item is not None
    ]

    logger.warning(
        "MULTI_DOC_DIAG total_documents=%s final_evidence=%s",
        len(groups),
        len(result),
    )

    return result