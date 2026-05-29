# Ironclad Home Services — AI Dispatcher Demo

![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi)
![Anthropic](https://img.shields.io/badge/Claude-Haiku_4.5-blueviolet?style=flat-square)
![MCP](https://img.shields.io/badge/MCP-Server-orange?style=flat-square)
![Railway](https://img.shields.io/badge/Deploy-Railway-0B0D0E?style=flat-square&logo=railway)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python)

> **"Every missed call is a $300 service job. Rex books it for you."**

A fully agentic AI dispatcher for a local HVAC, plumbing, and electrical service company in Fredericksburg, Virginia. Rex doesn't just answer questions — it checks real technician availability, provides accurate price estimates, and books service calls directly in the conversation.

Built as Demo 4 in the [AI Alo](https://aialo.io) portfolio of local business AI automation demos.

---

## What Makes This Different

Most AI chatbots answer FAQ-style questions from a document. Rex is an **agent** — it uses tools to take real actions:

| Old way | Rex |
|---|---|
| "Call us to schedule" | Books the appointment in chat |
| Vague pricing guesses | Pulls exact price ranges from the database |
| "Someone will follow up" | Issues a ticket number on the spot |
| Closed after hours | Available 24/7, routes emergencies properly |

---

## System Architecture

```mermaid
graph TD
    A[User Chat Message] --> B[FastAPI /api/chat]
    B --> C[Guardrails Layer]
    C -->|blocked| D[Rejection Response]
    C -->|allowed| E[RAG Retriever]
    E --> F[ChromaDB Vector Search]
    F --> G[Context Chunks]
    G --> H[Claude claude-haiku-4-5 with Tool Use]
    H -->|tool_use| I{Tool Dispatcher}
    I --> J[check_service_availability]
    I --> K[book_service_call]
    I --> L[get_service_quote]
    I --> M[check_existing_ticket]
    J & K & L & M --> N[SQLite Mock DB]
    N --> O[Tool Results]
    O --> H
    H -->|end_turn| P[Final Response]
    P --> A
```

### Agentic Loop Detail

```mermaid
sequenceDiagram
    participant U as User
    participant F as FastAPI
    participant G as Guardrails
    participant C as Claude
    participant T as Tool Handlers
    participant DB as SQLite DB

    U->>F: "My AC stopped working, can you send someone tomorrow?"
    F->>G: check_input(message, session_id, ip)
    G->>F: allowed
    F->>C: messages + RAG context + tools
    C->>F: tool_use: check_service_availability("AC Repair", "2026-05-30")
    F->>T: execute_tool("check_service_availability", ...)
    T->>DB: query availability
    DB->>T: [{date: "2026-05-30", windows: ["08:00-12:00", "12:00-17:00"]}]
    T->>F: tool_result
    F->>C: tool_result appended to messages
    C->>F: tool_use: book_service_call("...", "2026-05-30", "08:00-12:00")
    F->>T: execute_tool("book_service_call", ...)
    T->>DB: INSERT service_tickets
    DB->>T: ticket IHS-48291
    T->>F: {success: true, ticket: "IHS-48291", technician: "Marcus Webb"}
    F->>C: tool_result
    C->>F: end_turn — natural language confirmation
    F->>U: "Booked. Marcus Webb, tomorrow morning 8-12. Ticket IHS-48291."
```

### MCP Server Architecture

```mermaid
graph LR
    A[Claude Desktop] -->|stdio MCP| B[mcp_server.py]
    C[Other AI Agents] -->|MCP Protocol| B
    B --> D[check_availability]
    B --> E[book_service]
    B --> F[service_quote]
    B --> G[lookup_ticket]
    D & E & F & G --> H[Shared Tool Handlers]
    H --> I[SQLite DB]
    J[FastAPI App] --> H
```

---

## Project Structure

```
ironclad_home_services/
├── app/
│   ├── config.py            # Settings via pydantic-settings
│   ├── guardrails.py        # Input/output security layer
│   ├── main.py              # FastAPI app + DB init
│   ├── models.py            # Pydantic request/response models
│   ├── router.py            # /api/chat, /api/health endpoints
│   ├── rag/
│   │   ├── embedder.py      # ChromaDB + sentence-transformers setup
│   │   ├── pipeline.py      # Agentic Claude loop + Ollama fallback
│   │   └── retriever.py     # Vector similarity search
│   └── tools/
│       ├── definitions.py   # Claude tool_use JSON schemas
│       ├── handlers.py      # Tool execution functions
│       └── mock_db.py       # SQLite DB with seed data
├── data/
│   ├── services.md          # Full service catalog (ingested into ChromaDB)
│   └── faq.md               # Common questions and answers
├── frontend/
│   ├── index.html           # Ironclad Home Services site
│   └── static/
│       ├── app.js           # Chat widget JavaScript
│       ├── style.css        # Full site styles
│       └── favicon.svg      # Wrench-and-bolt icon
├── scripts/
│   └── ingest_data.py       # One-time ChromaDB ingestion
├── mcp_server.py            # Standalone MCP server (Claude Desktop compatible)
├── .env.example             # Environment variable template
├── Procfile                 # Railway deployment command
└── railway.json             # Railway build config
```

---

## Tools (4 Agentic Actions)

| Tool | Description |
|---|---|
| `check_service_availability` | Returns next 3 available days with morning/afternoon windows for a given service type |
| `book_service_call` | Creates a service ticket in SQLite, returns ticket number and assigned technician |
| `get_service_quote` | Returns price ranges and diagnostic fee info for any service |
| `check_existing_ticket` | Looks up existing tickets by name, phone, or ticket number |

---

## Security Guardrails

- **23 injection patterns** blocking prompt override, persona hijacking, system prompt extraction, code injection, credential fishing
- **Session-based rate limiting**: 25 messages per 5-minute window
- **IP-based rate limiting**: 120 requests per hour (Railway proxy-aware via `X-Forwarded-For`)
- **Session ID validation**: must match `^[a-zA-Z0-9_\-]{1,64}$`
- **Output length cap**: 2,000 characters, truncated at word boundary
- **Ollama token cap**: `num_predict: 512`

---

## Local Development

```bash
# 1. Clone and set up environment
git clone https://github.com/akabonge/ironclad
cd ironclad_home_services
python -m venv venv && source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env — add your ANTHROPIC_API_KEY (or leave blank for Ollama)

# 3. Ingest knowledge base
python scripts/ingest_data.py

# 4. Start the server
uvicorn app.main:app --reload --port 8000
# Visit http://localhost:8000
```

### MCP Server (Claude Desktop)

```bash
python mcp_server.py
```

Add to `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "ironclad-home": {
      "command": "python",
      "args": ["/absolute/path/to/ironclad_home_services/mcp_server.py"]
    }
  }
}
```

---

## Deploy to Railway

1. Push to GitHub
2. New Railway project → Deploy from GitHub repo → select this repo
3. Add environment variable: `ANTHROPIC_API_KEY=your_key`
4. Railway auto-detects `railway.json` and deploys

The `Procfile` runs data ingestion first, then starts the server:
```
python scripts/ingest_data.py && uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

---

## Part of the AI Alo Demo Portfolio

| Demo | Business | Assistant | Status |
|---|---|---|---|
| 1 | Casa Alo's Bistro | Aria | Live |
| 2 | Rappahannock Realty Group | Scout | Live |
| 3 | Luminara Med Spa | Luna | Live |
| 4 | **Ironclad Home Services** | **Rex** | **This repo** |

Built by [Aloysious Kabonge](https://aialo.io) — AI automation consulting for local businesses in Fredericksburg, VA.

---

*Ironclad Home Services is a fictional business created for demonstration purposes.*
