import { useEffect, useRef, useState } from "react";
import { FileText, FileUp, Loader2, Sparkles, Trash2 } from "lucide-react";
import { API_BASE, api } from "../api";
import type { DocumentItem } from "../types";

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState<number | null>(null);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const load = async () => {
    try {
      setDocuments(await api<DocumentItem[]>("/documents"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load documents.");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const upload = async (file: File) => {
    setError("");
    setUploading(true);
    const form = new FormData();
    form.append("file", file);
    try {
      const response = await fetch(`${API_BASE}/api/documents`, { method: "POST", body: form });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Upload failed.");
      }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const summarize = async (id: number) => {
    setBusyId(id);
    setError("");
    try {
      await api(`/documents/${id}/summarize`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not summarize.");
    } finally {
      setBusyId(null);
    }
  };

  const remove = async (id: number) => {
    try {
      await api(`/documents/${id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the document.");
    }
  };

  return (
    <div className="p-4 lg:p-6 flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight">Document learning</h1>
          <p className="text-sm mt-1" style={{ color: "var(--muted)" }}>Upload PDF files (max 15 MB). Ask questions from the chat and get page references.</p>
        </div>
        <label className={`btn btn-primary cursor-pointer ${uploading ? "pointer-events-none opacity-60" : ""}`}>
          {uploading ? <Loader2 size={16} className="animate-spin" /> : <FileUp size={16} />} {uploading ? "Uploading…" : "Upload PDF"}
          <input
            ref={fileRef}
            type="file"
            accept="application/pdf,.pdf"
            className="hidden"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void upload(file);
            }}
          />
        </label>
      </div>
      {error && <div className="alert-error">{error}</div>}
      {documents.length === 0 && <div className="empty-state"><FileText size={22} /><span className="text-sm">No documents uploaded yet. Upload a PDF to summarize it and ask questions with page references.</span></div>}
      <div className="grid md:grid-cols-2 gap-4">
        {documents.map((doc) => (
          <article key={doc.id} className="panel p-5">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2 min-w-0">
                <FileText size={18} style={{ color: "var(--accent)" }} />
                <div className="min-w-0">
                  <h2 className="font-bold truncate">{doc.filename}</h2>
                  <div className="text-xs" style={{ color: "var(--muted)" }}>{doc.pages} pages · {new Date(doc.uploaded_at).toLocaleString()}</div>
                </div>
              </div>
              <button className="btn !p-2" onClick={() => void remove(doc.id)} aria-label="Delete document"><Trash2 size={15} /></button>
            </div>
            <div className="flex gap-2 mt-4">
              <button className="btn text-sm" disabled={busyId === doc.id} onClick={() => void summarize(doc.id)}>
                <Sparkles size={14} /> {busyId === doc.id ? "Summarizing…" : doc.summary ? "Summarize again" : "Summarize"}
              </button>
            </div>
            {doc.summary && <div className="text-sm leading-6 mt-3 whitespace-pre-wrap rounded-xl p-3" style={{ background: "var(--surface-2)", color: "var(--muted)" }}>{doc.summary}</div>}
          </article>
        ))}
      </div>
    </div>
  );
}
