"""Initial schema with pg_trgm support on PostgreSQL.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-05
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "drugs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("generic_name", sa.String(length=255), nullable=False),
        sa.Column("brand_names", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("source_id", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("source", "source_id", name="uq_drugs_source_id"),
    )
    op.create_index("ix_drugs_generic_name", "drugs", ["generic_name"])
    if bind.dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX ix_drugs_generic_name_trgm ON drugs "
            "USING gin (generic_name gin_trgm_ops)"
        )

    op.create_table(
        "brand_map",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("brand_name", sa.String(length=255), nullable=False),
        sa.Column("ingredient_names", sa.JSON(), nullable=False),
        sa.Column("evidence_note", sa.Text(), nullable=False),
    )
    op.create_index("ix_brand_map_brand_name", "brand_map", ["brand_name"])

    op.create_table(
        "label_sections",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "drug_id",
            sa.Integer(),
            sa.ForeignKey("drugs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "section_type",
            sa.Enum(
                "indications",
                "warnings",
                "contraindications",
                "adverse_reactions",
                "drug_interactions",
                "other",
                name="sectiontype",
            ),
            nullable=False,
        ),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("source_name", sa.String(length=128), nullable=False),
        sa.Column("source_url", sa.String(length=512), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_label_sections_drug_id", "label_sections", ["drug_id"])

    op.create_table(
        "interactions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "drug_a_id",
            sa.Integer(),
            sa.ForeignKey("drugs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "drug_b_id",
            sa.Integer(),
            sa.ForeignKey("drugs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("severity", sa.String(length=64), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=128), nullable=False),
        sa.UniqueConstraint("drug_a_id", "drug_b_id", "source", name="uq_interactions_pair_source"),
    )

    op.create_table(
        "cabinet_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "drug_id",
            sa.Integer(),
            sa.ForeignKey("drugs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "drug_id", name="uq_cabinet_user_drug"),
    )
    op.create_index("ix_cabinet_items_user_id", "cabinet_items", ["user_id"])

    op.create_table(
        "search_history",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "input_type",
            sa.Enum("text", "voice", "image", name="inputtype"),
            nullable=False,
        ),
        sa.Column("raw_input", sa.Text(), nullable=False),
        sa.Column(
            "matched_drug_id",
            sa.Integer(),
            sa.ForeignKey("drugs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_search_history_user_id", "search_history", ["user_id"])


def downgrade() -> None:
    op.drop_table("search_history")
    op.drop_table("cabinet_items")
    op.drop_table("interactions")
    op.drop_table("label_sections")
    op.drop_table("brand_map")
    op.drop_table("drugs")
    op.drop_table("users")
