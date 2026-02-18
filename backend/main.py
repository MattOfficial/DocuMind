"""DocuMind — FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from db.database import init_db
from rag.vectorstore import VectorStore
from api.documents import router as documents_router
from api.chats import router as chats_router

# ── VectorStore singleton ────────────────────────────────────────────

_vector_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    """Return the persistent VectorStore instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore(persist_dir=str(settings.VECTOR_DIR))
    return _vector_store


# ── Lifespan ─────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown logic."""
    # Startup
    settings.validate()
    init_db()
    get_vector_store()  # warm up
    print("✓ DocuMind backend ready")
    yield
    # Shutdown
    print("✓ DocuMind backend shutting down")


# ── App ──────────────────────────────────────────────────────────────

app = FastAPI(
    title="DocuMind",
    description="Enterprise RAG Assistant — chat with your documents",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)
app.include_router(chats_router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "DocuMind"}
