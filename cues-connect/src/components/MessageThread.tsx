"use client";

import { useEffect, useRef, useState } from "react";

type Message = {
  id: string;
  body: string;
  createdAt: string;
  sender: { id: string; name: string };
};

export default function MessageThread({
  conversationId,
  currentUserId,
  initialMessages,
}: {
  conversationId: string;
  currentUserId: string;
  initialMessages: Message[];
}) {
  const [messages, setMessages] = useState<Message[]>(initialMessages);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const latestTimestamp = useRef<string | undefined>(
    initialMessages.at(-1)?.createdAt
  );

  useEffect(() => {
    const poll = async () => {
      const url = new URL(
        `/api/conversations/${conversationId}/messages`,
        window.location.origin
      );
      if (latestTimestamp.current) {
        url.searchParams.set("after", latestTimestamp.current);
      }
      const res = await fetch(url.toString());
      if (!res.ok) return;
      const data = await res.json();
      if (data.messages?.length) {
        setMessages((prev) => [...prev, ...data.messages]);
        latestTimestamp.current = data.messages.at(-1).createdAt;
      }
    };

    const interval = setInterval(poll, 3000);
    return () => clearInterval(interval);
  }, [conversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text) return;

    setSending(true);
    setDraft("");

    const res = await fetch(`/api/conversations/${conversationId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ body: text }),
    });

    if (res.ok) {
      const data = await res.json();
      setMessages((prev) => [...prev, data.message]);
      latestTimestamp.current = data.message.createdAt;
    }
    setSending(false);
  };

  return (
    <div className="flex flex-col flex-1 min-h-0">
      <div className="flex-1 min-h-0 overflow-y-auto flex flex-col gap-2 px-1 py-2">
        {messages.map((m) => {
          const mine = m.sender.id === currentUserId;
          return (
            <div
              key={m.id}
              className={`max-w-[75%] px-4 py-2 rounded-2xl text-sm ${
                mine
                  ? "self-end bg-stage-purple text-white rounded-br-sm"
                  : "self-start bg-white border border-border-rule text-velvet-night rounded-bl-sm"
              }`}
            >
              {m.body}
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={handleSend} className="flex gap-2 pt-3 border-t border-border-rule">
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Write a message..."
          className="flex-1 border border-border-rule rounded-full px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-stage-purple"
        />
        <button
          type="submit"
          disabled={sending || !draft.trim()}
          className="bg-stage-purple text-white font-bold rounded-full px-5 py-2 text-sm hover:brightness-110 transition disabled:opacity-50 cursor-pointer"
        >
          Send
        </button>
      </form>
    </div>
  );
}
