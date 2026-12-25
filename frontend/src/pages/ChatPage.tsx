import { useEffect, useMemo, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import {
  Bookmark,
  Bot,
  Copy,
  FileText,
  History,
  Loader2,
  MessageSquarePlus,
  Plus,
  RefreshCw,
  Send,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { api, jsonRequest, streamChat } from "../api";
import type { Conversation, DocumentItem, Message, Note } from "../types";

const PERSONALITIES = ["Friendly", "Academic"];
const MODES = [
  "Explain a Concept",
  "Summarize a Topic",
  "Step-by-Step Learning",
  "Generate Examples",
  "Generate Practice Questions",
  "Explain Code",
  "Compare Concepts",
];
const SUGGESTIONS = [
  "Explain neural networks with a real-world analogy.",
  "Summarize the causes of World War II in five points.",
  "Teach me recursion step by step with examples.",
  "Generate five practice questions on probability.",
  "Compare supervised and unsupervised learning.",
  "Explain this code: for i in range(3): print(i)",
];

export default function ChatPage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [draft, setDraft] = useState("");
  const [personality, setPersonality] = useState("Friendly");
  const [mode, setMode] = useState(MODES[0]);
  const [subject, setSubject] = useState("");
  const [documentId, setDocumentId] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [historyOpen, setHistoryOpen] = useState(false);
  const [optionsOpen, setOptionsOpen] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadConversations = async () => {
    try {
      setConversations(await api<Conversation[]>("/conversations"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load conversations.");
    }
  };

  const loadDocuments = async () => {
    try {
      setDocuments(await api<DocumentItem[]>("/documents"));
    } catch {
      setDocuments([]);
    }
  };

  useEffect(() => {
    void loadConversations();
    void loadDocuments();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const activeConversation = useMemo(
    () => conversations.find((item) => item.id === activeId) ?? null,
    [conversations, activeId],
  );

  const openConversation = async (id: number) => {
    setError("");
    setNotice("");
    setHistoryOpen(false);
    try {
      const data = await api<{ conversation: Conversation; messages: Message[] }>(`/conversations/${id}`);
      setActiveId(id);
      setMessages(data.messages);
      setPersonality(data.conversation.personality);
      setMode(data.conversation.mode);
      setSubject(data.conversation.subject);
      setDocumentId("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not open the conversation.");
    }
  };

  const newConversation = () => {
    setActiveId(null);
    setMessages([]);
    setDraft("");
    setError("");
    setNotice("");
    setHistoryOpen(false);
  };

  const deleteConversation = async (id: number) => {
    try {
      await api(`/conversations/${id}`, { method: "DELETE" });
      if (activeId === id) newConversation();
      await loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the conversation.");
    }
  };

  const submit = async (text: string, regenerate = false) => {
    const clean = text.trim();
    if (!clean || streaming) return;
    setError("");
    setNotice("");
    setStreaming(true);
    setDraft("");
    const assistantId = -Date.now();
    const now = new Date().toISOString();

    if (regenerate) {
      setMessages((prev) => {
        const withoutLast = prev.length && prev[prev.length - 1].role === "assistant" ? prev.slice(0, -1) : prev;
        return [...withoutLast, { id: assistantId, role: "assistant", content: "", created_at: now }];
      });
    } else {
      setMessages((prev) => [
        ...prev,
        { id: Date.now(), role: "user", content: clean, created_at: now },
        { id: assistantId, role: "assistant", content: "", created_at: now },
      ]);
    }

    try {
      await streamChat(
        {
          conversation_id: activeId,
          message: clean,
          personality,
          mode,
          subject,
          document_id: documentId ? Number(documentId) : null,
          regenerate,
        },
        {
          onMeta: (meta) => setActiveId(meta.conversation_id),
          onToken: (token) =>
            setMessages((prev) =>
              prev.map((item) => (item.id === assistantId ? { ...item, content: item.content + token } : item)),
            ),
          onDone: (done) => {
            setMessages((prev) =>
              prev.map((item) => (item.id === assistantId ? { ...item, content: done.answer } : item)),
            );
            if (done.document_pages?.length) {
              setNotice(`Used document pages: ${done.document_pages.join(", ")}`);
            }
          },
          onError: (message) => {
            setError(message);
            setMessages((prev) => prev.filter((item) => !(item.id === assistantId && !item.content)));
          },
        },
      );
      await loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "The request failed.");
      setMessages((prev) => prev.filter((item) => !(item.id === assistantId && !item.content)));
    } finally {
      setStreaming(false);
    }
  };

  const copyMessage = async (content: string) => {
    try {
      await navigator.clipboard.writeText(content);
      setNotice("Answer copied.");
    } catch {
      setError("Could not copy the answer.");
    }
  };

  const saveBookmark = async () => {
    if (!activeId) return;
    try {
      await api<Note>(`/conversations/${activeId}/bookmark`, { method: "POST" });
      setNotice("Last answer saved to notes.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the answer.");
    }
  };

  const lastUserMessage = useMemo(
    () => [...messages].reverse().find((item) => item.role === "user")?.content ?? "",
    [messages],
  );

  const lastAssistantIndex = useMemo(() => {
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      if (messages[index].role === "assistant") return index;
    }
    return -1;
  }, [messages]);

  const studyControls = (
    <>
      <div>
        <div className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>AI personality</div>
        <div className="grid grid-cols-2 gap-2 mt-2">
          {PERSONALITIES.map((item) => (
            <button
              key={item}
              className={`btn text-sm ${personality === item ? "btn-primary" : ""}`}
              onClick={() => setPersonality(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </div>
      <div>
        <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>Learning mode</label>
        <select className="input mt-2" value={mode} onChange={(event) => setMode(event.target.value)}>
          {MODES.map((item) => <option key={item}>{item}</option>)}
        </select>
      </div>
      <div>
        <label className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>Subject</label>
        <input className="input mt-2" placeholder="e.g. Biology" value={subject} onChange={(event) => setSubject(event.target.value)} />
      </div>
      <div>
        <label className="text-xs font-semibold uppercase tracking-wide flex items-center gap-1" style={{ color: "var(--muted)" }}>
          <FileText size={13} /> Document context
        </label>
        <select className="input mt-2" value={documentId} onChange={(event) => setDocumentId(event.target.value)}>
          <option value="">No document</option>
          {documents.map((doc) => (
            <option key={doc.id} value={doc.id}>{doc.filename} ({doc.pages} pages)</option>
          ))}
        </select>
        <p className="text-xs mt-2 leading-5" style={{ color: "var(--muted)" }}>
          Upload PDFs in the Documents tab. Answers cite page numbers when they use the document.
        </p>
      </div>
      <div className="mt-auto panel p-3 text-xs leading-5" style={{ boxShadow: "none" }}>
        <div className="font-semibold mb-1">Context</div>
        <div style={{ color: "var(--muted)" }}>
          {activeConversation ? `Session: ${activeConversation.title}` : "New session"}
        </div>
        <div style={{ color: "var(--muted)" }}>{messages.length} {messages.length === 1 ? "message" : "messages"} in view</div>
      </div>
    </>
  );

  const historyList = (
    <div className="flex-1 overflow-auto scroll-thin flex flex-col gap-1">
      {conversations.length === 0 && (
        <p className="text-xs p-2" style={{ color: "var(--muted)" }}>No conversations yet.</p>
      )}
      {conversations.map((item) => (
        <div
          key={item.id}
          className="group flex items-center gap-1 rounded-xl px-2 py-2 cursor-pointer"
          style={{
            background: activeId === item.id ? "color-mix(in srgb, var(--accent) 14%, transparent)" : "transparent",
          }}
          onClick={() => void openConversation(item.id)}
        >
          <MessageSquarePlus size={15} style={{ color: "var(--accent)" }} />
          <div className="min-w-0 flex-1">
            <div className="text-sm font-medium truncate">{item.title}</div>
            <div className="text-[11px] truncate" style={{ color: "var(--muted)" }}>
              {item.subject || item.personality} · {item.message_count} {item.message_count === 1 ? "message" : "messages"}
            </div>
          </div>
          <button
            className="opacity-0 group-hover:opacity-100 focus:opacity-100 p-1 rounded-lg"
            onClick={(event) => {
              event.stopPropagation();
              void deleteConversation(item.id);
            }}
            aria-label="Delete conversation"
          >
            <Trash2 size={14} />
          </button>
        </div>
      ))}
    </div>
  );

  return (
    <div className="h-full min-h-[calc(100vh-4rem)] flex">
      <aside className="w-64 shrink-0 border-r p-3 hidden xl:flex flex-col gap-2" style={{ borderColor: "var(--border)", background: "var(--surface)" }}>
        <button className="btn btn-primary w-full" onClick={newConversation}>
          <Plus size={16} /> New conversation
        </button>
        <div className="text-xs font-semibold uppercase tracking-wide mt-3 px-1" style={{ color: "var(--muted)" }}>
          Study history
        </div>
        {historyList}
      </aside>

      {historyOpen && (
        <div className="fixed inset-0 z-50 xl:hidden" role="dialog" aria-modal="true" aria-label="Study history">
          <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={() => setHistoryOpen(false)} />
          <aside
            className="absolute left-0 top-0 h-full w-72 max-w-[85vw] p-4 flex flex-col gap-2 shadow-2xl"
            style={{ background: "var(--surface)", borderRight: "1px solid var(--border)" }}
          >
            <div className="flex items-center justify-between">
              <div className="font-bold flex items-center gap-2"><History size={17} /> Study history</div>
              <button className="btn !p-2" onClick={() => setHistoryOpen(false)} aria-label="Close history"><X size={16} /></button>
            </div>
            <button className="btn btn-primary w-full" onClick={newConversation}>
              <Plus size={16} /> New conversation
            </button>
            {historyList}
          </aside>
        </div>
      )}

      <section className="flex-1 min-w-0 flex flex-col">
        <div
          className="xl:hidden flex items-center justify-between gap-2 px-4 py-2 border-b"
          style={{ borderColor: "var(--border)", background: "var(--surface)" }}
        >
          <button className="btn text-sm" onClick={() => setHistoryOpen(true)}>
            <History size={15} /> History ({conversations.length})
          </button>
          <div className="flex items-center gap-2">
            <button className="btn text-sm" onClick={() => setOptionsOpen(true)}>
              <Sparkles size={15} /> Options
            </button>
            <button className="btn text-sm" onClick={newConversation}>
              <Plus size={15} /> New chat
            </button>
          </div>
        </div>
        <div className="flex-1 overflow-auto scroll-thin p-4 lg:p-6" style={{ background: "var(--bg)" }}>
          {messages.length === 0 ? (
            <div className="max-w-3xl mx-auto hero-gradient panel p-8 lg:p-12 mt-6">
              <div className="chip mb-4"><Sparkles size={14} /> AI study workspace</div>
              <h1 className="text-3xl lg:text-5xl font-extrabold tracking-tight leading-tight">
                Learn anything with a tutor that fits your style.
              </h1>
              <p className="mt-4 max-w-2xl text-base leading-7" style={{ color: "var(--muted)" }}>
                Pick a Friendly Tutor or an Academic Professor. Choose a learning mode. Upload a PDF and ask questions with page references.
              </p>
              <div className="grid sm:grid-cols-2 gap-3 mt-7">
                {SUGGESTIONS.map((prompt) => (
                  <button key={prompt} className="panel p-4 text-left text-sm hover:border-indigo-400 transition" onClick={() => void submit(prompt)}>
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="max-w-4xl mx-auto flex flex-col gap-4">
              {messages.map((message, index) => (
                <div key={message.id} className={message.role === "user" ? "flex justify-end" : "flex justify-start"}>
                  <div
                    className={message.role === "user" ? "max-w-[88%] rounded-2xl px-4 py-3 text-white shadow-md" : "panel max-w-[94%] p-4 w-full"}
                    style={message.role === "user" ? { background: "linear-gradient(135deg, var(--accent), var(--accent-2))" } : undefined}
                  >
                    {message.role === "assistant" && (
                      <div className="flex items-center gap-2 text-xs font-semibold mb-2" style={{ color: "var(--muted)" }}>
                        <Bot size={15} style={{ color: "var(--accent)" }} /> EduMind AI
                      </div>
                    )}
                    {message.role === "assistant" ? (
                      message.content ? (
                        <div className="markdown">
                          <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]}>
                            {message.content}
                          </ReactMarkdown>
                        </div>
                      ) : (
                        <div className="flex items-center gap-2 text-sm" style={{ color: "var(--muted)" }}>
                          <Loader2 size={16} className="animate-spin" /> Thinking…
                        </div>
                      )
                    ) : (
                      <div className="whitespace-pre-wrap text-sm leading-6">{message.content}</div>
                    )}
                    {message.role === "assistant" && message.content && (
                      <div className="flex flex-wrap items-center gap-2 mt-3 pt-3 border-t" style={{ borderColor: "var(--border)" }}>
                        <button className="btn !py-1.5 !px-2.5 text-xs" onClick={() => void copyMessage(message.content)}>
                          <Copy size={13} /> Copy
                        </button>
                        {index === lastAssistantIndex && (
                          <button className="btn !py-1.5 !px-2.5 text-xs" onClick={() => void saveBookmark()}>
                            <Bookmark size={13} /> Save to notes
                          </button>
                        )}
                        <button
                          className="btn !py-1.5 !px-2.5 text-xs"
                          disabled={streaming || !lastUserMessage}
                          onClick={() => void submit(lastUserMessage, true)}
                        >
                          <RefreshCw size={13} /> Regenerate
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              ))}
              <div ref={bottomRef} />
            </div>
          )}
        </div>

        <div className="p-4 border-t" style={{ borderColor: "var(--border)", background: "var(--surface)" }}>
          {(error || notice) && (
            <div className={`max-w-4xl mx-auto mb-3 ${error ? "alert-error" : "alert-success"}`}>
              {error || notice}
            </div>
          )}
          <form
            className="max-w-4xl mx-auto flex items-end gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              void submit(draft);
            }}
          >
            <textarea
              className="input min-h-[52px] max-h-40 resize-y"
              placeholder="Ask a study question. Use Shift + Enter for a new line."
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  void submit(draft);
                }
              }}
              rows={2}
            />
            <button type="submit" className="btn btn-primary h-[52px] !px-4" disabled={streaming || !draft.trim()}>
              {streaming ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
            </button>
          </form>
          {!activeConversation && (
            <div className="max-w-4xl mx-auto mt-2 text-xs" style={{ color: "var(--muted)" }}>
              Start a new conversation. The title is created from your first question.
            </div>
          )}
        </div>
      </section>

      <aside className="w-72 shrink-0 border-l p-4 hidden lg:flex flex-col gap-4 overflow-auto scroll-thin" style={{ borderColor: "var(--border)", background: "var(--surface)" }}>
        {studyControls}
      </aside>

      {optionsOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Study options">
          <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={() => setOptionsOpen(false)} />
          <aside
            className="absolute right-0 top-0 h-full w-80 max-w-[90vw] p-4 flex flex-col gap-4 overflow-auto scroll-thin shadow-2xl"
            style={{ background: "var(--surface)", borderLeft: "1px solid var(--border)" }}
          >
            <div className="flex items-center justify-between">
              <div className="font-bold flex items-center gap-2"><Sparkles size={17} /> Study options</div>
              <button className="btn !p-2" onClick={() => setOptionsOpen(false)} aria-label="Close options"><X size={16} /></button>
            </div>
            {studyControls}
          </aside>
        </div>
      )}
    </div>
  );
}
