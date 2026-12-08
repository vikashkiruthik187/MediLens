"""Evidence-only drug interaction checker endpoint."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import (
    EvidenceOut,
    InteractionCheckRequest,
    InteractionCheckResponse,
    PairInteractionOut,
)
from app.core.safety import DISCLAIMER_TEXT
from app.db.models import Drug
from app.db.session import get_db
from app.services.interactions import check_interactions_for_drugs

router = APIRouter(prefix="/interactions", tags=["interactions"])


@router.post("/check", response_model=InteractionCheckResponse)
def check_interactions(
    payload: InteractionCheckRequest,
    db: Session = Depends(get_db),
) -> InteractionCheckResponse:
    """Check 2 or more medicines for interaction evidence in official label text."""
    unique_ids = list(dict.fromkeys(payload.drug_ids))
    if len(unique_ids) < 2:
        raise HTTPException(
            status_code=400,
            detail="Please select at least 2 distinct medicines to check interactions.",
        )

    existing_count = db.query(Drug).filter(Drug.id.in_(unique_ids)).count()
    if existing_count != len(unique_ids):
        raise HTTPException(status_code=404, detail="One or more selected medicines were not found.")

    pair_results = check_interactions_for_drugs(db, unique_ids)
    return InteractionCheckResponse(
        pairs=[
            PairInteractionOut(
                drug_a_id=pair.drug_a_id,
                drug_a_name=pair.drug_a_name,
                drug_b_id=pair.drug_b_id,
                drug_b_name=pair.drug_b_name,
                found=pair.found,
                message=pair.message,
                evidence=[
                    EvidenceOut(
                        quote=ev.quote,
                        section=ev.section,
                        source_name=ev.source_name,
                        source_url=ev.source_url,
                        fetched_at=ev.fetched_at,
                    )
                    for ev in pair.evidence
                ],
            )
            for pair in pair_results
        ],
        disclaimer=DISCLAIMER_TEXT,
    )
