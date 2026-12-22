import time

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.api.schemas import (
    ChatDetail,
    ChatRequest,
    ChatResponse,
    ChatSummary,
    DeleteResponse,
    LoginRequest,
    LoginResponse,
)
from app.auth import (
    SESSION_SECONDS,
    check_password,
    make_token,
    password_is_set,
)

router = APIRouter(prefix="/api/v1")


def get_server():
    from app import server
    return server


@router.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest):
    server = get_server()
    now = time.time()

    if not password_is_set():
        raise HTTPException(503, "No password is configured")

    if now < server.failed["until"]:
        raise HTTPException(429, "Too many tries")

    if not check_password(body.password):
        server.failed["count"] += 1

        if server.failed["count"] >= 5:
            server.failed["count"] = 0
            server.failed["until"] = now + 300

        raise HTTPException(401, "Wrong password")

    server.failed["count"] = 0

    response = JSONResponse({"ok": True})
    response.set_cookie(
        server.SESSION_COOKIE,
        make_token(),
        max_age=SESSION_SECONDS,
        httponly=True,
        samesite="strict",
    )
    return response


@router.post("/auth/logout", response_model=LoginResponse)
def logout():
    server = get_server()
    response = JSONResponse({"ok": True})
    response.delete_cookie(server.SESSION_COOKIE)
    return response


@router.post("/chat", response_model=ChatResponse)
def chat(message: ChatRequest):
    server = get_server()
    request = server.Message(
        text=message.text,
        chat_id=message.chat_id,
    )
    return server.chat(request)


@router.post("/voice/speak")
def speak(message: ChatRequest):
    server = get_server()
    request = server.Message(text=message.text)
    return server.speak_audio(request)


@router.get("/chats", response_model=list[ChatSummary])
def list_chats():
    server = get_server()

    with server.lock:
        chats = server.load_chats()

    newest = sorted(
        chats,
        key=lambda key: chats[key]["updated"],
        reverse=True,
    )

    return [
        {"id": key, "title": chats[key]["title"]}
        for key in newest
    ]


@router.get("/chats/{chat_id}", response_model=ChatDetail)
def get_chat(chat_id: str):
    server = get_server()

    with server.lock:
        chats = server.load_chats()

    if chat_id not in chats:
        raise HTTPException(404, "Chat not found")

    return chats[chat_id]


@router.delete("/chats/{chat_id}", response_model=DeleteResponse)
def delete_chat(chat_id: str):
    server = get_server()

    with server.lock:
        chats = server.load_chats()
        chats.pop(chat_id, None)
        server.save_chats(chats)

    return {"ok": True}
