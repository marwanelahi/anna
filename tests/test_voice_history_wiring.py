from app import voice_background
from app.settings import settings

# The voice comes from the settings
assert voice_background.VOICE == settings["voice"]

# A different voice must get a different cache file
cache_a = voice_background._cache_path("Hello")
original = voice_background.VOICE
voice_background.VOICE = "another-voice"
cache_b = voice_background._cache_path("Hello")
voice_background.VOICE = original
assert cache_a != cache_b

# main.py uses the history setting and no hard-coded 12 is left
source = open("main.py", encoding="utf-8").read()
assert 'history[-settings["history_messages"]:]' in source
assert "history[-12:]" not in source

print("Voice and history wiring test passed")
