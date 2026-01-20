# 🎙️ Sarvam AI Voice Bot

Simple local Sarvam AI voice assistant with a Streamlit UI.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Sarvam AI](https://img.shields.io/badge/Sarvam%20AI-Latest-orange.svg)](https://www.sarvam.ai/)

---

## ✅ Setup (venv + dependencies)

1. Create and activate a virtual environment

```bash
python -m venv venv

# Windows (PowerShell)
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

---

## 🔐 Sarvam AI configuration

This project uses a `.env` file at the repository root.

1. Copy the example file:

```bash
cp .env.example .env  # On Windows PowerShell: copy .env.example .env
```

2. Fill in your Sarvam-related values in `.env`:

```ini
SARVAM_API_KEY=your_sarvam_api_key_here

VOICE_LANGUAGE=en-IN
ENVIRONMENT=development
PORT=8000
```

---

## �️ Run the Streamlit app

From the project root (with venv activated and `.env` set):

```bash
streamlit run streamlit_app.py
```

Then open the URL shown in the console (typically `http://localhost:8501`), record your voice, and the app will:
- Send audio to Sarvam AI STT
- Run the LLM over the transcript
- Play back the Sarvam AI TTS response



## 📦 Project Structure

```text
sarvam-voice-agent-main/
├── sarvam_ai.py               # Sarvam AI STT/LLM/TTS integration
├── local_voice_agent.py       # Local CLI microphone agent (no Twilio)
├── streamlit_app.py           # Simple Streamlit UI for local agent
├── twilio_server.py           # FastAPI server for Twilio media streams
├── audio_utils.py             # Audio format conversion utilities
├── orchestrator/              # Agent Orchestrator module
│   ├── __init__.py
│   ├── agent_orchestrator.py  # Main orchestrator (STT→LLM→TTS)
│   ├── context_manager.py     # Conversation history
│   ├── language_coordinator.py# Multilingual coordination & auto-switch
│   ├── task_router.py         # Routing + retries for STT/LLM/TTS
│   ├── metrics.py             # Latency metrics collection
│   └── circuit_breaker.py     # Error handling / degradation
├── docs/                      # Detailed architecture docs
│   └── AGENT_ORCHESTRATOR_COMPLETE_IMPLEMENTATION.md
├── test_setup.py              # Environment/API smoke tests
├── requirements.txt           # Python dependencies
├── render.yaml                # Example Render.com deployment config
├── .env.example               # Sample environment configuration (copy to .env)
└── README.md                  # This file

```
---
## 🧩 Features

- 🎤 Speech-to-Text: Sarvam AI STT (`saarika:v2.5`)
- 🧠 Language Model: Sarvam AI LLM (`sarvam-m`)
- 🔊 Text-to-Speech: Sarvam AI TTS (`bulbul:v2`)
- 🌐 Multilingual: Telugu, Hindi, English, Gujarati
- 📞 Twilio Integration: Phone call support with IVR and media streams
- 🤖 Orchestrator: Central STT → LLM → TTS controller with context and metrics
- ⚡ Real-time: End-to-end latency typically 2–4 seconds


---