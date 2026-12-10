from abc import ABC, abstractmethod


class AIProvider(ABC):
    """Rules that every AI provider must follow."""

    @abstractmethod
    def generate(self, system_prompt, messages, on_text=None):
        """Send the conversation to the AI and return the full reply."""
