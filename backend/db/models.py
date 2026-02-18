"""CRUD operations for documents, chats, and messages."""

import json
from datetime import datetime, timezone
from typing import Any

from db.database import get_db


# ── Documents ────────────────────────────────────────────────────────

def create_document(doc_id: str, filename: str, page_count: int | None = None) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    with get_db() as db:
        db.execute(
            "INSERT INTO documents (id, filename, upload_date, page_count, status) "
            "VALUES (?, ?, ?, ?, 'processing')",
            (doc_id, filename, now, page_count),
        )
    return {"id": doc_id, "filename": filename, "upload_date": now, "status": "processing"}


def update_document_status(doc_id: str, status: str, chunk_count: int | None = None) -> None:
    with get_db() as db:
        if chunk_count is not None:
            db.execute(
                "UPDATE documents SET status = ?, chunk_count = ? WHERE id = ?",
                (status, chunk_count, doc_id),
            )
        else:
            db.execute("UPDATE documents SET status = ? WHERE id = ?", (status, doc_id))


def get_document(doc_id: str) -> dict | None:
    with get_db() as db:
        row = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    return dict(row) if row else None


def list_documents() -> list[dict]:
    with get_db() as db:
        rows = db.execute("SELECT * FROM documents ORDER BY upload_date DESC").fetchall()
    return [dict(r) for r in rows]


def delete_document(doc_id: str) -> bool:
    with get_db() as db:
        cur = db.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    return cur.rowcount > 0


# ── Chats ────────────────────────────────────────────────────────────

def create_chat(chat_id: str, title: str | None = None, document_ids: list[str] | None = None) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    with get_db() as db:
        db.execute(
            "INSERT INTO chats (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (chat_id, title or "New Chat", now, now),
        )
        for did in (document_ids or []):
            db.execute(
                "INSERT OR IGNORE INTO chat_documents (chat_id, document_id) VALUES (?, ?)",
                (chat_id, did),
            )
    return {"id": chat_id, "title": title or "New Chat", "created_at": now, "updated_at": now}


def list_chats() -> list[dict]:
    with get_db() as db:
        rows = db.execute("SELECT * FROM chats ORDER BY updated_at DESC").fetchall()
    return [dict(r) for r in rows]


def get_chat(chat_id: str) -> dict | None:
    with get_db() as db:
        row = db.execute("SELECT * FROM chats WHERE id = ?", (chat_id,)).fetchone()
    return dict(row) if row else None


def get_chat_documents(chat_id: str) -> list[dict]:
    with get_db() as db:
        rows = db.execute(
            "SELECT d.* FROM documents d "
            "JOIN chat_documents cd ON d.id = cd.document_id "
            "WHERE cd.chat_id = ?",
            (chat_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def update_chat_title(chat_id: str, title: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with get_db() as db:
        db.execute("UPDATE chats SET title = ?, updated_at = ? WHERE id = ?", (title, now, chat_id))


def touch_chat(chat_id: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with get_db() as db:
        db.execute("UPDATE chats SET updated_at = ? WHERE id = ?", (now, chat_id))


def add_document_to_chat(chat_id: str, document_id: str) -> None:
    with get_db() as db:
        db.execute(
            "INSERT OR IGNORE INTO chat_documents (chat_id, document_id) VALUES (?, ?)",
            (chat_id, document_id),
        )


def delete_chat(chat_id: str) -> bool:
    with get_db() as db:
        cur = db.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
    return cur.rowcount > 0


# ── Messages ─────────────────────────────────────────────────────────

def create_message(
    msg_id: str,
    chat_id: str,
    role: str,
    content: str,
    context: list[dict[str, Any]] | None = None,
) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    context_json = json.dumps(context) if context else None
    with get_db() as db:
        db.execute(
            "INSERT INTO messages (id, chat_id, role, content, created_at, context_json) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (msg_id, chat_id, role, content, now, context_json),
        )
    touch_chat(chat_id)
    return {
        "id": msg_id,
        "chat_id": chat_id,
        "role": role,
        "content": content,
        "created_at": now,
        "context": context,
    }


def get_messages(chat_id: str) -> list[dict]:
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM messages WHERE chat_id = ? ORDER BY created_at ASC",
            (chat_id,),
        ).fetchall()
    results = []
    for r in rows:
        d = dict(r)
        d["context"] = json.loads(d["context_json"]) if d["context_json"] else None
        del d["context_json"]
        results.append(d)
    return results
