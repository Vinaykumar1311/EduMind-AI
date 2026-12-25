# EduMind AI — Environment Configuration

Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env`. Never commit real `.env` files.

## Back end

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | For AI features | empty | Google Gemini API key. Without it, health reports `ai_configured: false` and AI endpoints return a clear 503/SSE error. |
| `GEMINI_MODEL` | No | `gemini-3.5-flash-lite` | Gemini model name. Must support `generate_content_stream`. |
| `EDUMIND_DATABASE_URL` | No | `sqlite:///./data/edumind.db` | SQLAlchemy database URL. The parent directory is created automatically. |
| `CORS_ORIGINS` | No | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed browser origins. |
| `MAX_UPLOAD_MB` | No | `15` | Maximum PDF upload size in megabytes. |

## Front end

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `VITE_API_URL` | No | `http://127.0.0.1:8001` | Back-end base URL used by the browser. Never put API keys in `VITE_*` variables because they are visible to users. |

## Get a Gemini key

1. Open Google AI Studio.
2. Create an API key for the Gemini API.
3. Put it in `backend/.env` as `GEMINI_API_KEY=...` and restart the backend.

## Verification

```bash
curl http://127.0.0.1:8001/api/health
# {"status":"ok","app":"EduMind AI","ai_configured":true}
```

Settings in the UI show the backend URL and whether the Gemini key is configured. The key is never sent to the browser.
