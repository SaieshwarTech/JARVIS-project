# ⬡ JARVIS — Joint Autonomous Reasoning Virtual Intelligence System

> Personal AI Operating System built for Sai.
> Not a chatbot. A real assistant.

---

## What JARVIS Does

| Capability | Details |
|---|---|
| 🧠 **AI Brain** | Ollama-powered (qwen2.5:3b, qwen2.5-coder:3b) runs locally on RTX 2050 |
| 🎤 **Voice** | Wake word "Hey Jarvis", Whisper STT, Piper TTS |
| 💾 **Memory** | SQLite + ChromaDB vector search, persists everything |
| 👁 **Vision** | Screen reading, OCR, window analysis |
| 🖥 **System Control** | Apps, files, terminal, Git, Docker, processes |
| 🤖 **Agents** | Coding, DevOps, SEO, Business, Automation |
| 🖼 **Desktop UI** | PyQt6 glassmorphism dark theme |
| 🌐 **API** | FastAPI REST at localhost:8765 |

---

## Quick Start

```bash
# 1. Setup (first time only)
bash ~/Desktop/JARVIS/scripts/setup.sh

# 2. Start JARVIS
bash ~/Desktop/JARVIS/scripts/start.sh

# 3. Stop JARVIS
bash ~/Desktop/JARVIS/scripts/stop.sh

# 4. Update
bash ~/Desktop/JARVIS/scripts/update.sh
```

---

## Architecture

```
JARVIS/
├── core/           # Brain, router, orchestrator
├── memory/         # Short-term, long-term, vector memory
├── agents/         # Specialized AI agents
├── voice/          # Wake word, STT, TTS
├── vision/         # Screen reading, OCR
├── automation/     # Task scheduler, workflows
├── system_control/ # Apps, monitor, file control
├── api/            # FastAPI REST backend
├── desktop_app/    # PyQt6 glassmorphism UI
├── config/         # Settings and configuration
└── scripts/        # Setup, start, stop, update
```

---

## AI Models (Optimized for RTX 2050 — 4GB VRAM)

| Model | Purpose | Size |
|---|---|---|
| `qwen2.5:3b` | Primary brain | ~2GB |
| `qwen2.5:1.5b` | Fast responses | ~1GB |
| `qwen2.5-coder:3b` | Code tasks | ~2GB |
| `nomic-embed-text` | Memory embeddings | ~300MB |

---

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/chat` | POST | Send message to JARVIS |
| `/system/stats` | GET | CPU, RAM, disk, battery |
| `/memory/store` | POST | Store a fact |
| `/memory/search` | GET | Search memory |
| `/models` | GET | List available models |
| `/greet` | GET | JARVIS greeting |

---

## System Requirements

- Ubuntu 25.10
- Python 3.13+
- NVIDIA RTX 2050 (4GB VRAM)
- 14GB RAM
- Ollama installed

---

## Voice Commands (after "Hey Jarvis...")

- "Open VSCode"
- "What's my system status?"
- "Fix the bug in [file]"
- "Docker status"
- "Add a new client"
- "Research [topic]"
- "Remember that [fact]"

---

Built by Sai | JARVIS v1.0.0
