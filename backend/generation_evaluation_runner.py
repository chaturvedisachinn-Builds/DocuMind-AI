
"""Gemini generation evaluation for DocuMind AI.

Keeps the retrieval-only baseline untouched.
Uses the same retrieval, evidence, generation, and validation
functions as the live application.
"""

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from app.config import settings
from app.evaluation import (
    calculate_abstention_metrics,
    calculate_citation_metrics,
)
from app.gemini import (
    generate as generate_gemini,
    validate as validate_gemini,
)

from evaluation_dataset import EVALUATION_DATASET
from evaluation_runner import TOP_K, retrieve


def normalize_tokens(text: str) -> list[str]:
    """Normalize text for a basic reference-answer overlap comparison."""
    return re.findall(r"\b[a-z0-9]+\b", text.lower())


def calculate_reference_overlap(
    generated_answer: str,
    reference_answer: str,
) -> dict:
    """Calculate token-level precision, recall, and F1.

    This is a lexical overlap proxy, not a semantic correctness score.
    """
    predicted = normalize_tokens(generated_answer)
    expected = normalize_tokens(reference_answer)

    if not predicted or not expected:
        return {
            "reference_token_precision": 0.0,
            "reference_token_recall": 0.0,
            "reference_token_f1": 0.0,
        }

    predicted_counts = {}
    expected_counts = {}

    for token in predicted:
        predicted_counts[token] = predicted_counts.get(token, 0) + 1

    for token in expected:
        expected_counts[token] = expected_counts.get(token, 0) + 1

    overlap = sum(
        min(count, expected_counts.get(token, 0))
        for token, count in predicted_counts.items()
    )

    precision = overlap / len(predicted)
    recall = overlap / len(expected)

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )

    return {
        "reference_token_precision": round(precision, 4),
        "reference_token_recall": round(recall, 4),
        "reference_token_f1": round(f1, 4),
    }


def evaluate_question(item: dict) -> dict:
    question_id = item["id"]

    print(f"\nEvaluating {question_id}: {item['question']}")

    retrieval = retrieve(
        item["question"],
        item["document_id"],
    )

    evidence = retrieval["evidence"]
    supplied_ids = {
        entry.evidence_id
        for entry in evidence
        if entry.evidence_id
    }

    evidence_chunk_ids = list(dict.fromkeys(
        entry.chunk_id for entry in evidence
    ))

    result = {
        "id": question_id,
        "category": item["category"],
        "question": item["question"],
        "answerable": item["answerable"],
        "reference_answer": item.get("reference_answer"),
        "retrieval_latency_ms": retrieval["latency_ms"],
        "semantic_status": retrieval["semantic_status"],
        "ranked_chunk_ids": retrieval["ranked_chunk_ids"],
        "evidence_chunk_ids": evidence_chunk_ids,
        "evidence_count": len(evidence),
        "answer": "",
        "answer_mode": "abstained",
        "abstained": True,
        "cited_evidence_ids": [],
        "cited_chunk_ids": [],
        "generation_attempted": False,
        "generation_latency_ms": None,
        "provider_note": None,
        "validation_note": None,
    }

    # Match the live API's early abstention when no evidence is selected.
    if not evidence:
        result["provider_note"] = "No selected evidence was available."
    else:
        grounded_evidence = [
            entry for entry in evidence
            if entry.evidence_id
        ]

        if grounded_evidence:
            result["generation_attempted"] = True

            generation_started = perf_counter()

            generated, provider_note = generate_gemini(
                item["question"],
                grounded_evidence,
            )

            generation_latency = (
                perf_counter() - generation_started
            ) * 1000

            result["generation_latency_ms"] = round(
                generation_latency,
                2,
            )
            result["provider_note"] = provider_note

            answer, citations, model_abstained, validation_note = (
                validate_gemini(
                    generated,
                    {
                        entry.evidence_id
                        for entry in grounded_evidence
                    },
                )
            )

            result["validation_note"] = validation_note

            if model_abstained:
                result["answer_mode"] = "abstained"
                result["abstained"] = True

            elif answer:
                result["answer"] = answer
                result["answer_mode"] = "gemini"
                result["abstained"] = False
                result["cited_evidence_ids"] = citations

            else:
                # Match the live API's extractive fallback.
                fallback = max(
                    grounded_evidence,
                    key=lambda entry: entry.selection_score or 0,
                    default=None,
                )

                if fallback:
                    result["answer"] = fallback.snippet
                    result["answer_mode"] = "extractive"
                    result["abstained"] = False
                    result["cited_evidence_ids"] = [
                        fallback.evidence_id
                    ]

        else:
            result["provider_note"] = (
                "Selected evidence did not contain valid evidence IDs."
            )

    # Convert cited evidence IDs back to their actual chunk IDs.
    evidence_by_id = {
        entry.evidence_id: entry
        for entry in evidence
        if entry.evidence_id
    }

    result["cited_chunk_ids"] = list(dict.fromkeys(
        evidence_by_id[evidence_id].chunk_id
        for evidence_id in result["cited_evidence_ids"]
        if evidence_id in evidence_by_id
    ))

    result.update(
        calculate_abstention_metrics(
            answerable=item["answerable"],
            abstained=result["abstained"],
        )
    )

    if item["answerable"] and result["answer"]:
        result.update(
            calculate_reference_overlap(
                result["answer"],
                item["reference_answer"],
            )
        )

    result.update(
        calculate_citation_metrics(
            result["cited_chunk_ids"],
            item["relevant_chunk_ids"],
        )
    )

    print(
        f"  Mode: {result['answer_mode']}"
        f" | Evidence: {result['evidence_count']}"
        f" | Generation: {result['generation_latency_ms']} ms"
        f" | Abstained: {result['abstained']}"
    )

    return result


def run_generation_evaluation(limit: int | None = None) -> dict:
    if not settings.gemini_api_key:
        raise RuntimeError(
            "Gemini API key is not configured. "
            "Check the backend .env configuration."
        )

    dataset = (
        EVALUATION_DATASET[:limit]
        if limit is not None
        else EVALUATION_DATASET
    )

    results = [
        evaluate_question(item)
        for item in dataset
    ]

    generation_times = [
        item["generation_latency_ms"]
        for item in results
        if item["generation_latency_ms"] is not None
    ]

    answerable_results = [
        item for item in results
        if item["answerable"]
    ]

    unanswerable_results = [
        item for item in results
        if not item["answerable"]
    ]

    answered_results = [
        item for item in answerable_results
        if "reference_token_f1" in item
    ]

    aggregate = {
        "total_questions": len(results),
        "answerable_questions": len(answerable_results),
        "unanswerable_questions": len(unanswerable_results),
        "generation_attempts": len(generation_times),
        "gemini_answers": sum(
            item["answer_mode"] == "gemini"
            for item in results
        ),
        "extractive_fallbacks": sum(
            item["answer_mode"] == "extractive"
            for item in results
        ),
        "model_abstentions": sum(
            item["answer_mode"] == "abstained"
            for item in results
        ),
        "abstention_accuracy": round(
            sum(item["correct_abstention"] for item in results)
            / len(results),
            4,
        ) if results else 0.0,
        "average_retrieval_latency_ms": round(
            sum(item["retrieval_latency_ms"] for item in results)
            / len(results),
            2,
        ) if results else 0.0,
        "average_generation_latency_ms": round(
            sum(generation_times) / len(generation_times),
            2,
        ) if generation_times else 0.0,
        "reference_token_f1": round(
            sum(
                item["reference_token_f1"]
                for item in answered_results
            ) / len(answered_results),
            4,
        ) if answered_results else 0.0,
        "citation_precision": round(
            sum(
                item["citation_precision"]
                for item in results
            ) / len(results),
            4,
        ) if results else 0.0,
        "citation_recall": round(
            sum(
                item["citation_recall"]
                for item in results
            ) / len(results),
            4,
        ) if results else 0.0,
    }

    report = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "evaluation_type": "gemini_generation",
        "top_k": TOP_K,
        "gemini_used": True,
        "dataset_questions": len(EVALUATION_DATASET),
        "evaluated_questions": len(results),
        "partial_run": len(results) < len(EVALUATION_DATASET),
        "aggregate": aggregate,
        "results": results,
        "notes": [
            "Generation uses the same Gemini generation and validation functions as live chat.",
            "Generation latency measures the Gemini generation call only.",
            "Retrieval latency is reported separately.",
            "Reference token F1 is a lexical overlap proxy, not semantic answer correctness.",
            "Citation precision and recall measure cited chunk overlap with manually verified relevant chunks.",
            "Chunk-level citation overlap does not establish sentence-level faithfulness.",
            "No independent semantic groundedness judge was used.",
            "Extractive fallback answers are reported separately from Gemini-generated answers.",
            "Questions with no selected evidence follow the live API's early abstention behavior.",
        ],
    }

    output_dir = Path(settings.data_dir) / "evaluation"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "latest_generation_run.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\n========== GENERATION EVALUATION SUMMARY ==========")
    print(json.dumps(aggregate, indent=2))
    print(f"\nFull report saved to: {output_path}")

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Evaluate DocuMind AI Gemini generation."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Evaluate only the first N dataset questions.",
    )

    args = parser.parse_args()

    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1.")

    run_generation_evaluation(args.limit)
