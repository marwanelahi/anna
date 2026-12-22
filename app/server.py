import json
import re
import subprocess
import threading
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.auth import SESSION_SECONDS, check_password, make_token, password_is_set, valid_token
from app.api.v1.router import router as api_v1_router
from app.settings import settings
from app.voice_background import prepare, split_sentences
from main import (anna_reply, is_memory_command, load_memory, load_profile,
                  save_memory, speech_for)

CHATS = Path(__file__).resolve().parent.parent / "data" / "chats.json"
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")
def tailscale_hosts():
    try:
        result = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=5)
        return result.stdout.split()
    except Exception:
        return []


app.add_middleware(TrustedHostMiddleware,
                   allowed_hosts=["localhost", "127.0.0.1"] + tailscale_hosts())
lock = threading.Lock()

SESSION_COOKIE = "anna_session"
failed = {"count": 0, "until": 0.0}

LOGIN_PAGE = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anna - Login</title>
<style>
* { box-sizing: border-box; }
body { margin: 0; min-height: 100dvh; display: grid; place-items: center; color: white;
  font: 17px "Segoe UI", sans-serif;
  background: linear-gradient(135deg, #0f0524, #2a0a5e, #06324f, #3b0764); }
form { width: min(380px, 92vw); padding: 30px; border-radius: 28px; text-align: center;
  background: rgba(10,5,35,.55); border: 1px solid rgba(255,255,255,.18);
  box-shadow: 0 0 50px rgba(124,58,237,.55); }
.orb { width: 70px; height: 70px; margin: 0 auto 10px; border-radius: 50%; display: grid; place-items: center;
  font-size: 30px; font-weight: bold; background: linear-gradient(135deg, #ff4fd8, #7c3aed, #22d3ee);
  box-shadow: 0 0 26px #22d3ee; }
h1 { margin: 6px 0 18px; letter-spacing: 6px; }
input, button { width: 100%; padding: 15px 20px; border-radius: 30px; font-size: 16px; color: white; }
input { background: rgba(0,0,0,.4); border: 2px solid #7c3aed; outline: none; }
input:focus { border-color: #22d3ee; }
button { margin-top: 12px; border: 0; cursor: pointer; font-weight: bold;
  background: linear-gradient(135deg, #ff4fd8, #22d3ee); }
#msg { min-height: 24px; margin-top: 12px; color: #fda4af; }
</style>
<form id="form">
  <div class="orb">A</div>
  <h1>ANNA</h1>
  <input id="pw" type="password" placeholder="Password" autocomplete="current-password" autofocus>
  <button>Unlock 🔓</button>
  <div id="msg"></div>
</form>
<script>
const pw = document.getElementById("pw");
const msg = document.getElementById("msg");
document.getElementById("form").onsubmit = async (event) => {
  event.preventDefault();
  msg.textContent = "";
  try {
    const response = await fetch("/login", {method: "POST",
      headers: {"Content-Type": "application/json"}, body: JSON.stringify({password: pw.value})});
    if (response.ok) { location.href = "/"; return; }
    msg.textContent = response.status === 429 ? "Too many tries. Please wait 5 minutes." : "Wrong password.";
  } catch {
    msg.textContent = "Could not reach Anna.";
  }
  pw.value = "";
};
</script>
"""


class Login(BaseModel):
    password: str


@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    if path in ("/login", "/logout", "/api/v1/auth/login") or valid_token(request.cookies.get(SESSION_COOKIE, "")):
        return await call_next(request)
    if path == "/":
        return RedirectResponse("/login")
    return JSONResponse({"detail": "Login required"}, status_code=401)


@app.get("/login", response_class=HTMLResponse)
def login_page():
    if not password_is_set():
        return HTMLResponse("No password is set yet. In Ubuntu, run: python set_password.py", status_code=503)
    return FileResponse(FRONTEND / "login.html")


@app.post("/login")
def login(body: Login):
    now = time.time()
    if now < failed["until"]:
        raise HTTPException(429, "Too many tries")
    if check_password(body.password):
        failed["count"] = 0
        response = JSONResponse({"ok": True})
        response.set_cookie(SESSION_COOKIE, make_token(), max_age=SESSION_SECONDS,
                            httponly=True, samesite="strict")
        return response
    failed["count"] += 1
    if failed["count"] >= 5:
        failed["count"] = 0
        failed["until"] = now + 300
    raise HTTPException(401, "Wrong password")


@app.post("/logout")
def logout():
    response = JSONResponse({"ok": True})
    response.delete_cookie(SESSION_COOKIE)
    return response


PAGE = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anna</title>
<style>
* { box-sizing: border-box; }
body { margin: 0; height: 100dvh; display: flex; color: white; font: 17px "Segoe UI", sans-serif;
  background: linear-gradient(135deg, #0f0524, #2a0a5e, #06324f, #3b0764);
  background-size: 300% 300%; animation: flow 14s ease infinite alternate; }
@keyframes flow { to { background-position: 100% 100%; } }
body::before, body::after { content: ""; position: fixed; width: 420px; height: 420px; border-radius: 50%;
  filter: blur(90px); opacity: .55; animation: float 9s ease-in-out infinite alternate; }
body::before { background: #ff2fb9; top: -120px; left: -100px; }
body::after { background: #00d4ff; bottom: -140px; right: -100px; animation-delay: -4s; }
@keyframes float { to { transform: translate(90px, 60px) scale(1.2); } }
aside, main { position: relative; z-index: 1; margin: 14px; border-radius: 28px; display: flex;
  flex-direction: column; background: rgba(10,5,35,.5); border: 1px solid rgba(255,255,255,.18);
  backdrop-filter: blur(24px); box-shadow: 0 0 40px rgba(124,58,237,.5); }
aside { width: 250px; flex-shrink: 0; margin-right: 0; padding: 16px; gap: 10px; }
aside.closed { display: none; }
main { flex: 1; min-width: 0; padding: 16px 22px 22px; }
button { border: 0; border-radius: 30px; color: white; cursor: pointer; font: inherit; font-size: 15px;
  padding: 10px 14px; background: rgba(255,255,255,.12); }
button:hover { background: rgba(255,255,255,.24); }
#new, #send { font-weight: bold; background: linear-gradient(135deg, #ff4fd8, #22d3ee); }
.label { color: #67e8f9; font-size: 13px; }
#list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
.row { display: flex; gap: 4px; flex-shrink: 0; }
.row .open { flex: 1; min-width: 0; text-align: left; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.row.active .open { background: linear-gradient(135deg, #db2777, #7c3aed); }
header { display: flex; align-items: center; gap: 14px; padding-bottom: 14px;
  border-bottom: 1px solid rgba(255,255,255,.14); }
.orb { width: 56px; height: 56px; flex-shrink: 0; border-radius: 50%; display: grid; place-items: center;
  font-size: 25px; font-weight: bold; background: linear-gradient(135deg, #ff4fd8, #7c3aed, #22d3ee);
  animation: glow 2s ease-in-out infinite alternate; }
@keyframes glow { from { box-shadow: 0 0 8px #ff4fd8; } to { box-shadow: 0 0 28px #22d3ee; } }
.orb.talking { animation: talk .5s ease-in-out infinite alternate; }
@keyframes talk { to { transform: scale(1.12); box-shadow: 0 0 36px #ff4fd8; } }
h1 { margin: 0; font-size: 30px; letter-spacing: 6px; color: transparent;
  background: linear-gradient(90deg, #ff7ad9, #c4b5fd, #67e8f9); -webkit-background-clip: text; background-clip: text; }
#status { color: #67e8f9; font-size: 14px; }
#voice { margin-left: auto; }
#chat { flex: 1; min-height: 0; overflow-y: auto; padding: 18px 8px; display: flex; flex-direction: column; gap: 12px; }
.msg { flex-shrink: 0; max-width: 80%; padding: 13px 18px; border-radius: 22px; white-space: pre-wrap;
  line-height: 1.55; box-shadow: 0 6px 20px rgba(0,0,0,.25); animation: pop .25s ease; }
@keyframes pop { from { opacity: 0; transform: translateY(10px); } }
.me { align-self: flex-end; border-bottom-right-radius: 4px; background: linear-gradient(135deg, #db2777, #7c3aed); }
.anna { align-self: flex-start; border-bottom-left-radius: 4px; border: 1px solid rgba(103,232,249,.4);
  background: linear-gradient(135deg, rgba(124,58,237,.35), rgba(6,182,212,.2)); }
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-thumb { background: #7c3aed; border-radius: 6px; }
form { display: flex; gap: 10px; }
input { flex: 1; min-width: 0; padding: 16px 22px; border-radius: 30px; font-size: 16px; color: white;
  background: rgba(0,0,0,.4); border: 2px solid #7c3aed; outline: none; }
input:focus { border-color: #22d3ee; box-shadow: 0 0 14px #22d3ee; }
#backdrop { display: none; }
#closeMenu { display: none; }
@media (max-width: 800px) {
  #closeMenu { display: block; }
  #backdrop.visible {
    display: block; position: fixed; inset: 0; z-index: 4;
    background: rgba(0,0,0,.55);
  }
  aside { position: fixed; top: 0; bottom: 0; left: 0; z-index: 5; background: #1b0b45; }
  main { margin: 6px; padding: 12px; }
  h1 { font-size: 22px; }
}
</style>
<div id="backdrop"></div>
<aside id="menu">
  <button id="closeMenu">✕ Close menu</button>
  <button id="new">＋ New chat</button>
  <div class="label">History</div>
  <div id="list"></div>
  <button id="notes">🧠 My notes</button>
  <button id="help">❓ Help</button>
  <button id="logout">🔒 Log out</button>
</aside>
<main>
  <header>
    <button id="toggle">☰</button>
    <div class="orb">A</div>
    <div><h1>ANNA</h1><div id="status">Ready for you ✨</div></div>
    <button id="voice">🔊 Voice on</button>
  </header>
  <div id="chat"></div>
  <form id="form">
    <input id="text" autocomplete="off" placeholder="Talk to Anna...">
    <button id="send">Send 🚀</button>
  </form>
</main>
<script>
const $ = (id) => document.getElementById(id);
const chat = $("chat"), box = $("text"), statusLine = $("status"), menu = $("menu"), backdrop = $("backdrop");
const orb = document.querySelector(".orb");
let chatId = "", view = 0, turn = 0, busy = false, voiceOn = true, current = null;

function openMenu() {
  menu.classList.remove("closed");
  backdrop.classList.add("visible");
}
function closeMenu() {
  menu.classList.add("closed");
  backdrop.classList.remove("visible");
}
function closeMobileMenu() {
  if (window.innerWidth <= 800) closeMenu();
}

function quiet() {
  turn++;
  if (current) current.pause();
  orb.classList.remove("talking");
  statusLine.textContent = "Ready for you ✨";
}
function show(text, who) {
  const bubble = document.createElement("div");
  bubble.className = "msg " + who;
  bubble.textContent = text;
  chat.appendChild(bubble);
  chat.scrollTop = chat.scrollHeight;
  return bubble;
}
function render(element, text) {
  element.textContent = "";
  text.split(/(\*\*.+?\*\*|\*[^* ](?:[^*]*[^* ])?\*)/).forEach((part, i) => {
    if (i % 2 === 0) { element.append(part); return; }
    const size = part.startsWith("**") ? 2 : 1;
    const node = document.createElement(size === 2 ? "b" : "i");
    node.textContent = part.slice(size, -size);
    element.appendChild(node);
  });
}
function post(url, body) {
  return fetch(url, {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(body)});
}
async function speak(sentences, myTurn) {
  const clips = sentences.map((text) =>
    post("/speak", {text}).then((r) => r.ok ? r.blob() : null).catch(() => null));
  for (const clip of clips) {
    const blob = await clip;
    if (myTurn !== turn) return;
    if (!blob) continue;
    const url = URL.createObjectURL(blob);
    current = new Audio(url);
    statusLine.textContent = "Speaking... 🎙️";
    orb.classList.add("talking");
    await new Promise((done) => {
      current.onended = current.onpause = current.onerror = done;
      current.play().catch(done);
    });
    URL.revokeObjectURL(url);
  }
}
async function send(text) {
  if (busy) return false;
  busy = true;
  quiet();
  const myTurn = turn, myView = view;
  show(text, "me");
  const reply = show("● ● ●", "anna");
  statusLine.textContent = "Thinking... 💭";
  let speech = [];
  try {
    const response = await post("/chat", {text, chat_id: chatId});
    if (!response.ok) throw new Error();
    const data = await response.json();
    render(reply, data.reply);
    reply.scrollIntoView({behavior: "smooth", block: "nearest"});
    if (myView === view) { chatId = data.chat_id; speech = data.speech; }
    loadList();
  } catch {
    reply.textContent = "Could not reach Anna. Is the server running?";
  }
  busy = false;
  if (voiceOn && myTurn === turn) await speak(speech, myTurn);
  if (myTurn === turn) {
    orb.classList.remove("talking");
    statusLine.textContent = "Ready for you ✨";
  }
}
function newChat() {
  if (busy) return;
  quiet();
  view++;
  chatId = "";
  chat.textContent = "";
  show("Hey Marwan! I'm here. What are we building today? 💜", "anna");
  loadList();
}
async function openChat(id) {
  if (busy) return;
  quiet();
  const myView = ++view;
  const response = await fetch("/chats/" + id);
  if (!response.ok || myView !== view) return;
  chatId = id;
  chat.textContent = "";
  for (const m of (await response.json()).messages) {
    if (m.role === "user") show(m.content, "me");
    else render(show("", "anna"), m.content);
  }
  chat.scrollTop = chat.scrollHeight;
  closeMobileMenu();
  loadList();
}
async function deleteChat(id) {
  if (busy || !confirm("Delete this chat?")) return;
  await fetch("/chats/" + id, {method: "DELETE"});
  if (id === chatId) newChat(); else loadList();
}
async function loadList() {
  const chats = await (await fetch("/chats")).json();
  $("list").textContent = "";
  for (const item of chats) {
    const row = document.createElement("div");
    row.className = item.id === chatId ? "row active" : "row";
    const open = document.createElement("button");
    open.className = "open";
    open.textContent = item.title;
    open.onclick = () => openChat(item.id);
    const remove = document.createElement("button");
    remove.textContent = "✕";
    remove.onclick = () => deleteChat(item.id);
    row.append(open, remove);
    $("list").appendChild(row);
  }
}
$("form").onsubmit = (event) => {
  event.preventDefault();
  const text = box.value.trim();
  if (!text || busy) return;
  box.value = "";
  send(text);
};
$("new").onclick = () => { newChat(); closeMobileMenu(); };
$("notes").onclick = () => { send("what do you remember"); closeMobileMenu(); };
$("help").onclick = () => { send("help"); closeMobileMenu(); };
$("closeMenu").onclick = closeMenu;
backdrop.onclick = closeMenu;
$("logout").onclick = async () => { await fetch("/logout", {method: "POST"}); location.href = "/login"; };
$("toggle").onclick = () => {
  if (menu.classList.contains("closed")) openMenu();
  else closeMenu();
};
$("voice").onclick = () => {
  voiceOn = !voiceOn;
  $("voice").textContent = voiceOn ? "🔊 Voice on" : "🔇 Voice off";
  if (!voiceOn) quiet();
};
if (window.innerWidth <= 800) menu.classList.add("closed");
newChat();
</script>
"""


class Message(BaseModel):
    text: str
    chat_id: str = ""


def load_chats():
    try:
        return json.loads(CHATS.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def save_chats(chats):
    temporary = CHATS.with_suffix(".tmp")
    temporary.write_text(json.dumps(chats, indent=2), encoding="utf-8")
    temporary.replace(CHATS)


@app.get("/", response_class=HTMLResponse)
def home():
    return FileResponse(FRONTEND / "index.html")


@app.get("/chats")
def list_chats():
    with lock:
        chats = load_chats()
    newest = sorted(chats, key=lambda key: chats[key]["updated"], reverse=True)
    return [{"id": key, "title": chats[key]["title"]} for key in newest]


@app.get("/chats/{chat_id}")
def get_chat(chat_id: str):
    with lock:
        chats = load_chats()
    if chat_id not in chats:
        raise HTTPException(404, "Chat not found")
    return chats[chat_id]


@app.delete("/chats/{chat_id}")
def delete_chat(chat_id: str):
    with lock:
        chats = load_chats()
        chats.pop(chat_id, None)
        save_chats(chats)
    return {"ok": True}


@app.post("/chat")
def chat(message: Message):
    text = message.text.strip()
    if not text:
        raise HTTPException(400, "Empty message")

    with lock:
        chats = load_chats()
        chat_id = message.chat_id if message.chat_id in chats else ""
        past = chats[chat_id]["messages"] if chat_id else []
        limit = settings["history_messages"]
        history = past[-limit:] if limit else []

        memory = load_memory()
        state = {"streamed": False, "buffer": ""}
        reply = anna_reply(text, memory, load_profile(), history, None, state)
        save_memory(memory)

        # memory commands (including private notes) are never saved in history
        if not is_memory_command(text):
            chat_id = chat_id or uuid.uuid4().hex
            item = chats.setdefault(chat_id, {"title": text[:40], "messages": []})
            item["messages"] += [{"role": "user", "content": text},
                                 {"role": "assistant", "content": reply}]
            item["updated"] = time.time()
            save_chats(chats)

    spoken = speech_for(text, reply, memory) or ""
    return {"chat_id": chat_id, "reply": reply,
            "speech": split_sentences(re.sub(r"[*#`]", "", spoken))}


@app.post("/speak")
def speak_audio(message: Message):
    task = prepare(message.text)
    if task is None:
        raise HTTPException(400, "Nothing to say")
    try:
        path = task.result()
    except Exception:
        raise HTTPException(502, "Voice unavailable")
    return FileResponse(path, media_type="audio/mpeg")


app.include_router(api_v1_router)
