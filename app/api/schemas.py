from pydantic import BaseModel


class ChatRequest(BaseModel):
    text: str
    chat_id: str = ""


class ChatResponse(BaseModel):
    chat_id: str
    reply: str
    speech: list[str]


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatSummary(BaseModel):
    id: str
    title: str


class ChatDetail(BaseModel):
    title: str
    messages: list[ChatMessage]
    updated: float


class DeleteResponse(BaseModel):
    ok: bool


class LoginRequest(BaseModel):
    password: str


class LoginResponse(BaseModel):
    ok: bool


class ErrorResponse(BaseModel):
    detail: str
