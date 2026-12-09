import asyncio
import subprocess
import time
from pathlib import Path

import edge_tts

VOICE = "en-US-AvaNeural"
OUTPUT_DIR = Path("experiments/audio_samples")

SENTENCES = [
    "Hello! This is Anna's audio timing test.",
    "I am preparing the next sentence while the previous one is playing.",
    "This test will measure the duration of every sentence separately.",
    "Let's see how smoothly everything works.",
]


async def generate_audio(number, sentence, start):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    filename = OUTPUT_DIR / f"sentence_{number}.mp3"

    first_audio = None
    audio = bytearray()

    async for chunk in edge_tts.Communicate(sentence, VOICE).stream():
        if chunk["type"] == "audio":
            if first_audio is None:
                first_audio = time.time() - start
            audio.extend(chunk["data"])

    filename.write_bytes(audio)

    generation_time = time.time() - start

    print(
        f"Sentence {number}: first audio at "
        f"{first_audio:.2f}s, generation finished at "
        f"{generation_time:.2f}s"
    )

    return filename


def get_duration(filename):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(filename),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(result.stdout.strip())


async def main():
    start = time.time()
    print("Anna sequential audio test starting...\n")

    files = []

    for number, sentence in enumerate(SENTENCES, start=1):
        try:
            filename = await generate_audio(number, sentence, start)
            files.append(filename)
        except Exception as error:
            print(f"Sentence {number} failed: {error}")

    print("\n--- Audio duration results ---")

    for filename in files:
        duration = get_duration(filename)
        print(f"{filename.name}: {duration:.2f} seconds")

    print(f"\nSuccessful sentences: {len(files)}/{len(SENTENCES)}")
    print(f"Total test time: {time.time() - start:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())
