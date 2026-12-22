import numpy as np

from app.memory.embeddings import LocalEmbeddingProvider
from app.memory.store import MemoryStore


class SemanticMemoryIndex:
    """Manage local semantic indexing for public memories."""

    def __init__(self, store=None, provider=None):
        self.store = store or MemoryStore()
        self.provider = provider or LocalEmbeddingProvider()

    def index_memory(self, memory):
        """Index one public memory."""
        if memory.get("is_private"):
            return False

        content = memory["content"]
        content_hash = self.provider.content_hash(content)

        existing = self.store.get_embedding(memory["id"])

        if (
            existing is not None
            and existing["model_name"] == self.provider.model_name
            and existing["content_hash"] == content_hash
        ):
            return True

        vector = self.provider.embed(content)

        return self.store.save_embedding(
            memory["id"],
            self.provider.model_name,
            int(vector.size),
            vector.tobytes(),
            content_hash,
        )

    def index_missing_memories(self):
        """Index public memories that are missing or have stale embeddings."""
        indexed = 0

        for memory in self.store.list():
            if self.index_memory(memory):
                indexed += 1

        return indexed

    def search(self, query, limit=10):
        """Return public memories ranked by semantic similarity.

        Returns an empty list if semantic search is unavailable.
        """
        if not isinstance(query, str) or not query.strip() or limit <= 0:
            return []

        try:
            memories = self.store.list()
            if not memories:
                return []

            self.index_missing_memories()

            query_vector = self.provider.embed(query)
            query_vector = np.asarray(query_vector, dtype=np.float32)

            results = []

            for memory in memories:
                embedding = self.store.get_embedding(memory["id"])

                if embedding is None:
                    continue

                if embedding["model_name"] != self.provider.model_name:
                    continue

                vector = np.frombuffer(
                    embedding["vector"],
                    dtype=np.float32,
                )

                if vector.size != embedding["dimensions"]:
                    continue

                if vector.size != query_vector.size:
                    continue

                score = float(np.dot(query_vector, vector))

                results.append({
                    "id": memory["id"],
                    "content": memory["content"],
                    "category": memory["category"],
                    "score": score,
                })

            results.sort(key=lambda item: item["score"], reverse=True)
            return results[:limit]

        except Exception:
            # The existing lexical retrieval remains available.
            return []
