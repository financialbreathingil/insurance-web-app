# CLAUDE.md — Insurance Agent App (working plan + memory)

> **Read this at the start of every session.** It's the single source of truth for what
> this app is, the target flow, what's done, what's next, and the open feedback.
> Update it whenever scope or status changes.

---

## What this is
A web app that lets an insurance agent (Guy / איגולים) onboard a **Keren Hishtalmut**
(study-fund) client and auto-generate all the signed company forms in minutes instead of
~10 min of manual re-typing, dozens of times a month.

Core idea: **collect each client's data once → reuse across all 7 Clal forms** (and renewals).

## Repos
- `insurance-web-app` (this) — the web app: React client + FastAPI api. **Active.**
- `insurance-agent-bot` (`insurance-agent-v2`) — WhatsApp bot + the tested `core_filler` engine + docs.

---

## Target flow — AGENT-FIRST (decided 2026-06-09, see FLOW.md)
```
1. AGENT fills first   → picks client + product; agent-only fields: investment track (מסלול),
                          management fee (0.5%), agency details. Client never sees these.
2. CLIENT fills        → upload ID (front/back/ספח) → OCR autofill → personal, bank,
                          beneficiaries, FATCA, KYC.
3. CLIENT previews → signs (finger/digital).
4. AGENT receives      → agent's signature AUTO-APPLIED from saved settings.
5. SYSTEM sends        → directly to the insurance company by email.
```
Today the app is **client-only**; agent-first is the target to build.

---

## How to run (dev)
```bash
# backend
cd insurance-web-app/api
~/insurance-forms/venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8000
# frontend
cd insurance-web-app/client && npm run dev -- --host 0.0.0.0
# open
http://localhost:5173/dev-agent        # this machine
http://192.168.0.4:5173/dev-agent       # phone on same WiFi
```
- Dev agent slug: `dev-agent` (auto-seeded in SQLite).
- DB: SQLite fallback at `/tmp/insurance_dev.db` (Supabase optional via env).
- OCR: Gemini (key in `api/.env`, gitignored). Models: gemini-2.5-flash → 2.0-flash → 2.5-flash-lite.

## Key files
| File | Role |
|------|------|
| `api/main.py` | API: agents, draft upload, run-ocr, form, sign, pdfs |
| `api/ocr.py` | Gemini OCR — parallel sides, model fallback, **HEIC→JPEG** convert |
| `api/pdf_filler.py` | Fills the 7 Clal PDFs — **Rubik+bidi** Hebrew rendering (no more "....") |
| `api/db.py` | SQLite/Supabase abstraction |
| `client/src/components/StepUpload.jsx` | ID upload — server-side incremental save, resumable, OCR-fail message |
| `client/src/components/StepForm.jsx` | Personal details form (persists as typed) |
| `client/src/pages/ClientFlow.jsx` | Flow controller (persists whole flow across reloads) |
| `api/fonts/Rubik.ttf` | Hebrew font (OFL) |

---

## ✅ Done
- ID upload → OCR → review → sign, working on phone
- **Hebrew renders correctly** on all 7 forms (Rubik+bidi; was "...." with helv)
- **Mobile-robust upload**: each photo saved to server instantly, survives reloads; PDF + gallery; loading screen
- **HEIC (iPhone) support**: converted to JPEG server-side before OCR
- OCR: parallel sides (~3x faster) + model fallback on 503; clear client error message on failure
- Whole flow + form values persist across reloads
- `core_filler` engine built test-first (20 tests) in the bot repo

## 🔲 TODO backlog (priority order)
1. **Complete data for all 7 forms** — add client steps: **beneficiaries (מוטבים)**, **FATCA/tax**, **KYC** (מקור כספים, איש ציבור, תושב חוץ). Move **track + 0.5% fee to the agent side**.
2. **Agent-first flow** — agent-side form (step 1) + **agent signature on file**, auto-stamped (step 4).
3. **Email delivery** to the insurance company (step 5).
4. **Agent CRM + follow-up** — statuses + auto WhatsApp/email reminders (Module B).
5. **Wire `core_filler` (tested engine)** into the web app, replacing ad-hoc `pdf_filler.py`.

## 🐞 Open feedback from user (2026-06-10)
- [ ] **Bank name = dropdown** (גלגלת) of Israeli banks, paired with **bank code**; same for branch.
- [ ] **OCR accuracy**: name sometimes split/misread (e.g. "אורן אריה לי" → "אורי/לוי"); **address not always filled correctly**. Improve the OCR prompt + field parsing, and prefill address fields into the form.
- [ ] **Phone auto-fill from WhatsApp** — the client's phone should come from their WhatsApp number, not typed.
- [ ] Consider client-side HEIC→JPEG to speed up upload (HEIC files are large).

## ⏳ Pending from user (needed to finish)
- [ ] Exact **who-fills-what** split (agent vs client) — after Guy's input
- [ ] **Insurance company emails** + agent email
- [ ] **SMTP credentials** for sending

---

## Working notes
- `.env` and keys are gitignored — never commit secrets.
- After editing `api/*.py`, restart uvicorn (no --reload). Frontend hot-reloads.
- Don't edit files while the user is mid-test on their phone — HMR reloads reset their state.
