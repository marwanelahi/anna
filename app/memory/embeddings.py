import hashlib

import numpy as np


DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class LocalEmbeddingProvider:
    """Generate normalized text embeddings using a local model."""

    def __init__(self, model_name=DEFAULT_EMBEDDING_MODEL, model=None):
        self.model_name = model_name
        self._model = model

    def _get_model(self):
        """Load the model only when an embedding is requested."""
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(
                self.model_name,
                device="cpu",
            )

        return self._model

    @staticmethod
    def content_hash(text):
        """Return a stable hash for detecting changed memory content."""
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def embed(self, text):
        """Generate one normalized float32 embedding."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Embedding text cannot be empty.")

        model = self._get_model()

        vector = model.encode(
            text.strip(),
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        vector = np.asarray(vector, dtype=np.float32)

        if vector.ndim != 1 or vector.size == 0:
            raise ValueError("The embedding model returned an invalid vector.")

        if not np.isfinite(vector).all():
            raise ValueError("The embedding contains invalid numeric values.")

        return vector

    @property
    def dimensions(self):
        """Return the embedding dimension reported by the model."""
        return int(self._get_model().get_sentence_embedding_dimension())
