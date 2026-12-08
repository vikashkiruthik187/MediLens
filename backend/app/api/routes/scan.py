"""Image OCR scan, voice transcript scan, and confirmation routes."""

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.api.routes.drugs import _to_summary
from app.api.schemas import (
    ScanCandidate,
    ScanConfirmRequest,
    ScanConfirmResponse,
    ScanResponse,
    VoiceScanRequest,
)
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.core.safety import DISCLAIMER_TEXT, UNIDENTIFIED_MSG
from app.db.models import Drug, InputType, SearchHistory, User
from app.db.session import get_db
from app.services.matching import match_drugs
from app.services.ocr import OCREngineError, extract_text_from_image

router = APIRouter(prefix="/scan", tags=["scan"])

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _build_scan_response(
    db: Session,
    input_type: str,
    extracted_text: str,
    use_phonetic: bool,
) -> ScanResponse:
    settings = get_settings()
    matches = match_drugs(
        db,
        extracted_text,
        limit=3,
        use_phonetic=use_phonetic,
        min_score=0.35,
    )
    if not matches or matches[0].confidence < settings.match_threshold:
        return ScanResponse(
            input_type=input_type,
            extracted_text=extracted_text,
            identified=False,
            message=UNIDENTIFIED_MSG,
            candidates=[],
            disclaimer=DISCLAIMER_TEXT,
        )

    return ScanResponse(
        input_type=input_type,
        extracted_text=extracted_text,
        identified=True,
        message="Please confirm which medicine matches your scan.",
        candidates=[
            ScanCandidate(
                drug=_to_summary(m.drug),
                confidence=m.confidence,
                matched_on=m.matched_on,
            )
            for m in matches
        ],
        disclaimer=DISCLAIMER_TEXT,
    )


@router.post("/image", response_model=ScanResponse)
@limiter.limit("20/minute")
async def scan_image(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ScanResponse:
    """Process an uploaded medicine photo in memory and return top 3 candidates."""
    settings = get_settings()
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format. Please upload a JPEG, PNG, or WebP image.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Image exceeds the {settings.max_upload_mb} MB upload limit.",
        )

    try:
        extracted_text = extract_text_from_image(raw_bytes)
    except OCREngineError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not extracted_text:
        return ScanResponse(
            input_type="image",
            extracted_text="",
            identified=False,
            message=UNIDENTIFIED_MSG,
            candidates=[],
            disclaimer=DISCLAIMER_TEXT,
        )

    return _build_scan_response(db, "image", extracted_text, use_phonetic=False)


@router.post("/voice", response_model=ScanResponse)
@limiter.limit("30/minute")
def scan_voice(
    request: Request,
    payload: VoiceScanRequest,
    db: Session = Depends(get_db),
) -> ScanResponse:
    """Match a spoken transcript using fuzzy + phonetic similarity."""
    return _build_scan_response(db, "voice", payload.transcript.strip(), use_phonetic=True)


@router.post("/confirm", response_model=ScanConfirmResponse)
def confirm_scan(
    payload: ScanConfirmRequest,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> ScanConfirmResponse:
    """Record user confirmation of a matched medicine and log search history."""
    drug = db.query(Drug).filter(Drug.id == payload.matched_drug_id).first()
    if not drug:
        raise HTTPException(status_code=404, detail="Selected medicine not found.")

    entry = SearchHistory(
        user_id=current_user.id if current_user else None,
        input_type=InputType(payload.input_type),
        raw_input=payload.raw_input[:500],
        matched_drug_id=drug.id,
        confidence=payload.confidence,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)

    return ScanConfirmResponse(
        confirmed_drug=_to_summary(drug),
        history_id=entry.id,
        disclaimer=DISCLAIMER_TEXT,
    )
