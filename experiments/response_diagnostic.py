import asyncio
import queue
import re
import shutil
import subprocess
import sys
import threading
import time

import edge_tts
from app.brain import ask_openai

VOICE = "en-US-AvaNeural"

PLAYER = [
    "ffplay", "-nodisp", "-autoexit", "-loglevel", "error",
    "-fflags", "nobuffer", "-probesize", "32",
    "-analyzeduration", "0", "-i", "pipe:0",
]

audio_queue = queue.Queue()
results = []
test_start = None


def elapsed(timestamp):
    return timestamp - test_start


def prepare_and_play(sentence, queued_at):
    record = {
        "sentence": sentence,
        "queued": queued_at,
    }

    try:
        record["tts_started"] = time.perf_counter()

        async def generate_audio():
            audio = bytearray()

            async for chunk in edge_tts.Communicate(
                sentence, VOICE
            ).stream():

                if chunk["type"] == "audio":
                    if "first_audio" not in record:
                        record["first_audio"] = time.perf_counter()

                    audio.extend(chunk["data"])

            return bytes(audio)

        audio = asyncio.run(generate_audio())
        record["tts_finished"] = time.perf_counter()

        if not audio:
            raise RuntimeError("Edge TTS returned no audio.")

        record["playback_started_estimate"] = time.perf_counter()

        playback = subprocess.run(
            PLAYER,
            input=audio,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            check=False,
        )

        record["playback_finished"] = time.perf_counter()

        if playback.returncode != 0:
            raise RuntimeError(
                playback.stderr.decode(errors="replace").strip()
                or f"FFplay exited with code {playback.returncode}"
            )

    except Exception as error:
        record["error"] = f"{type(error).__name__}: {error}"

    results.append(record)


def voice_worker():
    while True:
        item = audio_queue.get()

        try:
            if item is None:
                break

            sentence, queued_at = item
            prepare_and_play(sentence, queued_at)

        finally:
            audio_queue.task_done()


def main():
    global test_start

    if shutil.which("ffplay") is None:
        print("ERROR: ffplay was not found.")
        return

    print("\nANNA RESPONSE DIAGNOSTIC")
    print("========================")
    print("This test sends one real request to OpenAI.")
    print("It may consume your OpenAI API balance.")
    print("No changes will be made to Anna's main files.\n")

    confirmation = input("Type YES to continue: ").strip()

    if confirmation != "YES":
        print("Test cancelled. No API request was made.")
        return

    prompt = input("\nEnter a question for Anna: ").strip()

    if not prompt:
        print("No question entered. Test cancelled.")
        return

    worker = threading.Thread(target=voice_worker)
    worker.start()

    text_buffer = ""
    first_text_at = None
    complete_text_at = None

    test_start = time.perf_counter()

    def receive_text(content):
        nonlocal text_buffer, first_text_at

        if first_text_at is None:
            first_text_at = time.perf_counter()

        sys.stdout.write(content)
        sys.stdout.flush()

        text_buffer += content
        parts = re.split(r'(?<=[.!?])\s+', text_buffer)

        if len(parts) > 1:
            for sentence in parts[:-1]:
                if sentence.strip():
                    audio_queue.put(
                        (sentence.strip(), time.perf_counter())
                    )

            text_buffer = parts[-1]

    try:
        print("\n\nAnna: ", end="", flush=True)

        ask_openai(
            prompt,
            history=[],
            on_text=receive_text
        )

        complete_text_at = time.perf_counter()

    except Exception as error:
        print(f"\nAI ERROR: {type(error).__name__}: {error}")

    finally:
        if text_buffer.strip():
            audio_queue.put(
                (text_buffer.strip(), time.perf_counter())
            )

        audio_queue.put(None)
        worker.join()

    print("\n\nDIAGNOSTIC RESULTS")
    print("==================")

    if first_text_at is not None:
        print(f"First text received:       {elapsed(first_text_at):.2f}s")

    if complete_text_at is not None:
        print(f"Complete AI response:      {elapsed(complete_text_at):.2f}s")

    print(f"Sentences processed:       {len(results)}")

    previous_finish = None

    for index, item in enumerate(results, 1):
        print(f"\nSentence {index}: {item['sentence']}")

        if "error" in item:
            print(f"  ERROR: {item['error']}")
            continue

        print(
            f"  Queue waiting time:      "
            f"{item['tts_started'] - item['queued']:.2f}s"
        )

        print(
            f"  First audio received:    "
            f"{item['first_audio'] - item['tts_started']:.2f}s"
        )

        print(
            f"  TTS preparation total:   "
            f"{item['tts_finished'] - item['tts_started']:.2f}s"
        )

        print(
            f"  Speech start estimate:   "
            f"{elapsed(item['playback_started_estimate']):.2f}s"
        )

        print(
            f"  Playback process time:   "
            f"{item['playback_finished'] - item['playback_started_estimate']:.2f}s"
        )

        print(
            f"  Playback finished:       "
            f"{elapsed(item['playback_finished']):.2f}s"
        )

        if previous_finish is not None:
            gap = (
                item['playback_started_estimate'] - previous_finish
            )
            print(f"  Gap after previous audio: {gap:.2f}s")

        previous_finish = item['playback_finished']

    if not results:
        print("No sentences were played.")

    print("\nDiagnostic complete.")
    print("Note: playback start is an estimate, not microphone-measured audio.")


if __name__ == "__main__":
    main()
