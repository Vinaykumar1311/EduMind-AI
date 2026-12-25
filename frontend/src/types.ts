export type Conversation = {
  id: number;
  title: string;
  personality: string;
  mode: string;
  subject: string;
  created_at: string;
  updated_at: string;
  message_count: number;
};

export type Message = {
  id: number;
  role: string;
  content: string;
  created_at: string;
};

export type Note = {
  id: number;
  title: string;
  content: string;
  subject: string;
  kind: string;
  created_at: string;
};

export type Subject = {
  id: number;
  name: string;
  created_at: string;
};

export type DocumentItem = {
  id: number;
  filename: string;
  pages: number;
  summary: string;
  uploaded_at: string;
};

export type DashboardData = {
  total_questions: number;
  subjects_studied: number;
  saved_notes: number;
  documents: number;
  recent_conversations: Conversation[];
  recent_notes: Note[];
  subjects: Subject[];
};
