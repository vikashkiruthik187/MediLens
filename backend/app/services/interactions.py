"""Evidence-only drug interaction checker using cited official label text."""

from dataclasses import dataclass, field
from datetime import datetime
import re

from sqlalchemy.orm import Session

from app.core.safety import NOT_FOUND_INTERACTION_MSG, strip_dosing_instructions
from app.db.models import Drug, Interaction, LabelSection, SectionType


@dataclass
class EvidenceSnippet:
    """A single cited sentence/passage from an official drug label."""

    quote: str
    section: str
    source_name: str
    source_url: str
    fetched_at: datetime | None


@dataclass
class PairInteractionResult:
    """Interaction check result for a single pair of drugs."""

    drug_a_id: int
    drug_a_name: str
    drug_b_id: int
    drug_b_name: str
    found: bool
    message: str
    evidence: list[EvidenceSnippet] = field(default_factory=list)


_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def _candidate_terms(drug: Drug) -> list[str]:
    terms = [drug.generic_name]
    for brand in drug.brand_names or []:
        if brand and brand not in terms:
            terms.append(brand)
    return [t.strip() for t in terms if len(t.strip()) >= 3]


def _extract_matching_sentences(section: LabelSection, target_terms: list[str]) -> list[EvidenceSnippet]:
    sentences = _SENTENCE_SPLIT_RE.split(section.text.strip())
    matches: list[EvidenceSnippet] = []
    patterns = [re.compile(rf"\b{re.escape(term)}\b", re.I) for term in target_terms]

    for sentence in sentences:
        clean = sentence.strip()
        if not clean:
            continue
        if any(pat.search(clean) for pat in patterns):
            matches.append(
                EvidenceSnippet(
                    quote=strip_dosing_instructions(clean),
                    section=section.section_type.value,
                    source_name=section.source_name,
                    source_url=section.source_url,
                    fetched_at=section.fetched_at,
                )
            )
    return matches


def check_interactions_for_drugs(db: Session, drug_ids: list[int]) -> list[PairInteractionResult]:
    """Check all pairs among the selected drug IDs using only cited label evidence."""
    unique_ids = list(dict.fromkeys(drug_ids))
    drugs_by_id = {
        d.id: d for d in db.query(Drug).filter(Drug.id.in_(unique_ids)).all()
    }
    ordered_drugs = [drugs_by_id[did] for did in unique_ids if did in drugs_by_id]
    results: list[PairInteractionResult] = []

    for i in range(len(ordered_drugs)):
        for j in range(i + 1, len(ordered_drugs)):
            drug_a = ordered_drugs[i]
            drug_b = ordered_drugs[j]

            evidence: list[EvidenceSnippet] = []
            seen_quotes: set[str] = set()

            # Check drug A's interaction & warning sections for mentions of drug B
            a_sections = (
                db.query(LabelSection)
                .filter(
                    LabelSection.drug_id == drug_a.id,
                    LabelSection.section_type.in_(
                        [SectionType.drug_interactions, SectionType.contraindications]
                    ),
                )
                .all()
            )
            for sec in a_sections:
                for snip in _extract_matching_sentences(sec, _candidate_terms(drug_b)):
                    if snip.quote not in seen_quotes:
                        seen_quotes.add(snip.quote)
                        evidence.append(snip)

            # Check drug B's interaction & warning sections for mentions of drug A
            b_sections = (
                db.query(LabelSection)
                .filter(
                    LabelSection.drug_id == drug_b.id,
                    LabelSection.section_type.in_(
                        [SectionType.drug_interactions, SectionType.contraindications]
                    ),
                )
                .all()
            )
            for sec in b_sections:
                for snip in _extract_matching_sentences(sec, _candidate_terms(drug_a)):
                    if snip.quote not in seen_quotes:
                        seen_quotes.add(snip.quote)
                        evidence.append(snip)

            # Check optional structured interactions table (smaller id first)
            small_id, large_id = sorted((drug_a.id, drug_b.id))
            structured = (
                db.query(Interaction)
                .filter(Interaction.drug_a_id == small_id, Interaction.drug_b_id == large_id)
                .all()
            )
            for item in structured:
                quote = strip_dosing_instructions(item.description)
                if quote not in seen_quotes:
                    seen_quotes.add(quote)
                    evidence.append(
                        EvidenceSnippet(
                            quote=quote,
                            section="structured_interaction",
                            source_name=item.source,
                            source_url="https://open.fda.gov/apis/drug/label/",
                            fetched_at=None,
                        )
                    )

            if evidence:
                results.append(
                    PairInteractionResult(
                        drug_a_id=drug_a.id,
                        drug_a_name=drug_a.generic_name,
                        drug_b_id=drug_b.id,
                        drug_b_name=drug_b.generic_name,
                        found=True,
                        message="Potential interaction evidence found in official label text.",
                        evidence=evidence,
                    )
                )
            else:
                results.append(
                    PairInteractionResult(
                        drug_a_id=drug_a.id,
                        drug_a_name=drug_a.generic_name,
                        drug_b_id=drug_b.id,
                        drug_b_name=drug_b.generic_name,
                        found=False,
                        message=NOT_FOUND_INTERACTION_MSG,
                        evidence=[],
                    )
                )

    return results
