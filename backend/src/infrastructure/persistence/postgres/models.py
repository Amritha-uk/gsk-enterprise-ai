"""SQLAlchemy ORM models — PostgreSQL relational schema. Migrations are
managed by Alembic (see backend/alembic/), never by `Base.metadata.create_all`
in application code."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class UserModel(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(36), primary_key=True)  # Entra ID object ID
    display_name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    department: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    review_assignments: Mapped[list["ReviewAssignmentModel"]] = relationship(back_populates="reviewer")


class ReviewAssignmentModel(Base):
    __tablename__ = "review_assignments"

    assignment_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    workflow_id: Mapped[str] = mapped_column(String(36), index=True)
    reviewer_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.user_id"), index=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision: Mapped[str] = mapped_column(String(20), default="pending")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    comments: Mapped[str] = mapped_column(Text, default="")

    reviewer: Mapped["UserModel"] = relationship(back_populates="review_assignments")

    __table_args__ = (Index("ix_review_assignments_workflow_reviewer", "workflow_id", "reviewer_user_id"),)
