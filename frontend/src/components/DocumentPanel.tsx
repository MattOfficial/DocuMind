/* ── Document upload & management panel ── */

import { useRef } from "react";
import { useStore } from "../store/useStore";
import { Upload, FileText, Trash2, CheckCircle, AlertCircle, Loader2, Sun, Moon } from "lucide-react";

export default function DocumentPanel() {
    const { documents, uploadDocument, removeDocument, loadingDocuments, uploadingFile, theme, toggleTheme } = useStore();
    const fileRef = useRef<HTMLInputElement>(null);

    const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const files = e.target.files;
        if (!files) return;
        for (const file of Array.from(files)) {
            try {
                await uploadDocument(file);
            } catch (err) {
                console.error("Upload failed:", err);
            }
        }
        if (fileRef.current) fileRef.current.value = "";
    };

    const statusIcon = (status: string) => {
        switch (status) {
            case "ready":
                return <CheckCircle size={14} className="status-ready" />;
            case "error":
                return <AlertCircle size={14} className="status-error" />;
            default:
                return <Loader2 size={14} className="spin status-processing" />;
        }
    };

    return (
        <div className="document-panel">
            <div className="panel-header">
                <h3>Documents</h3>
                <div style={{ display: "flex", gap: "6px", alignItems: "center" }}>
                    <button className="theme-toggle" onClick={toggleTheme} title="Toggle theme">
                        {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
                    </button>
                    <button
                        className="btn btn-ghost"
                        onClick={() => fileRef.current?.click()}
                        disabled={!!uploadingFile}
                    >
                        <Upload size={16} />
                        Upload
                    </button>
                </div>
                <input
                    ref={fileRef}
                    type="file"
                    accept=".pdf"
                    multiple
                    onChange={handleUpload}
                    style={{ display: "none" }}
                />
            </div>

            {uploadingFile && (
                <div className="upload-overlay">
                    <Loader2 size={18} className="spin" />
                    <span>Ingesting <strong>{uploadingFile}</strong>…</span>
                </div>
            )}

            <div className="document-list">
                {loadingDocuments && <p className="loading-text">Loading…</p>}
                {documents.map((doc) => (
                    <div key={doc.id} className="document-item">
                        <FileText size={16} />
                        <div className="doc-info">
                            <span className="doc-name">{doc.filename}</span>
                            <span className="doc-meta">
                                {statusIcon(doc.status)}
                                {doc.page_count && ` ${doc.page_count} pages`}
                                {doc.chunk_count && ` · ${doc.chunk_count} chunks`}
                            </span>
                        </div>
                        <button
                            className="doc-delete"
                            onClick={() => removeDocument(doc.id)}
                        >
                            <Trash2 size={14} />
                        </button>
                    </div>
                ))}
                {!loadingDocuments && documents.length === 0 && (
                    <p className="empty-hint">No documents uploaded yet.</p>
                )}
            </div>
        </div>
    );
}
