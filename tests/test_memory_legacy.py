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

    # Repeated saves must not create duplicates.
    save_legacy_memory(updated, store)
    assert store.count(include_private=True) == 2

    print("Legacy memory adapter tests passed")
