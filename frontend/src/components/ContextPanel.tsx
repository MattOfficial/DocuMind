/* ── RAG transparency panel — shows retrieved context for each response ── */

import { useStore } from "../store/useStore";
import { Database, BrainCircuit, X } from "lucide-react";

export default function ContextPanel() {
    const { lastContext, toggleContextPanel } = useStore();

    const docChunks = lastContext.filter((c) => c.source === "document");
    const memoryChunks = lastContext.filter((c) => c.source === "memory");

    return (
        <aside className="context-panel">
            <div className="panel-header">
                <h3>RAG Context</h3>
                <button className="btn btn-ghost" onClick={toggleContextPanel}>
                    <X size={16} />
                </button>
            </div>

            {lastContext.length === 0 ? (
                <div className="empty-hint">
                    <p>Send a message to see what context the RAG pipeline retrieves.</p>
                </div>
            ) : (
                <div className="context-list">
                    {docChunks.length > 0 && (
                        <section>
                            <h4 className="context-section-title">
                                <Database size={16} />
                                Document Chunks ({docChunks.length})
                            </h4>
                            {docChunks.map((chunk, i) => (
                                <div key={i} className="context-card">
                                    <div className="context-meta">
                                        <span className="context-source">
                                            {(chunk.metadata as Record<string, unknown>).filename as string || "document"}
                                        </span>
                                        <span className="context-score">
                                            {(chunk.score * 100).toFixed(0)}% match
                                        </span>
                                    </div>
                                    <p className="context-text">{chunk.text.slice(0, 300)}…</p>
                                    {(chunk.metadata as Record<string, unknown>).page_number && (
                                        <span className="context-page">
                                            Page {(chunk.metadata as Record<string, unknown>).page_number as number}
                                        </span>
                                    )}
                                </div>
                            ))}
                        </section>
                    )}

                    {memoryChunks.length > 0 && (
                        <section>
                            <h4 className="context-section-title">
                                <BrainCircuit size={16} />
                                Chat Memory ({memoryChunks.length})
                            </h4>
                            {memoryChunks.map((chunk, i) => (
                                <div key={i} className="context-card memory">
                                    <div className="context-meta">
                                        <span className="context-source">past conversation</span>
                                        <span className="context-score">
                                            {(chunk.score * 100).toFixed(0)}% match
                                        </span>
                                    </div>
                                    <p className="context-text">{chunk.text}</p>
                                </div>
                            ))}
                        </section>
                    )}
                </div>
            )}
        </aside>
    );
}
