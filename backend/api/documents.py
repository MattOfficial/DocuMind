"""Document management API endpoints."""

import uuid
import os

import fitz  # PyMuPDF
from fastapi import APIRouter, UploadFile, File, HTTPException

from config import settings
from db import models as db
from api.schemas import DocumentOut

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("", response_model=DocumentOut, status_code=201)
async def upload_document(file: UploadFile = File(...)):
    """Upload a PDF document for ingestion."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    doc_id = str(uuid.uuid4())
    save_path = settings.UPLOAD_DIR / f"{doc_id}.pdf"

    # Save file to disk
    content = await file.read()
    with open(save_path, "wb") as f:
        f.write(content)

    # Get page count
    try:
        pdf = fitz.open(str(save_path))
        page_count = len(pdf)
        pdf.close()
    except Exception:
        page_count = None

    # Create DB record
    doc = db.create_document(doc_id, file.filename, page_count)

    # Trigger ingestion
    from main import get_vector_store
    from rag.ingestion import ingest_document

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

    return doc


@router.get("", response_model=list[DocumentOut])
async def list_documents():
    """List all uploaded documents."""
    return db.list_documents()


@router.get("/{doc_id}", response_model=DocumentOut)
async def get_document(doc_id: str):
    """Get a specific document by ID."""
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


@router.delete("/{doc_id}", status_code=204)
async def delete_document(doc_id: str):
    """Delete a document and its chunks from the vector store."""
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    # Remove from VectorStore
    from main import get_vector_store
    try:
        collection = get_vector_store().get_or_create_collection("document_chunks")
        chunk_ids = collection.get(where={"document_id": doc_id})["ids"]
        if chunk_ids:
            collection.delete(ids=chunk_ids)
    except Exception:
        pass  # Best-effort vector cleanup

    # Remove PDF file
    pdf_path = settings.UPLOAD_DIR / f"{doc_id}.pdf"
    if pdf_path.exists():
        os.remove(pdf_path)

    # Remove from DB
    db.delete_document(doc_id)
