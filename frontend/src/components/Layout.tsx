/* ── Main three-panel layout ── */

import { useEffect } from "react";
import { useStore } from "../store/useStore";
import ChatSidebar from "./ChatSidebar";
import ChatView from "./ChatView";
import ContextPanel from "./ContextPanel";
import DocumentPanel from "./DocumentPanel";

export default function Layout() {
    const { fetchDocuments, fetchChats, showContextPanel, showDocumentPanel, theme } = useStore();

    useEffect(() => {
        fetchDocuments();
        fetchChats();
    }, [fetchDocuments, fetchChats]);

    useEffect(() => {
        document.documentElement.setAttribute("data-theme", theme);
    }, [theme]);

    return (
        <div className="app-layout">
            <ChatSidebar />
            <main className="main-area">
                {showDocumentPanel && <DocumentPanel />}
                <ChatView />
            </main>
            {showContextPanel && <ContextPanel />}
        </div>
    );
}
