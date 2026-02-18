"""Retrieval: query document chunks and chat memory, merge results."""

from openai import OpenAI

from config import settings
from rag.vectorstore import VectorStore


def _get_openai() -> OpenAI:
    return OpenAI(api_key=settings.OPENAI_API_KEY)


def _embed_query(query: str) -> list[float]:
    client = _get_openai()
    response = client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=[query],
    )
    return response.data[0].embedding


def retrieve_document_chunks(
    query: str,
    vector_store: VectorStore,
    document_ids: list[str] | None = None,
    top_k: int | None = None,
) -> list[dict]:
    """
    Search the document_chunks collection for relevant chunks.

    Optionally filter by document_ids to scope retrieval to specific documents.
    """
    top_k = top_k or settings.DOC_TOP_K
    collection = vector_store.get_or_create_collection("document_chunks")

    if collection.count() == 0:
        return []

    query_embedding = _embed_query(query)

    where_filter = None
    if document_ids and len(document_ids) == 1:
        where_filter = {"document_id": document_ids[0]}
    elif document_ids and len(document_ids) > 1:
        where_filter = {"document_id": {"$in": document_ids}}

    results = collection.query(
        query_embedding=query_embedding,
        n_results=top_k,
        where=where_filter,
    )

    chunks = []
    if results["documents"] and results["documents"][0]:
        for i, doc_text in enumerate(results["documents"][0]):
            distance = results["distances"][0][i] if results["distances"] else 0
            # Distance is 1 - cosine_similarity, so similarity = 1 - distance
            score = 1 - distance
            metadata = results["metadatas"][0][i] if results["metadatas"] else {}

            chunks.append({
                "text": doc_text,
                "source": "document",
                "score": round(score, 4),
                "metadata": {
                    "document_id": metadata.get("document_id", ""),
                    "filename": metadata.get("filename", ""),
                    "page_number": metadata.get("page_number", 0),
                    "chunk_index": metadata.get("chunk_index", 0),
                },
            })

    return chunks


def retrieve_chat_memory(
    query: str,
    vector_store: VectorStore,
    chat_id: str | None = None,
    top_k: int | None = None,
) -> list[dict]:
    """
    Search the chat_memory collection for relevant past conversation summaries.

    Optionally filter by chat_id to scope to the current conversation.
    """
    top_k = top_k or settings.MEMORY_TOP_K
    collection = vector_store.get_or_create_collection("chat_memory")

    # Check if collection has any entries
    if collection.count() == 0:
        return []

    query_embedding = _embed_query(query)

    where_filter = None
    if chat_id:
        where_filter = {"chat_id": chat_id}

    results = collection.query(
        query_embedding=query_embedding,
        n_results=min(top_k, collection.count()),
        where=where_filter,
    )

    memories = []
    if results["documents"] and results["documents"][0]:
        for i, doc_text in enumerate(results["documents"][0]):
            distance = results["distances"][0][i] if results["distances"] else 0
            score = 1 - distance
            metadata = results["metadatas"][0][i] if results["metadatas"] else {}

            memories.append({
                "text": doc_text,
                "source": "memory",
                "score": round(score, 4),
                "metadata": {
                    "chat_id": metadata.get("chat_id", ""),
                    "message_id": metadata.get("message_id", ""),
                    "timestamp": metadata.get("timestamp", ""),
                },
            })

    return memories


def retrieve_context(
    query: str,
    vector_store: VectorStore,
    document_ids: list[str] | None = None,
    chat_id: str | None = None,
) -> list[dict]:
    """
    Retrieve relevant context from BOTH document chunks and chat memory.
    Results are merged and sorted by relevance score (descending).
    """
    doc_chunks = retrieve_document_chunks(query, vector_store, document_ids)
    memories = retrieve_chat_memory(query, vector_store, chat_id)

    # Merge and sort by score
    all_context = doc_chunks + memories
    all_context.sort(key=lambda x: x["score"], reverse=True)

    return all_context
