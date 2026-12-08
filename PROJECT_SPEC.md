# MediLens - Project Specification

Version 1.0. Read `AGENTS.md` first. Build milestone by milestone (Section 10).

## 1. Purpose

Let a user identify a medicine by typing, speaking or photographing it, read its official label information with sources, save medicines to a personal list, and check selected medicines for possible interactions using cited label text.

Audience: students and recruiters reviewing a portfolio project, plus general users trying the demo. This is an educational demo, not a clinical tool.

## 2. Scope

### Must have (MVP)
- Typo-tolerant search by brand or generic name
- Drug detail page with key label sections, source link and fetch date
- Image upload with OCR to identify the drug, then a confirmation step
- Live camera capture in the browser feeding the same pipeline
- Database linked to the app: drugs, label sections, users, cabinet, search history
- Interaction check for 2 or more drugs, evidence-only, with the exact "not found" wording
- Disclaimer on every result screen

### Should have
- Voice input (browser speech recognition) with phonetic matching
- User accounts, personal medicine cabinet, history page
- Confidence score on every scan and voice match
- Data freshness shown in the UI ("Label data fetched on ...")

### Stretch
- Alerts when a saved medicine appears in a recall, shortage or Indian NSQ list
- Backend Whisper fallback for browsers without speech recognition
- Evidence-only AI summary of retrieved label passages
- Brand-to-ingredient table for common Indian brands
- Installable progressive web app

### Non-goals
- Diagnosis, treatment advice, dosing, or "safe to combine" statements
- Real patient data
- Complete coverage of every medicine in every country

## 3. Data sources

Verify each source's current endpoints, fields, limits and terms in its official documentation before coding against it, and report what you found.

| Purpose | Source | Notes |
|---|---|---|
| Labels (primary) | openFDA drug label API (api.fda.gov) | Use a free API key via env var `OPENFDA_API_KEY`. Respect rate limits; ingest into the local database and serve from it. Labels may differ from the product actually sold. |
| Labels (cross-check) | DailyMed web services and update files (US National Library of Medicine) | Optional second source |
| Standard names | RxNorm / RxNav (NLM) | Optional, for name normalisation |
| Interactions | Label "drug interactions" text from the sources above | The earlier RxNav interaction API was discontinued in 2024, so do not use it |
| Recalls and shortages (stretch) | openFDA enforcement and shortages endpoints | Verify they are currently available |
| India (stretch) | CDSCO monthly Not of Standard Quality alert PDFs | PDFs only; no official API found. Parse with care and record the month of each list |

Refresh schedule (stretch): daily for shortages and recalls, weekly for labels, monthly for CDSCO lists. Store `fetched_at` on every record.

## 4. Architecture

```
Browser (React)  -> text | mic | camera | upload
   |  HTTPS JSON / multipart
Backend (FastAPI): auth, search, scan, voice, interactions, cabinet, history
   |-- PostgreSQL (pg_trgm)
   |-- OCR + matching services (OpenCV, pytesseract, rapidfuzz, jellyfish)
   '-- Ingestion scripts (openFDA -> normalise -> store with fetched_at)
```

## 5. Database schema

- `users`: id (uuid pk), email (unique), password_hash, created_at
- `drugs`: id (pk), generic_name (indexed, trigram), brand_names (text[] or child table, indexed), source, source_id, created_at; unique (source, source_id)
- `brand_map` (stretch): id, brand_name (indexed), ingredient_names (text[]), evidence_note
- `label_sections`: id, drug_id (fk), section_type (enum: indications, warnings, contraindications, adverse_reactions, drug_interactions, other), text, source_name, source_url, fetched_at
- `interactions` (optional structured pairs): id, drug_a_id, drug_b_id (store the smaller id first), severity (nullable), description, source; unique (drug_a_id, drug_b_id, source)
- `cabinet_items`: id, user_id (fk), drug_id (fk), note, added_at; unique (user_id, drug_id)
- `search_history`: id, user_id (fk, nullable for guests), input_type (text | voice | image), raw_input (text, never raw images), matched_drug_id (nullable), confidence (float), created_at

Use Alembic migrations for every schema change. Enable `pg_trgm` in the first migration and add trigram indexes on name columns.

## 6. API

All routes under `/api`. JSON errors use `{ "error": { "code": str, "message": str } }`.

| Route | Purpose |
|---|---|
| POST /auth/register, POST /auth/login | Create account, return JWT |
| GET /drugs/search?q= | Ranked matches with similarity score |
| GET /drugs/{id} | Drug summary |
| GET /drugs/{id}/label | Label sections with source and fetched_at |
| POST /scan/image | multipart image (max 5 MB, jpeg/png/webp) -> ranked candidates with confidence |
| POST /scan/voice | transcript text (or audio, stretch) -> ranked candidates |
| POST /scan/confirm | user confirms a candidate; writes search_history |
| POST /interactions/check | body `{ drug_ids: [..] }` -> per-pair evidence snippets or the exact "not found" message |
| GET, POST, DELETE /cabinet | saved medicines (auth required) |
| GET, DELETE /history | search history (auth required) |
| GET /health | liveness check |

## 7. Key flows

### Image flow
1. Frontend captures a frame with `getUserMedia` (HTTPS or localhost) or the user picks a file. On phones an `<input type="file" accept="image/*" capture="environment">` is an acceptable fallback.
2. Backend validates type and size, preprocesses with OpenCV (grayscale, resize, adaptive threshold), runs OCR.
3. Remove noise tokens (units, "tablets", "Rx", batch and date text). Keep candidate name tokens.
4. Match each token against drug names and brands with rapidfuzz and trigram search. Return the top 3 with confidence.
5. User confirms a candidate, then label data is shown.

### Voice flow
1. Browser speech recognition gives a transcript.
2. Match by fuzzy and phonetic similarity. Return the top 3 and require confirmation.

### Interaction flow
1. User selects 2 or more confirmed drugs.
2. For each pair, search drug A's `drug_interactions` text for drug B's generic and brand names, and the reverse. Optionally check the structured `interactions` table.
3. Return matching sentences with section, source link and fetched_at.
4. If nothing is found, return the exact wording from `.agents/rules/safety.md`.

## 8. Screens (design from `DESIGN.md`)

1. **Home / Search**: large search field, three input buttons (camera, microphone, upload), recent searches, disclaimer footer.
2. **Confirm match**: top 3 candidate cards with name, confidence and "This is it" / "Not this" actions.
3. **Drug detail**: header with names and source chips; tabs for Overview, Warnings, Interactions, Adverse reactions; fetched-on date; disclaimer banner.
4. **Interaction checker**: selected-drug chips, "Check" button, per-pair results with evidence quotes and source links.
5. **Cabinet**: saved medicines with remove action and "Check interactions" shortcut.
6. **History**: past lookups with delete.
7. **Auth**: register and login.
8. **About and data sources**: sources, update dates, limits, disclaimer.
9. **Alerts** (stretch).

Accessibility: keyboard reachable controls, visible focus, text contrast that meets WCAG AA, never rely on colour alone (pair severity colours with icons and words), tap targets at least 44 px, camera and mic permission errors explained in plain language.

## 9. Environment variables

`DATABASE_URL`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES`, `OPENFDA_API_KEY`, `MATCH_THRESHOLD`, `MAX_UPLOAD_MB`, `CORS_ORIGINS`. Provide `.env.example` with placeholders only.

## 10. Milestones and acceptance criteria

**M0 - Skeleton.** Docker Compose with backend, frontend, PostgreSQL. `/health` works. CI runs lint and one test.
*Accept:* `docker compose up --build` starts all services; CI is green.

**M1 - Database and ingestion.** Schema, migrations, openFDA ingestion script (idempotent, respects rate limits), label sections stored with source and fetched_at.
*Accept:* at least several hundred drugs ingested; re-running creates no duplicates; ingestion test passes.

**M2 - Search and detail API.** Typo-tolerant search and detail/label endpoints.
*Accept:* tests show misspellings (for example a dropped letter) still find the right drug; label responses always include source and fetched_at.

**M3 - Frontend shell and design.** Routing, design tokens from `DESIGN.md`, Home, Drug detail, About pages, disclaimer component.
*Accept:* search and view a drug end to end in the browser; disclaimer visible on result screens.

**M4 - Image input.** Upload endpoint, preprocessing, OCR, matching, confirmation screen, camera capture component.
*Accept:* works on at least 10 sample photos in `eval/`; low-confidence photos show the "could not identify" path; no images written to disk or logs.

**M5 - Voice input.** Speech capture component, phonetic matching, confirmation.
*Accept:* spoken names return the right drug in the top 3 for the test list; unsupported browsers see a clear fallback message.

**M6 - Interactions.** Evidence-only check with snippets and the exact "not found" wording.
*Accept:* 20 hand-verified pairs behave correctly; a test proves the "not found" message always contains the caveat; no generated claims.

**M7 - Accounts, cabinet, history.** Auth, ownership checks, cabinet, history, delete account.
*Accept:* tests show one user cannot read another's data; passwords are hashed.

**M8 - Evaluation.** Scripts and `eval/results.md` with measured numbers: OCR + matching top-1/top-3, voice top-3, search hit rate, interaction evidence recall, latency.
*Accept:* every number is measured from the committed scripts and test-set descriptions; error analysis included.

**M9 - Polish and ship.** README (architecture, screenshots, results, limits, data sources and licences), demo script, CI badge, cleanup, deployment notes.
*Accept:* a fresh clone runs from the README; known limitations are listed honestly.

**Stretch milestones (only after M9):** freshness jobs and alerts, Whisper fallback, evidence-only AI summary, Indian brand map, PWA.

## 11. Testing requirements

- Unit tests: name normalisation, noise-token removal, matching thresholds, interaction pair ordering.
- API tests: auth required where expected, ownership checks, upload limits, error format.
- Safety tests: the exact "not found" wording, source and fetched_at on label responses, disclaimer present, no dosing text.
- Manual tests: camera capture on a phone and a laptop; microphone permission denied case.
