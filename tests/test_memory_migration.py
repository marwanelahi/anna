import json
import tempfile
from pathlib import Path

from app.memory.store import MemoryStore
from app.memory.migration import migrate_json_memory


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    legacy_file = root / "memory.json"

    legacy_data = {
        "notes": [
            "I am learning Python",
            "My favourite food is biryani",
        ],
        "private_notes": [
            "This is a private note",
        ],
    }

    legacy_file.write_text(
        json.dumps(legacy_data),
        encoding="utf-8",
    )

    store = MemoryStore(root / "memory.db")

    # First migration.
    result = migrate_json_memory(legacy_file, store)

    assert result == {"imported": 3, "duplicates": 0}
    assert store.count() == 2
    assert store.count(include_private=True) == 3

    # Private data must remain separate.
    assert len(store.search("private")) == 0
    assert len(store.search("private", include_private=True)) == 1

    # Second migration must not create duplicates.
    result = migrate_json_memory(legacy_file, store)

    assert result == {"imported": 0, "duplicates": 3}
    assert store.count(include_private=True) == 3

    # Original JSON must remain untouched.
    assert json.loads(legacy_file.read_text()) == legacy_data

    print("Memory migration tests passed")
