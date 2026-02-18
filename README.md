# DocuMind — Enterprise RAG Assistant

A production-grade Retrieval-Augmented Generation (RAG) system that lets you upload PDF documents, chat with them using AI, and leverage both document content and past conversation memory as retrievable context.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React + TS)                     │
│  Zustand Store │ Chat UI │ Document Panel │ Context Panel   │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTP + SSE
┌────────────────────────────┴────────────────────────────────┐
│                   Backend (FastAPI)                          │
│  ┌──────────┐  ┌─────────────┐  ┌────────────────────────┐ │
│  │ API Layer│  │ RAG Pipeline │  │  Persistence Layer     │ │
│  │ /docs    │  │ • Ingestion  │  │  • SQLite (metadata)   │ │
│  │ /chats   │  │ • Retrieval  │  │  • ChromaDB (vectors)  │ │
│  │          │  │ • Generation │  │                        │ │
│  │          │  │ • Memory     │  │                        │ │
│  └──────────┘  └──────┬──────┘  └────────────────────────┘ │
│                       │                                     │
│                 OpenAI API                                   │
└─────────────────────────────────────────────────────────────┘
```

## Key Features

- **PDF Ingestion** — Upload PDFs → extract text → chunk → embed → store in ChromaDB
- **Dual-Source RAG** — Retrieves from both document chunks AND past chat memory
- **Chat Memory as Embeddings** — Chat turns are summarized, embedded, and stored for semantic retrieval (not blindly appended)
- **Streaming Responses** — Real-time token streaming via Server-Sent Events (SSE)
- **RAG Transparency** — Context panel shows exactly which chunks and memories were retrieved, with relevance scores
- **Modern UI** — Dark theme with glassmorphism, smooth animations, and a clean three-panel layout

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- OpenAI API key

### Backend

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
python -m uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

## Tech Stack

| Layer | Technology | Rationale |
|---|---|---|
| Frontend | Vite + React + TypeScript | Fast dev experience, type safety |
| State | Zustand | Minimal boilerplate, no providers |
| Backend | FastAPI | Async, auto-docs, Pydantic validation |
| Vector DB | ChromaDB | Free, local, Python-native |
| Relational DB | SQLite | Zero-config, file-based |
| LLM | OpenAI (gpt-4o-mini) | Cost-effective, high quality |
| Embeddings | text-embedding-3-small | OpenAI's efficient embedding model |
| PDF Parsing | PyMuPDF | Fast, reliable text extraction |

## Project Structure

```
DocuMind/
├── backend/
│   ├── main.py              # FastAPI app entry
│   ├── config.py             # Settings / env
│   ├── api/
│   │   ├── documents.py      # Document CRUD + upload
│   │   ├── chats.py          # Chat + message endpoints (SSE)
│   │   └── schemas.py        # Pydantic models
│   ├── rag/
│   │   ├── ingestion.py      # PDF → chunks → embeddings
│   │   ├── retrieval.py      # Dual-collection search
│   │   ├── generation.py     # Prompt builder + streaming
│   │   └── memory.py         # Chat memory pipeline
│   └── db/
│       ├── database.py       # SQLite schema + connection
│       └── models.py         # CRUD operations
├── frontend/
│   └── src/
│       ├── api/client.ts     # API client + SSE reader
│       ├── store/useStore.ts  # Zustand global store
│       ├── components/
│       │   ├── Layout.tsx
│       │   ├── ChatSidebar.tsx
│       │   ├── ChatView.tsx
│       │   ├── MessageBubble.tsx
│       │   ├── DocumentPanel.tsx
│       │   └── ContextPanel.tsx
│       └── types/index.ts
└── README.md
```

## How the RAG Pipeline Works

1. **Document Ingestion**: PDF → page extraction (PyMuPDF) → character-level chunking (2000 chars, 200 overlap) → batch embedding (OpenAI) → ChromaDB storage with metadata
2. **Query**: User message → embed query → search `document_chunks` collection (top 5) + search `chat_memory` collection (top 3) → merge and rank by cosine similarity
3. **Prompt**: System prompt + structured context blocks (document chunks + memory) + last 6 messages for conversational flow → OpenAI streaming completion
4. **Memory Storage**: After each response, the full turn is summarized by the LLM into 2-3 sentences → embedded → stored in `chat_memory` collection for future semantic retrieval
