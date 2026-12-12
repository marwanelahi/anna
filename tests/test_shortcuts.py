import main

main.ask_openai = lambda message, history=None, on_text=None, notes=None: "AI reply"

profile = main.load_profile()


def reply(text):
    return main.anna_reply(text, {"notes": []}, profile, [], None,
                           {"streamed": False, "buffer": ""})


# These should still be answered by Anna's own code
assert reply("time").startswith("It's")
assert reply("What time is it?").startswith("It's")
assert reply("date").startswith("Today is")
assert reply("What's today's date?").startswith("Today is")
assert reply("today").startswith("Today is")
assert reply("thanks").startswith("You're welcome")
assert reply("thank you").startswith("You're welcome")

# These should now go to the AI
assert reply("Did you eat fish today?") == "AI reply"
assert reply("How do I manage my time?") == "AI reply"
assert reply("What should I learn today?") == "AI reply"
assert reply("Thanks for explaining cloud computing, can you give an example?") == "AI reply"

print("Shortcut test passed")
