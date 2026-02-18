/* ── Zustand global store ── */

import { create } from "zustand";
import type { Document, Chat, Message, RetrievedChunk } from "../types";
import * as api from "../api/client";

interface AppState {
    // ─ Documents
    documents: Document[];
    loadingDocuments: boolean;
    uploadingFile: string | null;
    fetchDocuments: () => Promise<void>;
    uploadDocument: (file: File) => Promise<void>;
    removeDocument: (id: string) => Promise<void>;

    // ─ Chats
    chats: Chat[];
    activeChatId: string | null;
    fetchChats: () => Promise<void>;
    createChat: (docIds: string[]) => Promise<string>;
    selectChat: (id: string) => void;
    removeChat: (id: string) => Promise<void>;
    attachDocumentToChat: (file: File) => Promise<void>;

    // ─ Messages
    messages: Message[];
    streamingContent: string;
    isStreaming: boolean;
    lastContext: RetrievedChunk[];
    fetchMessages: (chatId: string) => Promise<void>;
    sendMessage: (content: string) => Promise<void>;

    // ─ UI
    showContextPanel: boolean;
    toggleContextPanel: () => void;
    showDocumentPanel: boolean;
    toggleDocumentPanel: () => void;
    theme: "dark" | "light";
    toggleTheme: () => void;
}

export const useStore = create<AppState>((set, get) => ({
    // ─ Documents ─────────────────────────────────────────────────────
    documents: [],
    loadingDocuments: false,
    uploadingFile: null,

    fetchDocuments: async () => {
        set({ loadingDocuments: true });
        try {
            const documents = await api.listDocuments();
            set({ documents });
        } finally {
            set({ loadingDocuments: false });
        }
    },

    uploadDocument: async (file: File) => {
        set({ uploadingFile: file.name });
        try {
            const doc = await api.uploadDocument(file);
            set((s) => ({ documents: [doc, ...s.documents] }));
        } finally {
            set({ uploadingFile: null });
        }
    },

    removeDocument: async (id: string) => {
        await api.deleteDocument(id);
        set((s) => ({ documents: s.documents.filter((d) => d.id !== id) }));
    },

    // ─ Chats ─────────────────────────────────────────────────────────
    chats: [],
    activeChatId: null,

    fetchChats: async () => {
        const chats = await api.listChats();
        set({ chats });
    },

    createChat: async (docIds: string[]) => {
        const chat = await api.createChat(undefined, docIds);
        set((s) => ({ chats: [chat, ...s.chats], activeChatId: chat.id, messages: [] }));
        return chat.id;
    },

    selectChat: (id: string) => {
        set({ activeChatId: id, messages: [], streamingContent: "", lastContext: [] });
        get().fetchMessages(id);
    },

    removeChat: async (id: string) => {
        await api.deleteChat(id);
        set((s) => ({
            chats: s.chats.filter((c) => c.id !== id),
            ...(s.activeChatId === id ? { activeChatId: null, messages: [] } : {}),
        }));
    },

    attachDocumentToChat: async (file: File) => {
        const { activeChatId } = get();
        if (!activeChatId) return;
        set({ uploadingFile: file.name });
        try {
            const doc = await api.addDocumentToChat(activeChatId, file);
            set((s) => ({ documents: [doc, ...s.documents] }));
        } finally {
            set({ uploadingFile: null });
        }
    },

    // ─ Messages ──────────────────────────────────────────────────────
    messages: [],
    streamingContent: "",
    isStreaming: false,
    lastContext: [],

    fetchMessages: async (chatId: string) => {
        const messages = await api.getMessages(chatId);
        set({ messages });
    },

    sendMessage: async (content: string) => {
        const { activeChatId } = get();
        if (!activeChatId) return;

        // Optimistic user message
        const tempUserMsg: Message = {
            id: `temp-${Date.now()}`,
            chat_id: activeChatId,
            role: "user",
            content,
            created_at: new Date().toISOString(),
            context: null,
        };
        set((s) => ({
            messages: [...s.messages, tempUserMsg],
            isStreaming: true,
            streamingContent: "",
            lastContext: [],
        }));

        let fullContent = "";
        let context: RetrievedChunk[] = [];

        await api.sendMessage(activeChatId, content, (event) => {
            switch (event.type) {
                case "context":
                    context = event.data;
                    set({ lastContext: event.data });
                    break;
                case "token":
                    fullContent += event.data;
                    set({ streamingContent: fullContent });
                    break;
                case "title": {
                    const title = event.data;
                    set((s) => ({
                        chats: s.chats.map((c) =>
                            c.id === activeChatId ? { ...c, title } : c
                        ),
                    }));
                    break;
                }
                case "done": {
                    const assistantMsg: Message = {
                        id: event.data,
                        chat_id: activeChatId,
                        role: "assistant",
                        content: fullContent,
                        created_at: new Date().toISOString(),
                        context,
                    };
                    set((s) => ({
                        messages: [...s.messages, assistantMsg],
                        isStreaming: false,
                        streamingContent: "",
                    }));
                    break;
                }
            }
        });
    },

    // ─ UI ────────────────────────────────────────────────────────────
    showContextPanel: false,
    toggleContextPanel: () => set((s) => ({ showContextPanel: !s.showContextPanel })),
    showDocumentPanel: true,
    toggleDocumentPanel: () => set((s) => ({ showDocumentPanel: !s.showDocumentPanel })),
    theme: (localStorage.getItem("documind-theme") as "dark" | "light") || "dark",
    toggleTheme: () =>
        set((s) => {
            const next = s.theme === "dark" ? "light" : "dark";
            localStorage.setItem("documind-theme", next);
            return { theme: next };
        }),
}));
