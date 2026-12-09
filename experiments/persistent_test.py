import asyncio
import subprocess
import time

import edge_tts

VOICE = "en-US-AvaNeural"

SENTENCES = [
    "Hello Marwan! This is a test of Anna's voice.",
    "I am using one single player for every sentence.",
    "If you hear no long gaps, then this idea works.",
]

PLAYER = [
    "ffplay", "-nodisp", "-autoexit", "-loglevel", "error",
    "-fflags", "nobuffer", "-probesize", "32",
    "-analyzeduration", "0", "-i", "pipe:0",
]


async def main():
    start = time.time()
    player = subprocess.Popen(PLAYER, stdin=subprocess.PIPE)

    for number, sentence in enumerate(SENTENCES, start=1):
        first_chunk = True
        communicate = edge_tts.Communicate(sentence, VOICE)

        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                if first_chunk:
                    seconds = time.time() - start
                    print(f"Sentence {number}: first audio at {seconds:.2f} s")
                    first_chunk = False
                player.stdin.write(chunk["data"])
                player.stdin.flush()

        seconds = time.time() - start
        print(f"Sentence {number}: all audio sent at {seconds:.2f} s")

    player.stdin.close()
    player.wait()
    print(f"Finished at {time.time() - start:.2f} s")


asyncio.run(main())
