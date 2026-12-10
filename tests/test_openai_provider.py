from types import SimpleNamespace as Box

from app.providers.openai_provider import OpenAIProvider


def fake_create(**request):
    assert request["messages"][0] == {"role": "system", "content": "You are Anna."}
    assert request["messages"][1] == {"role": "user", "content": "Hi"}

    for text in ["Hello ", None, "Marwan!"]:
        yield Box(choices=[Box(delta=Box(content=text))])


provider = OpenAIProvider()
provider.client = Box(chat=Box(completions=Box(create=fake_create)))

pieces = []
reply = provider.generate(
    "You are Anna.",
    [{"role": "user", "content": "Hi"}],
    on_text=pieces.append
)

assert reply == "Hello Marwan!"
assert pieces == ["Hello ", "Marwan!"]
print("Fake test passed:", reply)
