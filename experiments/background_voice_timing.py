import asyncio
import subprocess
import time
from pathlib import Path

import edge_tts

VOICE = "en-US-AvaNeural"
OUTPUT_DIR = Path("experiments/background_audio")

SENTENCES = [
    "Hello! This is Anna's timing experiment.",
    "I am preparing the next sentence while this one is playing.",
    "We are measuring exactly when each sentence becomes ready.",
    "Let's check whether playback stays smooth.",
]


async def generate_audio(number, sentence, start):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    filename = OUTPUT_DIR / f"timing_{number}.mp3"

    audio = bytearray()

    async for chunk in edge_tts.Communicate(sentence, VOICE).stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])

    filename.write_bytes(audio)

    ready_time = time.time() - start
    print(f"[READY] Sentence {number}: {ready_time:.2f}s")

    return filename, ready_time


def play_audio(number, filename, start):
    play_start = time.time() - start
    print(f"[PLAY START] Sentence {number}: {play_start:.2f}s")

    subprocess.run(
        [
            "ffplay", "-nodisp", "-autoexit",
            "-loglevel", "error", str(filename)
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )

    play_end = time.time() - start
    print(f"[PLAY END] Sentence {number}: {play_end:.2f}s")
    print(f"[PLAY DURATION] Sentence {number}: {play_end - play_start:.2f}s\n")


async def main():
    start = time.time()
    print("\nAnna background timing experiment starting...\n")

    first_file, _ = await generate_audio(1, SENTENCES[0], start)

    tasks = [
        asyncio.create_task(generate_audio(number, sentence, start))
        for number, sentence in enumerate(SENTENCES[1:], start=2)
    ]

    play_audio(1, first_file, start)

    for number, task in enumerate(tasks, start=2):
        try:
            filename, ready_time = await task
            play_audio(number, filename, start)
        except Exception as error:
            print(f"[ERROR] Sentence {number}: {error}")

    print(f"Experiment completed in {time.time() - start:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())
