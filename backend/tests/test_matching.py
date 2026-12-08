"""Unit tests for name normalization, noise-token removal, and fuzzy/phonetic matching."""

from sqlalchemy.orm import Session

from app.services.matching import match_drugs, normalize_name, remove_noise_tokens


def test_normalize_name() -> None:
    assert normalize_name("  Ibuprofen, 400mg! ") == "ibuprofen 400mg"


def test_remove_noise_tokens() -> None:
    tokens = remove_noise_tokens("Rx Metformin HCl 500mg Tablets USP Batch 123")
    assert tokens == ["metformin"]


def test_typo_tolerant_matching(db_session: Session) -> None:
    matches = match_drugs(db_session, "ibuprofin", limit=3)
    assert matches
    assert matches[0].drug.generic_name == "Ibuprofen"
    assert matches[0].confidence >= 0.7


def test_phonetic_matching_for_voice(db_session: Session) -> None:
    matches = match_drugs(db_session, "metphormin", limit=3, use_phonetic=True)
    assert matches
    assert matches[0].drug.generic_name == "Metformin"
