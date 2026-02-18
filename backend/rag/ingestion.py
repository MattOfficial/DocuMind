"""PDF ingestion pipeline: extract text → chunk → embed → store in VectorStore."""

import fitz  # PyMuPDF
from openai import OpenAI

from config import settings
from rag.vectorstore import VectorStore


def _get_openai() -> OpenAI:
    return OpenAI(api_key=settings.OPENAI_API_KEY)


def extract_text_from_pdf(pdf_path: str) -> list[dict]:
    """Return a list of {'page': int, 'text': str} for each page."""
    doc = fitz.open(pdf_path)
    pages = []
    for i, page in enumerate(doc):
        text = page.get_text()
        if text.strip():
            pages.append({"page": i + 1, "text": text})
    doc.close()
    return pages


def chunk_text(pages: list[dict], chunk_size: int = 2000, overlap: int = 200) -> list[dict]:
    """
    Split page text into overlapping chunks.

    Uses character-level splitting (≈ tokens × 4).
    Each chunk carries page_number and chunk_index metadata.
    """
    chunks: list[dict] = []
    chunk_idx = 0

    for page_info in pages:
        text = page_info["text"]
        page_num = page_info["page"]
        start = 0

        while start < len(text):
            end = start + chunk_size
            chunk_text_slice = text[start:end]

            if chunk_text_slice.strip():
                chunks.append({
                    "text": chunk_text_slice,
                    "page_number": page_num,
                    "chunk_index": chunk_idx,
                })
                chunk_idx += 1

            start += chunk_size - overlap

    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts using OpenAI embeddings API."""
    client = _get_openai()
    response = client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=texts,
    )
    return [item.embedding for item in response.data]


def ingest_document(
    pdf_path: str,
    document_id: str,
    filename: str,
    vector_store: VectorStore,
) -> int:
    """
    Full ingestion pipeline:
    1. Extract text from PDF
    2. Chunk the text
    3. Embed chunks
    4. Store in VectorStore

    Returns the number of chunks created.
    """
    # Extract
    pages = extract_text_from_pdf(pdf_path)

    # Chunk
    chunks = chunk_text(pages)

    if not chunks:
        return 0

    # Embed (batch in groups of 100 for API limits)
    collection = vector_store.get_or_create_collection("document_chunks")
    batch_size = 100

    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        texts = [c["text"] for c in batch]
        embeddings = embed_texts(texts)

        ids = [f"{document_id}_chunk_{c['chunk_index']}" for c in batch]
        metadatas = [
            {
                "document_id": document_id,
                "filename": filename,
                "page_number": c["page_number"],
                "chunk_index": c["chunk_index"],
            }
            for c in batch
        ]

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

    return len(chunks)
