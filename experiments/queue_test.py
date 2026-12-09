import asyncio
import subprocess
import time

import edge_tts

VOICE = "en-US-AvaNeural"

# (seconds to wait before this sentence arrives, sentence)
SENTENCES = [
    (0, "Hello Marwan! This is the second voice test."),
    (1, "Now my sentences arrive one by one, like a real answer."),
    (1, "The player should stay open and wait for more."),
    (12, "This last sentence came after a long silence. Did you hear it?"),
]

PLAYER = [
    "ffplay", "-nodisp", "-autoexit", "-loglevel", "error",
    "-fflags", "nobuffer", "-probesize", "32",
    "-analyzeduration", "0", "-i", "pipe:0",
]


async def fake_brain(queue, start):
    for delay, sentence in SENTENCES:
        await asyncio.sleep(delay)
        print(f"[brain]   sentence ready at {time.time() - start:.2f} s")
        await queue.put(sentence)
    await queue.put(None)


async def speaker(queue, player, start):
    while True:
        sentence = await queue.get()
        if sentence is None:
            break
        first = True
        async for chunk in edge_tts.Communicate(sentence, VOICE).stream():
            if chunk["type"] == "audio":
                if first:
                    print(f"[speaker] first audio at {time.time() - start:.2f} s")
                    first = False
                player.stdin.write(chunk["data"])
                player.stdin.flush()


async def main():
    start = time.time()
    queue = asyncio.Queue()
    player = subprocess.Popen(PLAYER, stdin=subprocess.PIPE)

    await asyncio.gather(fake_brain(queue, start), speaker(queue, player, start))

    player.stdin.close()
    player.wait()
    print(f"Finished at {time.time() - start:.2f} s")


asyncio.run(main())
