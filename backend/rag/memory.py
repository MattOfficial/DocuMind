"""Chat memory: summarize turns, embed, and store for future retrieval."""

from openai import OpenAI

from config import settings
from rag.vectorstore import VectorStore


def _get_openai() -> OpenAI:
    return OpenAI(api_key=settings.OPENAI_API_KEY)


def summarize_turn(user_message: str, assistant_message: str) -> str:
    """
    Produce a concise summary of a single chat turn.
    This summary is what gets embedded and stored for future retrieval.
    """
    client = _get_openai()
    response = client.chat.completions.create(
        model=settings.CHAT_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Summarize the following conversation turn in 2-3 sentences. "
                    "Preserve key facts, questions asked, and conclusions reached. "
                    "Write in third person."
                ),
            },
            {
                "role": "user",
                "content": f"User: {user_message}\n\nAssistant: {assistant_message}",
            },
        ],
        temperature=0.3,
        max_tokens=200,
    )
    return response.choices[0].message.content or ""


def embed_and_store_memory(
    summary: str,
    chat_id: str,
    message_id: str,
    timestamp: str,
    vector_store: VectorStore,
) -> None:
    """Embed a chat turn summary and store it in the chat_memory collection."""
    client = _get_openai()

    # Embed the summary
    emb_response = client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=[summary],
    )
    embedding = emb_response.data[0].embedding

    collection = vector_store.get_or_create_collection("chat_memory")
    memory_id = f"memory_{chat_id}_{message_id}"

    collection.add(
        ids=[memory_id],
        embeddings=[embedding],
        documents=[summary],
        metadatas=[{
            "chat_id": chat_id,
            "message_id": message_id,
            "timestamp": timestamp,
        }],
    )


def store_chat_memory(
    user_message: str,
    assistant_message: str,
    chat_id: str,
    message_id: str,
    timestamp: str,
    vector_store: VectorStore,
) -> str:
    """
    Full memory pipeline for a single turn:
    1. Summarize the turn
    2. Embed the summary
    3. Store in chat_memory collection

    Returns the generated summary.
    """
    summary = summarize_turn(user_message, assistant_message)
    embed_and_store_memory(summary, chat_id, message_id, timestamp, vector_store)
    return summary
