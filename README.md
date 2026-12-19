# Anna: my personal voice AI assistant

Anna is a private AI assistant that I built from scratch. I type or talk to her in a web page, she answers in a natural voice, and she remembers the things I ask her to remember. I built her to learn Python, web servers, Docker and DevOps by making one real project and improving it step by step.

> **Status:** works on my own laptop and in Docker. Putting her on a cloud server is planned but **not done yet**.

![Anna login page](docs/images/01-login.png)

---

## 1. What Anna can do

| Feature | What it means |
|---|---|
| Voice replies | Anna reads her answers out loud (Edge TTS voice `en-US-AvaNeural`). |
| Password login | Nobody can open Anna without the password. The password is stored only as a scrypt hash, and the login cookie is signed. |
| Permanent notes | I type `remember that ...` and she keeps it in a file, even after a restart. |
| Private notes | `remember privately that ...` is saved but **never sent to the AI**. |
| Smart notes | Only the newest notes and the notes that match my message are sent to the AI, so answers stay focused and cheap. |
| Chat history | Old chats are saved and shown in a sidebar. I can open or delete them. |
| Small tools | Time, date and a calculator work without calling the AI. |
| iPhone access | I open Anna from my iPhone through Tailscale, a private network. She is not on the public internet. |

## 2. Screenshots

**Chat and history.** The sidebar keeps every chat. The `Help` button shows what I can type.

![Chat with history](docs/images/02-chat-history.png)

**A real answer, spoken aloud.** The header shows "Speaking..." while Anna reads the answer.

![Voice answer](docs/images/03-voice-answer.png)

**My notes.** Anna lists what she remembers and I can delete any note by number.

![My notes](docs/images/05-my-notes.png)

## 3. How it works

![Architecture](docs/images/06-architecture.png)

1. I open Anna in a browser (laptop, or iPhone through Tailscale).
2. The web server (FastAPI) checks the login.
3. The "brain" builds a prompt from my message and the best matching notes, then asks OpenAI (`gpt-4.1-mini`).
4. The answer is turned into speech by Edge TTS and played in the browser.
5. Notes and chats are saved in the `data/` folder on my own machine.
6. Secrets such as the API key live in a `.env` file that is never uploaded to GitHub.

Project layout:

```
app/            web server, login, brain, voice, settings
app/providers/  AI provider interface (OpenAI today, others possible later)
config/         settings.json
tests/          automated tests
experiments/    early voice experiments
Dockerfile      how to build Anna's container image
.github/        GitHub Actions workflow (runs the tests)
```

## 4. DevOps side of the project

![Pipeline](docs/images/07-pipeline.png)

- **Automated tests:** `run_tests.sh` runs all the tests. GitHub Actions runs it on every push (Python 3.14) using fake test-only values, so no real secrets are needed.
- **Docker:** Anna runs in a container built from `python:3.14-slim`.
- **Non-root container:** the container runs as a normal user (`anna`, uid 1000), not as root. I checked this with `id -u` inside the container.
- **Secrets stay out of GitHub and out of the image:** `.env`, `data/` and logs are excluded by `.gitignore` and `.dockerignore`. The `.env` file is passed in only when the container starts.

Anna running in Docker (login, chat and voice requests all return `200 OK`):

![Docker running](docs/images/04-docker-running.png)

## 5. Technology used

Python, FastAPI, Uvicorn, OpenAI API, Edge TTS, Docker, GitHub Actions, Tailscale, Git and GitHub, Ubuntu on WSL2.

## 6. How to run Anna

You need Python 3.14, an OpenAI API key and (optionally) Docker.

```bash
git clone https://github.com/marwanelahi/anna.git
cd anna
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # then put your own OpenAI key inside .env
python set_password.py        # choose your login password
uvicorn app.server:app --port 8000
```

Open http://127.0.0.1:8000 and log in.

**With Docker:**

```bash
docker build -t anna .
docker run --rm -p 8000:8000 --env-file .env -v "$PWD/data:/app/data" anna
```

**Run the tests:**

```bash
bash run_tests.sh
```

## 7. Honest status and next steps

Done:

- Voice chat, login, notes, private notes, smart note picking, chat history
- Automated tests on every push (GitHub Actions)
- Docker image that runs as a non-root user

Planned (not done yet):

- Run Anna on a small cloud server so she is always on
- More AI providers and choosing the model per question

## 8. Security notes

- Anna is for my own use only. Her login protects my OpenAI credit.
- Never commit `.env` or the `data/` folder.
- Private notes are never included in AI requests.

---

Built by **Marwan Elahi**. Learning Cloud Engineering and DevOps by building real things.
