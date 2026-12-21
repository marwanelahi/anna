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
    """Synchronize legacy memory data without recreating unchanged records."""

    regular = memory.get("notes", [])
    private = memory.get("private_notes", [])

    desired = {}

    for content, is_private in [
        *((note, 0) for note in regular),
        *((note, 1) for note in private),
    ]:
        if not isinstance(content, str) or not content.strip():
            continue

        content = content.strip()
        key = (content.lower(), is_private)
        desired.setdefault(key, content)

    with store._connect() as connection:
        connection.execute("BEGIN IMMEDIATE")

        existing_rows = connection.execute("""
            SELECT id, content, category, is_private,
                   created_at, updated_at
            FROM memories
        """).fetchall()

        existing = {
            (row["content"].lower(), row["is_private"]): row
            for row in existing_rows
        }

        now = store._timestamp()

        # Remove only records no longer present in the legacy memory.
        for key, row in existing.items():
            if key not in desired:
                connection.execute(
                    "DELETE FROM memories WHERE id = ?",
                    (row["id"],),
                )

        # Preserve existing records and insert only genuinely new ones.
        for key, content in desired.items():
            row = existing.get(key)

            if row is not None:
                if row["content"] != content:
                    connection.execute("""
                        UPDATE memories
                        SET content = ?, updated_at = ?
                        WHERE id = ?
                    """, (content, now, row["id"]))
                continue

            connection.execute("""
                INSERT INTO memories
                (content, category, is_private, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                content,
                categorize_memory(content),
                key[1],
                now,
                now,
            ))
