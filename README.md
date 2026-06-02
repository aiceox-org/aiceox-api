# AICEO X API

**AI Chief Executive Officer & Strategy Advisor** — The backend API powering [AICEO X](https://www.aiceox.com/aiceox.html), an AI-driven strategic advisor for the Apex Claw Protocol.

## Features

- **Multi-Provider AI Chat** — Supports NVIDIA NIM API (Nemotron, Llama) with Gemini fallback, automatic retry and failover
- **Bilingual System Prompts** — Full English and Traditional Chinese system prompts with domain-specific knowledge
- **Persistent Host Memory** — Server-side conversation history and auto-generated progress summaries across devices
- **Action Items System** — AI generates structured action items from user requests, enabling automated task execution
- **Execution Reports** — Integration with AI execution agents (e.g., Devin) for task completion tracking and reporting
- **Google Sheets Logging** — Automatic conversation logging to Google Sheets via Apps Script webhook
- **Multi-Language Support** — EN, 繁中, 简中, 日本語, ES

## Architecture

```
User ↔ AICEO X (chat + strategy)
         ↓ generates action items
    Server (action_items.json)
         ↓ AI agent checks daily
    Execution Agent (runs tasks)
         ↓ submits reports
    Server (execution_reports.json)
         ↓ AICEO X reads
User ← AICEO X (reports results)
```

## Quick Start

### Prerequisites

- Python 3.11+
- At least one AI provider API key (NVIDIA NIM or Google Gemini)

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/aiceox-api.git
cd aiceox-api
pip install -e .
```

### Configuration

```bash
cp .env.example .env
# Edit .env with your API keys and settings
```

### Run

```bash
uvicorn main:app --host 0.0.0.0 --port 8900
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check and provider status |
| `GET` | `/config` | Get public configuration (Google Sheet URL) |
| `POST` | `/chat` | Send a message and get AI response |
| `POST` | `/history/save` | Save conversation history (host only) |
| `POST` | `/history/load` | Load conversation history (host only) |
| `POST` | `/history/summarize` | Auto-generate progress summary (host only) |
| `GET` | `/actions` | List action items |
| `POST` | `/actions/create` | Create action items |
| `POST` | `/actions/update` | Update action item status |
| `GET` | `/reports` | List execution reports |
| `POST` | `/reports/create` | Submit execution reports |
| `GET` | `/reports/unread` | Get unread reports |
| `POST` | `/reports/mark-read` | Mark reports as read |

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `NVIDIA_API_KEY` | Yes* | NVIDIA NIM API key |
| `GEMINI_API_KEY` | Yes* | Google Gemini API key |
| `NVIDIA_MODEL` | No | NVIDIA model name (default: `meta/llama-3.3-70b-instruct`) |
| `AICEOX_HOST_KEY` | Yes | Secret key for host authentication |
| `AICEOX_DATA_DIR` | No | Data storage directory (default: `./data`) |
| `GSHEET_WEBHOOK` | No | Google Apps Script webhook URL |
| `GSHEET_VIEW_URL` | No | Google Sheet view URL |

\* At least one AI provider API key is required.

## Tech Stack

- **Framework**: FastAPI
- **AI Providers**: NVIDIA NIM API, Google Gemini API
- **HTTP Client**: httpx (async)
- **Data Storage**: JSON files (lightweight, no database required)

## License

MIT
