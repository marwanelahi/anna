# Anna – Personal AI Assistant

Anna is a personal AI assistant built with Python, designed to provide natural AI conversations with a friendly female voice.

## Current Features

- AI-powered conversations using OpenAI GPT-4.1-mini
- Streaming text responses
- Text-to-speech using Microsoft Edge TTS
- Female voice (en-US-AvaNeural)
- Background voice generation and sequential playback
- Personal memory and profile support
- Conversation history
- Environment-based API key configuration

## Technology Stack

- Python 3.14
- OpenAI API
- Edge TTS
- FFmpeg / FFplay
- python-dotenv
- Ubuntu on WSL2

## Project Structure

    anna/
    ├── app/
    │   ├── brain.py
    │   └── voice.py
    ├── data/             # Private personal data (not tracked)
    ├── experiments/      # Development and testing scripts
    ├── logs/             # Local backups (not tracked)
    ├── main.py
    ├── requirements.txt
    ├── .env.example
    └── README.md

## Setup

Create and activate a virtual environment:

    python3 -m venv .venv
    source .venv/bin/activate

Install dependencies:

    python -m pip install -r requirements.txt

Configure your API key in a local `.env` file:

    OPENAI_API_KEY=your_api_key_here

Never upload your actual `.env` file or share your API keys.

## Run Anna

    python main.py

## Security and Privacy

- API credentials are stored locally in `.env`.
- Personal profile and memory files are excluded from Git.
- Virtual environments, generated audio, caches and local backups are excluded from Git.

## Future Goals

- Improved real-time voice conversations
- Long-term personalized memory
- Gmail integration
- PC application control
- Calendar integration
- Automatic startup
- Mobile access

## Project Status

Anna is an actively developed personal AI assistant. Features and architecture will continue to evolve.
