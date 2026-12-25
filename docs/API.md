# EduMind AI — API Documentation

Base URL: `http://127.0.0.1:8001`. Interactive docs: `/docs` (OpenAPI at `/openapi.json`).
All application endpoints are under `/api`. Errors use `{"detail": "..."}`.

## Health

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | `{"status":"ok","app":"EduMind AI","ai_configured":false}` |

## Chat

### `POST /api/chat`

Request body:

```json
{
  "conversation_id": null,
  "message": "Explain photosynthesis",
  "personality": "Friendly",
  "mode": "Explain a Concept",
  "subject": "Biology",
  "document_id": null,
  "regenerate": false
}
```

Response `200`: `conversation_id`, `answer`, `personality`, `mode`, `document_pages`.
Errors: `404` conversation/document not found, `503` missing Gemini key, `502` provider failure, `422` invalid input.

### `POST /api/chat/stream`

Same request body. Response is `text/event-stream`:

```text
event: meta
data: {"conversation_id": 1, "document_pages": [2]}

event: token
data: {"token": "Photosynthesis "}

event: done
data: {"conversation_id": 1, "answer": "...", "document_pages": [2]}
```

On failure the stream sends `event: error` with `{"message": "..."}` and does not save an assistant message.

## Conversations

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/conversations` | List conversations with `message_count`. |
| POST | `/api/conversations` | Create a conversation (`title`, `personality`, `mode`, `subject`). |
| GET | `/api/conversations/{id}` | Conversation metadata and messages. |
| DELETE | `/api/conversations/{id}` | Delete conversation and messages (`204`). |
| POST | `/api/conversations/{id}/bookmark` | Save latest assistant answer as a bookmark note (`201`; `400` if no answer). |

## Documents

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/documents` | List uploaded documents. |
| POST | `/api/documents` | Multipart upload field `file`. PDF only, max `MAX_UPLOAD_MB`. Returns `201`; `400` invalid PDF; `413` too large. |
| GET | `/api/documents/{id}` | Metadata plus `pages_text` (`[{"page":1,"text":"..."}]`). |
| POST | `/api/documents/{id}/summarize` | Summarize with Gemini. `503` if key missing. |
| DELETE | `/api/documents/{id}` | Delete document (`204`). |

Example upload:

```bash
curl -F "file=@notes.pdf;type=application/pdf" http://127.0.0.1:8001/api/documents
```

## Workspace

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/subjects` | List subjects. |
| POST | `/api/subjects` | Create subject (`name`, non-empty, case-insensitive dedupe). |
| DELETE | `/api/subjects/{id}` | Delete subject (`204`). |
| GET | `/api/notes` | List notes and bookmarks. |
| POST | `/api/notes` | Create note (`title`, `content`, optional `subject`, `kind`). |
| DELETE | `/api/notes/{id}` | Delete note (`204`). |
| GET | `/api/dashboard` | Counts, recent conversations/notes and subjects. |

## Example

```bash
curl -X POST http://127.0.0.1:8001/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Teach me recursion step by step","personality":"Academic","mode":"Step-by-Step Learning"}'
```
