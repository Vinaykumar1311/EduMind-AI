# EduMind AI — Architecture

## System diagram

```mermaid
flowchart LR
  subgraph Browser["Browser (http://127.0.0.1:5173)"]
    UI["React 19 + Vite + Tailwind UI"]
    Pages["Chat · Dashboard · Notes · Documents · Settings"]
    Theme["Light / Dark theme (localStorage)"]
  end

  subgraph Backend["FastAPI (http://127.0.0.1:8001)"]
    API["/api routes"]
    ChatSvc["Chat service (SSE stream)"]
    DocSvc["Document service (pypdf)"]
    Workspace["Notes / Subjects / Bookmarks"]
    AI["Gemini client (google-genai)"]
  end

  DB[("SQLite data/edumind.db")]
  Gemini["Google Gemini API"]

  UI --> Pages
  Pages -->|JSON + multipart| API
  Pages -->|SSE chat stream| API
  API --> ChatSvc
  API --> DocSvc
  API --> Workspace
  ChatSvc --> AI
  DocSvc --> AI
  AI -->|HTTPS + API key| Gemini
  ChatSvc --> DB
  DocSvc --> DB
  Workspace --> DB
```

## Components

| Layer | Path | Responsibility |
| --- | --- | --- |
| Front end shell | `frontend/src/App.tsx` | Routing, responsive sidebar/drawer, theme persistence. |
| Chat | `frontend/src/pages/ChatPage.tsx` | Streaming chat, personality/mode/subject/document controls, history and options drawers, copy/save/regenerate. |
| Dashboard | `frontend/src/pages/DashboardPage.tsx` | Real counts, bar chart, subjects, recent notes and conversations. |
| Documents | `frontend/src/pages/DocumentsPage.tsx` | PDF upload, summarize, delete, loading and error states. |
| API routes | `backend/app/api/routes/` | `health`, `chat`, `conversations`, `documents`, `workspace`. |
| Chat service | `backend/app/services/chat.py` | Conversation lifecycle, context assembly, SSE events, message persistence. |
| Document service | `backend/app/services/documents.py` | Page text extraction and keyword-based page selection for citations. |
| Gemini adapter | `backend/app/ai/study_assistant.py` | Personalities, seven learning modes, prompt building, streaming generation. |
| Data | `backend/app/models.py` | `Conversation`, `Message`, `Subject`, `Note`, `Document`. |

## Chat stream flow

1. The browser posts to `POST /api/chat/stream`.
2. `prepare_chat` creates or loads the conversation, stores the user message, and selects up to 12,000 characters of relevant PDF pages.
3. The response is `text/event-stream` with events: `meta`, `token` (repeated), `done` or `error`.
4. If Gemini succeeds, the assistant answer is saved to SQLite; if the key is missing, an `error` event is sent and no assistant message is stored.
5. The UI updates tokens live, then refreshes the conversation list.

## Data model

- `conversations` 1 → N `messages` (cascade delete).
- `subjects` names are unique case-insensitively.
- `notes` store manual notes and bookmarks (`kind = note | bookmark`).
- `documents` store filename, page count, JSON page texts and summary text.

## Security boundaries

- The Gemini API key exists only in the backend environment.
- PDF bytes are validated by extension/content type and read with a hard byte limit.
- Uploaded files are parsed in memory; nothing is written to disk or executed.
- CORS allows only the configured local front-end origins.
