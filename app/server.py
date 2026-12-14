import threading

from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.settings import settings
from main import anna_reply, is_memory_command, load_memory, load_profile, save_memory

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

history = []
lock = threading.Lock()

PAGE = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anna</title>
<body style="font-family:sans-serif;max-width:600px;margin:auto;padding:16px">
<h2>Anna</h2>
<div id="chat" style="white-space:pre-wrap"></div>
<form id="form">
<input id="text" autocomplete="off" style="width:75%;padding:10px">
<button style="padding:10px">Send</button>
</form>
<script>
const chat = document.getElementById("chat");
const box = document.getElementById("text");
function show(line) {
  const p = document.createElement("p");
  p.textContent = line;
  chat.appendChild(p);
  p.scrollIntoView();
}
document.getElementById("form").onsubmit = async (event) => {
  event.preventDefault();
  const text = box.value.trim();
  if (!text) return;
  box.value = "";
  show("Marwan: " + text);
  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text})
    });
    if (!response.ok) throw new Error();
    show("Anna: " + (await response.json()).reply);
  } catch {
    show("Could not reach Anna. Is the server running?");
  }
};
</script>
"""


class Message(BaseModel):
    text: str


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE


@app.post("/chat")
def chat(message: Message):
    text = message.text.strip()
    if not text:
        return {"reply": "You haven't said anything yet!"}

    with lock:
        memory = load_memory()
        state = {"streamed": False, "buffer": ""}
        reply = anna_reply(text, memory, load_profile(), history, None, state)
        if not is_memory_command(text):
            history.append({"role": "user", "content": text})
            history.append({"role": "assistant", "content": reply})
        del history[:-settings["history_messages"]]
        save_memory(memory)

    return {"reply": reply}
