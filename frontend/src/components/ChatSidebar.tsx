/* ── Chat history sidebar ── */

import { useStore } from "../store/useStore";
import {
    MessageSquarePlus,
    MessageSquare,
    Trash2,
    FileText,
    Eye,
} from "lucide-react";

export default function ChatSidebar() {
    const {
        chats,
        activeChatId,
        selectChat,
        createChat,
        removeChat,
        documents,
        toggleContextPanel,
        showContextPanel,
        toggleDocumentPanel,
        showDocumentPanel,
    } = useStore();

    const handleNewChat = async () => {
        const docIds = documents.filter((d) => d.status === "ready").map((d) => d.id);
        await createChat(docIds);
    };

    return (
        <aside className="sidebar">
            <div className="sidebar-header">
                <h1 className="logo">
                    <FileText size={22} />
                    DocuMind
                </h1>
            </div>

            <button className="btn btn-primary new-chat-btn" onClick={handleNewChat}>
                <MessageSquarePlus size={18} />
                New Chat
            </button>

            <div className="sidebar-toggles">
                <button
                    className={`btn btn-ghost ${showDocumentPanel ? "active" : ""}`}
                    onClick={toggleDocumentPanel}
                    title="Toggle documents panel"
                >
                    <FileText size={16} />
                    Documents
                </button>
                <button
                    className={`btn btn-ghost ${showContextPanel ? "active" : ""}`}
                    onClick={toggleContextPanel}
                    title="Toggle RAG context panel"
                >
                    <Eye size={16} />
                    Context
                </button>
            </div>

            <nav className="chat-list">
                {chats.map((chat) => (
                    <div
                        key={chat.id}
                        className={`chat-item ${chat.id === activeChatId ? "active" : ""}`}
                        onClick={() => selectChat(chat.id)}
                    >
                        <MessageSquare size={16} />
                        <span className="chat-title">{chat.title || "New Chat"}</span>
                        <button
                            className="chat-delete"
                            onClick={(e) => {
                                e.stopPropagation();
                                removeChat(chat.id);
                            }}
                        >
                            <Trash2 size={14} />
                        </button>
                    </div>
                ))}
                {chats.length === 0 && (
                    <p className="empty-hint">No chats yet. Upload a document and start chatting!</p>
                )}
            </nav>
        </aside>
    );
}
