import json
from pathlib import Path

SETTINGS_FILE = Path(__file__).resolve().parent.parent / "config" / "settings.json"

DEFAULTS = {
    "model": "gpt-4.1-mini",
    "provider": "openai",
    "voice": "en-US-AvaNeural",
    "max_reply_tokens": 500,
    "history_messages": 12,
    "notes_sent_to_ai": 30,
}


def _is_valid(value, default):
    if isinstance(value, bool) or not isinstance(value, type(default)):
        return False

    if isinstance(default, int):
        return value > 0

    return bool(value.strip())


def load_settings(path=SETTINGS_FILE):
    settings = dict(DEFAULTS)

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return settings
    except json.JSONDecodeError:
        print("[Anna's settings file is broken, using defaults]")
        return settings

    if not isinstance(data, dict):
        return settings

    for key, default in DEFAULTS.items():
        if key in data and _is_valid(data[key], default):
            settings[key] = data[key]

    return settings


settings = load_settings()
