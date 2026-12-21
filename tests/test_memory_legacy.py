import json
import tempfile
from pathlib import Path

from app.memory.store import MemoryStore
from app.memory.legacy import load_legacy_memory, save_legacy_memory


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    json_path = root / "memory.json"
    database_path = root / "memory.db"

    original = {
        "notes": ["Learning Python", "Building Anna"],
        "private_notes": ["A private note"],
    }

    json_path.write_text(json.dumps(original), encoding="utf-8")

    store = MemoryStore(database_path)

    # Import legacy memories.
    memory = load_legacy_memory(store, json_path)
    assert memory == original

    # Update and delete memories through Anna's existing interface.
    updated = {
        "notes": ["Learning Python", "Building Anna 2.0"],
        "private_notes": [],
    }
    save_legacy_memory(updated, store)

    # Reload must reflect SQLite, not stale JSON.
    reloaded = load_legacy_memory(store, json_path)
    assert reloaded == updated

    # The deleted private note must not return.
    assert "A private note" not in reloaded["private_notes"]

    # Repeated saves must not create duplicates or change unchanged records.
    before = {
        row["content"]: row
        for row in store.list(include_private=True)
    }

    save_legacy_memory(updated, store)

    after = {
        row["content"]: row
        for row in store.list(include_private=True)
    }

    assert store.count(include_private=True) == 2

    for content in after:
        assert after[content]["id"] == before[content]["id"]
        assert after[content]["created_at"] == before[content]["created_at"]
        assert after[content]["updated_at"] == before[content]["updated_at"]
        assert after[content]["category"] == before[content]["category"]

    # Case-only edits preserve the record identity.
    python_before = after["Learning Python"]

    changed = {
        "notes": ["learning python", "Building Anna 2.0"],
        "private_notes": [],
    }
    save_legacy_memory(changed, store)

    changed_rows = {
        row["content"]: row
        for row in store.list(include_private=True)
    }

    python_after = changed_rows["learning python"]

    assert python_after["id"] == python_before["id"]
    assert python_after["created_at"] == python_before["created_at"]
    assert python_after["updated_at"] >= python_before["updated_at"]

    print("Legacy memory adapter tests passed")
