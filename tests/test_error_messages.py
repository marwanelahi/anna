import main


def make_error(name):
    return type(name, (Exception,), {})("secret details sk-should-never-show")


def raising(name):
    def fake(message, history=None, on_text=None, notes=None):
        raise make_error(name)
    return fake


profile = main.load_profile()


def reply_when_ai_fails(error_name):
    main.ask_openai = raising(error_name)
    return main.anna_reply("Explain Docker to me", {"notes": []}, profile, [], None,
                           {"streamed": False, "buffer": ""})


expected = {
    "AuthenticationError": ".env file",
    "PermissionDeniedError": "API key",
    "RateLimitError": "billing",
    "APIConnectionError": "internet",
    "APITimeoutError": "too long",
    "InternalServerError": "try again in a minute",
    "SomethingUnknownError": "trouble reaching my AI brain",
}

for name, words in expected.items():
    answer = reply_when_ai_fails(name)
    assert words in answer, name + " gave: " + answer
    assert "sk-" not in answer

print("Error message test passed")
