from types import SimpleNamespace as Box

from app import brain
from app.providers.openai_provider import OpenAIProvider
from app.settings import settings

# brain.py uses the settings
assert brain.MODEL == settings["model"]
assert brain.provider.model == settings["model"]
assert brain.provider.max_reply_tokens == settings["max_reply_tokens"]

# the provider sends its model and reply limit to OpenAI (fake client)
seen = {}


def fake_create(**request):
    seen.update(request)
    yield Box(choices=[Box(delta=Box(content="ok"))])


provider = OpenAIProvider(model="test-model", max_reply_tokens=123)
provider.client = Box(chat=Box(completions=Box(create=fake_create)))
assert provider.generate("sys", [{"role": "user", "content": "Hi"}]) == "ok"
assert seen["model"] == "test-model"
assert seen["max_completion_tokens"] == 123

# the notes limit follows the setting
original = settings["notes_sent_to_ai"]
settings["notes_sent_to_ai"] = 2
prompt = brain.build_system_prompt(["a1", "a2", "a3"])
settings["notes_sent_to_ai"] = original
assert "- a3\n" in prompt and "- a2\n" in prompt and "- a1\n" not in prompt

print("Settings wiring test passed")
