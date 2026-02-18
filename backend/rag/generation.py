"""Prompt construction and LLM response generation (streaming)."""

import json
from collections.abc import Generator
from openai import OpenAI

from config import settings


def _get_openai() -> OpenAI:
    return OpenAI(api_key=settings.OPENAI_API_KEY)


SYSTEM_PROMPT = """You are DocuMind, an intelligent document assistant. You help users understand and query their uploaded documents.

You have access to two types of context:

1. **Document Chunks** — excerpts from the user's uploaded PDF documents, retrieved based on semantic similarity to the user's question.
2. **Chat Memory** — summaries of previous conversation turns, also retrieved semantically.

## Rules
- Ground your answers in the provided context. If the context doesn't contain enough information, say so honestly.
- Cite specific document sections when referencing them (e.g., "According to page 3 of the document...").
- When using chat memory, acknowledge it naturally (e.g., "As we discussed earlier...").
- Be concise, precise, and helpful.
- If no relevant context is found, you may still answer using general knowledge, but clearly disclose this."""


def build_context_block(context: list[dict]) -> str:
    """Format retrieved context into a structured block for the prompt."""
    if not context:
        return "No relevant context was retrieved."

    sections = []

    doc_chunks = [c for c in context if c["source"] == "document"]
    memory_chunks = [c for c in context if c["source"] == "memory"]

    if doc_chunks:
        sections.append("### Retrieved Document Chunks")
        for i, chunk in enumerate(doc_chunks, 1):
            meta = chunk.get("metadata", {})
            filename = meta.get("filename", "unknown")
            page = meta.get("page_number", "?")
            score = chunk.get("score", 0)
            sections.append(
                f"\n**[{i}]** _{filename}_ (page {page}, relevance: {score:.2f})\n"
                f"```\n{chunk['text'][:500]}\n```"
            )

    if memory_chunks:
        sections.append("\n### Retrieved Chat Memory")
        for i, mem in enumerate(memory_chunks, 1):
            score = mem.get("score", 0)
            sections.append(
                f"\n**[Memory {i}]** (relevance: {score:.2f})\n"
                f"{mem['text']}"
            )

    return "\n".join(sections)


def generate_response_stream(
    user_message: str,
    context: list[dict],
    chat_history: list[dict] | None = None,
) -> Generator[str, None, None]:
    """
    Build the full prompt and stream the LLM response.

    Yields chunks of the response text as they arrive.
    """
    client = _get_openai()

    context_block = build_context_block(context)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": f"## Retrieved Context\n\n{context_block}"},
    ]

    # Add recent chat history (last 6 messages for immediate conversational context)
    if chat_history:
        recent = chat_history[-6:]
        for msg in recent:
            messages.append({
                "role": msg["role"],
                "content": msg["content"],
            })

    messages.append({"role": "user", "content": user_message})

    stream = client.chat.completions.create(
        model=settings.CHAT_MODEL,
        messages=messages,
        temperature=0.7,
        max_tokens=2000,
        stream=True,
    )

    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
