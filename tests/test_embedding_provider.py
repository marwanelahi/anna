import numpy as np

from app.memory.embeddings import LocalEmbeddingProvider


class FakeModel:
    def __init__(self):
        self.calls = []

    def encode(self, text, convert_to_numpy, normalize_embeddings):
        self.calls.append(text)
        return np.array([0.6, 0.8], dtype=np.float32)

    def get_sentence_embedding_dimension(self):
        return 2


model = FakeModel()
provider = LocalEmbeddingProvider(model=model)

# Generate an embedding.
vector = provider.embed("Anna is my AI project")

assert vector.dtype == np.float32
assert vector.shape == (2,)
assert np.allclose(vector, [0.6, 0.8])
assert np.isclose(np.linalg.norm(vector), 1.0)

# Check model configuration.
assert provider.dimensions == 2
assert model.calls == ["Anna is my AI project"]

# Check deterministic content hashing.
first_hash = provider.content_hash("Anna is my AI project")
second_hash = provider.content_hash("Anna is my AI project")

assert first_hash == second_hash
assert first_hash != provider.content_hash("Anna is another project")

# Reject invalid input.
try:
    provider.embed("   ")
except ValueError:
    pass
else:
    raise AssertionError("Empty text must be rejected")

print("Embedding provider tests passed")
