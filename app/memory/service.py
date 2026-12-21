from app.memory.categorizer import categorize_memory
from app.memory.store import MemoryStore


class MemoryService:
    """Provide ID-based operations for Anna's persistent memories."""

    def __init__(self, store=None):
        self.store = store or MemoryStore()

    def create_memory(self, content, category=None, private=False):
        """Create a memory and return its database record."""
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Memory content cannot be empty.")

        if not isinstance(private, bool):
            raise ValueError("Private must be a boolean.")

        category = category or categorize_memory(content)

        if not isinstance(category, str) or not category.strip():
            raise ValueError("Memory category cannot be empty.")

        memory = self.store.add(
            content.strip(),
            category=category.strip(),
            private=private,
        )

        return memory

    def get_memory(self, memory_id, include_private=False):
        """Retrieve one memory by ID."""
        for memory in self.store.list(include_private=include_private):
            if memory["id"] == memory_id:
                return memory

        return None

    def update_memory(
        self,
        memory_id,
        content=None,
        category=None,
        private=None,
    ):
        """Update a memory identified by its database ID."""
        existing = self.get_memory(memory_id, include_private=True)

        if existing is None:
            return None

        new_content = existing["content"] if content is None else content

        if not isinstance(new_content, str) or not new_content.strip():
            raise ValueError("Memory content cannot be empty.")

        new_content = new_content.strip()

        new_category = category
        if new_category is None:
            new_category = (
                categorize_memory(new_content)
                if content is not None
                else existing["category"]
            )

        if not isinstance(new_category, str) or not new_category.strip():
            raise ValueError("Memory category cannot be empty.")

        new_private = (
            bool(existing["is_private"]) if private is None else private
        )

        if not isinstance(new_private, bool):
            raise ValueError("Private must be a boolean.")

        updated = self.store.update(
            memory_id,
            content=new_content,
            category=new_category.strip(),
            private=new_private,
        )

        if not updated:
            return None

        return self.get_memory(memory_id, include_private=True)

    def delete_memory(self, memory_id):
        """Delete one memory by ID."""
        return self.store.delete(memory_id)

    def search_memories(
        self,
        query,
        category=None,
        include_private=False,
    ):
        """Search memories with optional category filtering."""
        results = self.store.search(
            query,
            include_private=include_private,
        )

        if category is not None:
            results = [
                memory for memory in results
                if memory["category"] == category
            ]

        return results
