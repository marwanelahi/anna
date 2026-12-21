from types import SimpleNamespace
from app import brain

# 1. No notes: the prompt must be unchanged
assert brain.build_system_prompt() == brain.SYSTEM_PROMPT
assert brain.build_system_prompt([]) == brain.SYSTEM_PROMPT

# 2. Notes are added, with the safety rule
prompt = brain.build_system_prompt(["i like cricket"])
assert brain.SYSTEM_PROMPT in prompt
assert "- i like cricket" in prompt
assert "Never invent memories" in prompt

# 3. Only the 30 newest notes are used
many = ["note " + str(i) for i in range(40)]
prompt = brain.build_system_prompt(many)
assert "- note 39\n" in prompt
assert "- note 10\n" in prompt
assert "note 9\n" not in prompt

# 4. ask_openai passes the notes to the provider
def fake_generate(system_prompt, messages, on_text=None):
    assert "- i like cricket" in system_prompt
    return "ok"

brain._provider = SimpleNamespace(generate=fake_generate)
assert brain.ask_openai("Hi", notes=["i like cricket"]) == "ok"

print("Notes test passed")
