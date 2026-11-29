import asyncio
import subprocess

import edge_tts

VOICE = "en-US-AvaNeural"
PLAYER = ["ffplay", "-nodisp", "-autoexit", "-fflags", "nobuffer", "-probesize", "32", "-analyzeduration", "0", "-loglevel", "error", "-i", "pipe:0"]


async def stream_speech(text):
    communicator = edge_tts.Communicate(text, VOICE)
    player = None
    try:
        async for chunk in communicator.stream():
            if chunk["type"] == "audio":
                if player is None:
                    player = subprocess.Popen(PLAYER, stdin=subprocess.PIPE)
                player.stdin.write(chunk["data"])
                player.stdin.flush()
    finally:
        if player:
            player.stdin.close()
            player.wait()


def speak(text):
    if not text.strip():
        return
    try:
        asyncio.run(stream_speech(text))
    except Exception as error:
        print(f"[Anna's voice error: {error}]")
