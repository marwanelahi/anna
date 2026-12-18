from app import brain

notes = ["note " + str(i) for i in range(40)]
notes[2] = "my favourite food is biryani"
notes[3] = "my cricket team is the university department team"

# 1. An old note that matches the message is included
chosen = brain.select_notes(notes, "what is my favourite food?", 30)
assert "my favourite food is biryani" in chosen
assert len(chosen) == 30

# 2. The 10 newest notes are always included
for i in range(30, 40):
    assert "note " + str(i) in chosen

# 3. With no message, the 30 newest notes are used
chosen = brain.select_notes(notes, None, 30)
assert "my favourite food is biryani" not in chosen
assert len(chosen) == 30

# 4. 30 notes or fewer: all notes are used, in order
assert brain.select_notes(notes[:30], "anything", 30) == notes[:30]

# 5. The original order is kept
chosen = brain.select_notes(notes, "favourite food", 30)
assert chosen == [n for n in notes if n in chosen]

# 6. The system prompt contains the matching old note
prompt = brain.build_system_prompt(notes, "what is my favourite food?")
assert "- my favourite food is biryani" in prompt

print("smart notes OK")
