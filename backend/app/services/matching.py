"""Typo-tolerant and phonetic drug name matching."""

from dataclasses import dataclass
import re

import jellyfish
from rapidfuzz import fuzz
from sqlalchemy.orm import Session

from app.db.models import Drug

NOISE_TOKENS = {
    "mg",
    "mcg",
    "ml",
    "gm",
    "g",
    "iu",
    "tablet",
    "tablets",
    "tab",
    "tabs",
    "capsule",
    "capsules",
    "cap",
    "caps",
    "rx",
    "usp",
    "ip",
    "bp",
    "exp",
    "expiry",
    "mfg",
    "batch",
    "lot",
    "ndc",
    "oral",
    "solution",
    "syrup",
    "drops",
    "suspension",
    "injection",
    "only",
    "use",
    "take",
    "daily",
    "store",
    "keep",
    "children",
    "extended",
    "release",
    "delayed",
    "er",
    "xr",
    "sr",
    "hcl",
    "sodium",
    "calcium",
}

_UNIT_NUM_RE = re.compile(r"^\d+(?:[./-]\d+)*(?:mg|mcg|ml|g|iu|%)?$")
_PUNCT_RE = re.compile(r"[^a-z0-9\s]")


@dataclass
class DrugMatch:
    """A ranked drug match candidate."""

    drug: Drug
    confidence: float
    matched_on: str


def normalize_name(text: str) -> str:
    """Lowercase, strip punctuation, and collapse whitespace."""
    cleaned = _PUNCT_RE.sub(" ", text.lower())
    return " ".join(cleaned.split())


def remove_noise_tokens(text: str) -> list[str]:
    """Extract candidate medicine name tokens by removing packaging/unit noise."""
    normalized = normalize_name(text)
    tokens: list[str] = []
    for tok in normalized.split():
        if tok in NOISE_TOKENS:
            continue
        if _UNIT_NUM_RE.match(tok):
            continue
        if len(tok) < 3:
            continue
        tokens.append(tok)
    return tokens


def _score_pair(query_norm: str, candidate_norm: str, use_phonetic: bool) -> float:
    """Compute a normalized [0.0, 1.0] similarity score between query and candidate."""
    if not query_norm or not candidate_norm:
        return 0.0
    if query_norm == candidate_norm:
        return 1.0

    ratio = fuzz.ratio(query_norm, candidate_norm) / 100.0
    partial = fuzz.partial_ratio(query_norm, candidate_norm) / 100.0
    token_set = fuzz.token_set_ratio(query_norm, candidate_norm) / 100.0

    # Weight full-string similarity higher so short substrings do not dominate
    fuzzy_score = 0.65 * ratio + 0.20 * token_set + 0.15 * partial
    if candidate_norm.startswith(query_norm) and len(query_norm) >= 3:
        fuzzy_score = max(fuzzy_score, 0.85)

    if not use_phonetic:
        return round(min(fuzzy_score, 1.0), 4)

    q_meta = jellyfish.metaphone(query_norm)
    c_meta = jellyfish.metaphone(candidate_norm)
    meta_sim = fuzz.ratio(q_meta, c_meta) / 100.0 if (q_meta and c_meta) else 0.0
    jw_sim = jellyfish.jaro_winkler_similarity(query_norm, candidate_norm)
    phonetic_score = 0.55 * meta_sim + 0.45 * jw_sim

    combined = max(fuzzy_score, 0.5 * fuzzy_score + 0.5 * phonetic_score)
    return round(min(combined, 1.0), 4)


def match_drugs(
    db: Session,
    query: str,
    limit: int = 10,
    use_phonetic: bool = False,
    min_score: float = 0.35,
) -> list[DrugMatch]:
    """Match a free-text, OCR, or voice query against stored drugs."""
    query_norm = normalize_name(query)
    if not query_norm:
        return []

    candidate_tokens = remove_noise_tokens(query)
    probes = [query_norm]
    if candidate_tokens and " ".join(candidate_tokens) != query_norm:
        probes.append(" ".join(candidate_tokens))
    # Also test individual meaningful tokens for noisy OCR text
    for tok in candidate_tokens:
        if len(tok) >= 4 and tok not in probes:
            probes.append(tok)

    drugs = db.query(Drug).all()
    results: list[DrugMatch] = []

    for drug in drugs:
        best_score = 0.0
        best_label = drug.generic_name

        names_to_check = [drug.generic_name, *(drug.brand_names or [])]
        for name in names_to_check:
            cand_norm = normalize_name(name)
            for probe in probes:
                score = _score_pair(probe, cand_norm, use_phonetic=use_phonetic)
                if score > best_score:
                    best_score = score
                    best_label = name

        if best_score >= min_score:
            results.append(DrugMatch(drug=drug, confidence=best_score, matched_on=best_label))

    results.sort(key=lambda item: item.confidence, reverse=True)
    return results[:limit]
