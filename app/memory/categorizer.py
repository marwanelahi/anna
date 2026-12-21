import re


CATEGORY_PATTERNS = {
    "preferences": [
        r"\bi (?:like|love|prefer|enjoy|dislike|hate)\b",
        r"\bmy favourite\b",
        r"\bmy favorite\b",
        r"\bi prefer\b",
    ],
    "projects": [
        r"\bi am building\b",
        r"\bi'm building\b",
        r"\bmy project\b",
        r"\bworking on\b",
        r"\bdeveloping\b",
    ],
    "education": [
        r"\bi am learning\b",
        r"\bi'm learning\b",
        r"\bstudying\b",
        r"\blearning\b",
        r"\bcourse\b",
    ],
    "career": [
        r"\bmy career\b",
        r"\bcareer goal\b",
        r"\bi want to become\b",
        r"\bmy profession\b",
        r"\bmy job\b",
    ],
    "personal": [
        r"\bi live in\b",
        r"\bi was born\b",
        r"\bmy birthday\b",
        r"\bmy family\b",
        r"\bmy name is\b",
    ],
}


def categorize_memory(content):
    """Assign a category using local text-pattern matching."""

    if not isinstance(content, str) or not content.strip():
        return "general"

    text = content.lower()
    scores = {}

    for category, patterns in CATEGORY_PATTERNS.items():
        scores[category] = sum(
            bool(re.search(pattern, text))
            for pattern in patterns
        )

    best_category = max(scores, key=scores.get)

    if scores[best_category] == 0:
        return "general"

    return best_category
