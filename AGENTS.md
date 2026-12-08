# MediLens - Agent Instructions

MediLens is an educational web app that identifies a medicine (typed name, spoken name, or photo of the box/strip), shows its official label information with sources, and checks selected medicines for possible interactions using cited label text. It is a portfolio project for SDE and AI internship applications.

Read order for any task: this file, then `PROJECT_SPEC.md`. For any UI work also read `DESIGN.md`. Safety rules in `.agents/rules/safety.md` always apply.

## Stack (do not swap without asking)

- Backend: Python 3.11, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2
- Database: PostgreSQL 16 with the `pg_trgm` extension
- Matching and AI: rapidfuzz, jellyfish (phonetic), OpenCV, pytesseract (Tesseract installed in the Docker image)
- Frontend: React + TypeScript + Vite, Tailwind CSS, React Router
- Speech input: browser Web Speech API first; optional backend Whisper fallback (stretch)
- Auth: JWT access tokens, passwords hashed with argon2 or bcrypt
- Tooling: pytest, ruff, ESLint, Docker Compose, GitHub Actions

## Repository layout

```
medilens/
  AGENTS.md  PROJECT_SPEC.md  DESIGN.md  README.md  docker-compose.yml  .env.example
  .agents/rules/safety.md
  backend/app/{main.py, api/, core/, db/, services/}  backend/scripts/  backend/tests/
  frontend/src/{pages/, components/, hooks/, lib/}
  eval/        # test-set description, eval scripts, results.md
  docs/        # architecture image, screenshots
```

## Commands

- Start everything: `docker compose up --build`
- Backend tests: `docker compose exec backend pytest -q`
- Migrations: `docker compose exec backend alembic upgrade head`
- Ingest label data: `docker compose exec backend python scripts/ingest_openfda.py`
- Frontend dev: `cd frontend && npm install && npm run dev`
- Lint: `ruff check backend` and `npm run lint --prefix frontend`

## How to work

1. Build one milestone at a time, in the order in `PROJECT_SPEC.md`. Before coding a milestone, write a short plan. After finishing it, run the tests, summarise what changed, and stop for review. Do not start the next milestone on your own.
2. Make small, reviewable commits with clear messages.
3. Never invent an API endpoint, field name or dataset. If you are unsure that an external API still exists or what it returns, read its official documentation first and tell me what you found. If it cannot be verified, ask.
4. Keep secrets out of the repo. Configuration comes from environment variables and `.env.example` documents every variable.
5. Write tests alongside code. A milestone is not done until its acceptance criteria pass.
6. Keep dependencies minimal and pin versions in `requirements.txt` and `package-lock.json`.
7. Handle errors with clear user-facing messages. Never show stack traces in the UI.
8. For UI, use only the tokens and components defined in `DESIGN.md`. Do not add random colours, fonts or shadows.

## Non-negotiable safety rules (summary)

Full text is in `.agents/rules/safety.md`. In short: no dosing or "safe to take" statements, every label statement shows its source and fetch date, every scanned or spoken match needs user confirmation, a disclaimer appears on every result screen, and no AI model may generate interaction claims that are not present in retrieved source text.

## Definition of done (whole project)

- Text, voice and image/camera input all reach the same confirm-then-lookup flow
- Database populated with drugs, label sections, users, cabinet and history
- Interaction check returns cited snippets and the exact "not found" wording
- Disclaimers everywhere; no dosing output anywhere
- Tests pass in CI and a fresh clone runs from the README with Docker Compose
- Evaluation results in `eval/results.md` with real measured numbers
