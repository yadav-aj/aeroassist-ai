
# ✈️ AeroAssist AI

### Local AI-Powered Airline Customer Support Assistant

AeroAssist AI is a Python-based airline customer support chatbot powered by local LLMs using Ollama.

The project explores LLM engineering concepts including prompt engineering, streaming responses, conversation memory, persistent storage and interactive web applications.

## Features

- Local LLM integration with Ollama
- Support for Llama 3.2 and Qwen 2.5
- Streaming AI responses
- Airline-focused system prompts
- Multi-turn conversation memory
- SQLite persistent conversation storage
- Custom dark-themed Gradio interface
- Conversation history management

## Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| Ollama | Local LLM runtime |
| Llama 3.2 / Qwen 2.5 | Language models |
| Gradio | Web interface |
| SQLite | Conversation storage |
| Pydantic Settings | Configuration |
| uv | Dependency management |
| Git | Version control |

## Project Structure

```text
aeroassist-ai/
├── src/
│   └── aeroassist_ai/
│       ├── core/
│       ├── database/
│       ├── llm/
│       ├── ui/
│       └── main.py
├── data/
├── logs/
├── .env.example
├── .gitignore
├── pyproject.toml
└── uv.lock
```

## Prerequisites

- Ubuntu or another Linux distribution
- Python 3.12+
- uv
- Ollama

## Local Setup

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd aeroassist-ai
```

Install dependencies:

```bash
uv sync
```

Download a local model:

```bash
ollama pull llama3.2:3b
```

Create your environment file:

```bash
cp .env.example .env
```

Run the web application:

```bash
uv run python -m aeroassist_ai.ui.gradio_app
```

Open:

http://127.0.0.1:7860

## Current Limitations

This is an actively developed prototype.

- Live airline flight data is not connected.
- Real booking and refund transactions are not implemented.
- Image and audio support are planned.
- User authentication is planned.

## Development Roadmap

- [x] Local LLM integration
- [x] Streaming responses
- [x] Conversation memory
- [x] SQLite persistence
- [x] Gradio dark interface
- [ ] Dynamic model selection
- [ ] Airline function calling
- [ ] RAG knowledge base
- [ ] Image and audio support
- [ ] AI agent workflows
- [ ] Automated testing
- [ ] Production deployment

## Author

Ajay Yadav

Built as a hands-on AI engineering learning project.
