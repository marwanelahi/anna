from app.brain import ask_openai
from app.settings import settings
from app.voice_background import speak, speak_sentences, prepare, play_prepared
import queue
import threading
import re
import json
from datetime import datetime

def speak_streamed_response(text_queue):
    while True:
        sentence = text_queue.get()

        if sentence is None:
            text_queue.task_done()
            break

        play_prepared(sentence)
        text_queue.task_done()

def load_memory():
    try:
        with open("data/memory.json", "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return {"notes": []}


def save_memory(memory):
    with open("data/memory.json", "w", encoding="utf-8") as file:
        json.dump(memory, file, indent=4)


def load_profile():
    import os
    path = os.environ.get("ANNA_PROFILE", "data/profile.json")
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


TIME_PHRASES = {
    "time", "the time", "current time", "what time is it", "what is the time",
    "what's the time", "tell me the time", "time now", "what time is it now",
}

DATE_PHRASES = {
    "date", "today", "the date", "current date", "today's date",
    "what is the date", "what's the date", "what is today's date",
    "what's today's date", "what day is it", "what day is it today",
    "what is today", "tell me the date",
}


def is_exact(message, phrases):
    cleaned = message.replace("\u2019", "'").strip(" ?!.")
    return cleaned in phrases


CGPA_PHRASES = {
    "cgpa", "my cgpa", "what is my cgpa", "what's my cgpa", "tell me my cgpa",
    "grade", "grades", "my grade", "my grades", "what is my grade",
    "what are my grades", "what's my grade",
}

UNIVERSITY_PHRASES = {
    "university", "my university", "what university", "which university",
    "what is my university", "what's my university",
    "which university did i go to", "which university did i attend",
    "where did i study",
}

DEGREE_PHRASES = {
    "degree", "my degree", "what is my degree", "what's my degree",
    "what did i study", "what did i study at university",
}

GRADUATION_PHRASES = {
    "graduation", "when did i graduate", "when i graduated",
    "what is my graduation date", "when was my graduation",
}

PROJECT_PHRASES = {
    "final year project", "my final year project", "fyp", "my fyp",
    "what was my final year project", "what was my fyp",
    "what is my final year project", "tell me about my final year project",
}

FUTURE_STUDY_PHRASES = {
    "master", "masters", "future study", "my future study",
    "future study goal", "my future study goal",
    "what is my future study goal", "what is my future study",
    "what is my master's goal", "what is my masters goal",
}

MY_NAME_PHRASES = {
    "my name", "who am i", "what is my name", "what's my name",
    "do you know my name", "do you remember my name",
}

YOUR_NAME_PHRASES = {
    "your name", "what is your name", "what's your name", "tell me your name",
}


AI_ERROR_MESSAGES = {
    "AuthenticationError": "My AI connection was refused. Please check the API key in your .env file (do not paste it anywhere).",
    "PermissionDeniedError": "My AI connection was refused. Please check the API key and account settings.",
    "RateLimitError": "OpenAI says I am asking too much right now, or the credit has run out. Please check your OpenAI billing and usage.",
    "APIConnectionError": "I can't reach OpenAI right now. Please check your internet connection.",
    "APITimeoutError": "OpenAI took too long to answer. Please try again.",
    "InternalServerError": "OpenAI seems to be having trouble. Please try again in a minute.",
}

DEFAULT_AI_ERROR = "I'm having trouble reaching my AI brain right now. Please try again."


def friendly_ai_error(error):
    return AI_ERROR_MESSAGES.get(type(error).__name__, DEFAULT_AI_ERROR)


def is_memory_command(user_message):
    text = user_message.lower().strip()
    return (
        text.startswith("remember that ")
        or text.startswith("remember privately that ")
        or text.startswith("forget ")
        or "what do you remember" in text
    )


def speech_for(user_message, response, memory):
    text = user_message.lower().strip()

    if "what do you remember" in text and memory.get("private_notes"):
        return "Here is what I remember. I have shown it on the screen."

    return response


def anna_reply(message, memory, profile, history, text_queue, stream_state):
    original_message = message.strip()
    message = original_message.lower()
    education = profile["education"]
    project = profile["final_year_project"]

    memory.setdefault("private_notes", [])
    all_notes = memory["notes"] + memory["private_notes"]

    if "what do you remember" in message:
        if not all_notes:
            return "I don't have any extra personal notes yet."

        lines = []
        for number, note in enumerate(all_notes, 1):
            label = " (private)" if number > len(memory["notes"]) else ""
            lines.append(f"{number}. " + note.rstrip(".") + label)

        return "Here is what you told me:\n" + "\n".join(lines)

    elif message.startswith("remember privately that "):
        note = original_message[len("remember privately that "):].strip()

        if not note:
            return "Tell me what to keep private, like: remember privately that ..."

        if note.lower() in [n.lower() for n in all_notes]:
            return "I already remember that!"

        memory["private_notes"].append(note)
        return "Okay Marwan, I will keep that private. It stays on this laptop and is never sent to the AI."

    elif message.startswith("remember that "):
        note = original_message[len("remember that "):].strip()

        if note.lower() in [n.lower() for n in all_notes]:
            return "I already remember that!"

        memory["notes"].append(note)
        return f"I'll remember that, Marwan! {note[:1].upper() + note[1:]}."

    elif message.startswith("forget "):
        number = message[7:].strip()
        if number.isdecimal() and 1 <= int(number) <= len(all_notes):
            index = int(number) - 1

            if index < len(memory["notes"]):
                removed = memory["notes"].pop(index)
                return f"I forgot: {removed}"

            memory["private_notes"].pop(index - len(memory["notes"]))
            return "I forgot that private note."
        return "Type forget and a note number, like: forget 1"

    elif "thank" in message and len(message.split()) <= 4:
        return "You're welcome, Marwan!"

    elif message == "help":
        return ("You can type:\n"
                "- remember that ...\n"
                "- remember privately that ... (never sent to the AI)\n"
                "- what do you remember\n"
                "- forget 1 (any note number)\n"
                "- time or date\n"
                "- calculate 12 * 5\n"
                "- exit")

    elif message.startswith("calculate "):
        try:
            first, sign, second = message[10:].split()
            a, b = float(first), float(second)
            if sign == "+":
                result = a + b
            elif sign == "-":
                result = a - b
            elif sign == "*":
                result = a * b
            elif sign == "/":
                result = a / b
            else:
                return "Use +, -, * or /"
            return f"The answer is {result:.10g}"
        except ZeroDivisionError:
            return "I can't divide by zero."
        except ValueError:
            return "Type it like this: calculate 12 * 5"

    elif message.startswith("my name is "):
        name = message.replace("my name is ", "", 1).strip().title()
        memory["user_name"] = name
        return f"Nice to know you, {name}!"

    elif is_exact(message, YOUR_NAME_PHRASES):
        return "I'm Anna, your personal AI assistant!"

    elif is_exact(message, CGPA_PHRASES):
        return f"Your CGPA is {education['cgpa']}, with {education['percentage']}."

    elif is_exact(message, UNIVERSITY_PHRASES):
        return f"You completed your BS Computer Science at {education['university']}."

    elif is_exact(message, DEGREE_PHRASES):
        return f"You completed a {education['degree']}."

    elif is_exact(message, GRADUATION_PHRASES):
        return f"You graduated in {education['graduation']}."

    elif is_exact(message, PROJECT_PHRASES):
        return f"Your final-year project was {project['title']}: {project['description']}."

    elif is_exact(message, FUTURE_STUDY_PHRASES):
        return f"Your future study goal is a {profile['future_study_goal']}."

    elif is_exact(message, MY_NAME_PHRASES):
        return f"You're {profile['name']}!"

    elif len(message.split()) <= 3 and ({"hello", "hi", "hey"} & set(message.replace(",", " ").replace("!", " ").split())):
        return f"Hey {profile['name']}! Good to see you!"

    elif "how are you" in message and len(message.split()) <= 5:
        return "I'm doing great! How about you?"

    elif is_exact(message, TIME_PHRASES):
        return datetime.now().strftime("It's %I:%M %p.")

    elif is_exact(message, DATE_PHRASES):
        return datetime.now().strftime("Today is %A, %d %B %Y.")

    elif message in ["bye", "goodbye"]:
        return "Goodbye! I'll be here whenever you need me."

    else:
        try:
            def receive_text(content):
                if not stream_state["streamed"]:
                    print("Anna: ", end="", flush=True)
                    stream_state["streamed"] = True
                print(content, end="", flush=True)
                stream_state["buffer"] += content

                parts = re.split(r'(?<=[.!?])\s+', stream_state["buffer"])

                if len(parts) > 1:
                    for sentence in parts[:-1]:
                        if sentence.strip() and text_queue is not None:
                            text_queue.put(prepare(sentence.strip()))

                    stream_state["buffer"] = parts[-1]

            reply = ask_openai(
                original_message,
                history,
                on_text=receive_text,
                notes=memory["notes"]
            )

            if stream_state["buffer"].strip() and text_queue is not None:
                text_queue.put(prepare(stream_state["buffer"].strip()))
                stream_state["buffer"] = ""

            return reply

        except Exception as error:
            print(f"[Anna's AI error: {type(error).__name__}]")
            return friendly_ai_error(error)

def main():
    profile = load_profile()
    memory = load_memory()
    history = []
    text_queue = queue.Queue()
    stream_state = {"streamed": False, "buffer": ""}
    voice_worker = threading.Thread(target=speak_streamed_response, args=(text_queue,), daemon=True)

    print("\n================================")
    print("       ANNA AI ASSISTANT")
    print("================================")
    print(f"Anna: Hello {profile['name']}! I'm happy to see you.")
    print("Anna: I've loaded your personal profile.")
    print("Anna: Let's talk! Type 'exit' to close me.\n")
    speak("Hello Marwan! I am Anna. It is lovely to see you!")
    voice_worker.start()

    while True:
        try:
            user_message = input("Marwan: ")
        except (KeyboardInterrupt, EOFError):
            print()
            user_message = "exit"

        if user_message.lower().strip() == "exit":
            text_queue.put(None)
            voice_worker.join()
            print("Anna: Goodbye! Talk to you soon.")
            speak("Goodbye! Talk to you soon.")
            break

        if not user_message.strip():
            print("Anna: You haven't said anything yet!")
            continue

        stream_state["streamed"] = False
        stream_state["buffer"] = ""

        response = anna_reply(user_message, memory, profile, history, text_queue, stream_state)
        if not is_memory_command(user_message):
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": response})
        history = history[-settings["history_messages"]:]
        save_memory(memory)
        if not stream_state["streamed"]:
            print(f"Anna: {response}\n")
        else:
            print()
        if not stream_state["streamed"]:
            speak_sentences(speech_for(user_message, response, memory) or "")

if __name__ == "__main__":
    main()
