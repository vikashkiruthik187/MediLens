"""Search history routes (authenticated, ownership-checked)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.routes.drugs import _to_summary
from app.api.schemas import HistoryItemOut
from app.db.models import SearchHistory, User
from app.db.session import get_db

router = APIRouter(prefix="/history", tags=["history"])


@router.get("", response_model=list[HistoryItemOut])
def list_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[HistoryItemOut]:
    """List past lookups for the authenticated user."""
    rows = (
        db.query(SearchHistory)
        .filter(SearchHistory.user_id == current_user.id)
        .order_by(SearchHistory.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        HistoryItemOut(
            id=row.id,
            input_type=row.input_type.value,
            raw_input=row.raw_input,
            matched_drug=_to_summary(row.matched_drug) if row.matched_drug else None,
            confidence=row.confidence,
            created_at=row.created_at,
        )
        for row in rows
    ]


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_history_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a single history entry belonging to the authenticated user."""
    row = (
        db.query(SearchHistory)
        .filter(SearchHistory.id == item_id, SearchHistory.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="History item not found.")
    db.delete(row)
    db.commit()


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Clear all search history belonging to the authenticated user."""
    db.query(SearchHistory).filter(SearchHistory.user_id == current_user.id).delete()
    db.commit()
