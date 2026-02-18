/* ── API client — typed fetch wrappers + SSE reader ── */

import type { Document, Chat, ChatDetail, Message, SSEEvent } from "../types";

const BASE_URL = "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await fetch(`${BASE_URL}${path}`, {
        headers: { "Content-Type": "application/json" },
        ...init,
    });
    if (!res.ok) {
        const body = await res.text();
        throw new Error(`API error ${res.status}: ${body}`);
    }
    if (res.status === 204) return undefined as T;
    return res.json();
}

// ── Documents ──────────────────────────────────────────────────────

export async function uploadDocument(file: File): Promise<Document> {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${BASE_URL}/api/documents`, {
        method: "POST",
        body: form,
    });
    if (!res.ok) {
        const body = await res.text();
        throw new Error(`Upload failed: ${body}`);
    }
    return res.json();
}

export async function listDocuments(): Promise<Document[]> {
    return request("/api/documents");
}

export async function deleteDocument(id: string): Promise<void> {
    return request(`/api/documents/${id}`, { method: "DELETE" });
}

// ── Chats ──────────────────────────────────────────────────────────

export async function createChat(
    title?: string,
    documentIds?: string[]
): Promise<Chat> {
    return request("/api/chats", {
        method: "POST",
        body: JSON.stringify({
            title: title || null,
            document_ids: documentIds || [],
        }),
    });
}

export async function listChats(): Promise<Chat[]> {
    return request("/api/chats");
}

export async function getChat(id: string): Promise<ChatDetail> {
    return request(`/api/chats/${id}`);
}

export async function deleteChat(id: string): Promise<void> {
    return request(`/api/chats/${id}`, { method: "DELETE" });
}

export async function addDocumentToChat(chatId: string, file: File): Promise<Document> {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${BASE_URL}/api/chats/${chatId}/documents`, {
        method: "POST",
        body: form,
    });
    if (!res.ok) {
        const body = await res.text();
        throw new Error(`Upload failed: ${body}`);
    }
    return res.json();
}

// ── Messages ───────────────────────────────────────────────────────

export async function getMessages(chatId: string): Promise<Message[]> {
    return request(`/api/chats/${chatId}/messages`);
}

/**
 * Send a message and consume the SSE stream.
 * Calls `onEvent` for each parsed event.
 */
export async function sendMessage(
    chatId: string,
    content: string,
    onEvent: (event: SSEEvent) => void,
    signal?: AbortSignal
): Promise<void> {
    const res = await fetch(`${BASE_URL}/api/chats/${chatId}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content }),
        signal,
    });

    if (!res.ok || !res.body) {
        throw new Error(`Send failed: ${res.status}`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
            if (line.startsWith("data: ")) {
                try {
                    const event: SSEEvent = JSON.parse(line.slice(6));
                    onEvent(event);
                } catch {
                    // skip malformed events
                }
            }
        }
    }
}
