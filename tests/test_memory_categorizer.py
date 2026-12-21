from app.memory.categorizer import categorize_memory


cases = {
    "I prefer Python over JavaScript": "preferences",
    "My favourite food is biryani": "preferences",
    "I am building Anna": "projects",
    "I am developing a personal AI assistant": "projects",
    "I am learning Cloud Engineering": "education",
    "I am studying Python": "education",
    "I want to become a cloud engineer": "career",
    "My career goal is software engineering": "career",
    "I live in Pakistan": "personal",
    "My birthday is in December": "personal",
    "The sky is blue": "general",
}

for content, expected in cases.items():
    actual = categorize_memory(content)
    assert actual == expected, (
        f"{content!r}: expected {expected!r}, got {actual!r}"
    )

assert categorize_memory("") == "general"
assert categorize_memory(None) == "general"

print("Memory categorization tests passed")
