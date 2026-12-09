import asyncio
import subprocess
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import edge_tts

VOICE = "en-US-AvaNeural"
OUTPUT_DIR = Path("experiments/background_audio_v2")

SENTENCES = [
    "Hello! This is Anna's improved background audio test.",
    "I am preparing the next sentence while the previous one is playing.",
    "All sentences are generated concurrently in the background.",
    "Let's see whether this reduces the pauses.",
]


async def generate_audio(number, sentence, start):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    filename = OUTPUT_DIR / f"sentence_{number}.mp3"

    audio = bytearray()

    async for chunk in edge_tts.Communicate(sentence, VOICE).stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])

    filename.write_bytes(audio)

    ready_time = time.time() - start
    print(f"[READY] Sentence {number}: {ready_time:.2f}s")

    return filename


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
    print("\nAnna background voice V2 test starting...\n")

    first_task = asyncio.create_task(
        generate_audio(1, SENTENCES[0], start)
    )

    remaining_tasks = [
        asyncio.create_task(
            generate_audio(number, sentence, start)
        )
        for number, sentence in enumerate(SENTENCES[1:], start=2)
    ]

    try:
        first_file = await first_task

        loop = asyncio.get_running_loop()

        with ThreadPoolExecutor(max_workers=1) as executor:
            playback = loop.run_in_executor(
                executor, play_audio, 1, first_file, start
            )

            for number, task in enumerate(remaining_tasks, start=2):
                try:
                    filename = await task
                    await loop.run_in_executor(
                        executor, play_audio, number, filename, start
                    )
                except Exception as error:
                    print(f"[ERROR] Sentence {number}: {error}")

            await playback

    except Exception as error:
        print(f"[ERROR] {error}")

    print(f"\nTest completed in {time.time() - start:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())
