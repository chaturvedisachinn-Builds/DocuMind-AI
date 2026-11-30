from typing import Any


def calculate_retrieval_metrics(
    ranked_chunk_ids: list[str],
    expected_chunk_ids: list[str],
    k: int = 5,
) -> dict[str, float]:
    """Calculate Recall@K, Precision@K and MRR."""

    expected = set(expected_chunk_ids)
    ranked = ranked_chunk_ids[:k]

    if not expected or k <= 0:
        return {
            "recall_at_k": 0.0,
            "precision_at_k": 0.0,
            "mrr": 0.0,
        }

    relevant_count = sum(
        1 for chunk_id in ranked if chunk_id in expected
    )

    recall = relevant_count / len(expected)
    precision = relevant_count / k

    reciprocal_rank = 0.0

    for rank, chunk_id in enumerate(ranked, start=1):
        if chunk_id in expected:
            reciprocal_rank = 1.0 / rank
            break

    return {
        "recall_at_k": round(recall, 4),
        "precision_at_k": round(precision, 4),
        "mrr": round(reciprocal_rank, 4),
    }


def calculate_abstention_metrics(
    answerable: bool,
    abstained: bool,
) -> dict[str, int]:

    correct = (
        (not answerable and abstained)
        or (answerable and not abstained)
    )

    return {
        "correct_abstention": int(correct),
        "false_abstention": int(answerable and abstained),
        "missed_abstention": int(not answerable and not abstained),
    }


def calculate_citation_metrics(
    cited_chunk_ids: list[str],
    expected_chunk_ids: list[str],
) -> dict[str, float]:

    cited = set(cited_chunk_ids)
    expected = set(expected_chunk_ids)

    if not cited:
        return {
            "citation_precision": 0.0,
            "citation_recall": 0.0,
        }

    correct = cited.intersection(expected)

    precision = len(correct) / len(cited)
    recall = len(correct) / len(expected) if expected else 0.0

    return {
        "citation_precision": round(precision, 4),
        "citation_recall": round(recall, 4),
    }


def aggregate_metrics(
    results: list[dict[str, Any]],
) -> dict[str, Any]:

    if not results:
        return {
            "total_questions": 0,
            "note": "No evaluation results available.",
        }

    metric_names = [
        "recall_at_k",
        "precision_at_k",
        "mrr",
        "citation_precision",
        "citation_recall",
    ]

    averages = {}

    for metric in metric_names:
        values = [
            result[metric]
            for result in results
            if metric in result
        ]

        averages[metric] = (
            round(sum(values) / len(values), 4)
            if values else 0.0
        )

    correct = sum(
        result.get("correct_abstention", 0)
        for result in results
    )

    return {
        "total_questions": len(results),
        **averages,
        "abstention_accuracy": round(
            correct / len(results), 4
        ),
    }