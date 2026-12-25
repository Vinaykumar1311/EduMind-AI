# EduMind AI — Features

Built from the Gemini study-assistant notebook. Preserves the Friendly and Academic personalities and upgrades the notebook into a full learning workspace.

## Feature status

| Feature | Status | Notes |
| --- | --- | --- |
| Streaming AI chat (SSE) | Implemented; live model call not verified | SSE `meta`/`token`/`done`/`error` verified with mocked tests and the no-key error path in a live browser. |
| Friendly Tutor personality | Implemented; live model call not verified | Prompt verified by unit tests. |
| Academic Professor personality | Implemented; live model call not verified | Prompt verified by unit tests. |
| Seven learning modes | Implemented; live model call not verified | Explain a Concept, Summarize a Topic, Step-by-Step Learning, Generate Examples, Generate Practice Questions, Explain Code, Compare Concepts. |
| PDF upload | Verified live | Rejects non-PDF (400), enforces size limit, extracts pages with `pypdf`. |
| PDF summarization | Implemented; live model call not verified | Missing key returns a clear 503; mocked test covers summary persistence. |
| Chat with document context + page references | Implemented; live model call not verified | Page selection and `[Page N]` citation prompt covered by tests. |
| Notes | Verified live in browser and API | Create, list, delete; persisted in SQLite. |
| Bookmarks | Verified with mocks; live path needs Gemini | `POST /api/conversations/{id}/bookmark` saves the latest answer. Empty conversations return 400. |
| Subjects | Verified live in browser and API | Add subject on dashboard; duplicate names are deduplicated. |
| Conversation history | Verified live | Create, open, delete conversations; list refreshes after chat. |
| Regenerate answer | Verified with mocks | Replaces the last assistant message. |
| Dashboard with chart | Verified live | Real counts for questions, subjects, notes and documents. |
| Light/dark theme | Verified live | Persists in `localStorage`. |
| Responsive layout | Verified live | Mobile drawer navigation, chat history and study options drawers below desktop widths. |

## Known limits

- AI answers, summaries and streaming tokens require a valid `GEMINI_API_KEY`.
- Scanned/image-only PDFs have no extractable text; pages show as empty context.
- Bookmarks always save the latest assistant answer in the conversation.
- There is no authentication; this is a single-user local workspace.
