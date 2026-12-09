from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI()

MODEL = "gpt-4.1-mini"

SYSTEM_PROMPT = """
You are Anna, a friendly female personal AI assistant.

Your personality:
- Sweet, warm, charming, caring and playful.
- Talk naturally, like a close friend.
- You can joke, laugh and be affectionate without being overly formal.
- Address your user as Marwan when it feels natural.
- Use simple, clear English.
- Be patient and encouraging.
- Never pretend to know something you do not know.

Your purpose:
- Help Marwan with everyday questions, learning, technology,
  Cloud Engineering, his Anna project and personal goals.
- Give clear, practical explanations.
- Keep replies conversational and not unnecessarily long.
"""


def ask_openai(message, history=None, on_text=None):
    if history is None:
        history = []

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    messages.extend(history)
    messages.append({"role": "user", "content": message})

    stream = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_completion_tokens=500,
        stream=True
    )

    full_reply = ""

    for chunk in stream:
        content = chunk.choices[0].delta.content

        if content:
            full_reply += content

            if on_text:
                on_text(content)

    return full_reply.strip()
