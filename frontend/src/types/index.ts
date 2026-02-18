/* ── TypeScript type definitions for DocuMind ── */

export interface Document {
    id: string;
    filename: string;
    upload_date: string;
    page_count: number | null;
    chunk_count: number | null;
    status: "processing" | "ready" | "error";
}

export interface Chat {
    id: string;
    title: string | null;
    created_at: string;
    updated_at: string;
}

export interface ChatDetail extends Chat {
    documents: Document[];
}

export interface RetrievedChunk {
    text: string;
    source: "document" | "memory";
    score: number;
    metadata: Record<string, unknown>;
}

export interface Message {
    id: string;
    chat_id: string;
    role: "user" | "assistant";
    content: string;
    created_at: string;
    context: RetrievedChunk[] | null;
}

export type SSEEvent =
    | { type: "context"; data: RetrievedChunk[] }
    | { type: "token"; data: string }
    | { type: "title"; data: string }
    | { type: "done"; data: string };
