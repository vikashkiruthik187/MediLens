"""Drug search, summary, and official label endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.schemas import (
    DrugLabelResponse,
    DrugSearchItem,
    DrugSearchResponse,
    DrugSummary,
    LabelSectionOut,
)
from app.core.safety import DISCLAIMER_TEXT, strip_dosing_instructions
from app.db.models import Drug, LabelSection
from app.db.session import get_db
from app.services.matching import match_drugs

router = APIRouter(prefix="/drugs", tags=["drugs"])


def _to_summary(drug: Drug) -> DrugSummary:
    return DrugSummary(
        id=drug.id,
        generic_name=drug.generic_name,
        brand_names=drug.brand_names or [],
        source=drug.source,
        source_id=drug.source_id,
    )


@router.get("/search", response_model=DrugSearchResponse)
def search_drugs(
    q: str = Query(..., min_length=1, max_length=200),
    limit: int = Query(default=10, ge=1, le=25),
    db: Session = Depends(get_db),
) -> DrugSearchResponse:
    """Typo-tolerant search by generic or brand name."""
    matches = match_drugs(db, q, limit=limit, use_phonetic=False, min_score=0.40)
    return DrugSearchResponse(
        query=q,
        results=[
            DrugSearchItem(
                drug=_to_summary(m.drug),
                confidence=m.confidence,
                matched_on=m.matched_on,
            )
            for m in matches
        ],
        disclaimer=DISCLAIMER_TEXT,
    )


@router.get("/{drug_id}", response_model=DrugSummary)
def get_drug(drug_id: int, db: Session = Depends(get_db)) -> DrugSummary:
    """Return drug summary by ID."""
    drug = db.query(Drug).filter(Drug.id == drug_id).first()
    if not drug:
        raise HTTPException(status_code=404, detail="Medicine not found.")
    return _to_summary(drug)


@router.get("/{drug_id}/label", response_model=DrugLabelResponse)
def get_drug_label(drug_id: int, db: Session = Depends(get_db)) -> DrugLabelResponse:
    """Return official label sections with source attribution and fetch date."""
    drug = db.query(Drug).filter(Drug.id == drug_id).first()
    if not drug:
        raise HTTPException(status_code=404, detail="Medicine not found.")

    sections = db.query(LabelSection).filter(LabelSection.drug_id == drug.id).all()
    return DrugLabelResponse(
        drug=_to_summary(drug),
        sections=[
            LabelSectionOut(
                id=sec.id,
                section_type=sec.section_type.value,
                text=strip_dosing_instructions(sec.text),
                source_name=sec.source_name,
                source_url=sec.source_url,
                fetched_at=sec.fetched_at,
            )
            for sec in sections
        ],
        disclaimer=DISCLAIMER_TEXT,
    )
