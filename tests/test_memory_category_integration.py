import json
import tempfile
from pathlib import Path

from app.memory.store import MemoryStore
from app.memory.legacy import load_legacy_memory, save_legacy_memory


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    json_path = root / "memory.json"

    legacy_data = {
        "notes": [
            "I am learning Cloud Engineering",
            "I am building Anna",
            "I prefer Python",
        ],
        "private_notes": [
            "My birthday is in December",
        ],
    }

    json_path.write_text(json.dumps(legacy_data), encoding="utf-8")

    store = MemoryStore(root / "memory.db")
    load_legacy_memory(store, json_path)

    memories = store.list(include_private=True)

    categories = {
        item["content"]: item["category"]
        for item in memories
    }

    assert categories["I am learning Cloud Engineering"] == "education"
    assert categories["I am building Anna"] == "projects"
    assert categories["I prefer Python"] == "preferences"
    assert categories["My birthday is in December"] == "personal"

    # Saving through Anna's compatibility adapter must also categorize.
    save_legacy_memory({
        "notes": ["I want to become a cloud engineer"],
        "private_notes": [],
    }, store)

    saved = store.list()

    assert len(saved) == 1
    assert saved[0]["category"] == "career"

    print("Memory category integration tests passed")
