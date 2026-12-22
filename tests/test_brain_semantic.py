from app import brain


class FakeSemanticIndex:
    def __init__(self, results=None, should_fail=False):
        self.results = results or []
        self.should_fail = should_fail

    def search(self, query, limit=10):
        if self.should_fail:
            raise RuntimeError("Simulated embedding failure")
        return self.results[:limit]


notes = [
    f"unrelated memory {i}"
    for i in range(40)
]

notes[0] = "biryani food"
notes[1] = "biryani"

original_get_semantic_index = brain.get_semantic_index

try:
    # Semantic ranking should promote the second note.
    brain.get_semantic_index = lambda: FakeSemanticIndex([
        {"content": "biryani", "score": 0.99},
    ])

    selected = brain.select_notes(notes, "biryani food", limit=1)

    assert selected == ["biryani"], (
        f"Semantic ranking did not influence selection: {selected}"
    )

    # If semantic retrieval fails, lexical ranking must still work.
    brain.get_semantic_index = lambda: FakeSemanticIndex(
        should_fail=True
    )

    selected = brain.select_notes(notes, "biryani food", limit=1)

    assert selected == ["biryani food"], (
        f"Lexical fallback failed: {selected}"
    )

finally:
    brain.get_semantic_index = original_get_semantic_index


print("Brain semantic integration tests passed")
