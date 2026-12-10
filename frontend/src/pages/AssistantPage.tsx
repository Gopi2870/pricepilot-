import { useMutation } from "@tanstack/react-query";
import { Bot, Send, Sparkles } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, CardContent } from "@/components/ui";
import { assistantService } from "@/services/assistantService";
import type { AssistantChatResponse } from "@/types/assistant";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  response?: AssistantChatResponse;
}

const SUGGESTED_PROMPTS = [
  "Wireless headphones under $400",
  "Compare laptops under $1000",
  "Should I buy a 4K monitor now?",
];

export function AssistantPage() {
  const [sessionId] = useState(() => `web-${Date.now()}`);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      text: "Tell me what you're shopping for and your target budget. I'll find matching offers and explain why each option stands out.",
    },
  ]);

  const chatMutation = useMutation({
    mutationFn: (text: string) => assistantService.chat(text, sessionId),
    onSuccess: (data) => {
      setMessages((prev) => [
        ...prev,
        {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          text: data.message,
          response: data,
        },
      ]);
    },
  });

  function sendPrompt(text: string) {
    const trimmed = text.trim();
    if (!trimmed) return;
    setMessages((prev) => [
      ...prev,
      { id: `user-${Date.now()}`, role: "user", text: trimmed },
    ]);
    setInput("");
    chatMutation.mutate(trimmed);
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    sendPrompt(input);
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-600 text-white">
          <Bot className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            AI Shopping Assistant
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Natural-language product discovery, budget filtering, and purchase-timing guidance.
          </p>
        </div>
      </div>

      <div className="mt-6 flex flex-wrap gap-2">
        {SUGGESTED_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            onClick={() => sendPrompt(prompt)}
            className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-emerald-400 hover:bg-emerald-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <Sparkles className="h-3 w-3 text-emerald-600" />
            {prompt}
          </button>
        ))}
      </div>

      <Card className="mt-6">
        <CardContent className="space-y-4">
          <div className="max-h-[460px] space-y-4 overflow-y-auto pr-1">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-xl rounded-2xl px-4 py-3 text-sm ${
                    msg.role === "user"
                      ? "bg-emerald-600 text-white"
                      : "bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-100"
                  }`}
                >
                  {msg.text}
                </div>

                {msg.response && msg.response.recommendations.length > 0 ? (
                  <div className="mt-3 grid w-full gap-3 sm:grid-cols-2">
                    {msg.response.recommendations.map((rec) => (
                      <div
                        key={rec.product_id}
                        className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <Badge variant="success">${rec.price}</Badge>
                          <span className="text-xs text-slate-500">
                            Match {Math.round(rec.score * 100)}%
                          </span>
                        </div>
                        <Link
                          to={`/products/${rec.slug}`}
                          className="mt-2 block font-semibold text-slate-900 hover:text-emerald-600 dark:text-white"
                        >
                          {rec.title}
                        </Link>
                        <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
                          {rec.reason}
                        </p>
                      </div>
                    ))}
                  </div>
                ) : null}

                {msg.response?.follow_up_prompts && msg.response.follow_up_prompts.length > 0 ? (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {msg.response.follow_up_prompts.map((prompt) => (
                      <button
                        key={prompt}
                        type="button"
                        onClick={() => sendPrompt(prompt)}
                        className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 transition hover:bg-emerald-100 dark:border-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
                      >
                        {prompt}
                      </button>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="flex gap-2 border-t border-slate-100 pt-4 dark:border-slate-800">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask for recommendations, e.g. 'Best headphones under $350'..."
              aria-label="Ask the shopping assistant"
              className="flex-1 rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-emerald-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            />
            <Button type="submit" isLoading={chatMutation.isPending}>
              <Send className="h-4 w-4" />
              Ask
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
