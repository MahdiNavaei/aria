"use client";

import React, { useState, useRef, useEffect } from "react";
import { cn } from "@/lib/utils";
import { Send, Loader2, Bot, User } from "lucide-react";
import { useChatStore } from "@/stores/chat-store";
import { useI18n } from "@/lib/i18n/client";

interface ChatPanelProps {
  onSend: (message: string) => void;
  className?: string;
}

export function ChatPanel({ onSend, className }: ChatPanelProps) {
  const { locale } = useI18n();
  const { messages, isProcessing } = useChatStore();
  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages.length]);

  const handleSend = () => {
    const trimmed = input.trim();
    if (!trimmed || isProcessing) return;
    onSend(trimmed);
    setInput("");
  };

  return (
    <div className={cn("flex flex-col rounded-lg border border-border bg-card", className)}>
      <div className="p-3 border-b border-border">
        <h3 className="text-sm font-semibold">{locale === "fa" ? "چت" : "Chat"}</h3>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-3 space-y-3" style={{ maxHeight: "300px" }}>
        {messages.length === 0 && (
          <div className="text-center text-sm text-muted-foreground py-8">
            {locale === "fa" ? "یک گفتگو با ARIA شروع کنید" : "Start a conversation with ARIA"}
          </div>
        )}
        {messages.map((msg) => (
          <div key={msg.id} className={cn("flex gap-2", msg.role === "user" ? "justify-end" : "justify-start")}>
            {msg.role !== "user" && (
              <div className="w-6 h-6 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
                <Bot className="w-3.5 h-3.5 text-primary" />
              </div>
            )}
            <div className={cn(
              "max-w-[80%] rounded-lg px-3 py-2 text-sm",
              msg.role === "user" ? "bg-primary text-primary-foreground" : "bg-secondary"
            )}>
              {msg.content}
            </div>
            {msg.role === "user" && (
              <div className="w-6 h-6 rounded-full bg-emerald-500/10 flex items-center justify-center shrink-0">
                <User className="w-3.5 h-3.5 text-emerald-400" />
              </div>
            )}
          </div>
        ))}
        {isProcessing && (
          <div className="flex gap-2">
            <div className="w-6 h-6 rounded-full bg-primary/10 flex items-center justify-center">
              <Bot className="w-3.5 h-3.5 text-primary" />
            </div>
            <div className="bg-secondary rounded-lg px-3 py-2">
              <Loader2 className="w-4 h-4 animate-spin text-muted-foreground" />
            </div>
          </div>
        )}
      </div>

      {/* Input */}
      <div className="p-3 border-t border-border">
        <div className="flex gap-2">
          <input
            data-aria-chat-input="true"
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder={locale === "fa" ? "پیام خود را بنویسید..." : "Type a message..."}
            className="flex-1 bg-secondary rounded-md px-3 py-2 text-sm placeholder:text-muted-foreground/50 border border-border focus:border-primary focus:outline-none"
            disabled={isProcessing}
          />
          <button
            data-aria-chat-send="true"
            onClick={handleSend}
            disabled={!input.trim() || isProcessing}
            className="p-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
