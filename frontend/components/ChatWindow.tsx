"use client";

import { useEffect, useRef } from "react";
import { Citation } from "@/lib/api";

export interface Message {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  escalated?: boolean;
  loading?: boolean;
}

interface ChatWindowProps {
  messages: Message[];
}

function CitationBadge({ citation }: { citation: Citation }) {
  return (
    <span className="inline-block rounded bg-indigo-50 px-2 py-0.5 text-xs text-indigo-700 border border-indigo-200">
      {citation.source}, p.{citation.page}
    </span>
  );
}

function AssistantBubble({ msg }: { msg: Message }) {
  return (
    <div className="flex flex-col gap-1 max-w-[80%]">
      <div className="rounded-2xl rounded-tl-sm bg-white border border-gray-200 px-4 py-3 text-sm text-gray-800 shadow-sm">
        {msg.loading ? (
          <span className="flex gap-1 items-center text-gray-400">
            <span className="animate-bounce">●</span>
            <span className="animate-bounce [animation-delay:0.15s]">●</span>
            <span className="animate-bounce [animation-delay:0.3s]">●</span>
          </span>
        ) : (
          msg.content
        )}
      </div>
      {!msg.loading && msg.citations && msg.citations.length > 0 && (
        <div className="flex flex-wrap gap-1 pl-1">
          {msg.citations.map((c, i) => (
            <CitationBadge key={i} citation={c} />
          ))}
        </div>
      )}
    </div>
  );
}

export function ChatWindow({ messages }: ChatWindowProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (messages.length === 0) {
    return (
      <div className="flex flex-1 items-center justify-center text-gray-400 text-sm">
        Ask anything about your documents to get started.
      </div>
    );
  }

  return (
    <div className="flex flex-1 flex-col gap-4 overflow-y-auto px-4 py-6">
      {messages.map((msg, i) =>
        msg.role === "user" ? (
          <div key={i} className="flex justify-end">
            <div className="max-w-[80%] rounded-2xl rounded-tr-sm bg-indigo-600 px-4 py-3 text-sm text-white shadow-sm">
              {msg.content}
            </div>
          </div>
        ) : (
          <div key={i} className="flex justify-start">
            <AssistantBubble msg={msg} />
          </div>
        )
      )}
      <div ref={bottomRef} />
    </div>
  );
}
