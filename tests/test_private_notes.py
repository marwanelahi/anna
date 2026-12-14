import main

captured = {}


def fake_ai(message, history=None, on_text=None, notes=None):
    captured["notes"] = notes
    return "AI reply"


main.ask_openai = fake_ai
profile = main.load_profile()


def reply(text, memory):
    return main.anna_reply(text, memory, profile, [], None,
                           {"streamed": False, "buffer": ""})


# An old-style memory file (no private_notes key) still works
memory = {"notes": ["I like tea"]}

answer = reply("remember privately that my secret is blue", memory)
assert "private" in answer and "blue" not in answer
assert memory["private_notes"] == ["my secret is blue"]
assert memory["notes"] == ["I like tea"]

answer = reply("what do you remember", memory)
assert answer.startswith("Here is what you told me")
assert "1. I like tea" in answer
assert "2. my secret is blue (private)" in answer

# Duplicates are caught across both lists
assert reply("remember that MY SECRET IS BLUE", memory) == "I already remember that!"
assert reply("remember privately that I like TEA", memory) == "I already remember that!"

# Private notes are never sent to the AI
assert reply("Explain Docker to me", memory) == "AI reply"
assert captured["notes"] == ["I like tea"]
assert "blue" not in str(captured)

# Memory commands stay out of the chat history, normal chat does not
assert main.is_memory_command("remember privately that x")
assert main.is_memory_command("Remember that x")
assert main.is_memory_command("forget 2")
assert main.is_memory_command("what do you remember")
assert not main.is_memory_command("Remember when we first met?")
assert not main.is_memory_command("Explain Docker to me")

# Private notes are never spoken
spoken = main.speech_for("what do you remember", "Here is what you told me:\n2. blue (private)", memory)
assert "blue" not in spoken
assert main.speech_for("hello", "Hey!", memory) == "Hey!"
assert main.speech_for("what do you remember", "Here", {"notes": ["a"]}) == "Here"

# Forget works on the combined numbered list
answer = reply("forget 2", memory)
assert answer == "I forgot that private note."
assert "blue" not in answer
assert memory["private_notes"] == []
assert reply("forget 1", memory) == "I forgot: I like tea"
assert memory["notes"] == []
assert reply("forget 1", memory).startswith("Type forget")

# main.py really uses the two helpers
source = open("main.py", encoding="utf-8").read()
assert "if not is_memory_command(user_message):" in source
assert 'speak_sentences(speech_for(user_message, response, memory) or "")' in source

print("Private notes test passed")
