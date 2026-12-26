import math
import re
from collections import Counter


def _terms(value: str) -> list[str]:
    return re.findall(r"[a-z0-9]{2,}", value.lower())


PAGE_REFERENCE = re.compile(
    r"\b(?:on|from|at)?\s*page(?:\s+number)?\s+(?:no\.?\s*)?(\d{1,4})\b",
    re.IGNORECASE,
)


def requested_page_number(question: str) -> int | None:
    """Return an explicit page reference, never an unrelated numeric value."""
    match = PAGE_REFERENCE.search(question)
    if not match:
        return None
    page_number = int(match.group(1))
    return page_number if page_number > 0 else None


def filter_chunks_by_page(chunks, page_number: int | None):
    """Keep normal retrieval unchanged unless a page was explicitly requested."""
    if page_number is None:
        return chunks
    return [row for row in chunks if row["page_number"] == page_number]


def bm25(question: str, chunks) -> list[tuple[object, float]]:
    query = _terms(question)
    if not query:
        return []
    documents = [_terms(row['content']) for row in chunks]
    if not documents:
        return []
    average_length = sum(len(doc) for doc in documents) / len(documents)
    frequencies = Counter(term for doc in documents for term in set(doc))
    phrases = [' '.join(query[index:index + size]) for size in (2, 3) for index in range(len(query) - size + 1)]
    numbers = re.findall(r'\d[\d,]*(?:\.\d+)?', question)
    intent_terms = {
        'payment': ('payment', 'salary', 'stipend', 'inr', 'compensation'),
        'duration': ('duration', 'month', 'months', 'period', 'traineeship'),
        'eligible': ('eligible', 'eligibility', 'freshers', 'graduation', 'specialization'),
        'responsibilities': ('responsibilities', 'responsibility', 'what you will do', 'handle', 'solve'),
    }
    requested_boosts = [terms for intent, terms in intent_terms.items() if intent in question.lower() or any(term in question.lower() for term in terms)]
    scores: list[tuple[object, float]] = []
    for row, terms in zip(chunks, documents):
        counts = Counter(terms)
        score = 0.0
        for term in query:
            if not counts[term]:
                continue
            idf = math.log(1 + (len(documents) - frequencies[term] + 0.5) / (frequencies[term] + 0.5))
            score += idf * (counts[term] * 2.0) / (counts[term] + 1.2 * (1 - 0.75 + 0.75 * len(terms) / max(average_length, 1)))
        content = row['content'].lower()
        score += sum(1.25 for phrase in phrases if phrase and phrase in content)
        score += sum(1.5 for number in numbers if number in content)
        score += sum(0.35 for terms_for_intent in requested_boosts for term in terms_for_intent if term in content)
        if score > 0:
            scores.append((row, score))
    return sorted(scores, key=lambda item: item[1], reverse=True)


def extractive_answer(evidence) -> str:
    snippets = [item.snippet for item in evidence[:2]]
    return ' '.join(snippets)


def reciprocal_rank_fusion(rankings: list[list[str]], constant: int = 60) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for position, chunk_id in enumerate(ranking, 1):
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (constant + position)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)
