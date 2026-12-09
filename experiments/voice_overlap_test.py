
import asyncio
import subprocess
import time
from pathlib import Path

import edge_tts

VOICE = "en-US-AvaNeural"

SENTENCES = [
    "Hello! This is Anna's voice overlap experiment.",
    "I am preparing the next sentence while the previous one is playing.",
    "This should help reduce the silence between my sentences.",
    "Let's see how smoothly everything works.",
]

PLAYER = [
    "ffplay", "-nodisp", "-autoexit", "-loglevel", "error",
    "-fflags", "nobuffer", "-probesize", "32",
    "-analyzeduration", "0", "-i", "pipe:0",
]


async def generate_audio(number, sentence, start):
    """Generate one complete sentence without playing it."""
    audio = bytearray()
    first_chunk = True

    async for chunk in edge_tts.Communicate(sentence, VOICE).stream():
        if chunk["type"] == "audio":
            if first_chunk:
                print(
                    f"[TTS] Sentence {number}: "
                    f"first audio at {time.time() - start:.2f}s"
                )
                first_chunk = False

            audio.extend(chunk["data"])

    print(
        f"[TTS] Sentence {number}: "
        f"ready at {time.time() - start:.2f}s"
    )

    return bytes(audio)


async def main():
    start = time.time()

    print("Anna voice overlap experiment starting...\n")

    player = subprocess.Popen(PLAYER, stdin=subprocess.PIPE)

    try:
        # Prepare the first sentence.
        first_audio = await generate_audio(
            1, SENTENCES[0], start
        )

        print("\n[PLAYBACK] Starting sentence 1")
        player.stdin.write(first_audio)
        player.stdin.flush()

        # Prepare later sentences concurrently.
        tasks = [
            asyncio.create_task(
                generate_audio(number, sentence, start)
            )
            for number, sentence in enumerate(
                SENTENCES[1:], start=2
            )
        ]

        # Play each sentence in its original order.
        for number, task in enumerate(tasks, start=2):
            audio = await task

            print(
                f"[PLAYBACK] Sending sentence {number} "
                f"at {time.time() - start:.2f}s"
            )

            player.stdin.write(audio)
            player.stdin.flush()

        print("\nAll sentence audio has been sent.")

    finally:
        player.stdin.close()
        player.wait()

    print(f"Experiment finished at {time.time() - start:.2f}s")


if __name__ == "__main__":
    asyncio.run(main())
