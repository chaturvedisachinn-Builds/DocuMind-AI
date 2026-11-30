
"""Exact sentence/bullet evidence selection with section-aware ranking."""

import hashlib
import json
import re

from .schemas import PageEvidence


STOP = {
    "what", "are", "the", "and", "for", "this", "that",
    "with", "who", "is", "of", "to", "a", "an", "in",
    "on", "their", "monthly", "mentioned", "about",
    "does", "do", "can", "could", "would", "should",
    "explain", "describe", "according",
}

FACT_ANCHORS = {"founder", "ceo", "owner"}

RESPONSIBILITY_TERMS = {
    "responsibility", "responsibilities", "duty", "duties",
    "task", "tasks", "role", "roles", "handle",
    "perform", "activities",
}

SECTION_MARKERS = {
    "what you will do": "responsibilities",
    "responsibilities": "responsibilities",
    "key responsibilities": "responsibilities",
    "role and responsibilities": "responsibilities",
    "traineeship details": "traineeship",
    "who should apply": "eligibility",
    "eligibility": "eligibility",
    "selection process": "selection",
    "company overview": "company",
    "why join us": "benefits",
}

REQUIRED_CONCEPTS = {
    "frequency_band": {
        "question_terms": {"frequency", "band"},
        "evidence_terms": {
            "frequency", "band", "hz", "khz", "mhz", "ghz"
        },
    },
    "exact_address": {
        "question_terms": {"address", "street"},
        "evidence_terms": {
            "address", "street", "road", "avenue",
            "building", "plot", "postal", "pin",
        },
    },
}


def _terms(value: str) -> list[str]:
    return [
        term
        for term in re.findall(r"[a-z0-9]{2,}", value.lower())
        if term not in STOP
    ]



# Normalize month names so month-specific questions select the matching
# monthly table row without changing retrieval for other document types.
_MONTH_ALIASES = {
    "jan": "jan", "january": "jan",
    "feb": "feb", "february": "feb",
    "mar": "mar", "march": "mar",
    "apr": "apr", "april": "apr",
    "may": "may",
    "jun": "jun", "june": "jun",
    "jul": "jul", "july": "jul",
    "aug": "aug", "august": "aug",
    "sep": "sep", "sept": "sep", "september": "sep",
    "oct": "oct", "october": "oct",
    "nov": "nov", "november": "nov",
    "dec": "dec", "december": "dec",
}


def _requested_month(question: str):
    """Return a normalized month only when explicitly named in the question."""
    words = re.findall(r"[a-z]+", question.lower())
    for word in words:
        if word in _MONTH_ALIASES:
            return _MONTH_ALIASES[word]
    return None


def _candidate_month(text: str):
    """Extract the month label from a structured monthly table row."""
    row_match = re.search(
        r"Table\s+\d+\s*,\s*row\s+\d+\s*:\s*(.*)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if not row_match:
        return None

    month_match = re.search(
        r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
        r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|"
        r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b",
        row_match.group(1),
        re.IGNORECASE,
    )
    if not month_match:
        return None

    return _MONTH_ALIASES[month_match.group(1).lower()]


def _section_contexts(rows):
    """Infer section context using stored headings and heading spans."""

    grouped = {}

    for row in rows:
        key = (row["document_id"], row["page_number"])
        grouped.setdefault(key, []).append(row)

    contexts = {}

    for page_rows in grouped.values():
        page_rows.sort(
            key=lambda row: (
                row["start_word_index"],
                row["end_word_index"],
            )
        )

        current_section = None

        for row in page_rows:
            heading_text = row["heading"] or ""
            span_text = row["text"] or ""

            combined = re.sub(
                r"[^a-z0-9 ]+",
                " ",
                f"{heading_text} {span_text}".lower(),
            )
            combined = " ".join(combined.split())

            detected = None

            for marker, section in SECTION_MARKERS.items():
                if marker in combined:
                    detected = section
                    break

            if detected:
                current_section = detected

            key = (
                row["chunk_id"],
                row["start_word_index"],
                row["end_word_index"],
            )

            contexts[key] = current_section

    return contexts


def _table_row_groups(group):
    """Split flattened table evidence into individual rows when row markers exist."""
    combined = " ".join(row["text"] for row in group).strip()
    matches = list(re.finditer(r"Table\s+\d+\s*,\s*row\s+\d+\s*:", combined, re.I))

    if not matches:
        return [group]

    result = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(combined)
        row_text = combined[match.start():end].strip()
        if not row_text:
            continue

        # Preserve the original span metadata but narrow its text to this row.
        row_group = [dict(group[0])]
        row_group[0]["text"] = row_text
        result.append(row_group)

    return result or [group]


def _coordinate_tokens(blocks):
    """Return normalized positioned words while preserving their source blocks."""
    result = []
    for block in blocks:
        token_list = re.findall(r"[a-z0-9]+", str(block.get("text", "")).lower())
        for token in token_list:
            result.append((token, block))
    return result


def _table_row_rectangles(text, blocks):
    """
    Match a table row's month and cell values against positioned PDF words.

    Table extraction text contains semantic labels that are not printed in each
    physical row. Matching the month followed by the row's numeric cell values
    gives a precise, ordered signature without inventing coordinates.
    """
    row_match = re.search(
        r"Table\s+\d+\s*,\s*row\s+\d+\s*:\s*(.*)",
        text,
        re.I | re.S,
    )
    if not row_match:
        return []

    row_text = row_match.group(1)
    month_match = re.search(
        r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
        r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
        r"Dec(?:ember)?)\b",
        row_text,
        re.I,
    )
    if not month_match:
        return []

    values = re.findall(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?", row_text[month_match.end():])
    signature = [month_match.group(1).lower()[:3]]
    signature.extend(value.replace(",", "").lower() for value in values)

    positioned = _coordinate_tokens(blocks)
    tokens = [token for token, _ in positioned]

    # First try an exact contiguous sequence in the PDF's visual reading order.
    for start in range(len(tokens) - len(signature) + 1):
        if tokens[start:start + len(signature)] == signature:
            return [
                positioned[index][1]
                for index in range(start, start + len(signature))
            ]

    # Some PDF layouts insert separate currency/unit tokens. In that case,
    # accept an ordered match only when all matched words share the same row.
    for start, token in enumerate(tokens):
        if token != signature[0]:
            continue

        matched = [positioned[start][1]]
        cursor = start + 1
        for expected in signature[1:]:
            found = None
            for index in range(cursor, len(tokens)):
                if tokens[index] == expected:
                    found = index
                    break
            if found is None:
                matched = []
                break
            matched.append(positioned[found][1])
            cursor = found + 1

        if matched:
            y_values = [float(block["y0"]) for block in matched]
            if max(y_values) - min(y_values) <= 5.0:
                return matched

    return []


def _evidence_kind(row):
    """Return the evidence type, defaulting legacy rows to ordinary text."""
    return row.get("kind") or "text"


def _candidates(rows):
    """Join consecutive spans without mixing evidence types."""

    grouped = {}

    for row in rows:
        grouped.setdefault(row["chunk_id"], []).append(row)

    for chunk_rows in grouped.values():
        chunk_rows.sort(
            key=lambda row: row["start_word_index"]
        )

        current = []

        for row in chunk_rows:
            same_bullet_group = (
                current
                and _evidence_kind(row) == "bullet"
                and _evidence_kind(current[-1]) == "bullet"
                and row.get("heading") == current[-1].get("heading")
            )

            different_kind = (
                current
                and _evidence_kind(row) != _evidence_kind(current[-1])
            )

            disconnected = (
                current
                and row["start_word_index"]
                != current[-1]["end_word_index"] + 1
            )

            sentence_finished = (
                current
                and current[-1]["text"].rstrip().endswith(
                    (".", "!", "?")
                )
                and not same_bullet_group
            )

            if current and (
                different_kind
                or disconnected
                or sentence_finished
            ):
                if _evidence_kind(current[0]) == "table":
                    yield from _table_row_groups(current)
                else:
                    yield current
                current = []

            current.append(row)

        if current:
            if _evidence_kind(current[0]) == "table":
                yield from _table_row_groups(current)
            else:
                yield current


def _required_concept(question: str):
    terms = set(_terms(question))

    for name, rule in REQUIRED_CONCEPTS.items():
        if rule["question_terms"].issubset(terms):
            return name, rule["evidence_terms"]

    return None, set()



def _aggregate_comparison_rows(items):
    """Combine retrieved monthly table rows so comparisons see every month."""
    grouped = {}
    passthrough = []

    for item in items:
        is_monthly_table_row = (
            re.search(r"Table\s+\d+\s*,\s*row\s+\d+\s*:", item["snippet"], re.I)
            and re.search(
                r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)",
                item["snippet"],
                re.I,
            )
        )
        if not is_monthly_table_row:
            passthrough.append(item)
            continue

        # Comparison questions need all monthly rows, even when the
        # table was split across multiple retrieval chunks.
        table_match = re.search(
            r"Table\s+(\d+)\s*,\s*row\s+\d+\s*:",
            item["snippet"],
            re.I,
        )
        table_number = table_match.group(1) if table_match else "unknown"
        key = (
            item["document_id"],
            item["page_number"],
            table_number,
        )
        grouped.setdefault(key, []).append(item)

    aggregated = []
    for (document_id, page_number, table_number), group in grouped.items():
        # Keep each month once, in document/table order, across chunk boundaries.
        group = sorted(
            group,
            key=lambda item: (
                item.get("start_word_index", 0),
                item["snippet"].lower(),
            ),
        )
        unique_rows = []
        seen_rows = set()
        for item in group:
            row_key = item["snippet"].strip().lower()
            if row_key not in seen_rows:
                seen_rows.add(row_key)
                unique_rows.append(item)

        if len(unique_rows) < 2:
            aggregated.extend(unique_rows)
            continue

        rectangles = []
        seen_rectangles = set()
        for item in unique_rows:
            for rect in item.get("highlight_rectangles") or []:
                rect_key = tuple(
                    rect.get(key)
                    for key in ("text", "x0", "y0", "x1", "y1")
                )
                if rect_key not in seen_rectangles:
                    seen_rectangles.add(rect_key)
                    rectangles.append(rect)

        combined_text = " ".join(item["snippet"] for item in unique_rows)
        first = unique_rows[0]
        # Use the first row's chunk as the backing evidence record;
        # the combined snippet and rectangles retain all selected rows.
        chunk_id = first["chunk_id"]
        stable = hashlib.sha256(
            f"{document_id}:{page_number}:{table_number}:comparison:{combined_text}".encode()
        ).hexdigest()[:16]

        aggregated.append({
            **first,
            "evidence_id": f"ev_{stable}",
            "snippet": combined_text,
            "start_word_index": min(
                item["start_word_index"] for item in unique_rows
            ),
            "end_word_index": max(
                item["end_word_index"] for item in unique_rows
            ),
            "highlight_rectangles": rectangles,
            "selection_score": max(
                item["selection_score"] for item in unique_rows
            ) + min(len(unique_rows), 6),
        })

    return passthrough + aggregated

def select(question: str, rows, maximum: int = 5):
    """Select exact evidence using lexical and section-aware ranking."""

    if not rows:
        return []

    # SQLite returns sqlite3.Row objects, which support key indexing but
    # do not implement dict.get(). Normalize once so the selector can safely
    # use both mapping access styles throughout its helpers.
    rows = [dict(row) for row in rows]

    terms = _terms(question)
    question_lower = question.lower()

    numbers = re.findall(r"\d[\d,]*", question)

    question_terms = set(terms)

    responsibility_intent = bool(
        question_terms & RESPONSIBILITY_TERMS
    )

    shift_intent = bool(
        question_terms & {
            "shift", "shifts", "schedule", "schedules",
            "hour", "hours", "timing", "timings",
        }
    )

    benefits_intent = bool(
        question_terms & {
            "benefit", "benefits", "perk", "perks",
            "insurance", "remote", "bonus",
        }
    ) or "why join" in question_lower

    eligibility_intent = any(
        term in question_lower
        for term in ("eligible", "eligibility", "who can apply")
    )

    selection_intent = any(
        term in question_lower
        for term in ("selection", "stages", "rounds", "interview")
    )

    position_intent = (
        "position" in question_lower
        or "positions" in question_lower
        or "vacancies" in question_lower
    )

    definition_intent = any(
        phrase in question_lower
        for phrase in (
            "what is a",
            "what is an",
            "what is the meaning",
            "what does",
        )
    )

    numeric_intent = any(
        cue in question_lower
        for cue in (
            "what year",
            "which year",
            "how many",
            "how much",
            "amount",
            "salary",
            "date",
            "duration",
            "period",
            "number of",
        )
    )

    comparison_intent = any(
        cue in question_lower
        for cue in (
            "largest gap",
            "gap between",
            "difference between",
            "highest difference",
            "largest difference",
            "compare",
            "compared with",
            "increase from",
            "decrease from",
            "most increased",
            "least increased",
            "highest increase",
            "lowest increase",
        )
    ) or (
        any(term in question_terms for term in ("largest", "highest", "lowest"))
        and any(term in question_terms for term in ("month", "months"))
        and any(term in question_terms for term in ("revenue", "expenses", "profit", "customers"))
    )

    concept_name, required_terms = _required_concept(question)

    # Deadline-specific intent: an application invitation is not
    # sufficient evidence of an actual application deadline.
    deadline_intent = any(
        term in question_lower
        for term in (
            "deadline",
            "last date",
            "due date",
            "closing date",
        )
    )

    contexts = _section_contexts(rows)

    selected = []

    for group in _candidates(rows):
        text = " ".join(
            row["text"] for row in group
        ).replace("\u200b", "").strip()

        if not text:
            continue

        lower = text.lower()
        candidate_terms = set(_terms(text))

        # Reject passages that do not explicitly mention a deadline
        # when the user asks for an application deadline.
        if deadline_intent:
            has_deadline_evidence = bool(
                candidate_terms
                & {
                    "deadline",
                    "expires",
                    "expiry",
                    "closes",
                    "closing",
                    "last",
                    "due",
                    "until",
                }
            )

            if not has_deadline_evidence:
                continue

        first = group[0]
        last = group[-1]

        # For a direct month-specific question, keep only the matching
        # structured monthly table row. Comparison questions deliberately
        # bypass this filter because they need multiple months.
        requested_month = _requested_month(question)
        if requested_month and not comparison_intent and _evidence_kind(first) == "table":
            candidate_month = _candidate_month(text)
            if (
                candidate_month is not None
                and candidate_month != requested_month
            ):
                continue

        # Suggested validation prompts are not source evidence for comparisons.
        if comparison_intent and _evidence_kind(first) != "table":
            if "suggested validation questions" in lower:
                continue
            if (
                text.rstrip().endswith("?")
                and ("according to figure" in lower or "gap between" in lower)
            ):
                continue

        context_key = (
            first["chunk_id"],
            first["start_word_index"],
            first["end_word_index"],
        )

        section = contexts.get(context_key)

        heading = first["heading"] or ""

        if section == "responsibilities":
            heading = "What You Will Do"
        elif section == "traineeship":
            heading = "Traineeship Details"
        elif section == "eligibility":
            heading = "Who Should Apply"
        elif section == "selection":
            heading = "Selection Process"
        elif section == "company":
            heading = "Company Overview"
        elif section == "benefits":
            heading = "Why Join Us"

        if concept_name and not (candidate_terms & required_terms):
            continue

        if (
            any(anchor in question_lower for anchor in FACT_ANCHORS)
            and not any(anchor in candidate_terms for anchor in FACT_ANCHORS)
        ):
            continue

        lexical = sum(
            1 for term in terms if term in candidate_terms
        )

        numeric = (
            sum(1 for number in numbers if number in lower)
            if numeric_intent
            else 0
        )

        score = lexical + numeric * 2

        if (
            _evidence_kind(first) == "table"
            and re.search(r"Table\s+\d+\s*,\s*row\s+\d+\s*:", text, re.I)
        ):
            score += 8

            # For revenue/expense comparisons, prefer the underlying monthly
            # financial rows over narrative references or suggested questions.
            if comparison_intent and (
                "revenue" in candidate_terms
                and "expenses" in candidate_terms
            ):
                score += 20

        if responsibility_intent and section == "responsibilities":
            score += 12

            if _evidence_kind(first) == "bullet":
                score += 2

        if eligibility_intent and section == "eligibility":
            score += 12

        if selection_intent and section == "selection":
            score += 12

        if position_intent and (
            "position" in candidate_terms
            or "positions" in candidate_terms
            or "vacancies" in candidate_terms
        ):
            score += 10

        if definition_intent and lexical >= 1:
            score += 3

        # Prioritize actual shift names and schedules.
        if shift_intent:
            shift_names = (
                "europe",
                "asia pacific",
                "half north america",
                "full north america",
                "middle east",
            )

            if (
                "shift" in candidate_terms
                or "shifts" in candidate_terms
                or any(name in lower for name in shift_names)
            ):
                score += 15

            if any(name in lower for name in shift_names):
                score += 4

        # Prioritize evidence under the benefits section.
        if benefits_intent:
            if section == "benefits":
                score += 15

            benefit_terms = {
                "remote", "sponsored", "insurance",
                "competitive", "bonus", "outbounds",
                "programs", "performance",
            }

            if candidate_terms & benefit_terms:
                score += 4

        if score < 1:
            continue

        blocks = json.loads(first["text_blocks"] or "[]")

        if _evidence_kind(first) == "table":
            rectangles = _table_row_rectangles(text, blocks)
        else:
            rectangles = [
                blocks[index]
                for index in range(
                    first["start_word_index"],
                    last["end_word_index"] + 1,
                )
                if 0 <= index < len(blocks)
            ]

        stable = hashlib.sha256(
            (
                f"{first['chunk_id']}:"
                f"{first['start_word_index']}:"
                f"{last['end_word_index']}:"
                f"{text}"
            ).encode()
        ).hexdigest()[:16]

        selected.append({
            "evidence_id": f"ev_{stable}",
            "chunk_id": first["chunk_id"],
            "document_id": first["document_id"],
            "page_number": first["page_number"],
            "snippet": text,
            "heading": heading or None,
            "start_word_index": first["start_word_index"],
            "end_word_index": last["end_word_index"],
            "highlight_rectangles": rectangles,
            "selection_score": float(score),
        })

    if comparison_intent:
        selected = _aggregate_comparison_rows(selected)

    return sorted(
        selected,
        key=lambda item: item["selection_score"],
        reverse=True,
    )[:maximum]


def merge_page_evidence(base: dict, exact: dict) -> dict:
    merged = dict(base)
    merged.update(exact)
    return merged


def compose_exact_evidence(
    broad: list[PageEvidence],
    selected: list[dict],
) -> list[PageEvidence]:

    by_chunk = {
        item.chunk_id: item
        for item in broad
    }

    return [
        PageEvidence(
            **merge_page_evidence(
                by_chunk[item["chunk_id"]].model_dump(),
                item,
            )
        )
        for item in selected
        if item["chunk_id"] in by_chunk
    ]
