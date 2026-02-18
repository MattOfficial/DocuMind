/* ── Main chat area ── */

import { useState, useRef, useEffect } from "react";
import { useStore } from "../store/useStore";
import MessageBubble from "./MessageBubble";
import { Send, Loader2, Paperclip } from "lucide-react";

export default function ChatView() {
    const {
        activeChatId,
        messages,
        streamingContent,
        isStreaming,
        sendMessage,
        attachDocumentToChat,
        uploadingFile,
    } = useStore();

    const [input, setInput] = useState("");
    const bottomRef = useRef<HTMLDivElement>(null);
    const attachRef = useRef<HTMLInputElement>(null);

    // Auto-scroll on new content
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, streamingContent]);

    const handleSend = async () => {
        const trimmed = input.trim();
        if (!trimmed || isStreaming || !activeChatId) return;
        setInput("");
        await sendMessage(trimmed);
    };

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const handleAttach = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const files = e.target.files;
        if (!files) return;
        for (const file of Array.from(files)) {
            try {
                await attachDocumentToChat(file);
            } catch (err) {
                console.error("Attach failed:", err);
            }
        }
        if (attachRef.current) attachRef.current.value = "";
    };

    if (!activeChatId) {
        return (
            <div className="chat-area empty-state">
                <div className="empty-state-content">
                    <div className="empty-icon">💬</div>
                    <h2>Welcome to DocuMind</h2>
                    <p>
                        Upload a PDF document and start a new chat to begin querying your
                        documents with AI-powered retrieval.
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className="chat-area">
            <div className="messages-container">
                {messages.map((msg) => (
                    <MessageBubble key={msg.id} role={msg.role} content={msg.content} />
                ))}
                {isStreaming && streamingContent && (
                    <MessageBubble role="assistant" content={streamingContent} isStreaming />
                )}
                <div ref={bottomRef} />
            </div>

            <form className="chat-input-bar" onSubmit={(e) => { e.preventDefault(); handleSend(); }}>
                <button
                    type="button"
                    className="btn-attach"
                    onClick={() => attachRef.current?.click()}
                    disabled={!!uploadingFile}
                    title="Attach PDF to this chat"
                >
                    {uploadingFile ? <Loader2 size={20} className="spin" /> : <Paperclip size={20} />}
                </button>
                <input
                    ref={attachRef}
                    type="file"
                    accept=".pdf"
                    multiple
                    onChange={handleAttach}
                    style={{ display: "none" }}
                />
                <textarea
                    className="chat-input"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={handleKeyDown}
                    placeholder="Ask about your documents..."
                    rows={1}
                    disabled={isStreaming}
                />
                <button
                    className="btn btn-send"
                    type="submit"
                    disabled={!input.trim() || isStreaming}
                >
                    {isStreaming ? <Loader2 size={20} className="spin" /> : <Send size={20} />}
                </button>
            </form>
        </div>
    );
}
