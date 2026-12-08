"""ORM models matching PROJECT_SPEC.md Section 5."""

from datetime import datetime, timezone
import enum
import uuid

from sqlalchemy import (
    JSON,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SectionType(str, enum.Enum):
    """Official drug label section types."""

    indications = "indications"
    warnings = "warnings"
    contraindications = "contraindications"
    adverse_reactions = "adverse_reactions"
    drug_interactions = "drug_interactions"
    other = "other"


class InputType(str, enum.Enum):
    """User query input modalities."""

    text = "text"
    voice = "voice"
    image = "image"


class User(Base):
    """Registered user account."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    cabinet_items: Mapped[list["CabinetItem"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    search_history: Mapped[list["SearchHistory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Drug(Base):
    """Normalized medicine record."""

    __tablename__ = "drugs"
    __table_args__ = (UniqueConstraint("source", "source_id", name="uq_drugs_source_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    generic_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    brand_names: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="openFDA")
    source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    label_sections: Mapped[list["LabelSection"]] = relationship(
        back_populates="drug", cascade="all, delete-orphan"
    )


class BrandMap(Base):
    """Optional brand-to-ingredient mapping (e.g., common regional brands)."""

    __tablename__ = "brand_map"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    brand_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    ingredient_names: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    evidence_note: Mapped[str] = mapped_column(Text, nullable=False, default="")


class LabelSection(Base):
    """Official label text section with source attribution and fetch timestamp."""

    __tablename__ = "label_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    drug_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("drugs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    section_type: Mapped[SectionType] = mapped_column(Enum(SectionType), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    source_name: Mapped[str] = mapped_column(String(128), nullable=False)
    source_url: Mapped[str] = mapped_column(String(512), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    drug: Mapped["Drug"] = relationship(back_populates="label_sections")


class Interaction(Base):
    """Optional structured interaction pair (smaller drug_id stored first)."""

    __tablename__ = "interactions"
    __table_args__ = (
        UniqueConstraint("drug_a_id", "drug_b_id", "source", name="uq_interactions_pair_source"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    drug_a_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False
    )
    drug_b_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False
    )
    severity: Mapped[str | None] = mapped_column(String(64), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(128), nullable=False)


class CabinetItem(Base):
    """User's saved medicine cabinet item."""

    __tablename__ = "cabinet_items"
    __table_args__ = (UniqueConstraint("user_id", "drug_id", name="uq_cabinet_user_drug"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    drug_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False
    )
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user: Mapped["User"] = relationship(back_populates="cabinet_items")
    drug: Mapped["Drug"] = relationship()


class SearchHistory(Base):
    """User lookup history (never stores raw images or audio)."""

    __tablename__ = "search_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )
    input_type: Mapped[InputType] = mapped_column(Enum(InputType), nullable=False)
    raw_input: Mapped[str] = mapped_column(Text, nullable=False)
    matched_drug_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("drugs.id", ondelete="SET NULL"), nullable=True
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user: Mapped["User"] = relationship(back_populates="search_history")
    matched_drug: Mapped["Drug | None"] = relationship()
