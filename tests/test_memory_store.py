import tempfile
from pathlib import Path

from app.memory.store import MemoryStore


with tempfile.TemporaryDirectory() as directory:
    store = MemoryStore(Path(directory) / "test_memory.db")

    # Add regular and private memories.
    first = store.add("I am learning Cloud Engineering", "education")
    second = store.add("My favourite food is biryani", "preferences")
    private = store.add("This is private information", private=True)

    assert first["id"] == 1
    assert second["category"] == "preferences"
    assert private["is_private"] == 1

    # Duplicate memories must not be saved.
    assert store.add("I AM LEARNING CLOUD ENGINEERING", "education") is None

    # Private memories must be excluded by default.
    assert store.count() == 2
    assert store.count(include_private=True) == 3
    assert len(store.list()) == 2
    assert len(store.list(include_private=True)) == 3

    # Category filtering.
    assert len(store.list(category="education")) == 1

    # Search.
    results = store.search("biryani")
    assert len(results) == 1
    assert results[0]["id"] == second["id"]

    # Private search protection.
    assert store.search("private") == []
    assert len(store.search("private", include_private=True)) == 1

    # Update.
    assert store.update(second["id"], content="My favourite food is pulao")
    assert store.get(second["id"])["content"] == "My favourite food is pulao"

    # Delete.
    assert store.delete(first["id"])
    assert store.get(first["id"]) is None
    assert not store.delete(first["id"])

    # Empty content must be rejected.
    try:
        store.add("   ")
    except ValueError:
        pass
    else:
        raise AssertionError("Empty memories must be rejected")

    print("Memory store tests passed")
