import sqlite3
from pathlib import Path
from datetime import datetime, timezone


DEFAULT_DATABASE = Path("data/memory.db")


class MemoryStore:
    """Persistent SQLite storage for Anna's long-term memories."""

    def __init__(self, database=DEFAULT_DATABASE):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'general',
                    is_private INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(content COLLATE NOCASE, is_private)
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_memories_category
                ON memories(category)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_memories_privacy
                ON memories(is_private)
            """)

    @staticmethod
    def _timestamp():
        return datetime.now(timezone.utc).isoformat()

    def add(self, content, category="general", private=False):
        content = content.strip()
        category = category.strip().lower()

        if not content:
            raise ValueError("Memory content cannot be empty.")

        if not category:
            raise ValueError("Memory category cannot be empty.")

        now = self._timestamp()

        try:
            with self._connect() as connection:
                cursor = connection.execute("""
                    INSERT INTO memories
                    (content, category, is_private, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (content, category, int(private), now, now))

                memory_id = cursor.lastrowid

            return self.get(memory_id)

        except sqlite3.IntegrityError:
            return None

    def get(self, memory_id):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM memories WHERE id = ?",
                (memory_id,),
            ).fetchone()

        return dict(row) if row else None

    def list(self, include_private=False, category=None):
        query = "SELECT * FROM memories WHERE 1 = 1"
        parameters = []

        if not include_private:
            query += " AND is_private = 0"

        if category:
            query += " AND category = ?"
            parameters.append(category.strip().lower())

        query += " ORDER BY id ASC"

        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()

        return [dict(row) for row in rows]

    def search(self, keyword, include_private=False):
        keyword = keyword.strip()

        if not keyword:
            return []

        query = """
            SELECT * FROM memories
            WHERE content LIKE ? COLLATE NOCASE
        """
        parameters = [f"%{keyword}%"]

        if not include_private:
            query += " AND is_private = 0"

        query += " ORDER BY id ASC"

        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()

        return [dict(row) for row in rows]

    def update(self, memory_id, content=None, category=None, private=None):
        existing = self.get(memory_id)

        if existing is None:
            return False

        new_content = (
            content.strip() if content is not None
            else existing["content"]
        )
        new_category = (
            category.strip().lower() if category is not None
            else existing["category"]
        )
        new_private = (
            int(private) if private is not None
            else existing["is_private"]
        )

        if not new_content or not new_category:
            raise ValueError("Content and category cannot be empty.")

        if new_private not in (0, 1):
            raise ValueError("Private must be a boolean.")

        if (
            new_content == existing["content"]
            and new_category == existing["category"]
            and new_private == existing["is_private"]
        ):
            return True

        try:
            with self._connect() as connection:
                connection.execute("""
                    UPDATE memories
                    SET content = ?, category = ?, is_private = ?,
                        updated_at = ?
                    WHERE id = ?
                """, (
                    new_content,
                    new_category,
                    new_private,
                    self._timestamp(),
                    memory_id,
                ))

            return True

        except sqlite3.IntegrityError:
            return False

    def delete(self, memory_id):
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM memories WHERE id = ?",
                (memory_id,),
            )

        return cursor.rowcount > 0

    def count(self, include_private=False):
        query = "SELECT COUNT(*) FROM memories"

        if not include_private:
            query += " WHERE is_private = 0"

        with self._connect() as connection:
            return connection.execute(query).fetchone()[0]
