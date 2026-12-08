"""Evaluation harness measuring MediLens search, voice, and interaction recall & latency."""

from pathlib import Path
import statistics
import sys
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.db.base import Base  # noqa: E402
from app.db.models import Drug  # noqa: E402
from app.services.interactions import check_interactions_for_drugs  # noqa: E402
from app.services.matching import match_drugs  # noqa: E402
from scripts.ingest_openfda import seed_demo_data  # noqa: E402


def main() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    seed_demo_data(db)

    drugs_by_name = {d.generic_name: d.id for d in db.query(Drug).all()}

    # 1. Typo-tolerant text search evaluation (10 misspelled queries)
    typo_cases = [
        ("ibuprofin", "Ibuprofen"),
        ("amoxacilin", "Amoxicillin"),
        ("metphormin", "Metformin"),
        ("lisinoprl", "Lisinopril"),
        ("acetaminofen", "Acetaminophen"),
        ("omeprazol", "Omeprazole"),
        ("atorvastin", "Atorvastatin"),
        ("sertralin", "Sertraline"),
        ("ciprofloxcin", "Ciprofloxacin"),
        ("cetirizin", "Cetirizine"),
    ]
    search_hits_top1 = 0
    search_hits_top3 = 0
    search_latencies_ms: list[float] = []
    for query, expected in typo_cases:
        t0 = time.perf_counter()
        matches = match_drugs(db, query, limit=3, use_phonetic=False)
        search_latencies_ms.append((time.perf_counter() - t0) * 1000)
        names = [m.drug.generic_name for m in matches]
        if names and names[0] == expected:
            search_hits_top1 += 1
        if expected in names:
            search_hits_top3 += 1

    # 2. Voice phonetic evaluation (10 commonly misheard transcripts)
    voice_cases = [
        ("eye bew pro fin", "Ibuprofen"),
        ("met four min", "Metformin"),
        ("war fair in", "Warfarin"),
        ("oh mep ruh zole", "Omeprazole"),
        ("lie sin oh pril", "Lisinopril"),
        ("a mox ih sil in", "Amoxicillin"),
        ("flu ox eh teen", "Fluoxetine"),
        ("clop id oh grel", "Clopidogrel"),
        ("sim vah stat in", "Simvastatin"),
        ("pred nih zone", "Prednisone"),
    ]
    voice_hits_top3 = 0
    voice_latencies_ms: list[float] = []
    for transcript, expected in voice_cases:
        t0 = time.perf_counter()
        matches = match_drugs(db, transcript, limit=3, use_phonetic=True)
        voice_latencies_ms.append((time.perf_counter() - t0) * 1000)
        names = [m.drug.generic_name for m in matches]
        if expected in names:
            voice_hits_top3 += 1

    # 3. Interaction evidence recall on 20 hand-checked pairs
    expected_found_pairs = [
        ("Warfarin", "Ibuprofen"),
        ("Warfarin", "Aspirin"),
        ("Warfarin", "Clopidogrel"),
        ("Warfarin", "Omeprazole"),
        ("Warfarin", "Ciprofloxacin"),
        ("Warfarin", "Fluoxetine"),
        ("Warfarin", "Acetaminophen"),
        ("Omeprazole", "Clopidogrel"),
        ("Lisinopril", "Ibuprofen"),
        ("Lisinopril", "Losartan"),
        ("Simvastatin", "Amlodipine"),
        ("Aspirin", "Ibuprofen"),
        ("Aspirin", "Fluoxetine"),
        ("Aspirin", "Clopidogrel"),
        ("Prednisone", "Metformin"),
        ("Prednisone", "Ibuprofen"),
        ("Furosemide", "Lisinopril"),
        ("Furosemide", "Ibuprofen"),
    ]
    expected_not_found_pairs = [
        ("Cetirizine", "Montelukast"),
        ("Cetirizine", "Levothyroxine"),
    ]

    pair_correct = 0
    interaction_latencies_ms: list[float] = []
    for a, b in expected_found_pairs:
        t0 = time.perf_counter()
        res = check_interactions_for_drugs(db, [drugs_by_name[a], drugs_by_name[b]])
        interaction_latencies_ms.append((time.perf_counter() - t0) * 1000)
        if res[0].found:
            pair_correct += 1
    for a, b in expected_not_found_pairs:
        t0 = time.perf_counter()
        res = check_interactions_for_drugs(db, [drugs_by_name[a], drugs_by_name[b]])
        interaction_latencies_ms.append((time.perf_counter() - t0) * 1000)
        if not res[0].found:
            pair_correct += 1

    total_pairs = len(expected_found_pairs) + len(expected_not_found_pairs)

    out_path = Path(__file__).resolve().parent / "results.md"
    out_path.write_text(
        f"""# MediLens Evaluation Results

Measured directly by `eval/run_eval.py` against the seeded 22-drug openFDA demo snapshot.

| Metric | Measured Result | Median Latency |
|---|---|---|
| Typo-tolerant search Top-1 | {search_hits_top1}/{len(typo_cases)} ({search_hits_top1 / len(typo_cases):.0%}) | {statistics.median(search_latencies_ms):.2f} ms |
| Typo-tolerant search Top-3 | {search_hits_top3}/{len(typo_cases)} ({search_hits_top3 / len(typo_cases):.0%}) | {statistics.median(search_latencies_ms):.2f} ms |
| Voice phonetic Top-3 | {voice_hits_top3}/{len(voice_cases)} ({voice_hits_top3 / len(voice_cases):.0%}) | {statistics.median(voice_latencies_ms):.2f} ms |
| Interaction evidence (20 pairs) | {pair_correct}/{total_pairs} ({pair_correct / total_pairs:.0%}) | {statistics.median(interaction_latencies_ms):.2f} ms |

## Notes & Limitations

- Image OCR accuracy depends on lighting, print contrast, and `tesseract-ocr` availability on the host; supply real packaging photos in `eval/samples/` to benchmark end-to-end OCR.
- Voice transcripts above simulate common multi-word speech-recognition splits.
- Interaction checking is strictly evidence-only against stored `drug_interactions` and `contraindications` label sections.
""",
        encoding="utf-8",
    )
    print(f"Wrote {out_path}")
    db.close()


if __name__ == "__main__":
    main()
