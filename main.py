from app.brain import ask_openai
from app.voice_background import speak, prepare, play_prepared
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
    with open("data/profile.json", "r", encoding="utf-8") as file:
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


def anna_reply(message, memory, profile, history, text_queue, stream_state):
    original_message = message.strip()
    message = original_message.lower()
    education = profile["education"]
    project = profile["final_year_project"]

    if "what do you remember" in message:
        if not memory["notes"]:
            return "I don't have any extra personal notes yet."

        notes = "\n".join("- " + n.rstrip(".") for n in memory["notes"])
        return f"Here is what you told me:\n{notes}"

    elif message.startswith("remember that "):
        note = message.replace("remember that ", "", 1).strip()

        if note.lower() in [n.lower() for n in memory["notes"]]:
            return "I already remember that!"

        memory["notes"].append(note)
        return f"I'll remember that, Marwan! {note.capitalize()}."

    elif message.startswith("forget "):
        number = message[7:].strip()
        if number.isdecimal() and 1 <= int(number) <= len(memory["notes"]):
            removed = memory["notes"].pop(int(number) - 1)
            return f"I forgot: {removed}"
        return "Type forget and a note number, like: forget 1"

    elif "thank" in message and len(message.split()) <= 4:
        return "You're welcome, Marwan!"

    elif message == "help":
        return ("You can type:\n"
                "- remember that ...\n"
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

    elif "your name" in message:
        return "I'm Anna, your personal AI assistant!"

    elif "cgpa" in message or "grade" in message:
        return f"Your CGPA is {education['cgpa']}, with {education['percentage']}."

    elif "university" in message:
        return f"You completed your BS Computer Science at {education['university']}."

    elif ("degree" in message and "master" not in message) or "what did i study" in message:
        return f"You completed a {education['degree']}."

    elif "graduat" in message:
        return f"You graduated in {education['graduation']}."

    elif "final year project" in message or "fyp" in message:
        return f"Your final-year project was {project['title']}: {project['description']}."

    elif "master" in message or "future study" in message:
        return f"Your future study goal is a {profile['future_study_goal']}."

    elif "my name" in message or "who am i" in message:
        return f"You're {profile['name']}!"

    elif {"hello", "hi", "hey"} & set(message.replace(",", " ").replace("!", " ").split()):
        return f"Hey {profile['name']}! Good to see you!"

    elif "how are you" in message:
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
                        if sentence.strip():
                            text_queue.put(prepare(sentence.strip()))

                    stream_state["buffer"] = parts[-1]

            reply = ask_openai(
                original_message,
                history,
                on_text=receive_text,
                notes=memory["notes"]
            )

            if stream_state["buffer"].strip():
                text_queue.put(prepare(stream_state["buffer"].strip()))
                stream_state["buffer"] = ""

            return reply

        except Exception as error:
            print(f"[Anna's AI error: {type(error).__name__}]")
            return "I'm having trouble reaching my AI brain right now. Please try again."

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
        user_message = input("Marwan: ")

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
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": response})
        history = history[-12:]
        save_memory(memory)
        if not stream_state["streamed"]:
            print(f"Anna: {response}\n")
        else:
            print()
        if not stream_state["streamed"]:
            speak(response)

if __name__ == "__main__":
    main()
