# MediLens

An educational web application that identifies medicines by typed name, spoken name, or photo/camera scan, displays official drug label sections with cited sources and fetch timestamps, and checks two or more medicines for documented interactions using only retrieved label evidence.

> **Disclaimer:** Educational information only. Not medical advice. Consult a doctor or pharmacist.

## Architecture

```
Browser (React + TypeScript + Tailwind CSS)
  ├── Text search, Web Speech API voice capture, getUserMedia camera / upload
  └── HTTPS JSON / multipart
        │
FastAPI Backend (Python 3.12)
  ├── /api/drugs/*         Typo-tolerant fuzzy search + official label sections
  ├── /api/scan/*          In-memory OpenCV + Tesseract OCR, phonetic matching, confirmation
  ├── /api/interactions/*  Evidence-only pairwise sentence retrieval from label text
  ├── /api/auth/*          JWT + bcrypt authentication & account deletion
  ├── /api/cabinet         Personal saved medicine cabinet (ownership-checked)
  └── /api/history         Search/scan history (never stores raw images or audio)
        │
SQLAlchemy 2.x + Alembic -> PostgreSQL 16 (pg_trgm) or local SQLite
```

## Quickstart (Local)

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/ingest_openfda.py --seed-demo
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 3. Docker Compose (PostgreSQL 16 + Backend + Frontend)
```bash
docker compose up --build
```

## Running Tests & Evaluation

```bash
# Backend lint & tests
ruff check backend
cd backend && pytest -q

# Evaluation harness (writes eval/results.md)
python eval/run_eval.py

# Frontend lint & build
cd frontend && npm run lint && npm run build
```

## Data Sources & Licences

- **openFDA Drug Label API** (`https://api.fda.gov/drug/label.json`): Public domain US FDA structured product labeling data.
- **Safety rules** (`.agents/rules/safety.md`): No dosing instructions, no "safe to combine" claims, mandatory source + fetch date on every label section, mandatory user confirmation on every photo/voice scan.
