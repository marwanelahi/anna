import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import voice_background as v

assert v.split_sentences("Hi Marwan. How are you?") == ["Hi Marwan.", "How are you?"]
assert v.split_sentences("1. I like tea.\n2. My CGPA is 3.05.") == ["1. I like tea.", "2. My CGPA is 3.05."]

events = []
v.prepare = lambda text: events.append("make " + text) or text
v.play_prepared = lambda task: events.append("play " + task)
v.speak_sentences("One. Two.")
assert events == ["make One.", "make Two.", "play One.", "play Two."]
print("test_voice_sentences PASSED")
