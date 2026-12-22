from app.api.schemas import (
    ChatRequest,
    ChatResponse,
    ChatMessage,
    ChatSummary,
    ChatDetail,
    DeleteResponse,
    LoginRequest,
    LoginResponse,
    ErrorResponse,
)

request = ChatRequest(text="Hello Anna")
assert request.text == "Hello Anna"
assert request.chat_id == ""

request = ChatRequest(text="Continue", chat_id="chat-123")
assert request.chat_id == "chat-123"

response = ChatResponse(
    chat_id="chat-123",
    reply="Hello!",
    speech=["Hello!"],
)
assert response.reply == "Hello!"
assert response.speech == ["Hello!"]

message = ChatMessage(role="assistant", content="Welcome.")
assert message.role == "assistant"

summary = ChatSummary(id="chat-123", title="First chat")
assert summary.title == "First chat"

detail = ChatDetail(
    title="First chat",
    messages=[message],
    updated=123.0,
)
assert detail.messages[0].content == "Welcome."

assert DeleteResponse(ok=True).ok is True
assert LoginRequest(password="example").password == "example"
assert LoginResponse(ok=True).ok is True
assert ErrorResponse(detail="Not found").detail == "Not found"

print("API schema tests passed")
