"""initial schema — users, review_assignments

Revision ID: 0001
Revises:
Create Date: 2026-07-21
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", sa.String(36), primary_key=True),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("department", sa.String(255), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "review_assignments",
        sa.Column("assignment_id", sa.String(36), primary_key=True),
        sa.Column("workflow_id", sa.String(36), nullable=False),
        sa.Column(
            "reviewer_user_id",
            sa.String(36),
            sa.ForeignKey("users.user_id"),
            nullable=False,
        ),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("comments", sa.Text(), nullable=False, server_default=""),
    )
    op.create_index(
        "ix_review_assignments_workflow_reviewer",
        "review_assignments",
        ["workflow_id", "reviewer_user_id"],
    )
    op.create_index("ix_review_assignments_workflow_id", "review_assignments", ["workflow_id"])
    op.create_index(
        "ix_review_assignments_reviewer_user_id", "review_assignments", ["reviewer_user_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_review_assignments_reviewer_user_id", table_name="review_assignments")
    op.drop_index("ix_review_assignments_workflow_id", table_name="review_assignments")
    op.drop_index("ix_review_assignments_workflow_reviewer", table_name="review_assignments")
    op.drop_table("review_assignments")
    op.drop_table("users")
