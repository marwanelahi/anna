import asyncio
import atexit
import hashlib
import subprocess
import threading
from pathlib import Path

import edge_tts

VOICE = "en-US-AvaNeural"
PLAYER = [
    "ffplay", "-nodisp", "-autoexit", "-loglevel", "error",
    "-fflags", "nobuffer", "-probesize", "32",
    "-analyzeduration", "0", "-i", "pipe:0",
]
CACHE = Path(__file__).resolve().parent.parent / "cache"
FIXED = {
    "Hello Marwan! I am Anna. It is lovely to see you!",
    "Goodbye! Talk to you soon.",
}

_player = None
_lock = threading.Lock()


def _get_player():
    global _player
    if _player is None or _player.poll() is not None:
        _player = subprocess.Popen(PLAYER, stdin=subprocess.PIPE)
    return _player


def _send(data):
    global _player
    for attempt in range(2):
        try:
            player = _get_player()
            player.stdin.write(data)
            player.stdin.flush()
            return
        except (BrokenPipeError, OSError):
            _player = None
            if attempt == 1:
                raise


async def _generate(text, save_to):
    audio = bytearray()
    async for chunk in edge_tts.Communicate(text, VOICE).stream():
        if chunk["type"] == "audio":
            _send(chunk["data"])
            audio.extend(chunk["data"])
    if save_to and audio:
        CACHE.mkdir(exist_ok=True)
        save_to.write_bytes(audio)


def speak(text):
    if not text.strip():
        return
    saved = None
    if text in FIXED or text.startswith("You can type:"):
        key = hashlib.sha256((VOICE + text).encode("utf-8")).hexdigest()
        saved = CACHE / f"{key}.mp3"
    try:
        with _lock:
            if saved and saved.exists():
                _send(saved.read_bytes())
            else:
                asyncio.run(_generate(text, saved))
    except Exception as error:
        print(f"[Anna's voice error: {error}]")


def finish():
    global _player
    with _lock:
        if _player is not None:
            try:
                _player.stdin.close()
            except Exception:
                pass
            _player.wait()
            _player = None


atexit.register(finish)
