from app.providers.openai_provider import OpenAIProvider


def create_provider(provider_name, model, max_reply_tokens):
    """Create an AI provider based on the configured provider name."""

    if provider_name == "openai":
        return OpenAIProvider(
            model=model,
            max_reply_tokens=max_reply_tokens,
        )

    raise ValueError(f"Unsupported AI provider: {provider_name}")
