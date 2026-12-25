# EduMind AI — Installation Guide

## Requirements

- Python 3.11 or newer (verified on Python 3.14)
- Node.js 20 or newer and npm
- A Gemini API key from Google AI Studio (optional for UI testing; required for AI features)

## Back end (port 8001)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env             # add GEMINI_API_KEY
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Check: `curl http://127.0.0.1:8001/api/health` → `{"status":"ok",...}`.
API docs: `http://127.0.0.1:8001/docs`.

## Front end (port 5173)

```bash
cd frontend
npm install
cp .env.example .env             # optional: VITE_API_URL=http://127.0.0.1:8001
npm run dev -- --port 5173 --strictPort
```

Open `http://127.0.0.1:5173`.

## Tests and build

```bash
cd backend && python -m pytest -q        # 11 passed
cd frontend && npm run build             # tsc --noEmit + vite build
```

## Reset local data

Stop the backend, delete `backend/data/edumind.db`, and start the backend again. Tables are recreated automatically.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `GEMINI_API_KEY is not configured on the server.` | Add the key to `backend/.env` and restart the backend. |
| `Port 8001 is already in use` | Stop the other process or choose another port and update `VITE_API_URL` and `CORS_ORIGINS`. |
| CORS error in the browser | Add the exact front-end origin to `CORS_ORIGINS` in `backend/.env`. |
| PDF rejected as unsupported | Use a `.pdf` file with `application/pdf` content type and keep it under `MAX_UPLOAD_MB`. |
| Front end calls the wrong API | Set `VITE_API_URL` in `frontend/.env` and restart Vite. |
