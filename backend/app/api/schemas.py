"""Pydantic v2 request and response schemas."""

from datetime import datetime
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class AuthCredentials(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str


class UserResponse(BaseModel):
    id: str
    email: str
    created_at: datetime


class DrugSummary(BaseModel):
    id: int
    generic_name: str
    brand_names: list[str]
    source: str
    source_id: str


class DrugSearchItem(BaseModel):
    drug: DrugSummary
    confidence: float
    matched_on: str


class DrugSearchResponse(BaseModel):
    query: str
    results: list[DrugSearchItem]
    disclaimer: str


class LabelSectionOut(BaseModel):
    id: int
    section_type: str
    text: str
    source_name: str
    source_url: str
    fetched_at: datetime


class DrugLabelResponse(BaseModel):
    drug: DrugSummary
    sections: list[LabelSectionOut]
    disclaimer: str


class ScanCandidate(BaseModel):
    drug: DrugSummary
    confidence: float
    matched_on: str


class ScanResponse(BaseModel):
    input_type: str
    extracted_text: str
    identified: bool
    message: str
    candidates: list[ScanCandidate]
    disclaimer: str


class VoiceScanRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=300)


class ScanConfirmRequest(BaseModel):
    input_type: str = Field(..., pattern="^(text|voice|image)$")
    raw_input: str = Field(..., min_length=1, max_length=500)
    matched_drug_id: int
    confidence: float = Field(..., ge=0.0, le=1.0)


class ScanConfirmResponse(BaseModel):
    confirmed_drug: DrugSummary
    history_id: int
    disclaimer: str


class InteractionCheckRequest(BaseModel):
    drug_ids: list[int] = Field(..., min_length=2, max_length=15)


class EvidenceOut(BaseModel):
    quote: str
    section: str
    source_name: str
    source_url: str
    fetched_at: datetime | None


class PairInteractionOut(BaseModel):
    drug_a_id: int
    drug_a_name: str
    drug_b_id: int
    drug_b_name: str
    found: bool
    message: str
    evidence: list[EvidenceOut]


class InteractionCheckResponse(BaseModel):
    pairs: list[PairInteractionOut]
    disclaimer: str


class CabinetAddRequest(BaseModel):
    drug_id: int
    note: str = Field(default="", max_length=500)


class CabinetItemOut(BaseModel):
    id: int
    drug: DrugSummary
    note: str
    added_at: datetime


class HistoryItemOut(BaseModel):
    id: int
    input_type: str
    raw_input: str
    matched_drug: DrugSummary | None
    confidence: float
    created_at: datetime
