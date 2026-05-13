# RAG Helpdesk

> **AI-powered customer support that reads your PDFs, answers with citations, and escalates to humans when it can't.**

A production-grade Retrieval-Augmented Generation (RAG) helpdesk built as a full-stack monorepo: FastAPI backend, Next.js frontend, ChromaDB vector store, and an n8n workflow that creates support tickets when the AI hits its limits.

---

## Highlights

- **Cites its sources** — every AI answer comes with `[filename, page]` references, so users (and auditors) can verify claims against the original documents.
- **Knows when to give up** — the LLM is prompted to flag low-confidence answers, which automatically trigger an n8n workflow that creates a real support ticket.
- **No-code escalation routing** — instead of hardcoding Jira / Slack / email integrations in Python, n8n handles the downstream work visually. Change ticket routing without redeploying.
- **Drop-in PDF ingestion** — upload PDFs from the UI; the vectorstore re-indexes automatically.
- **Production patterns** — service layer separation, dependency injection, structured logging, pytest suite with mocked LLM, `.env`-driven config, and CORS hardening.

---

## Demo & Screenshots

> Drop a PDF, ask a question, get an answer with citations. If the AI can't answer confidently, a support ticket is created in the background via n8n.

| | |
|---|---|
| **Chat UI with citations** | `[manual.pdf, p.4]` badges under every answer |
| **Drag-and-drop sidebar** | Upload PDFs without touching the filesystem |
| **Toast on escalation** | Live confirmation when n8n creates a ticket |

*(Add screenshots to `docs/` and link here once captured.)*

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Architecture](#architecture)
4. [Tech Stack](#tech-stack)
5. [Getting Started](#getting-started)
6. [Usage Examples](#usage-examples)
7. [Skills Demonstrated](#skills-demonstrated)
8. [Project Structure](#project-structure)
9. [Testing](#testing)

---

## Overview

**For non-technical readers:** Imagine a customer support chatbot that's actually grounded in your company's real documentation — manuals, policies, FAQs — instead of hallucinating answers. When a user asks a question, the system searches the docs, builds an answer, and shows the user *exactly* which page it came from. If the bot isn't confident enough to answer, it doesn't fake it — it quietly creates a support ticket so a human can take over. This is what enterprise AI deployments actually look like in 2026.

**For engineers:** This is a clean, three-tier system: a FastAPI backend running a LangChain RAG pipeline against ChromaDB, a Next.js 14 (App Router) frontend with Tailwind, and an n8n workflow that decouples ticket-creation logic from the Python codebase. The LLM (OpenAI `gpt-4o-mini`) returns structured JSON with `answer`, `citations`, and `needs_escalation`. When the flag fires, FastAPI POSTs to an n8n webhook that handles the rest — Slack/Jira/email/whatever — without a code change.

---

## Features

- **PDF ingestion via UI** — drag-and-drop upload, automatic re-indexing
- **Vector retrieval with ChromaDB** — top-K semantic search over chunked documents
- **Cited answers** — LLM is contractually required to return source filename and page number
- **Smart escalation** — `needs_escalation: true` triggers an n8n webhook
- **Visual ticket creation** — n8n workflow turns an HTTP POST into a Slack message / Jira issue / email
- **Live UI feedback** — loading spinners, citation badges, toast notifications on escalation
- **Pluggable vector store** — abstracted via `langchain_chroma`; swap to Pinecone with a single import change
- **Testable** — pytest suite mocks the LLM and verifies the escalation path end-to-end

---

## Architecture

```
                    ┌───────────────────────────┐
                    │  Next.js Frontend (3001)  │
                    │  • Chat UI + citations    │
                    │  • PDF upload sidebar     │
                    │  • Escalation toast       │
                    └─────────────┬─────────────┘
                                  │  POST /api/chat
                                  │  POST /api/upload
                                  ▼
                    ┌───────────────────────────┐
                    │  FastAPI Backend (8001)   │
                    │  ┌─────────────────────┐  │
                    │  │  rag_service        │──┼──► ChromaDB (local persistent)
                    │  │  • Load + chunk PDF │  │
                    │  │  • Embed + retrieve │  │
                    │  │  • Call OpenAI LLM  │──┼──► OpenAI (gpt-4o-mini)
                    │  └─────────────────────┘  │
                    │  ┌─────────────────────┐  │
                    │  │  n8n_service        │  │
                    │  │  • If needs_escal.  │──┼──┐
                    │  └─────────────────────┘  │  │
                    └───────────────────────────┘  │
                                                   │  POST webhook
                                                   ▼
                                       ┌───────────────────────────┐
                                       │  n8n Workflow (5678)      │
                                       │  Webhook → Format Ticket  │
                                       │   → Slack / Jira / Email  │
                                       │   → Respond w/ ticket_id  │
                                       └───────────────────────────┘
```

**Why this split?**
- The **backend** owns the AI logic — retrieval, prompting, parsing.
- **n8n** owns the integration logic — which ticketing system, what channel, what SLA. This means support engineers can change the routing without a Python deploy.
- The **frontend** is a thin client that renders messages, citations, and the escalation toast.

---

## Tech Stack

| Layer | Tools |
|---|---|
| **Backend** | Python 3.13, FastAPI, Pydantic v2, `python-multipart`, `httpx` |
| **AI / LLM** | OpenAI `gpt-4o-mini`, OpenAI `text-embedding-3-small`, LangChain |
| **Vector DB** | ChromaDB (local persistent, abstracted via `langchain-chroma`) |
| **Frontend** | Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS |
| **Workflow Automation** | n8n (Docker, self-hosted) |
| **Testing** | pytest, pytest-asyncio, FastAPI TestClient, `unittest.mock` |
| **Tooling** | dotenv, structured logging, hot-reload (uvicorn + Next.js) |

---

## Getting Started

### Prerequisites

- Python 3.11+ (3.13 tested)
- Node.js 18+
- Docker (for n8n)
- An OpenAI API key

### 1. Clone and configure

```bash
git clone <repo-url>
cd "RAG helpdesk"
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
```

### 2. Start n8n (workflow engine)

```bash
docker run -d --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n n8nio/n8n
```

Open `http://localhost:5678`, then **Import from File → `n8n-helpdesk-workflow.json`** and **activate** the workflow. Copy the webhook URL into your `.env` as `N8N_WEBHOOK_URL`.

### 3. Start the backend

```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8001
```

API docs: `http://localhost:8001/docs`

### 4. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3001` to use the helpdesk.

---

## Usage Examples

### Upload a PDF (UI)

Drag a PDF into the left sidebar — it uploads, re-indexes the vectorstore, and is immediately queryable.

### Chat (UI)

Type any question about the uploaded documents. Answers appear with citation badges:

> **AI:** Password resets are completed by clicking "Forgot password" on the login screen.
> `manual.pdf, p.4`

### Programmatic API

```bash
curl -X POST http://localhost:8001/api/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "How do I reset my password?", "user_id": "u123"}'
```

```json
{
  "answer": "Click 'Forgot password' on the login screen.",
  "citations": [{"source": "manual.pdf", "page": 4}],
  "needs_escalation": false,
  "escalation": null
}
```

### Escalation flow

When the LLM cannot confidently answer:

```json
{
  "answer": "I could not find this in the documentation.",
  "citations": [],
  "needs_escalation": true,
  "escalation": {"ticket_id": "TICKET-1746748800000", "status": "created"}
}
```

The frontend simultaneously shows a toast: *"Support ticket created via n8n (ID: TICKET-1746748800000)"*.

---

## Skills Demonstrated

This project is intentionally designed to showcase the skills modern AI engineering teams hire for:

| Capability | Where to find it |
|---|---|
| **Production-grade FastAPI** | `backend/main.py`, `backend/api/routes.py` — modular routing, dependency injection, CORS, structured logging |
| **Pydantic v2 schemas** | `backend/models/schemas.py` — typed request/response contracts |
| **RAG pipeline design** | `backend/services/rag_service.py` — PDF loading, recursive chunking, vector retrieval, prompted JSON output |
| **Prompt engineering** | The system prompt explicitly contracts the LLM to return structured JSON with citations and an escalation flag |
| **Vector DB abstraction** | Designed to swap ChromaDB → Pinecone/Weaviate via the `langchain-chroma` interface |
| **External system integration** | `backend/services/n8n_service.py` — async webhook with timeouts, retries, structured error handling |
| **Workflow automation** | `n8n-helpdesk-workflow.json` — a full importable n8n workflow showing webhook → transform → respond pattern |
| **Modern React/Next.js** | App Router, client components, custom hooks, drag-and-drop, optimistic UI |
| **Polished UX** | Loading states, empty states, error boundaries, citation badges, toast notifications |
| **Testing discipline** | `backend/tests/test_chat.py` — happy path, escalation path, validation errors, all with mocked LLM |
| **DevOps hygiene** | `.env.example`, secrets never hardcoded, Docker for n8n, port collision handling |
| **Cross-stack debugging** | Successfully resolved Python 3.13 wheel issues, langchain version migrations, and Windows port reservations during development |

---

## Project Structure

```
RAG helpdesk/
├── backend/
│   ├── main.py                    # FastAPI entrypoint + CORS
│   ├── api/routes.py              # /api/chat, /api/upload, /api/documents
│   ├── services/
│   │   ├── rag_service.py         # PDF → ChromaDB → LLM
│   │   └── n8n_service.py         # Async webhook caller
│   ├── models/schemas.py          # Pydantic request/response models
│   └── tests/test_chat.py         # pytest suite
├── frontend/
│   ├── app/page.tsx               # Main chat page
│   ├── components/
│   │   ├── ChatWindow.tsx         # Message list + citations
│   │   ├── ChatInput.tsx          # Input + send button
│   │   ├── DocumentUpload.tsx     # Drag-and-drop sidebar
│   │   └── Toast.tsx              # Escalation notification
│   └── lib/api.ts                 # Typed API client
├── n8n-helpdesk-workflow.json     # Importable n8n workflow
├── requirements.txt
├── .env.example
└── README.md
```

---

## Testing

```bash
pytest backend/tests/ -v
```

The suite mocks the LLM (no API spend during tests) and covers:
- Happy path with citations
- Escalation path that triggers the n8n webhook
- Empty-query rejection (400)
- Health endpoint

---

## Roadmap

- [ ] Streaming responses (SSE) for token-by-token LLM output
- [ ] Multi-document filtering ("only search in the HR handbook")
- [ ] Conversation memory (multi-turn context)
- [ ] Pinecone migration with the existing abstraction
- [ ] OAuth / per-user document libraries
- [ ] Authenticated admin endpoints to delete or re-index documents

---
