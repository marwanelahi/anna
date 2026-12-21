from app.memory.retrieval import rank_memories


memories = [
    {"id": 1, "content": "I enjoy playing football"},
    {"id": 2, "content": "I am learning Python and Cloud Engineering"},
    {"id": 3, "content": "Python is my programming language"},
    {"id": 4, "content": "My favourite food is biryani"},
    {"id": 5, "content": "I am building a personal AI assistant named Anna"},
]

# Relevant memories should rank above unrelated ones.
results = rank_memories(
    "Tell me about learning Python",
    memories,
    limit=3,
)

assert results
assert results[0]["id"] == 3 or results[0]["id"] == 2
assert all("relevance_score" in item for item in results)

# Exact phrase matching should improve relevance.
phrase_results = rank_memories(
    "Cloud Engineering",
    memories,
)

assert phrase_results[0]["id"] == 2

# Empty queries should return no results.
assert rank_memories("", memories) == []
assert rank_memories("   ", memories) == []

# Result limits must be respected.
assert len(rank_memories("Python", memories, limit=1)) == 1

# String-based memories should also work.
string_results = rank_memories(
    "football",
    ["I enjoy playing football", "I like reading books"],
)

assert string_results[0]["content"] == "I enjoy playing football"

print("Memory retrieval tests passed")
