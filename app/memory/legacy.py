import sqlite3

from app.memory.store import MemoryStore
from app.memory.migration import migrate_json_memory
from app.memory.categorizer import categorize_memory


def load_legacy_memory(store, json_path="data/memory.json"):
    """Load SQLite memories using Anna's existing dictionary format."""

    with store._connect() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS memory_metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        migrated = connection.execute(
            "SELECT value FROM memory_metadata WHERE key = ?",
            ("legacy_json_migrated",),
        ).fetchone()

        if migrated is None:
            migrate_json_memory(json_path, store)

            connection.execute("""
                INSERT OR REPLACE INTO memory_metadata (key, value)
                VALUES (?, ?)
            """, ("legacy_json_migrated", "true"))

    memories = store.list(include_private=True)

    return {
        "notes": [
            item["content"] for item in memories
            if not item["is_private"]
        ],
        "private_notes": [
            item["content"] for item in memories
            if item["is_private"]
        ],
    }


def save_legacy_memory(memory, store):
    """Save Anna's existing dictionary format into SQLite atomically."""

    regular = memory.get("notes", [])
    private = memory.get("private_notes", [])

    with store._connect() as connection:
        connection.execute("BEGIN IMMEDIATE")

        connection.execute("DELETE FROM memories")

        now = store._timestamp()

        for content, is_private in [
            *((note, 0) for note in regular),
            *((note, 1) for note in private),
        ]:
            if not isinstance(content, str) or not content.strip():
                continue

            try:
                connection.execute("""
                    INSERT INTO memories
                    (content, category, is_private, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    content.strip(),
                    categorize_memory(content),
                    is_private,
                    now,
                    now,
                ))
            except sqlite3.IntegrityError:
                continue
