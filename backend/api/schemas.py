"""Pydantic request / response models for the API."""

from pydantic import BaseModel


# ── Documents ────────────────────────────────────────────────────────

class DocumentOut(BaseModel):
    id: str
    filename: str
    upload_date: str
    page_count: int | None = None
    chunk_count: int | None = None
    status: str


# ── Chats ────────────────────────────────────────────────────────────

class ChatCreate(BaseModel):
    title: str | None = None
    document_ids: list[str] = []


class ChatOut(BaseModel):
    id: str
    title: str | None
    created_at: str
    updated_at: str


class ChatDetail(ChatOut):
    documents: list[DocumentOut] = []


# ── Messages ─────────────────────────────────────────────────────────

class MessageSend(BaseModel):
    content: str


class RetrievedChunk(BaseModel):
    text: str
    source: str          # "document" or "memory"
    score: float
    metadata: dict = {}


class MessageOut(BaseModel):
    id: str
    chat_id: str
    role: str
    content: str
    created_at: str
    context: list[RetrievedChunk] | None = None
