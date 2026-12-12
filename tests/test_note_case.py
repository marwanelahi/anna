import main

profile = main.load_profile()


def reply(text, memory):
    return main.anna_reply(text, memory, profile, [], None,
                           {"streamed": False, "buffer": ""})


memory = {"notes": []}

answer = reply("Remember that I am learning Cloud Engineering and DevOps", memory)
assert memory["notes"] == ["I am learning Cloud Engineering and DevOps"]
assert "I am learning Cloud Engineering and DevOps" in answer

answer = reply("remember that my cousin is called Ali", memory)
assert memory["notes"][1] == "my cousin is called Ali"
assert "My cousin is called Ali" in answer

answer = reply("remember that i am learning cloud engineering and devops", memory)
assert answer == "I already remember that!"
assert len(memory["notes"]) == 2

print("Note case test passed")
