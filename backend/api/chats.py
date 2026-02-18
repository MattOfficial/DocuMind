"""Chat and messaging API endpoints."""

import uuid
import json
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse

from db import models as db
from api.schemas import ChatCreate, ChatOut, ChatDetail, MessageOut, MessageSend
from rag.retrieval import retrieve_context
from rag.generation import generate_response_stream
from rag.memory import store_chat_memory

router = APIRouter(prefix="/api/chats", tags=["chats"])


@router.post("", response_model=ChatOut, status_code=201)
async def create_chat(body: ChatCreate):
    """Create a new chat, optionally associated with documents."""
    chat_id = str(uuid.uuid4())
    chat = db.create_chat(chat_id, body.title, body.document_ids)
    return chat


@router.get("", response_model=list[ChatOut])
async def list_chats():
    """List all chats, newest first."""
    return db.list_chats()


@router.get("/{chat_id}", response_model=ChatDetail)
async def get_chat(chat_id: str):
    """Get chat details including associated documents."""
    chat = db.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found.")
    chat["documents"] = db.get_chat_documents(chat_id)
    return chat


@router.delete("/{chat_id}", status_code=204)
async def delete_chat(chat_id: str):
    """Delete a chat and its messages."""
    if not db.delete_chat(chat_id):
        raise HTTPException(status_code=404, detail="Chat not found.")


@router.post("/{chat_id}/documents", status_code=201)
async def add_document_to_chat(chat_id: str, file: UploadFile = File(...)):
    """Upload a PDF and associate it with this chat."""
    chat = db.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found.")

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    import fitz
    from config import settings
    from rag.ingestion import ingest_document
    from main import get_vector_store

    doc_id = str(uuid.uuid4())
    save_path = settings.UPLOAD_DIR / f"{doc_id}.pdf"
    content = await file.read()
    with open(save_path, "wb") as f:
        f.write(content)

    try:
        pdf = fitz.open(str(save_path))
        page_count = len(pdf)
        pdf.close()
    except Exception:
        page_count = None

    doc = db.create_document(doc_id, file.filename, page_count)

    try:
        chunk_count = ingest_document(
            pdf_path=str(save_path),
            document_id=doc_id,
            filename=file.filename,
            vector_store=get_vector_store(),
        )
        db.update_document_status(doc_id, "ready", chunk_count)
        doc["status"] = "ready"
        doc["chunk_count"] = chunk_count
        doc["page_count"] = page_count
    except Exception as e:
        db.update_document_status(doc_id, "error")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

    # Associate with chat
    db.add_document_to_chat(chat_id, doc_id)

    return doc


@router.get("/{chat_id}/messages", response_model=list[MessageOut])
async def get_messages(chat_id: str):
    """Get all messages for a chat."""
    chat = db.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found.")
    return db.get_messages(chat_id)


@router.post("/{chat_id}/messages")
async def send_message(chat_id: str, body: MessageSend):
    """
    Send a user message and stream the assistant's response via SSE.

    The flow:
    1. Save user message to DB
    2. Retrieve context (document chunks + chat memory)
    3. Stream LLM response
    4. Save assistant message + context metadata
    5. Store chat memory (summarize + embed the turn)
    """
    chat = db.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found.")

    from main import get_vector_store
    vector_store = get_vector_store()

    # 1. Save user message
    user_msg_id = str(uuid.uuid4())
    db.create_message(user_msg_id, chat_id, "user", body.content)

    # 2. Retrieve context
    doc_ids = [d["id"] for d in db.get_chat_documents(chat_id)]
    context = retrieve_context(
        query=body.content,
        vector_store=vector_store,
        document_ids=doc_ids if doc_ids else None,
        chat_id=chat_id,
    )

    # Get recent chat history for conversational continuity
    chat_history = db.get_messages(chat_id)

    # 3-5. Stream response and handle post-processing
    assistant_msg_id = str(uuid.uuid4())

    async def event_stream():
        full_response = []

        # First, send the retrieved context as a metadata event
        context_event = json.dumps({
            "type": "context",
            "data": context,
        })
        yield f"data: {context_event}\n\n"

        # Stream the LLM response
        for chunk in generate_response_stream(body.content, context, chat_history):
            full_response.append(chunk)
            token_event = json.dumps({
                "type": "token",
                "data": chunk,
            })
            yield f"data: {token_event}\n\n"

        # Post-stream: save assistant message and store memory
        assistant_content = "".join(full_response)
        now = datetime.now(timezone.utc).isoformat()

        # Save assistant message with context metadata
        db.create_message(
            assistant_msg_id, chat_id, "assistant", assistant_content,
            context=context,
        )

        # Store chat memory (summarize + embed)
        try:
            store_chat_memory(
                user_message=body.content,
                assistant_message=assistant_content,
                chat_id=chat_id,
                message_id=assistant_msg_id,
                timestamp=now,
                vector_store=vector_store,
            )
        except Exception:
            pass  # Memory storage is best-effort

        # Auto-generate chat title from first message
        if len(chat_history) <= 1:
            title = body.content[:50] + ("..." if len(body.content) > 50 else "")
            db.update_chat_title(chat_id, title)
            title_event = json.dumps({"type": "title", "data": title})
            yield f"data: {title_event}\n\n"

        # Signal completion
        done_event = json.dumps({"type": "done", "data": assistant_msg_id})
        yield f"data: {done_event}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
