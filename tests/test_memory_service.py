import tempfile
from pathlib import Path

from app.memory.store import MemoryStore
from app.memory.service import MemoryService


with tempfile.TemporaryDirectory() as directory:
    store = MemoryStore(Path(directory) / "memory.db")
    service = MemoryService(store)

    # Create and automatically categorize a memory.
    memory = service.create_memory("I am learning Python")

    assert memory is not None
    assert memory["category"] == "education"
    assert memory["is_private"] == 0

    memory_id = memory["id"]
    original_created = memory["created_at"]

    # Retrieve by ID.
    retrieved = service.get_memory(memory_id)
    assert retrieved["content"] == "I am learning Python"

    # Update content and preserve the ID.
    updated = service.update_memory(
        memory_id,
        content="I am learning Cloud Engineering",
    )

    assert updated["id"] == memory_id
    assert updated["content"] == "I am learning Cloud Engineering"
    assert updated["category"] == "education"
    assert updated["created_at"] == original_created

    # Change privacy.
    private_memory = service.update_memory(memory_id, private=True)

    assert private_memory["is_private"] == 1
    assert service.get_memory(memory_id) is None
    assert service.get_memory(memory_id, include_private=True) is not None

    # Private memories must not appear in ordinary searches.
    assert service.search_memories("Cloud") == []
    assert len(service.search_memories("Cloud", include_private=True)) == 1

    # Change category.
    categorized = service.update_memory(memory_id, category="projects")
    assert categorized["category"] == "projects"

    # Duplicate creation must be handled safely.
    duplicate = service.create_memory(
        "I am learning Cloud Engineering",
        category="projects",
        private=True,
    )
    assert duplicate is None

    # Conflicting updates must not overwrite another memory.
    first = service.create_memory("First project note")
    second = service.create_memory("Second project note")

    conflict = service.update_memory(
        second["id"],
        content="First project note",
    )

    assert conflict is None
    assert service.get_memory(first["id"])["content"] == "First project note"
    assert service.get_memory(second["id"])["content"] == "Second project note"

    # Delete by ID.
    assert service.delete_memory(memory_id) is True
    assert service.get_memory(memory_id, include_private=True) is None
    assert service.delete_memory(memory_id) is False

    # Invalid input must be rejected.
    try:
        service.create_memory("")
    except ValueError:
        pass
    else:
        raise AssertionError("Empty memory content was accepted.")

    print("Memory service tests passed")
