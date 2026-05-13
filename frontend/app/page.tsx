"use client";

import { useState, useCallback } from "react";
import { ChatWindow, Message } from "@/components/ChatWindow";
import { ChatInput } from "@/components/ChatInput";
import { Toast } from "@/components/Toast";
import { DocumentUpload } from "@/components/DocumentUpload";
import { sendMessage } from "@/lib/api";

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const handleSend = useCallback(async (query: string) => {
    setMessages((prev) => [
      ...prev,
      { role: "user", content: query },
      { role: "assistant", content: "", loading: true },
    ]);
    setLoading(true);

    try {
      const data = await sendMessage(query);

      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: "assistant",
          content: data.answer,
          citations: data.citations,
          escalated: data.needs_escalation,
          loading: false,
        };
        return updated;
      });

      if (data.needs_escalation) {
        const ticketId = data.escalation?.ticket_id;
        setToast(
          ticketId
            ? `Support ticket created via n8n (ID: ${ticketId})`
            : "Support ticket created via n8n"
        );
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "Something went wrong.";
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: "assistant",
          content: `Error: ${message}`,
          loading: false,
        };
        return updated;
      });
    } finally {
      setLoading(false);
    }
  }, []);

  return (
    <main className="flex h-screen flex-col bg-gray-50">
      <header className="border-b border-gray-200 bg-white px-6 py-4 shadow-sm">
        <h1 className="text-xl font-semibold text-gray-800">RAG Helpdesk</h1>
        <p className="text-xs text-gray-500 mt-0.5">Ask questions about your documents</p>
      </header>

      <div className="flex flex-1 overflow-hidden">
        <DocumentUpload />
        <div className="flex flex-1 flex-col overflow-hidden">
          <ChatWindow messages={messages} />
          <ChatInput onSend={handleSend} disabled={loading} />
        </div>
      </div>

      {toast && <Toast message={toast} onClose={() => setToast(null)} />}
    </main>
  );
}
