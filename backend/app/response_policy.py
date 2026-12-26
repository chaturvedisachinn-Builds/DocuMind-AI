"""Response policy for unavailable or unvalidated model generation."""


def generation_unavailable_response(provider_note: str | None, validation_note: str | None):
    """Never promote retrieved evidence to a generated answer without validation."""
    return {
        "answer": "I cannot provide a verified answer from the selected document evidence.",
        "answer_mode": "abstained",
        "abstained": True,
        "note": provider_note or validation_note or "No validated Gemini answer was available.",
        "cited_evidence_ids": [],
    }
