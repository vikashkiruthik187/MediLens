"""Personal medicine cabinet routes (authenticated, ownership-checked)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.routes.drugs import _to_summary
from app.api.schemas import CabinetAddRequest, CabinetItemOut
from app.db.models import CabinetItem, Drug, User
from app.db.session import get_db

router = APIRouter(prefix="/cabinet", tags=["cabinet"])


@router.get("", response_model=list[CabinetItemOut])
def list_cabinet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CabinetItemOut]:
    """List saved medicines for the authenticated user."""
    items = (
        db.query(CabinetItem)
        .filter(CabinetItem.user_id == current_user.id)
        .order_by(CabinetItem.added_at.desc())
        .all()
    )
    return [
        CabinetItemOut(
            id=item.id,
            drug=_to_summary(item.drug),
            note=item.note,
            added_at=item.added_at,
        )
        for item in items
    ]


@router.post("", response_model=CabinetItemOut, status_code=status.HTTP_201_CREATED)
def add_cabinet_item(
    payload: CabinetAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CabinetItemOut:
    """Save a medicine to the authenticated user's cabinet."""
    drug = db.query(Drug).filter(Drug.id == payload.drug_id).first()
    if not drug:
        raise HTTPException(status_code=404, detail="Medicine not found.")

    existing = (
        db.query(CabinetItem)
        .filter(CabinetItem.user_id == current_user.id, CabinetItem.drug_id == drug.id)
        .first()
    )
    if existing:
        existing.note = payload.note
        db.commit()
        db.refresh(existing)
        return CabinetItemOut(
            id=existing.id,
            drug=_to_summary(drug),
            note=existing.note,
            added_at=existing.added_at,
        )

    item = CabinetItem(user_id=current_user.id, drug_id=drug.id, note=payload.note)
    db.add(item)
    db.commit()
    db.refresh(item)
    return CabinetItemOut(
        id=item.id,
        drug=_to_summary(drug),
        note=item.note,
        added_at=item.added_at,
    )


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_cabinet_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Remove a medicine from the authenticated user's cabinet."""
    item = (
        db.query(CabinetItem)
        .filter(CabinetItem.id == item_id, CabinetItem.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Cabinet item not found.")
    db.delete(item)
    db.commit()
