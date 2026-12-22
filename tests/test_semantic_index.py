import hashlib
import tempfile
from pathlib import Path

import numpy as np

from app.memory.store import MemoryStore
from app.memory.semantic_index import SemanticMemoryIndex


class FakeProvider:
    model_name = "fake-model"

    def content_hash(self, text):
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def embed(self, text):
        text = text.lower()

        if "football" in text:
            return np.array([1.0, 0.0], dtype=np.float32)

        return np.array([0.0, 1.0], dtype=np.float32)


with tempfile.TemporaryDirectory() as directory:
    store = MemoryStore(Path(directory) / "semantic.db")

    football = store.add("I enjoy playing football")
    project = store.add("I am developing an AI assistant")
    private = store.add("Private football information", private=True)

    index = SemanticMemoryIndex(store, FakeProvider())

    # Index public memories only.
    assert index.index_missing_memories() == 2
    assert store.get_embedding(football["id"]) is not None
    assert store.get_embedding(project["id"]) is not None
    assert store.get_embedding(private["id"]) is None

    # Search should rank the matching memory first.
    results = index.search("football")
    assert results
    assert results[0]["id"] == football["id"]

    # Private memories must never appear.
    assert all(item["id"] != private["id"] for item in results)

    # Invalid searches should return no results.
    assert index.search("") == []
    assert index.search("football", limit=0) == []

    # Updating content should trigger re-indexing.
    assert store.update(
        project["id"],
        content="I enjoy football and sports",
    )

    results = index.search("football")
    assert results[0]["id"] == football["id"]

    print("Semantic index tests passed")
