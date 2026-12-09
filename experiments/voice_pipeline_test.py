import asyncio
import subprocess
import time
from pathlib import Path

import edge_tts

VOICE = "en-US-AvaNeural"
OUTPUT_DIR = Path("experiments/pipeline_audio")

SENTENCES = [
    "Hello! This is Anna's improved voice pipeline test.",
    "I am preparing the next sentence while speaking this one.",
    "This should help reduce the silence between my sentences.",
    "Let's see how smoothly the new system works.",
]

PLAYER = [
    "ffplay", "-nodisp", "-autoexit", "-loglevel", "error",
    "-fflags", "nobuffer", "-probesize", "32",
    "-analyzeduration", "0", "-i", "pipe:0",
]


async def generate_audio(number, sentence, start):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    filename = OUTPUT_DIR / f"sentence_{number}.mp3"

    audio = bytearray()
    first_audio = None

    async for chunk in edge_tts.Communicate(sentence, VOICE).stream():
        if chunk["type"] == "audio":
            if first_audio is None:
                first_audio = time.time() - start
            audio.extend(chunk["data"])

    filename.write_bytes(audio)

    print(
        f"[TTS] Sentence {number} ready at "
        f"{time.time() - start:.2f}s"
    )

    return bytes(audio)


async def main():
    start = time.time()
    print("Anna improved voice pipeline test starting...\n")

    player = subprocess.Popen(PLAYER, stdin=subprocess.PIPE)

    try:
        # Generate the first sentence before playback.
        first_audio = await generate_audio(
            1, SENTENCES[0], start
        )

        print(f"[PLAYBACK] Sentence 1 at {time.time() - start:.2f}s")
        player.stdin.write(first_audio)
        player.stdin.flush()

        # Generate the remaining sentences concurrently.
        tasks = [
            asyncio.create_task(
                generate_audio(number, sentence, start)
            )
            for number, sentence in enumerate(
                SENTENCES[1:], start=2
            )
        ]

        # Send audio in the original sentence order.
        for number, task in enumerate(tasks, start=2):
            audio = await task

            print(
                f"[PLAYBACK] Sentence {number} sent at "
                f"{time.time() - start:.2f}s"
            )

            player.stdin.write(audio)
            player.stdin.flush()

        print("\nAll sentences sent to playback.")

    finally:
        player.stdin.close()
        player.wait()

    print(f"\nExperiment finished at {time.time() - start:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())
