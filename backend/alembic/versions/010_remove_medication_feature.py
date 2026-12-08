"""Remove the medication management feature.

Revision ID: 010
Revises: 009
Create Date: 2026-12-08

Medication-linked reminders are retained as ordinary reminders. The medication
records and their metadata are removed with the feature.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy import inspect

revision = "010"
down_revision = "009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "reminder" in tables:
        columns = {column["name"] for column in inspector.get_columns("reminder")}
        if "medication_id" in columns:
            constraints = inspector.get_foreign_keys("reminder")
            constraint_name = next(
                (
                    constraint["name"]
                    for constraint in constraints
                    if constraint.get("constrained_columns") == ["medication_id"]
                ),
                None,
            )
            if constraint_name:
                op.drop_constraint(constraint_name, "reminder", type_="foreignkey")
            op.drop_column("reminder", "medication_id")

    if "medication" in tables:
        op.drop_table("medication")


def downgrade() -> None:
    # The migration intentionally drops medication records. Downgrading restores
    # the schema only; deleted medication data cannot be recovered.
    op.create_table(
        "medication",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("caregiver_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("dosage", sa.String(200), nullable=True),
        sa.Column("moments", postgresql.ARRAY(sa.String(20)), nullable=False),
        sa.Column("frequency", sa.String(10), nullable=False),
        sa.Column("recurrence_days", postgresql.ARRAY(sa.Integer()), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["caregiver_id"], ["caregiver.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_medication_user_id", "medication", ["user_id"])
    op.create_index("ix_medication_caregiver_id", "medication", ["caregiver_id"])
    op.add_column(
        "reminder",
        sa.Column(
            "medication_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.create_foreign_key(
        "reminder_medication_id_fkey",
        "reminder",
        "medication",
        ["medication_id"],
        ["id"],
        ondelete="SET NULL",
    )
