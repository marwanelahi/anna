import json
from pathlib import Path

from app.memory.store import MemoryStore
from app.memory.categorizer import categorize_memory


def migrate_json_memory(json_path, store):
    """Import legacy JSON memories into SQLite without deleting the source."""

    path = Path(json_path)

    if not path.exists():
        return {"imported": 0, "duplicates": 0}

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Legacy memory file must contain a JSON object.")

    imported = 0
    duplicates = 0

    for note in data.get("notes", []):
        if not isinstance(note, str) or not note.strip():
            continue

        result = store.add(note, category=categorize_memory(note), private=False)

        if result is None:
            duplicates += 1
        else:
            imported += 1

    for note in data.get("private_notes", []):
        if not isinstance(note, str) or not note.strip():
            continue

        result = store.add(note, category=categorize_memory(note), private=True)

        if result is None:
            duplicates += 1
        else:
            imported += 1

    return {"imported": imported, "duplicates": duplicates}
