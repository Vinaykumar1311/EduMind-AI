import { useEffect, useState } from "react";
import { Bookmark, NotebookPen, Plus, Trash2 } from "lucide-react";
import { api, jsonRequest } from "../api";
import type { Note } from "../types";

export default function NotesPage() {
  const [notes, setNotes] = useState<Note[]>([]);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [subject, setSubject] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    try {
      setNotes(await api<Note[]>("/notes"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load notes.");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const createNote = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!title.trim() || !content.trim()) return;
    try {
      await api<Note>("/notes", jsonRequest("POST", { title, content, subject, kind: "note" }));
      setTitle("");
      setContent("");
      setSubject("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the note.");
    }
  };

  const remove = async (id: number) => {
    try {
      await api(`/notes/${id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the note.");
    }
  };

  return (
    <div className="p-4 lg:p-6 grid lg:grid-cols-[360px_1fr] gap-5">
      <form className="panel p-5 h-fit flex flex-col gap-3" onSubmit={createNote}>
        <div className="flex items-center gap-2 font-bold"><NotebookPen size={18} /> New note</div>
        <input className="input" placeholder="Title" value={title} onChange={(event) => setTitle(event.target.value)} />
        <input className="input" placeholder="Subject (optional)" value={subject} onChange={(event) => setSubject(event.target.value)} />
        <textarea className="input min-h-36" placeholder="Write a note…" value={content} onChange={(event) => setContent(event.target.value)} />
        <button className="btn btn-primary" type="submit"><Plus size={16} /> Save note</button>
        {error && <div className="alert-error">{error}</div>}
      </form>

      <div className="flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-extrabold tracking-tight">Saved notes</h1>
          <span className="chip">{notes.length} items</span>
        </div>
        {notes.length === 0 && <div className="empty-state"><Bookmark size={22} /><span className="text-sm">No notes yet. Save a note here or bookmark an answer from chat.</span></div>}
        {notes.map((note) => (
          <article key={note.id} className="panel p-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="font-bold">{note.title}</h2>
                  {note.kind === "bookmark" && <span className="chip"><Bookmark size={12} /> Bookmark</span>}
                </div>
                <div className="text-xs mt-1" style={{ color: "var(--muted)" }}>
                  {note.subject || "General"} · {new Date(note.created_at).toLocaleString()}
                </div>
              </div>
              <button className="btn !p-2" onClick={() => void remove(note.id)} aria-label="Delete note"><Trash2 size={15} /></button>
            </div>
            <p className="text-sm leading-6 mt-3 whitespace-pre-wrap">{note.content}</p>
          </article>
        ))}
      </div>
    </div>
  );
}
