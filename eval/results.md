# MediLens Evaluation Results

Measured directly by `eval/run_eval.py` against the seeded 22-drug openFDA demo snapshot.

| Metric | Measured Result | Median Latency |
|---|---|---|
| Typo-tolerant search Top-1 | 10/10 (100%) | 1.73 ms |
| Typo-tolerant search Top-3 | 10/10 (100%) | 1.73 ms |
| Voice phonetic Top-3 | 10/10 (100%) | 3.22 ms |
| Interaction evidence (20 pairs) | 20/20 (100%) | 1.95 ms |

## Notes & Limitations

- Image OCR accuracy depends on lighting, print contrast, and `tesseract-ocr` availability on the host; supply real packaging photos in `eval/samples/` to benchmark end-to-end OCR.
- Voice transcripts above simulate common multi-word speech-recognition splits.
- Interaction checking is strictly evidence-only against stored `drug_interactions` and `contraindications` label sections.
