import json
import tempfile
from pathlib import Path

from app.settings import DEFAULTS, load_settings, settings

folder = Path(tempfile.mkdtemp())

# Missing file: defaults
assert load_settings(folder / "missing.json") == DEFAULTS

# Partial file: only the given values change
partial = folder / "partial.json"
partial.write_text(json.dumps({"voice": "en-US-JennyNeural", "history_messages": 8}))
result = load_settings(partial)
assert result["voice"] == "en-US-JennyNeural"
assert result["history_messages"] == 8
assert result["model"] == DEFAULTS["model"]

# Bad values are ignored
bad = folder / "bad.json"
bad.write_text(json.dumps({"model": "", "max_reply_tokens": -5, "notes_sent_to_ai": True, "voice": 7}))
assert load_settings(bad) == DEFAULTS

# Broken JSON and wrong shape: defaults
broken = folder / "broken.json"
broken.write_text("{ not json")
assert load_settings(broken) == DEFAULTS
listfile = folder / "list.json"
listfile.write_text("[1, 2]")
assert load_settings(listfile) == DEFAULTS

# The real settings file matches Anna's current behavior
assert settings == DEFAULTS

print("Settings test passed")
