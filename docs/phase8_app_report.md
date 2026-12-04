# Phase 8 — API + Emerald vault UI

**Run:** `uvicorn app.main:app --reload` → http://localhost:8000 (API docs at `/api/docs`)

## API (Architecture §13): all 9 routes, plus `/api/meta`
`/api/health`, `/api/amcs`, `/api/schemes`, `/api/fact-card`, `/api/suggest`, `POST /api/ask`, `/api/compare`, `/api/statements`, `/api/sources`.
- Model and index load once at startup; `/api/health` reports `index_ready`.
- Question text is replaced with `[redacted: PII]` in logs when PII is detected (tested).
- Refusal, returns, PII and out-of-scope responses carry 2 alternative questions.
- Input limits: 1–500 characters; unknown AMC/scheme → 404.

## UI (`web/index.html`, `styles.css`, `app.js`; plain JS, no build step)
Header with facts-only note · welcome line · 3 AMC cards → 5 scheme cards → fact card (each field with source + date) · 3 example questions · typeahead · suggestion chips · answer card (source pill with hover snippet, "Last updated from sources") · refusal card · "Reading … documents" loading text · Compare tab with "Show differences only" · Statements tab · Sources drawer (32 docs) · footer disclaimer + independence note. No Groww logo, colours or wordmark.

## Checks
- Desktop 1280 px and mobile 375 px: no horizontal overflow, 0 console errors.
- 179/179 tests (5 new API tests).

## Fixes during Phase 8
| Issue | Fix |
|---|---|
| FastAPI 0.165 telemetry bug → every route 500 | Pinned `fastapi==0.115.12` |
| PII question text was written to the log | Redact based on the response type as well as the classifier; test added |
| HDFC Liquid exit-load answer garbled from a PDF table | Exit load now facts-first (checked value), like expense ratio/AUM/riskometer |
| Typeahead ignored partial words ("exi") | Prefix matching |
| Sources showed scheme "ALL" | Shown as "All schemes" |

Screenshots: `docs/screens/1_home.png` … `7_mobile.png`.
