import tempfile
from pathlib import Path

from app.memory.store import MemoryStore


with tempfile.TemporaryDirectory() as directory:
    store = MemoryStore(Path(directory) / "test_embeddings.db")

    public = store.add("I am building Anna", "projects")
    private = store.add("Private personal note", private=True)

    vector = bytes([1, 2, 3, 4])

    # Public memories can be indexed.
    assert store.save_embedding(
        public["id"],
        "test-model",
        4,
        vector,
        "hash-public",
    )

    embedding = store.get_embedding(public["id"])
    assert embedding is not None
    assert embedding["model_name"] == "test-model"
    assert embedding["dimensions"] == 4
    assert embedding["vector"] == vector
    assert embedding["content_hash"] == "hash-public"

    # Private memories must never receive embeddings.
    assert not store.save_embedding(
        private["id"],
        "test-model",
        4,
        vector,
        "hash-private",
    )
    assert store.get_embedding(private["id"]) is None

    # Embeddings can be filtered by model.
    assert len(store.list_embeddings("test-model")) == 1
    assert store.list_embeddings("another-model") == []

    # Updating memory content invalidates its embedding.
    assert store.update(public["id"], content="Anna is my AI project")
    assert store.get_embedding(public["id"]) is None

    # Re-indexing and changing privacy must remove the embedding.
    assert store.save_embedding(
        public["id"],
        "test-model",
        4,
        vector,
        "hash-updated",
    )
    assert store.update(public["id"], private=True)
    assert store.get_embedding(public["id"]) is None
    assert store.list_embeddings() == []

    # Deleting a memory automatically deletes its embedding.
    another = store.add("Another public memory")
    assert store.save_embedding(
        another["id"],
        "test-model",
        4,
        vector,
        "hash-another",
    )
    assert store.delete(another["id"])
    assert store.get_embedding(another["id"]) is None

    print("Memory embedding storage tests passed")
