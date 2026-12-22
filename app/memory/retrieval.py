import math
import re
from collections import Counter


STOP_WORDS = {
    "the", "and", "for", "you", "are", "was", "what", "when",
    "where", "who", "how", "why", "can", "could", "would",
    "should", "did", "does", "have", "has", "had", "with",
    "that", "this", "about", "from", "your", "anna", "tell",
    "please", "know", "not", "any", "all", "his", "her",
    "she", "him", "they", "them", "then", "than", "too",
    "but", "just", "like", "remember", "recall",
}


def tokenize(text):
    """Convert text into useful searchable words."""
    words = re.findall(r"[a-z0-9]+", text.lower())

    return [
        word for word in words
        if len(word) >= 2 and word not in STOP_WORDS
    ]


def rank_memories(query, memories, limit=10):
    """Rank memories by weighted relevance to a user's query."""

    if not isinstance(query, str) or not query.strip():
        return []

    if limit <= 0:
        return []

    query_words = tokenize(query)

    if not query_words:
        return []

    query_counts = Counter(query_words)
    query_unique = set(query_words)

    documents = []

    for index, memory in enumerate(memories):
        if isinstance(memory, str):
            content = memory
            record = {"content": memory}
        else:
            content = memory.get("content", "")
            record = dict(memory)

        if not isinstance(content, str) or not content.strip():
            continue

        words = tokenize(content)
        documents.append((index, record, content, Counter(words)))

    document_frequency = Counter()

    for _, _, _, word_counts in documents:
        document_frequency.update(word_counts.keys())

    total_documents = max(len(documents), 1)
    scored = []

    for index, record, content, word_counts in documents:
        score = 0.0

        for word in query_unique:
            frequency = word_counts.get(word, 0)

            if frequency:
                inverse_frequency = (
                    math.log(
                        1 + total_documents /
                        (1 + document_frequency[word])
                    )
                    + 1
                )

                score += (
                    inverse_frequency
                    * (1 + math.log(frequency))
                    * (1 + math.log(query_counts[word]))
                )

        normalized_query = " ".join(query_words)
        normalized_content = " ".join(tokenize(content))

        if normalized_query and normalized_query in normalized_content:
            score += 3.0

        if score > 0:
            scored.append((score, index, record))

    scored.sort(key=lambda item: (-item[0], -item[1]))

    return [
        {
            **record,
            "relevance_score": round(score, 4),
        }
        for score, _, record in scored[:limit]
    ]


def hybrid_rank_memories(query, memories, semantic_results=None, limit=10, rrf_k=60):
    """Combine lexical and semantic rankings using Reciprocal Rank Fusion."""

    if not isinstance(query, str) or not query.strip() or limit <= 0:
        return []

    if not memories:
        return []

    if rrf_k <= 0:
        raise ValueError("rrf_k must be positive.")

    records = []

    for memory in memories:
        record = {"content": memory} if isinstance(memory, str) else dict(memory)

        if isinstance(record.get("content"), str) and record["content"].strip():
            records.append(record)

    if not records:
        return []

    def identity(record):
        if record.get("id") is not None:
            return ("id", record["id"])
        return ("content", record["content"].casefold())

    record_map = {identity(record): record for record in records}
    fused_scores = {}

    lexical_results = rank_memories(query, records, limit=len(records))

    for rank, record in enumerate(lexical_results, start=1):
        key = identity(record)
        fused_scores[key] = fused_scores.get(key, 0.0) + 1 / (rrf_k + rank)

    semantic_results = semantic_results or []
    semantic_results = sorted(
        semantic_results,
        key=lambda item: item.get("score", 0.0),
        reverse=True,
    )

    for rank, result in enumerate(semantic_results, start=1):
        key = identity(result)

        if key not in record_map:
            continue

        fused_scores[key] = fused_scores.get(key, 0.0) + 1 / (rrf_k + rank)

    ranked = [
        {
            **record_map[key],
            "hybrid_score": round(score, 8),
        }
        for key, score in fused_scores.items()
    ]

    ranked.sort(key=lambda item: item["hybrid_score"], reverse=True)

    return ranked[:limit]
