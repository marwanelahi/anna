import asyncio
import hashlib
import re
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import edge_tts

from app.settings import settings

VOICE = settings["voice"]
CACHE = Path(__file__).resolve().parent.parent / "cache"

PLAYER = [
    "ffplay",
    "-nodisp",
    "-autoexit",
    "-loglevel", "error",
]

_executor = ThreadPoolExecutor(
    max_workers=3,
    thread_name_prefix="anna-voice"
)


def _cache_path(text):
    key = hashlib.sha256(
        (VOICE + text).encode("utf-8")
    ).hexdigest()

    return CACHE / f"{key}.mp3"


async def _generate_audio(text, destination):
    CACHE.mkdir(exist_ok=True)

    if destination.exists():
        return destination

    temporary = destination.with_name(
        f".{destination.stem}.{threading.get_ident()}.tmp.mp3"
    )

    try:
        communicate = edge_tts.Communicate(text, VOICE)
        await communicate.save(str(temporary))
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)

    return destination


def _prepare_audio(text):
    destination = _cache_path(text)

    return asyncio.run(
        _generate_audio(text, destination)
    )


def prepare(text):
    if not text or not text.strip():
        return None

    return _executor.submit(_prepare_audio, text)


def play_prepared(task):
    if task is None:
        return

    try:
        audio_file = task.result()

        subprocess.run(
            PLAYER + [str(audio_file)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    except Exception as error:
        print(f"[Anna's voice error: {error}]")


def speak(text):
    task = prepare(text)

    try:
        play_prepared(task)
    except Exception as error:
        print(f"[Anna's voice error: {error}]")


def split_sentences(text):
    sentences = []
    for line in text.splitlines():
        number = ""
        for part in re.split(r"(?<=[.!?])\s+", line.strip()):
            part = f"{number} {part}".strip()
            number = ""
            if re.fullmatch(r"\d+\.", part):
                number = part  # keep "1." with its sentence
            elif part:
                sentences.append(part)
        if number:
            sentences.append(number)
    return sentences


def speak_sentences(text):
    # create all audio first (in parallel), then play in order
    tasks = [prepare(sentence) for sentence in split_sentences(text)]
    for task in tasks:
        play_prepared(task)
