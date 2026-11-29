import asyncio
import os
import subprocess
import tempfile

import edge_tts


VOICE = "en-US-AvaNeural"


async def generate_speech(text, output_file):
    communicator = edge_tts.Communicate(
        text,
        VOICE
    )
    await communicator.save(output_file)


def speak(text):
    if not text.strip():
        return

    audio_file = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".mp3",
            delete=False
        ) as temp:
            audio_file = temp.name

        asyncio.run(generate_speech(text, audio_file))

        subprocess.run(
            [
                "ffplay",
                "-nodisp",
                "-autoexit",
                "-loglevel", "error",
                audio_file
            ],
            check=True
        )

    except Exception as error:
        print(f"[Anna's voice error: {error}]")

    finally:
        if audio_file and os.path.exists(audio_file):
            os.remove(audio_file)
