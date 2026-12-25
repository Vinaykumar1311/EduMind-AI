# EduMind AI — AI Study Assistant

EduMind AI turns a simple Gemini study-assistant notebook into a complete learning workspace. It keeps the original two personalities and adds streaming chat, learning modes, notes, bookmarks, subjects, PDF learning with page references, and a real activity dashboard.

## Problem statement

Students often get unstructured, one-size-fits-all answers from generic chatbots. They need a study workspace that adapts explanations to their level, supports different learning tasks (explain, summarise, practise, compare), keeps notes and history, and can answer questions from their own PDFs with page references. EduMind AI solves this as a local, single-user study assistant with honest error handling when the AI key is missing or the model is busy.

## Features implemented

- **AI study chat**: streaming responses (Server-Sent Events), Markdown rendering, code highlighting, copy answer, regenerate answer, persistent chat history, new conversation and delete conversation.
- **Teaching personalities**: Friendly Tutor and Academic Professor.
- **Learning modes**: Explain a Concept, Summarize a Topic, Step-by-Step Learning, Generate Examples, Generate Practice Questions, Explain Code, Compare Concepts.
- **Study workspace**: subjects, saved notes, bookmarked answers and recent study history.
- **Document learning**: PDF upload (15 MB limit), page text extraction with `pypdf`, document summary, document-based chat and page references.
- **Learning dashboard**: real counts for questions, subjects, notes and documents, plus recent activity.
- **UI**: responsive React workspace with light/dark theme, sidebar, session list, right context panel, empty states, errors, loading indicators and suggested prompts.

## Architecture

```mermaid
flowchart LR
  React[React 19 + Vite + Tailwind] -->|JSON / SSE| FastAPI[FastAPI]
  FastAPI --> Chat[Chat service]
  FastAPI --> Docs[Document service]
  Chat --> Gemini[Google Gemini API]
  Chat --> DB[(SQLite)]
  Docs --> PDF[pypdf extraction]
  Docs --> DB
  FastAPI --> Workspace[Notes / Subjects / Dashboard]
  Workspace --> DB
```

## Technology stack

- Back end: Python 3.11+, FastAPI, SQLAlchemy, Pydantic, SQLite, `google-genai`, `pypdf`.
- Front end: React 19, TypeScript, Vite, Tailwind CSS, React Router, Recharts, Lucide icons, Framer Motion, React Markdown, highlight.js.
- Tests: pytest with FastAPI TestClient and mocked AI calls.

## Project structure

```text
01-AI-STUDY-ASSISTANT/
├── backend/
│   ├── app/
│   │   ├── ai/study_assistant.py
│   │   ├── api/routes/
│   │   ├── services/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/pages/
│   ├── src/api.ts
│   ├── src/App.tsx
│   └── .env.example
├── docs/screenshots/
└── .env.example
```

## Local setup

### Back end

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # add your GEMINI_API_KEY
uvicorn app.main:app --reload --port 8001
```

### Front end

```bash
cd frontend
npm install
cp .env.example .env             # optional: VITE_API_URL
npm run dev
```

Open `http://127.0.0.1:5173`.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | empty | Gemini API key. Required for AI answers and summaries. |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model name. |
| `EDUMIND_DATABASE_URL` | `sqlite:///./data/edumind.db` | SQLite database URL. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed front-end origins. |
| `MAX_UPLOAD_MB` | `15` | Maximum PDF upload size. |

The front end uses `VITE_API_URL` (default `http://127.0.0.1:8001`). API keys live only in the back-end environment and are never sent to the browser.

## API endpoints

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | Health check and whether the Gemini key is configured. |
| POST | `/api/chat` | Non-streaming chat answer. |
| POST | `/api/chat/stream` | SSE streaming chat (`meta`, `token`, `done`, `error` events). |
| GET/POST | `/api/conversations` | List or create conversations. |
| GET/DELETE | `/api/conversations/{id}` | Read or delete a conversation. |
| POST | `/api/conversations/{id}/bookmark` | Save the last answer as a note. |
| GET/POST | `/api/notes` | List or create notes. |
| DELETE | `/api/notes/{id}` | Delete a note. |
| GET/POST | `/api/subjects` | List or create subjects. |
| DELETE | `/api/subjects/{id}` | Delete a subject. |
| GET | `/api/dashboard` | Dashboard statistics and recent activity. |
| GET/POST | `/api/documents` | List or upload PDF documents. |
| GET/DELETE | `/api/documents/{id}` | Read metadata/pages or delete a document. |
| POST | `/api/documents/{id}/summarize` | Summarize a document with Gemini. |

Interactive API docs: `http://127.0.0.1:8001/docs`.

## Testing

```bash
cd backend
python -m pytest -q
```

Observed result: **17 passed**. Tests mock Gemini and cover chat persistence, streaming, missing-key errors, bookmarks, notes, subjects, PDF upload, document summary, page references, dashboard counts, SQLite file persistence across a fresh connection, CORS origin checks, and retry-policy tests (transient 503 retried, permanent 401 not retried, no retry after tokens were streamed).

Front end check:

```bash
cd frontend
npm run build
```

Observed result: TypeScript check and production Vite build passed.

### Live verification

With real credentials, the running app was verified for streaming chat (SSE `meta`/`token`/`done`), Friendly and Academic personalities, all seven learning modes, PDF upload/summarize/chat with page citations, and the dashboard. See `TEST_REPORT.md` for results and latencies. Scanned PDFs without a text layer are not supported (they extract no text).

## Security notes

- API keys are read only from the back-end environment.
- Uploads are restricted to PDF files and the configured size limit.
- CORS is restricted to local front-end origins by default.
- Errors shown to the browser do not include internal stack traces.
- The front end never receives the Gemini key.

## Deployment

- **Back end**: deploy `backend/` to Render, Railway, Fly.io or a similar Python host. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Add `GEMINI_API_KEY`, `GEMINI_MODEL`, `EDUMIND_DATABASE_URL` and `CORS_ORIGINS`.
- **Front end**: deploy `frontend/` to Vercel, Netlify or Cloudflare Pages. Set `VITE_API_URL` to the public back-end URL and build with `npm run build`.
- SQLite is suitable for a single small instance. For multi-instance production, replace it with PostgreSQL.
- Add the deployed front-end origin to `CORS_ORIGINS`.

## Screenshots

Screenshots were captured from the running app with Playwright (Chromium).

| Dashboard | Study chat with live AI answer | Light theme |
| --- | --- | --- |
| ![Dashboard](docs/screenshots/dashboard.png) | ![Chat result](docs/screenshots/ai-result.png) | ![Light theme](docs/screenshots/dashboard-alt-theme.png) |

| Main feature | Mobile | Mobile menu |
| --- | --- | --- |
| ![Chat](docs/screenshots/main-feature.png) | ![Mobile](docs/screenshots/mobile.png) | ![Mobile menu](docs/screenshots/mobile-menu.png) |

More images: `docs/screenshots/secondary-page.png` (documents page), `docs/screenshots/error-state.png` (document summarize error), `docs/screenshots/chat-stream-error.png` (error state from the earlier missing-key audit).

## Important implementation decisions

- **Model:** `gemini-3.5-flash-lite` is the default because `gemini-2.5-flash` is not available to new Google AI Studio keys. Set `GEMINI_MODEL` to override.
- **Streaming:** `/api/chat/stream` uses Server-Sent Events. The assistant answer is saved only after the stream completes, so partial or failed streams do not create fake completed answers.
- **Retries:** transient Gemini 429/5xx errors are retried up to 3 attempts in total with bounded exponential backoff (0.5 s base, 4 s cap) and jitter. Permanent errors such as 401/403 are not retried. A stream is never restarted after tokens were sent, to avoid duplicate text.
- **PDF handling:** uploads are PDF-only, bounded to `MAX_UPLOAD_MB`, parsed in memory with `pypdf`, and never written to disk or executed. Relevant pages are selected by keyword overlap and page numbers are cited.
- **Lazy loading:** route pages are loaded with `React.lazy` and `Suspense`, so the initial JavaScript bundle is about 274 kB (88 kB gzip) and page-specific libraries load on demand.
- **No authentication:** this is a single-user local workspace. Do not expose it publicly without adding authentication.

## More documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Features](docs/FEATURES.md)
- [Installation guide](docs/INSTALLATION.md)
- [API documentation](docs/API.md)
- [Environment configuration](docs/ENVIRONMENT.md)
- [Test report](TEST_REPORT.md)
- [Interview preparation](INTERVIEW_PREPARATION.md)
