import asyncio
import subprocess
import time
from pathlib import Path

import edge_tts

VOICE = "en-US-AvaNeural"
OUTPUT_DIR = Path("experiments/background_audio")

SENTENCES = [
    "Hello! This is Anna's background audio test.",
    "I am preparing the next sentence while the previous one is playing.",
    "This test will help us reduce pauses between sentences.",
    "Let's see how smoothly everything works.",
]


async def generate_audio(number, sentence, start):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    filename = OUTPUT_DIR / f"sentence_{number}.mp3"

    audio = bytearray()

    async for chunk in edge_tts.Communicate(sentence, VOICE).stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])

    filename.write_bytes(audio)

    print(
        f"[Generated] Sentence {number} "
        f"at {time.time() - start:.2f}s"
    )

    return filename


def play_audio(filename, number, start):
    print(
        f"[Playing] Sentence {number} "
        f"at {time.time() - start:.2f}s"
    )

    subprocess.run(
        [
            "ffplay", "-nodisp", "-autoexit",
            "-loglevel", "error", str(filename)
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )


async def main():
    start = time.time()

    print("\nAnna background audio test starting...\n")

    first_file = await generate_audio(
        1, SENTENCES[0], start
    )

    remaining_tasks = [
        asyncio.create_task(
            generate_audio(number, sentence, start)
        )
        for number, sentence in enumerate(SENTENCES[1:], start=2)
    ]

    play_audio(first_file, 1, start)

    for number, task in enumerate(remaining_tasks, start=2):
        try:
            filename = await task
            play_audio(filename, number, start)
        except Exception as error:
            print(f"[Error] Sentence {number}: {error}")

    print(
        f"\nTest completed in {time.time() - start:.2f}s"
    )


if __name__ == "__main__":
    asyncio.run(main())
