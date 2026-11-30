import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from app.config import settings
from app.evaluation import (
    aggregate_metrics,
    calculate_abstention_metrics,
    calculate_citation_metrics,
    calculate_retrieval_metrics,
)
from app.evidence import select as select_evidence, compose_exact_evidence
from app.rerank import reranker
from app.retrieval import bm25, reciprocal_rank_fusion
from app.schemas import PageEvidence
from app.storage import Storage
from app.vectors import vector_index

from evaluation_dataset import EVALUATION_DATASET


TOP_K = 5

storage = Storage(settings.sqlite_path)


def retrieve(question: str, document_id: str) -> dict:
    """Run the same retrieval and evidence-selection pipeline as the API."""

    started = perf_counter()

    available_chunks = storage.chunks([document_id])

    lexical = bm25(question, available_chunks)[:30]

    semantic = vector_index.search(
        question,
        [document_id],
        30,
    )

    rows = {row["id"]: row for row in available_chunks}

    if semantic:
        fused = reciprocal_rank_fusion([
            [row["id"] for row, _ in lexical],
            [hit.chunk_id for hit in semantic],
        ])[:20]

        ranked = [
            (rows[chunk_id], score, "hybrid")
            for chunk_id, score in fused
            if chunk_id in rows
        ]
    else:
        ranked = [
            (row, score, "bm25")
            for row, score in lexical[:20]
        ]

    reranked = reranker.rank_scored(question, ranked)
    ranked = [item for item, _ in reranked][:TOP_K]

    broad_evidence = [
        PageEvidence(
            chunk_id=row["id"],
            document_id=row["document_id"],
            filename=row["filename"],
            page_number=row["page_number"],
            snippet=row["content"][:700],
            score=round(score, 5),
            retrieval=mode,
        )
        for row, score, mode in ranked
    ]

    span_rows = storage.spans_for_chunks(
        [row["id"] for row, _, _ in ranked]
    )

    selected = select_evidence(
        question,
        span_rows,
        maximum=TOP_K,
    )

    evidence = compose_exact_evidence(
        broad_evidence,
        selected,
    )

    elapsed_ms = (perf_counter() - started) * 1000

    return {
        "ranked_chunk_ids": [row["id"] for row, _, _ in ranked],
        "evidence": evidence,
        "latency_ms": round(elapsed_ms, 2),
        "semantic_status": (
            "available"
            if semantic
            else "unavailable" if vector_index.error
            else "no_hits"
        ),
    }


def run_evaluation() -> dict:
    results = []

    for item in EVALUATION_DATASET:
        question_id = item["id"]

        print(f"Evaluating {question_id}: {item['question']}")

        retrieval = retrieve(
            item["question"],
            item["document_id"],
        )

        evidence = retrieval["evidence"]
        evidence_chunk_ids = list(dict.fromkeys(
            entry.chunk_id for entry in evidence
        ))

        predicted_abstention = len(evidence) == 0

        result = {
            "id": question_id,
            "category": item["category"],
            "answerable": item["answerable"],
            "predicted_abstention": predicted_abstention,
            "latency_ms": retrieval["latency_ms"],
            "semantic_status": retrieval["semantic_status"],
            "ranked_chunk_ids": retrieval["ranked_chunk_ids"],
            "evidence_chunk_ids": evidence_chunk_ids,
            "evidence_count": len(evidence),
        }

        result.update(
            calculate_abstention_metrics(
                answerable=item["answerable"],
                abstained=predicted_abstention,
            )
        )

        if item["answerable"]:
            result.update(
                calculate_retrieval_metrics(
                    retrieval["ranked_chunk_ids"],
                    item["relevant_chunk_ids"],
                    TOP_K,
                )
            )

            result.update(
                calculate_citation_metrics(
                    evidence_chunk_ids,
                    item["relevant_chunk_ids"],
                )
            )

        results.append(result)

        print(
            f"  Retrieved: {len(retrieval['ranked_chunk_ids'])}"
            f" | Evidence: {len(evidence)}"
            f" | Abstained: {predicted_abstention}"
            f" | Latency: {retrieval['latency_ms']} ms"
        )

    aggregate = aggregate_metrics(results)

    aggregate["answerable_questions"] = sum(
        item["answerable"] for item in EVALUATION_DATASET
    )
    aggregate["unanswerable_questions"] = sum(
        not item["answerable"] for item in EVALUATION_DATASET
    )
    aggregate["average_latency_ms"] = round(
        sum(item["latency_ms"] for item in results) / len(results),
        2,
    )

    report = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "evaluation_type": "retrieval_only",
        "top_k": TOP_K,
        "gemini_used": False,
        "total_questions": len(results),
        "aggregate": aggregate,
        "results": results,
        "notes": [
            "Retrieval metrics use manually verified relevant chunk IDs.",
            "Abstention is based on whether selected evidence exists.",
            "No Gemini answer generation or semantic groundedness judging was performed.",
            "Citation metrics measure evidence-chunk overlap, not generated-answer citation correctness.",
        ],
    }

    output_dir = Path(settings.data_dir) / "evaluation"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "latest_run.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\n========== EVALUATION SUMMARY ==========")
    print(json.dumps(aggregate, indent=2))
    print(f"\nFull report saved to: {output_path}")

    return report


if __name__ == "__main__":
    run_evaluation()