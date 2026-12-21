from types import SimpleNamespace
from app import brain


def fake_generate(system_prompt, messages, on_text=None):
    assert system_prompt == brain.SYSTEM_PROMPT
    assert [m["content"] for m in messages] == ["Earlier", "Hi"]
    on_text("Hello!")
    return "Hello!"


brain._provider = SimpleNamespace(generate=fake_generate)

history = [{"role": "user", "content": "Earlier"}]
pieces = []

assert brain.ask_openai("Hi", history, pieces.append) == "Hello!"
assert pieces == ["Hello!"]
assert len(history) == 1
print("Brain test passed")
