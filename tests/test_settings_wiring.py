from types import SimpleNamespace as Box

from app import brain
from app.providers import factory
from app.providers.openai_provider import OpenAIProvider
from app.settings import settings

# brain.py uses the configured model.
assert brain.MODEL == settings["model"]

# Provider creation must be lazy.
assert brain._provider is None

created = {}


class FakeProvider:
    pass


def fake_create_provider(**kwargs):
    created.update(kwargs)
    return FakeProvider()


brain.create_provider = fake_create_provider

configured_provider = brain.get_provider()

assert created["provider_name"] == settings["provider"]
assert created["model"] == settings["model"]
assert created["max_reply_tokens"] == settings["max_reply_tokens"]
assert brain.get_provider() is configured_provider


# The factory must create the configured provider.
factory_created = {}


class FakeOpenAIProvider:
    def __init__(self, model, max_reply_tokens):
        factory_created["model"] = model
        factory_created["max_reply_tokens"] = max_reply_tokens


factory.OpenAIProvider = FakeOpenAIProvider

factory_provider = factory.create_provider(
    "openai",
    "test-model",
    123,
)

assert isinstance(factory_provider, FakeOpenAIProvider)
assert factory_created["model"] == "test-model"
assert factory_created["max_reply_tokens"] == 123


# Unsupported providers must raise a clear error.
try:
    factory.create_provider("unsupported", "test-model", 123)
except ValueError as error:
    assert "Unsupported AI provider" in str(error)
else:
    raise AssertionError("Unsupported provider should raise ValueError")


# The OpenAI provider sends its model and reply limit to OpenAI.
seen = {}


def fake_create(**request):
    seen.update(request)
    yield Box(choices=[Box(delta=Box(content="ok"))])


provider = OpenAIProvider(model="test-model", max_reply_tokens=123)
provider.client = Box(chat=Box(completions=Box(create=fake_create)))

assert provider.generate("sys", [{"role": "user", "content": "Hi"}]) == "ok"
assert seen["model"] == "test-model"
assert seen["max_completion_tokens"] == 123


# The notes limit follows the setting.
original = settings["notes_sent_to_ai"]
settings["notes_sent_to_ai"] = 2

prompt = brain.build_system_prompt(["a1", "a2", "a3"])

settings["notes_sent_to_ai"] = original

assert "- a3\n" in prompt
assert "- a2\n" in prompt
assert "- a1\n" not in prompt

print("Settings wiring test passed")
