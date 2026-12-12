import main

main.ask_openai = lambda message, history=None, on_text=None, notes=None: "AI reply"

profile = main.load_profile()


def reply(text, memory=None):
    memory = memory if memory is not None else {"notes": []}
    return main.anna_reply(text, memory, profile, [], None,
                           {"streamed": False, "buffer": ""})


# Short exact questions: answered from the profile
assert reply("What is my CGPA?").startswith("Your CGPA is")
assert reply("my grades").startswith("Your CGPA is")
assert reply("Which university did I go to?").startswith("You completed your BS")
assert reply("What is my degree?").startswith("You completed a")
assert reply("When did I graduate?").startswith("You graduated in")
assert reply("What was my FYP?").startswith("Your final-year project was")
assert reply("What is my future study goal?").startswith("Your future study goal is")
assert reply("What's my name?").startswith("You're")
assert reply("What is your name?").startswith("I'm Anna")
assert reply("Hi").startswith("Hey")
assert reply("Hello Anna!").startswith("Hey")
assert reply("How are you?").startswith("I'm doing great")

# Longer questions: now go to the AI
assert reply("Which university has the best cloud course?") == "AI reply"
assert reply("What master's courses suit cloud engineering?") == "AI reply"
assert reply("Can you help me improve my grade in networking?") == "AI reply"
assert reply("Hey, can you explain Docker to me?") == "AI reply"
assert reply("How are you finding the cloud course so far today?") == "AI reply"

# Memory commands still work
memory = {"notes": []}
assert reply("remember that I like tea", memory).startswith("I'll remember that")
assert memory["notes"] == ["I like tea"]
assert reply("what do you remember", memory).startswith("Here is what you told me")
assert reply("forget 1", memory).startswith("I forgot")
assert memory["notes"] == []

print("Profile shortcut test passed")
