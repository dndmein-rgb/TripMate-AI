# ✈️ TripMate AI

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://github.com/langchain-ai/langgraph)
[![Groq](https://img.shields.io/badge/Groq-F55036?style=for-the-badge&logoColor=white)](https://groq.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

> A multi-agent travel planner built with **LangGraph**, **FastAPI**, and **MCP**. A supervisor agent routes each request to specialist agents for flights, hotels, weather, and budget. The draft itinerary then pauses for **human review** before the final plan is generated.

---

## 📑 Table of Contents

- [✨ Features](#-features)
- [🏗️ Architecture](#️-architecture)
- [🛠️ Tech Stack](#️-tech-stack)
- [📁 Project Structure](#-project-structure)
- [📋 Prerequisites](#-prerequisites)
- [⚙️ Setup](#️-setup)
- [🐳 Running with Docker](#-running-with-docker)
- [🧭 Using the App](#-using-the-app)
- [🔌 API](#-api)
- [⚠️ Known Limitations](#️-known-limitations)
- [🗺️ Roadmap](#️-roadmap)
- [🙏 Acknowledgements](#-acknowledgements)

---

## ✨ Features

- 🧠 **Supervisor routing:** An LLM decides which specialist agents a request needs, so simple questions don't trigger the full pipeline.
- 🛡️ **Input guardrail:** Unrelated or harmful requests are blocked before any agent runs.
- 🤖 **Specialist agents:** Flight ✈️, hotel 🏨, weather 🌦️, and budget 💰 agents, plus a 🗓️ itinerary agent that combines their output.
- 👤 **Human-in-the-loop approval:** The graph pauses at a draft itinerary. Approve it, or send revision feedback and the final agent rewrites the plan.
- 💾 **Durable state:** LangGraph checkpoints each run in PostgreSQL, so a paused plan survives server restarts.
- 🎨 **Web UI:** A dark-themed interface with quick-start prompts, an execution-plan view, and PDF export.
- 🩹 **Graceful degradation:** If a live data source fails, the agent continues with general guidance and labels the output as non-live.

---

## 🏗️ Architecture

```
Browser (static/script.js)
        │
        ▼
FastAPI (app.py)
  ├── POST /api/travel          → start a run, returns draft + approval request
  └── POST /api/travel/approve  → resume after approve or revise
        │
        ▼
LangGraph workflow (backend.py)
  supervisor → [flight] → [hotel] → [weather] → [budget] → itinerary
                                                              │
                                                              ▼
                                              human_approval (interrupt) 👤
                                                              │
                                                              ▼
                                                        final_agent → END

Live data via MCP (mcp_client.py)
  ├── 🏨 Tavily         (hotel search, remote HTTP MCP)
  ├── ✈️ AviationStack  (flight data, stdio MCP via uvx)
  └── 🌦️ OpenWeather    (weather + forecast, custom stdio MCP server)
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| 🧠 LLM | Groq (`openai/gpt-oss-120b`) via `langchain-groq` |
| 🔀 Orchestration | LangGraph with a PostgreSQL checkpointer |
| ⚡ Backend | FastAPI, Uvicorn |
| 🔌 Tools | Model Context Protocol via `langchain-mcp-adapters` |
| 🎨 Frontend | Vanilla HTML, CSS, JavaScript |
| 📝 Rendering | `marked` (Markdown), `html2pdf.js` (PDF export) |
| 🐳 Deployment | Docker, Render |

---

## 📁 Project Structure

```
.
├── 🐍 app.py                        # FastAPI routes and template setup
├── 🐍 backend.py                    # LangGraph graph, agents, and HITL logic
├── 🐍 mcp_client.py                 # MCP server configuration and tool wrappers
├── 🐍 custom_weather_mcp_server.py  # OpenWeather MCP server (stdio)
├── 🐍 test.py                       # Checks connectivity to all MCP servers
├── 🧰 tools/                        # Earlier direct-API tool implementations
├── 🎨 static/
│   ├── script.js
│   └── style.css
├── 📄 templates/
│   └── index.html
├── 🐳 Dockerfile
└── 📦 requirements.txt
```

---

## 📋 Prerequisites

- 🐍 Python 3.11+
- 🐘 PostgreSQL database
- ⚡ [`uv`](https://docs.astral.sh/uv/) (launches the AviationStack MCP server with `uvx`)
- 🔑 API keys for Groq, Tavily, OpenWeather, and AviationStack

---

## ⚙️ Setup

**1. Clone the repository**

```bash
git clone https://github.com/<your-username>/tripmate-ai.git
cd tripmate-ai
```

**2. Create and activate a virtual environment**

```bash
python -m venv .venv

# 🪟 Windows
.venv\Scripts\activate

# 🍎 macOS / 🐧 Linux
source .venv/bin/activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Create a `.env` file** in the project root:

```env
GROQ_API_KEY=your_groq_key
DATABASE_URL=postgresql://user:password@localhost:5432/tripmate
TAVILY_API_KEY=your_tavily_key
OPENWEATHER_API_KEY=your_openweather_key
AVIATION_STACK_API_KEY=your_aviationstack_key
```

**5. Verify the MCP connections** *(optional)*

```bash
python test.py
```

**6. Run the server**

```bash
uvicorn app:app --reload
```

Open 👉 **http://127.0.0.1:8000** in your browser.

---

## 🐳 Running with Docker

```bash
docker build -t tripmate-ai .
docker run --env-file .env -p 8000:8000 tripmate-ai
```

> 💡 If PostgreSQL runs on your host machine, use `host.docker.internal` instead of `localhost` in `DATABASE_URL`.

---

## 🧭 Using the App

1. ✍️ Describe your trip, or click a quick-start prompt such as **Japan Trip**.
2. 🔍 Review the **Execution Plan** to see which agents ran.
3. 📝 Read the **draft itinerary**. Click **✅ Approve & Generate Final**, or enter feedback and click **🔁 Revise Using Feedback**.
4. 📋 Copy the result or download it as a PDF.

---

## 🔌 API

| Method | Endpoint | Body | Description |
|---|---|---|---|
| `POST` | `/api/travel` | `{ "message": str, "thread_id": str \| null }` | Starts a run and returns the draft and approval state |
| `POST` | `/api/travel/approve` | `{ "thread_id": str, "approved": bool, "feedback": str }` | Resumes a paused run |
| `GET` | `/health` | — | Health check |

---

## ⚠️ Known Limitations

- ✈️ **Flight data:** The AviationStack plan used during development does not allow airport or airline lookups, so the flight agent gives general estimates, not live fares or schedules.
- 💲 **Pricing:** Live airfare requires a pricing API such as Amadeus, which isn't integrated yet.
- 🧮 **Token limits:** Agent outputs are clipped before they go into prompts to stay within Groq's per-minute token limit.
- 🏨 **Hotel search:** Results depend on Tavily's web search and aren't booking data.

---

## 🗺️ Roadmap

- 💲 Integrate a flight-pricing API for real fares
- ⚡ Add streaming progress updates to the UI
- 💾 Save and reload past itineraries

---

## 🙏 Acknowledgements

Built with [LangGraph](https://github.com/langchain-ai/langgraph), [FastAPI](https://fastapi.tiangolo.com/), [Groq](https://groq.com/), [Tavily](https://tavily.com/), [OpenWeather](https://openweathermap.org/), and [AviationStack](https://aviationstack.com/).
