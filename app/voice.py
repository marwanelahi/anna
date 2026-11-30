import asyncio
import hashlib
import subprocess
from pathlib import Path

import edge_tts

VOICE = "en-US-AvaNeural"
FFPLAY = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "error"]
PLAYER = FFPLAY + ["-fflags", "nobuffer", "-probesize", "32", "-analyzeduration", "0", "-i", "pipe:0"]
CACHE = Path(__file__).resolve().parent.parent / "cache"
FIXED = {
    "Hello Marwan! I am Anna. It is lovely to see you!",
    "Goodbye! Talk to you soon.",
}


async def stream_speech(text, save_to=None):
    communicator = edge_tts.Communicate(text, VOICE)
    player = None
    audio = bytearray()
    try:
        async for chunk in communicator.stream():
            if chunk["type"] == "audio":
                if player is None:
                    player = subprocess.Popen(PLAYER, stdin=subprocess.PIPE)
                player.stdin.write(chunk["data"])
                player.stdin.flush()
                audio.extend(chunk["data"])
    finally:
        if player:
            player.stdin.close()
            player.wait()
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
        if saved and saved.exists():
            subprocess.run(FFPLAY + [str(saved)], check=True)
        else:
            asyncio.run(stream_speech(text, saved))
    except Exception as error:
        print(f"[Anna's voice error: {error}]")
