/* ── Individual message bubble ── */

import ReactMarkdown from "react-markdown";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";
import { oneLight } from "react-syntax-highlighter/dist/esm/styles/prism";
import { Bot, User } from "lucide-react";
import { useStore } from "../store/useStore";

interface Props {
    role: "user" | "assistant";
    content: string;
    isStreaming?: boolean;
}

export default function MessageBubble({ role, content, isStreaming }: Props) {
    const theme = useStore((s) => s.theme);

    return (
        <div className={`message ${role}`}>
            <div className="message-avatar">
                {role === "assistant" ? <Bot size={20} /> : <User size={20} />}
            </div>
            <div className="message-body">
                <div className="message-role">{role === "assistant" ? "DocuMind" : "You"}</div>
                <div className="message-content">
                    {role === "assistant" ? (
                        <ReactMarkdown
                            components={{
                                code({ className, children, ...props }) {
                                    const match = /language-(\w+)/.exec(className || "");
                                    const codeString = String(children).replace(/\n$/, "");

                                    if (match) {
                                        return (
                                            <SyntaxHighlighter
                                                style={theme === "dark" ? oneDark : oneLight}
                                                language={match[1]}
                                                PreTag="div"
                                                customStyle={{
                                                    borderRadius: "8px",
                                                    margin: "8px 0",
                                                    fontSize: "0.85rem",
                                                }}
                                            >
                                                {codeString}
                                            </SyntaxHighlighter>
                                        );
                                    }

                                    return (
                                        <code className={className} {...props}>
                                            {children}
                                        </code>
                                    );
                                },
                            }}
                        >
                            {content}
                        </ReactMarkdown>
                    ) : (
                        <p>{content}</p>
                    )}
                    {isStreaming && <span className="cursor-blink">▊</span>}
                </div>
            </div>
        </div>
    );
}
