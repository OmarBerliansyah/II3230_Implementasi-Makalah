"use client";

import clsx from "clsx";
import { Bot, FlaskConical, KeyRound, Send, ShieldCheck, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";

type Sender = "user" | "system";

interface Message {
  id: string;
  sender: Sender;
  text: string;
  timestamp: string;
}

interface ChallengeState {
  sessionId: string;
  n: number;
  q: number;
  m: number;
  secretDistribution: string;
}

const initialMessage: Message = {
  id: "0",
  sender: "system",
  text: "Toy-LWE lab channel online. Challenge telemetry will appear here when a new session starts.",
  timestamp: new Date().toISOString(),
};

const labStats = [
  { label: "Mode", value: "Toy-LWE", tone: "bg-[#f7c948]" },
  { label: "Claim", value: "Testbed", tone: "bg-[#27b7d8]" },
  { label: "Policy", value: "Agent", tone: "bg-[#39d3a2]" },
] as const;

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([initialMessage]);
  const [input, setInput] = useState("");
  const [challenge, setChallenge] = useState<ChallengeState | null>(null);
  const [isCreatingChallenge, setIsCreatingChallenge] = useState(false);

  const latestSessionLabel = useMemo(() => {
    if (!challenge) {
      return "No active challenge";
    }
    return `session ${challenge.sessionId.slice(0, 8)}`;
  }, [challenge]);

  const createChallenge = async () => {
    setIsCreatingChallenge(true);
    try {
      const response = await fetch("/api/crypto/handshake/challenge", { method: "POST" });
      const data = await response.json();
      const nextChallenge: ChallengeState = {
        sessionId: data.session_id,
        n: data.n,
        q: data.q,
        m: data.m,
        secretDistribution: data.secret_distribution,
      };
      setChallenge(nextChallenge);
      appendMessage(
        "system",
        `Challenge minted: n=${nextChallenge.n}, q=${nextChallenge.q}, m=${nextChallenge.m}, secret=${nextChallenge.secretDistribution}.`,
      );
    } finally {
      setIsCreatingChallenge(false);
    }
  };

  const sendMessage = () => {
    const text = input.trim();
    if (!text) {
      return;
    }
    appendMessage("user", text);
    setInput("");
  };

  const appendMessage = (sender: Sender, text: string) => {
    setMessages((currentMessages) => [
      ...currentMessages,
      { id: crypto.randomUUID(), sender, text, timestamp: new Date().toISOString() },
    ]);
  };

  return (
    <div className="grid gap-5 lg:grid-cols-[320px_1fr]">
      <aside className="app-glass rounded-[8px] p-4">
        <div className="mb-5 flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-[7px] bg-[#2b1635] text-[#f7c948]">
            <Sparkles size={20} />
          </div>
          <div>
            <p className="font-display text-lg font-black uppercase text-[#2b1635]">Pink Lab</p>
            <p className="text-xs font-semibold text-[#6f3c66]">{latestSessionLabel}</p>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-2">
          {labStats.map((stat) => (
            <div key={stat.label} className="rounded-[7px] border border-[#2b1635]/10 bg-white/60 p-3">
              <span className={clsx("mb-2 block h-2 w-8 rounded-full", stat.tone)} />
              <p className="text-[10px] font-black uppercase text-[#7a4a72]">{stat.label}</p>
              <p className="mt-1 text-sm font-black text-[#2b1635]">{stat.value}</p>
            </div>
          ))}
        </div>

        <div className="mt-4 rounded-[8px] border border-[#2b1635]/10 bg-[#fff7fb]/75 p-4">
          <div className="mb-3 flex items-center gap-2 text-[#2b1635]">
            <ShieldCheck size={18} />
            <p className="text-sm font-black">Research Guardrail</p>
          </div>
          <p className="text-sm leading-6 text-[#593051]">
            This surface demos a Toy-LWE challenge. Paper evidence lives in the experiment
            logs and dashboard.
          </p>
        </div>

        <button
          onClick={createChallenge}
          disabled={isCreatingChallenge}
          className="mt-4 flex w-full items-center justify-center gap-2 rounded-[7px] bg-[#2b1635] px-4 py-3 text-sm font-black uppercase text-[#ffe8f2] shadow-[inset_0_-4px_0_rgba(255,255,255,0.16)] transition hover:bg-[#3b2148] disabled:cursor-wait disabled:opacity-70"
        >
          <KeyRound size={17} />
          {isCreatingChallenge ? "Minting" : "New Challenge"}
        </button>
      </aside>

      <section className="app-glass-strong flex min-h-[calc(100vh-132px)] flex-col rounded-[8px]">
        <header className="flex items-center justify-between border-b border-[#2b1635]/10 px-4 py-4 sm:px-5">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-[7px] bg-[#b83272] text-white">
              <Bot size={19} />
            </div>
            <div>
              <h1 className="font-display text-lg font-black uppercase text-[#2b1635]">
                Cryptanalysis Chat
              </h1>
              <p className="text-xs font-semibold text-[#7a4a72]">Toy-LWE communication demo</p>
            </div>
          </div>
          <div className="hidden items-center gap-2 rounded-[7px] border border-[#2b1635]/10 bg-white/60 px-3 py-2 text-xs font-black text-[#4e244c] sm:flex">
            <FlaskConical size={15} />
            live lab
          </div>
        </header>

        <div className="flex-1 space-y-3 overflow-y-auto px-4 py-5 sm:px-5">
          {messages.map((message) => (
            <ChatBubble key={message.id} message={message} />
          ))}
        </div>

        <footer className="border-t border-[#2b1635]/10 p-4 sm:p-5">
          <div className="flex gap-3 rounded-[8px] border border-[#2b1635]/10 bg-white/70 p-2">
            <input
              type="text"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => event.key === "Enter" && sendMessage()}
              placeholder="Send a lab note..."
              className="min-w-0 flex-1 bg-transparent px-3 text-sm font-semibold text-[#2b1635] outline-none placeholder:text-[#936287]"
            />
            <button
              onClick={sendMessage}
              className="grid h-11 w-11 place-items-center rounded-[7px] bg-[#27b7d8] text-white shadow-[inset_0_-4px_0_rgba(0,0,0,0.12)] transition hover:bg-[#159bb8]"
              aria-label="Send message"
            >
              <Send size={18} />
            </button>
          </div>
        </footer>
      </section>
    </div>
  );
}

function ChatBubble({ message }: { message: Message }) {
  const isUser = message.sender === "user";

  return (
    <div className={clsx("flex", isUser ? "justify-end" : "justify-start")}>
      <div
        className={clsx(
          "max-w-[min(74ch,86%)] rounded-[8px] px-4 py-3 text-sm leading-6 shadow-sm",
          isUser
            ? "bg-[#2b1635] text-[#fff7fb]"
            : "border border-[#2b1635]/10 bg-[#fff7fb] text-[#4e244c]",
        )}
      >
        {message.text}
      </div>
    </div>
  );
}
