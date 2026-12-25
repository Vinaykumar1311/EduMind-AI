# EduMind AI — Interview Preparation

This guide is based on the actual source code in `01-AI-STUDY-ASSISTANT`. It describes
what is implemented, not a hypothetical design.

## 1. Problem statement

Students need more than a generic chatbot answer. They need explanations that fit
their level, different study tasks (explain, summarise, practise, compare), saved notes
and history, and answers grounded in their own PDFs with page references. EduMind AI
is a local single-user study workspace for these tasks.

## 2. Why the project was developed

The starting point was a simple Gemini notebook with two personalities. The project
turns that into a full application with streaming chat, seven learning modes, PDF
learning, notes, subjects, conversation history and a dashboard, while keeping failures
honest when the key is missing or the model is busy.

## 3. Architecture

- **Front end:** React 19 + TypeScript + Vite + Tailwind CSS. `src/App.tsx` holds the
  layout, theme toggle, navigation and lazy-loaded route pages.
- **Back end:** FastAPI with routers for chat, conversations, documents, workspace and
  health. `app/services/chat.py` prepares conversations and streams answers.
- **AI layer:** `app/ai/study_assistant.py` builds prompts from personality, learning
  mode, subject and document context, and calls `google-genai`.
- **Data:** SQLite through SQLAlchemy (`Conversation`, `Message`, `Document`, `Note`,
  `Subject`).
- **Reliability:** `app/services/retry.py` retries only transient upstream errors.

## 4. Technology choices

- **FastAPI:** async-friendly, typed request/response models, automatic OpenAPI docs.
- **SQLite + SQLAlchemy ORM:** zero-setup local storage; parameterized queries.
- **google-genai SDK:** direct access to streaming, token limits and error status codes.
- **SSE (`StreamingResponse`):** simpler than WebSockets for one-way token streaming and
  works through normal HTTP.
- **pypdf:** in-memory PDF text extraction with per-page text.
- **Vite + React + Tailwind:** fast build and a responsive UI; route pages use
  `React.lazy` to keep the initial bundle small.

## 5. Back-end workflow

1. `POST /api/chat/stream` calls `prepare_chat`.
2. `prepare_chat` loads or creates a conversation, saves the user message, builds the
   last 12 messages of context, and selects relevant PDF pages when `document_id` is set.
3. `stream_chat_events` sends `meta`, streams `token` events, then saves the assistant
   message and sends `done`. On error it sends an `error` event and returns.
4. Non-streaming `POST /api/chat` uses `generate_answer`.
5. Document routes validate the PDF, extract page texts, store them as JSON, and support
   summarization and document chat.

## 6. AI integration

- `build_system_prompt` combines the chosen personality prompt, learning-mode instruction,
  optional subject and optional document pages with `[Page N]` markers.
- `generate_stream` uses `client.models.generate_content_stream` with
  `max_output_tokens=4096`.
- Default model is `gemini-3.5-flash-lite`; `gemini-2.5-flash` is unavailable to new keys.
- Retry policy: up to 3 attempts in total, bounded exponential backoff (0.5 s base, 4 s cap)
  with jitter, only for transient status codes (429/500/502/503/504) or network errors.
  401/403/400 are not retried. A stream is never restarted after tokens were yielded.

## 7. Database design

- `Conversation`: id, title, personality, mode, subject, timestamps, messages relation.
- `Message`: id, conversation_id, role (`user`/`assistant`), content, created_at.
- `Document`: id, filename, pages, page_texts (JSON list of `{page, text}`), summary,
  uploaded_at.
- `Note`: saved notes and bookmarked answers (`kind` distinguishes them).
- `Subject`: unique subject names.
- `get_db` opens one session per request and closes it in `finally`. Streaming saves use
  a short-lived session after the stream completes.

## 8. Important algorithms and concepts

- **Relevant page selection:** tokenise the question and each page into words longer than
  3 characters, score by overlap, sort by score then page number, and fit pages into a
  12,000-character budget. This is simple lexical retrieval, not embeddings.
- **SSE framing:** each event is `event: <name>\ndata: <json>\n\n`.
- **Retry with jitter:** `ceiling = min(4, 0.5 * 2^attempt)`, delay = ceiling * random in
  [0.5, 1.0].
- **Upload guard:** check `.pdf` suffix and MIME type, check `UploadFile.size`, then read
  at most `limit + 1` bytes.

## 9. API communication

- Front end reads `VITE_API_URL` (default `http://127.0.0.1:8001`).
- Normal requests use JSON. Streaming reads the SSE response and appends tokens to the
  current assistant message.
- Errors return HTTP 400/404/413/502/503 with short messages; SSE uses an `error` event.
- `/api/health` returns only booleans (`ai_configured`), never keys.

## 10. Error handling

- Missing key → `AIConfigurationError` → HTTP 503 with a setup message.
- Upstream/other failure → logged with `logger.exception`, HTTP 502 generic message.
- Streaming failure → logged server-side, SSE `error` event; partial answer is not saved.
- Invalid PDF → 400; too large → 413.
- Pydantic rejects invalid request fields (422).

## 11. Security considerations

- Keys exist only in backend `.env`; frontend uses only the public API URL.
- `.env` is gitignored; `.env.example` has placeholders only.
- Uploads are PDF-only, size-limited, parsed in memory and never executed.
- CORS uses an explicit origin list.
- External links use `rel="noopener noreferrer"`; no `dangerouslySetInnerHTML`.
- **Blocker for public hosting:** no authentication or per-user data isolation.
- No rate limiting on AI calls.

## 12. Technical challenges

1. Streaming answers must also persist to SQLite without creating duplicate messages.
2. Transient Gemini 503 errors caused random 502 responses.
3. Retrying a stream after partial tokens would duplicate text.
4. PDF context can exceed model limits, so pages must be selected.
5. Large PDF uploads could exhaust memory if read fully.

## 13. Solutions implemented

1. The assistant message is saved only once the stream finishes; `prepare_chat` saves the
   user message before streaming so history stays correct.
2. Retry helper classifies errors by status code and retries only transient ones.
3. `generate_stream` tracks `yielded`; it retries only before the first token.
4. `select_relevant_pages` ranks pages by token overlap inside a character budget.
5. The upload route checks size first and reads at most `limit + 1` bytes.

## 14. Limitations

- No authentication; single-user local app.
- SQLite suits a single instance only.
- Lexical page selection can miss synonyms; scanned PDFs have no text layer.
- Upstream 503 can still occur after retries.
- Token usage is not exposed by the API.

## 15. Future improvements

- Add authentication and per-user isolation.
- Add embeddings-based retrieval and OCR for scanned PDFs.
- Add rate limiting and request cancellation.
- Add token usage tracking and response caching.
- Add streaming cancellation tests in a browser harness.

## Realistic interview questions and answers

**Q: Why did you use SSE instead of WebSockets?**
A: The server only sends one-way text tokens. SSE works over normal HTTP, is simple with
FastAPI `StreamingResponse`, and reconnects are easy. WebSockets would add state and
protocol complexity for no benefit here.

**Q: How does a retry avoid duplicating an answer?**
A: `generate_stream` sets `yielded = True` as soon as a token is sent. If an error occurs
after that, it raises instead of retrying. Retry is only allowed before the first token
for transient status codes.

**Q: How do you stop retrying invalid API keys?**
A: `is_transient_error` checks `status_code`/`code` first. Codes 400/401/403/404 return
False. Only 429/500/502/503/504 and network/timeout errors are retried.

**Q: How are page citations produced?**
A: PDF text is stored per page. `select_relevant_pages` picks pages by keyword overlap and
labels blocks `[Page N]`. The system prompt asks the model to cite `[Page N]`, and the API
returns `document_pages`.

**Q: How is conversation context passed to the model?**
A: `prepare_chat` takes the last 12 messages, formats them as `Student:`/`Assistant:`
lines, and includes them before the current question. It is a simple text window, not a
separate memory store.

**Q: Why store page texts as JSON in the Document row?**
A: It keeps the demo simple and portable with one SQLite file. The trade-off is that large
documents increase row size; a production version would use a separate pages table or
object storage.

**Q: How do you prevent large file uploads from using too much memory?**
A: The route checks `UploadFile.size` and then reads only `limit + 1` bytes. If the read
returns more than the limit, it returns 413. Parsing stays in memory and nothing is written
to disk.

**Q: What happens if the model returns an empty answer?**
A: The stream yields an `error` event ("empty response") and the assistant message is not
saved. Non-streaming generation produces an empty string, and the UI shows the error path
from the route.

**Q: Why is `gemini-3.5-flash-lite` the default?**
A: The user's Google AI Studio key returned 404 for `gemini-3.5-flash-lite` because it is not
available to new users. `gemini-3.5-flash-lite` worked reliably and is configurable via
`GEMINI_MODEL`.

**Q: How did you reduce the frontend bundle?**
A: Route pages use `React.lazy` with `Suspense`. Vite splits each page and heavy libraries
(Recharts, Markdown/highlight) into separate chunks, so the initial JS is about 274 kB
(88 kB gzip).

**Q: What is the biggest security gap?**
A: There is no authentication or authorization and no rate limiting. The app is safe for
local single-user use, but exposing it publicly requires authentication, origin
restrictions, and abuse controls.
