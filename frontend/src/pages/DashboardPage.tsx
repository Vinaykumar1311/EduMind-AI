import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { BookOpen, FileText, Loader2, MessageSquare, NotebookPen, Plus } from "lucide-react";
import { api, jsonRequest } from "../api";
import type { DashboardData, Subject } from "../types";

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");
  const [subjectName, setSubjectName] = useState("");

  const load = async () => {
    try {
      setData(await api<DashboardData>("/dashboard"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load the dashboard.");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const addSubject = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!subjectName.trim()) return;
    try {
      await api<Subject>("/subjects", jsonRequest("POST", { name: subjectName.trim() }));
      setSubjectName("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add the subject.");
    }
  };

  if (!data) {
    return (
      <div className="p-6">
        {error ? (
          <div className="alert-error max-w-xl">{error}</div>
        ) : (
          <div className="flex items-center gap-2 text-sm" style={{ color: "var(--muted)" }}>
            <Loader2 size={16} className="animate-spin" /> Loading dashboard…
          </div>
        )}
      </div>
    );
  }

  const chartData = [
    { name: "Questions", count: data.total_questions },
    { name: "Subjects", count: data.subjects_studied },
    { name: "Notes", count: data.saved_notes },
    { name: "Documents", count: data.documents },
  ];

  const cards = [
    { label: "Questions asked", value: data.total_questions, icon: MessageSquare },
    { label: "Subjects studied", value: data.subjects_studied, icon: BookOpen },
    { label: "Saved notes", value: data.saved_notes, icon: NotebookPen },
    { label: "Documents", value: data.documents, icon: FileText },
  ];

  return (
    <div className="p-4 lg:p-6 flex flex-col gap-5">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight">Learning dashboard</h1>
        <p className="text-sm mt-1" style={{ color: "var(--muted)" }}>Real counts from your local study workspace.</p>
      </div>
      {error && <div className="alert-error">{error}</div>}

      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="panel p-5">
              <div className="flex items-center justify-between">
                <div className="text-sm" style={{ color: "var(--muted)" }}>{card.label}</div>
                <Icon size={18} style={{ color: "var(--accent)" }} />
              </div>
              <div className="text-3xl font-extrabold mt-2">{card.value}</div>
            </div>
          );
        })}
      </div>

      <div className="grid lg:grid-cols-2 gap-5">
        <div className="panel p-5">
          <h2 className="font-bold">Workspace activity</h2>
          <div className="h-56 mt-3">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="var(--accent)" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-5">
          <h2 className="font-bold">Subjects</h2>
          <form className="flex gap-2 mt-3" onSubmit={addSubject}>
            <input className="input" placeholder="Add a subject" value={subjectName} onChange={(event) => setSubjectName(event.target.value)} />
            <button className="btn btn-primary" type="submit"><Plus size={16} /></button>
          </form>
          <div className="flex flex-wrap gap-2 mt-3">
            {data.subjects.length === 0 && <span className="text-sm" style={{ color: "var(--muted)" }}>No subjects yet.</span>}
            {data.subjects.map((subject) => <span key={subject.id} className="chip">{subject.name}</span>)}
          </div>
          <h3 className="font-bold mt-5 text-sm">Recent notes</h3>
          <div className="flex flex-col gap-2 mt-2">
            {data.recent_notes.length === 0 && <span className="text-sm" style={{ color: "var(--muted)" }}>No saved notes yet.</span>}
            {data.recent_notes.map((note) => (
              <div key={note.id} className="rounded-xl p-2 text-sm" style={{ background: "var(--surface-2)" }}>
                <div className="font-semibold">{note.title}</div>
                <div className="text-xs truncate" style={{ color: "var(--muted)" }}>{note.content}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="panel p-5">
        <h2 className="font-bold">Recent activity</h2>
        <div className="grid md:grid-cols-2 gap-3 mt-3">
          {data.recent_conversations.length === 0 && <span className="text-sm" style={{ color: "var(--muted)" }}>No study conversations yet.</span>}
          {data.recent_conversations.map((item) => (
            <div key={item.id} className="rounded-xl p-3" style={{ background: "var(--surface-2)" }}>
              <div className="font-semibold text-sm">{item.title}</div>
              <div className="text-xs mt-1" style={{ color: "var(--muted)" }}>
                {item.personality} · {item.mode} · {item.message_count} messages
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
