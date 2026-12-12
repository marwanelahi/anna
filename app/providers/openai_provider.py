from dotenv import load_dotenv
from openai import OpenAI

from app.providers.base import AIProvider


class OpenAIProvider(AIProvider):
    """Talks to OpenAI."""

    def __init__(self, model="gpt-4.1-mini", max_reply_tokens=500):
        load_dotenv()
        self.client = OpenAI()
        self.model = model
        self.max_reply_tokens = max_reply_tokens

    def generate(self, system_prompt, messages, on_text=None):
        stream = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system_prompt}] + messages,
            max_completion_tokens=self.max_reply_tokens,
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
