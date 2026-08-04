"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { motion } from "framer-motion";
import { Send, Sparkles, Users } from "lucide-react";
import { DEMO_AGENTS, DEMO_MESSAGES } from "@/lib/demo-data";
import type { ChatMessage } from "@/types";
import { Avatar } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";

export default function ChatPage() {
  const params = useParams<{ id: string }>();
  const [messages, setMessages] = useState<ChatMessage[]>(
    DEMO_MESSAGES.filter((m) => m.conversation_id === params.id || params.id === "conv-1"),
  );
  const [content, setContent] = useState("");
  const [orchestrate, setOrchestrate] = useState(true);
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function send() {
    if (!content.trim() || sending) return;
    setSending(true);
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      conversation_id: params.id,
      role: "user",
      content: content.trim(),
      citations: [],
      tool_calls: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setContent("");

    // Demo orchestration reply
    await new Promise((r) => setTimeout(r, 700));
    const responders = orchestrate
      ? DEMO_AGENTS.filter((a) =>
          ["product_manager", "software_engineer", "designer"].includes(a.agent_type),
        ).slice(0, 2)
      : [DEMO_AGENTS[0]];

    const replies: ChatMessage[] = responders.map((agent, i) => ({
      id: `a-${Date.now()}-${i}`,
      conversation_id: params.id,
      role: "assistant",
      content:
        i === 0
          ? `Got it. I'll coordinate next steps for: “${userMsg.content.slice(0, 120)}”. Pulling relevant project docs via RAG and assigning owners.`
          : `From an implementation angle, I recommend sequencing the work, grounding answers in uploaded docs, and opening a PR-ready task checklist.`,
      agent_id: agent.id,
      citations: [{ filename: "product-brief.md", snippet: "Collaborate across AI employees…" }],
      tool_calls: [],
      created_at: new Date().toISOString(),
      meta: { agent_name: agent.name },
    }));
    setMessages((prev) => [...prev, ...replies]);
    setSending(false);
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-7rem)] max-w-5xl flex-col">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-semibold">Team chat</h1>
          <p className="text-sm text-muted-foreground">
            Multi-agent conversation with RAG citations and memory.
          </p>
        </div>
        <div className="flex items-center gap-3 rounded-xl border border-border bg-card px-3 py-2">
          <Users className="h-4 w-4 text-primary" />
          <span className="text-sm">Orchestrate team</span>
          <Switch checked={orchestrate} onCheckedChange={setOrchestrate} />
        </div>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto rounded-3xl border border-border bg-card/60 p-4 scrollbar-thin">
        {messages.map((message, index) => {
          const agent = DEMO_AGENTS.find((a) => a.id === message.agent_id);
          const isUser = message.role === "user";
          return (
            <motion.div
              key={message.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: Math.min(index * 0.02, 0.2) }}
              className={cn("flex gap-3", isUser && "flex-row-reverse")}
            >
              <Avatar name={isUser ? "You" : agent?.name || "Agent"} />
              <div
                className={cn(
                  "max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed",
                  isUser ? "bg-primary text-primary-foreground" : "bg-muted",
                )}
              >
                {!isUser ? (
                  <div className="mb-1 flex items-center gap-2">
                    <span className="font-medium">{agent?.name}</span>
                    <Badge variant="outline">{agent?.title}</Badge>
                  </div>
                ) : null}
                <div className="whitespace-pre-wrap">{message.content}</div>
                {message.citations?.length ? (
                  <div className="mt-3 space-y-1 border-t border-border/40 pt-2">
                    <div className="flex items-center gap-1 text-xs opacity-80">
                      <Sparkles className="h-3 w-3" /> RAG citations
                    </div>
                    {message.citations.map((c, i) => (
                      <div key={i} className="text-xs opacity-80">
                        {(c as { filename?: string }).filename || "source"} —{" "}
                        {(c as { snippet?: string }).snippet || ""}
                      </div>
                    ))}
                  </div>
                ) : null}
              </div>
            </motion.div>
          );
        })}
        <div ref={bottomRef} />
      </div>

      <div className="mt-4 flex gap-2">
        <Textarea
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="Ask your AI employees…"
          className="min-h-[56px] resize-none"
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              void send();
            }
          }}
        />
        <Button className="h-auto px-4" onClick={() => void send()} disabled={sending}>
          <Send className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
}
