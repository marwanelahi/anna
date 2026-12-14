import re
import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from app.settings import settings
from app.voice_background import prepare, split_sentences
from main import anna_reply, is_memory_command, load_memory, load_profile, save_memory, speech_for

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

history = []
lock = threading.Lock()

PAGE = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anna</title>
<style>
* { box-sizing: border-box; }
body { margin: 0; height: 100dvh; display: flex; justify-content: center; color: white;
  font-family: "Segoe UI", sans-serif;
  background: linear-gradient(135deg, #0f0524, #2a0a5e, #06324f, #3b0764);
  background-size: 300% 300%; animation: flow 14s ease infinite alternate; }
@keyframes flow { to { background-position: 100% 100%; } }
main { width: 100%; max-width: 720px; display: flex; flex-direction: column; padding: 16px; }
header { display: flex; align-items: center; gap: 14px; }
.orb { width: 58px; height: 58px; border-radius: 50%; display: grid; place-items: center;
  font-size: 26px; font-weight: bold;
  background: linear-gradient(135deg, #ff4fd8, #7c3aed, #22d3ee);
  animation: glow 2s ease-in-out infinite alternate; }
@keyframes glow { from { box-shadow: 0 0 8px #ff4fd8; } to { box-shadow: 0 0 30px #22d3ee; } }
h1 { margin: 0; font-size: 26px; letter-spacing: 2px; }
#status { color: #67e8f9; font-size: 14px; }
#chat { flex: 1; overflow-y: auto; padding: 18px 4px; display: flex; flex-direction: column; gap: 10px; }
.msg { max-width: 82%; padding: 12px 16px; border-radius: 20px; white-space: pre-wrap;
  line-height: 1.5; animation: pop .25s ease; }
@keyframes pop { from { opacity: 0; transform: translateY(10px); } }
.me { align-self: flex-end; border-bottom-right-radius: 4px;
  background: linear-gradient(135deg, #db2777, #7c3aed); }
.anna { align-self: flex-start; border-bottom-left-radius: 4px;
  background: rgba(255,255,255,.12); border: 1px solid rgba(103,232,249,.4); }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }
button { border: 0; border-radius: 30px; color: white; cursor: pointer; font-size: 15px; }
.chips button { padding: 8px 14px; background: rgba(255,255,255,.12); }
form { display: flex; gap: 8px; }
input { flex: 1; min-width: 0; padding: 14px 18px; border-radius: 30px; font-size: 16px;
  color: white; background: rgba(0,0,0,.35); border: 2px solid #7c3aed; outline: none; }
input:focus { border-color: #22d3ee; box-shadow: 0 0 14px #22d3ee; }
#send { padding: 0 24px; font-weight: bold; background: linear-gradient(135deg, #ff4fd8, #22d3ee); }
body { font-size: 17px; }
main { max-width: 980px; padding: 14px 20px 40px; }
#chat { min-height: 0; padding: 18px 10px; }
.msg { flex-shrink: 0; max-width: 80%; box-shadow: 0 6px 20px rgba(0,0,0,.25); }
#chat::-webkit-scrollbar { width: 6px; }
#chat::-webkit-scrollbar-thumb { background: #7c3aed; border-radius: 6px; }
header button { margin-left: auto; padding: 9px 16px; background: rgba(255,255,255,.14); }
.orb.talking { animation: talk .5s ease-in-out infinite alternate; }
@keyframes talk { to { transform: scale(1.12); box-shadow: 0 0 36px #ff4fd8; } }
body::before, body::after { content: ""; position: fixed; width: 420px; height: 420px;
  border-radius: 50%; filter: blur(90px); opacity: .55; animation: float 9s ease-in-out infinite alternate; }
body::before { background: #ff2fb9; top: -120px; left: -100px; }
body::after { background: #00d4ff; bottom: -140px; right: -100px; animation-delay: -4s; }
@keyframes float { to { transform: translate(90px, 60px) scale(1.2); } }
main { position: relative; z-index: 1; margin: 14px; padding: 18px 24px 24px; border-radius: 30px;
  background: rgba(10,5,35,.45); border: 1px solid rgba(255,255,255,.18);
  backdrop-filter: blur(24px); box-shadow: 0 0 50px rgba(124,58,237,.55); }
header { padding-bottom: 14px; border-bottom: 1px solid rgba(255,255,255,.14); }
h1 { font-size: 32px; letter-spacing: 6px; color: transparent;
  background: linear-gradient(90deg, #ff7ad9, #c4b5fd, #67e8f9); -webkit-background-clip: text; background-clip: text; }
.anna { background: linear-gradient(135deg, rgba(124,58,237,.35), rgba(6,182,212,.2)); }
form { padding-top: 14px; }
input { padding: 17px 24px; background: rgba(0,0,0,.4); }
#send { font-size: 17px; box-shadow: 0 0 18px rgba(255,79,216,.55); transition: transform .15s; }
#send:hover { transform: scale(1.07); }
</style>
<main>
  <header>
    <div class="orb">A</div>
    <div><h1>ANNA</h1><div id="status">Ready for you ✨</div></div>
  </header>
  <div id="chat"></div>
  <form id="form">
    <input id="text" autocomplete="off" placeholder="Talk to Anna...">
    <button id="send">Send 🚀</button>
  </form>
</main>
<script>
const chat = document.getElementById("chat");
const box = document.getElementById("text");
const status = document.getElementById("status");
function show(text, who) {
  const p = document.createElement("div");
  p.className = "msg " + who;
  p.textContent = text;
  chat.appendChild(p);
  chat.scrollTop = chat.scrollHeight;
  return p;
}
let voiceOn = true, turn = 0, current = null;
const orb = document.querySelector(".orb");
const voiceButton = document.createElement("button");
voiceButton.type = "button";
voiceButton.textContent = "🔊 Voice on";
document.querySelector("header").appendChild(voiceButton);
voiceButton.onclick = () => {
  voiceOn = !voiceOn;
  voiceButton.textContent = voiceOn ? "🔊 Voice on" : "🔇 Voice off";
  if (!voiceOn) { turn++; stopVoice(); status.textContent = "Ready for you ✨"; }
};
function stopVoice() {
  if (current) current.pause();
  orb.classList.remove("talking");
}
function post(url, text) {
  return fetch(url, {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({text})});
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
async function speak(sentences, myTurn) {
  const clips = sentences.map((s) =>
    post("/speak", s).then((r) => r.ok ? r.blob() : null).catch(() => null));
  for (const clip of clips) {
    const blob = await clip;
    if (myTurn !== turn) return;
    if (!blob) continue;
    const url = URL.createObjectURL(blob);
    current = new Audio(url);
    status.textContent = "Speaking... 🎙️";
    orb.classList.add("talking");
    await new Promise((done) => {
      current.onended = current.onpause = current.onerror = done;
      current.play().catch(done);
    });
    URL.revokeObjectURL(url);
  }
}
async function send(text) {
  const myTurn = ++turn;
  stopVoice();
  show(text, "me");
  const reply = show("● ● ●", "anna");
  status.textContent = "Thinking... 💭";
  try {
    const response = await post("/chat", text);
    if (!response.ok) throw new Error();
    const data = await response.json();
    render(reply, data.reply);
    reply.scrollIntoView({behavior: "smooth", block: "nearest"});
    if (voiceOn && myTurn === turn) await speak(data.speech || [], myTurn);
  } catch {
    reply.textContent = "Could not reach Anna. Is the server running?";
  }
  if (myTurn === turn) {
    orb.classList.remove("talking");
    status.textContent = "Ready for you ✨";
  }
}
document.getElementById("form").onsubmit = (event) => {
  event.preventDefault();
  const text = box.value.trim();
  if (!text) return;
  box.value = "";
  send(text);
};
document.querySelectorAll(".chips button").forEach((b) => b.onclick = () => send(b.textContent));
show("Hey Marwan! I'm here. What are we building today? 💜", "anna");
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

    spoken = speech_for(text, reply, memory) or ""
    return {"reply": reply, "speech": split_sentences(re.sub(r"[*#`]", "", spoken))}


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
