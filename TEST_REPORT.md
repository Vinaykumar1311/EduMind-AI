# EduMind AI — Test Report

Date: 2026-12-25
Ports: backend 8001, frontend 5173

## Automated back-end tests

```bash
cd backend
python -m pytest -q
```

Result: **17 passed** (11 original + 6 new retry-policy tests).

Coverage includes: health and key flags, chat persistence, SSE streaming, missing-key
503, bookmarks, notes and subjects, PDF upload, non-PDF rejection, document summary,
page-reference context, dashboard counts, SQLite persistence, CORS origin checks, and:

- transient 503 errors are retried with bounded backoff;
- permanent 401 errors are not retried;
- `generate_stream` retries before the first token;
- `generate_stream` does not retry after tokens were sent;
- backoff delay is bounded (<= 4 s) and jittered.

## Front-end checks

```bash
cd frontend
npm run build
```

Result: `tsc --noEmit` and Vite production build passed. Route pages are lazy-loaded.
Initial bundle: `index-*.js` 273.56 kB (87.59 kB gzip); the chat page chunk is 360.90 kB
(109.92 kB gzip) and the dashboard chunk (Recharts) is 434.72 kB (125.66 kB gzip).

## Live API verification (real Gemini)

| Check | Result |
| --- | --- |
| `POST /api/chat/stream` | 200, SSE `meta`…`token`…`done`, 5.73 s total, TTFT 5.48 s, 405 chars |
| Friendly personality | Real answer with follow-up question |
| Academic personality | 200, 4354 chars, 5.58 s |
| Seven learning modes | Exercised; occasional upstream 503 returned 502 on one mode in a run |
| PDF upload | 3-page PDF accepted; non-PDF rejected 400 |
| PDF summarize | 1641 chars with sections, 2.54 s |
| Document chat | Cited pages 1-3, 5.06 s |

## Browser / screenshots

Headless Chromium (Playwright) captured real screens from the running app:
`docs/screenshots/dashboard.png`, `dashboard-alt-theme.png`, `main-feature.png`,
`ai-result.png` (live answer to "What is 2 + 2?"), `mobile.png`.

## Known limits

- Intermittent upstream Gemini 503 "high demand" can still surface after 3 attempts.
- A stream is not retried after tokens were sent (to avoid duplicate text).
- Scanned PDFs without a text layer extract no text.
- No authentication; local single-user only.
- `gemini-2.5-flash` is unavailable to new keys; default is `gemini-3.5-flash-lite`.
