from app.voice import speak
import json
from datetime import datetime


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


def anna_reply(message, memory, profile):
    message = message.lower().strip()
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

    elif "thank" in message:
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

    elif "time" in message:
        return datetime.now().strftime("It's %I:%M %p.")

    elif "date" in message or "today" in message:
        return datetime.now().strftime("Today is %A, %d %B %Y.")

    elif message in ["bye", "goodbye"]:
        return "Goodbye! I'll be here whenever you need me."

    else:
        return "I'm still learning, but tell me more! I want to understand."


def main():
    profile = load_profile()
    memory = load_memory()

    print("\n================================")
    print("       ANNA AI ASSISTANT")
    print("================================")
    print(f"Anna: Hello {profile['name']}! I'm happy to see you.")
    print("Anna: I've loaded your personal profile.")
    print("Anna: Let's talk! Type 'exit' to close me.\n")
    speak("Hello Marwan! I am Anna. It is lovely to see you!")

    while True:
        user_message = input("Marwan: ")

        if user_message.lower().strip() == "exit":
            print("Anna: Goodbye! Talk to you soon.")
            speak("Goodbye! Talk to you soon.")
            break

        if not user_message.strip():
            print("Anna: You haven't said anything yet!")
            continue

        response = anna_reply(user_message, memory, profile)
        save_memory(memory)
        print(f"Anna: {response}\n")
        speak(response)


if __name__ == "__main__":
    main()
