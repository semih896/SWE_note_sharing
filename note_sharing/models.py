from datetime import datetime, timezone
from enum import Enum as PyEnum

try:
    from enum import StrEnum
except ImportError:  # Python 3.10 compatibility
    class StrEnum(str, PyEnum):
        def __str__(self) -> str:
            return str(self.value)

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Role(StrEnum):
    STUDENT = "STUDENT"
    MODERATOR = "MODERATOR"


class NoteStatus(StrEnum):
    VISIBLE = "VISIBLE"
    HIDDEN = "HIDDEN"
    REMOVED = "REMOVED"


class ReportStatus(StrEnum):
    OPEN = "OPEN"
    ACCEPTED = "ACCEPTED"
    DISMISSED = "DISMISSED"


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(trim(email)) AND length(email) > 0"),
        CheckConstraint("length(password_hash) > 0"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(Enum(Role, create_constraint=True), default=Role.STUDENT)


class Note(Base):
    __tablename__ = "notes"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0"),
        CheckConstraint("length(trim(course_code)) > 0"),
        CheckConstraint("content_type IN ('application/pdf', 'image/jpeg', 'image/png')"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    course_code: Mapped[str] = mapped_column(String(32))
    description: Mapped[str | None] = mapped_column(String(2000))
    file_key: Mapped[str] = mapped_column(String(32), unique=True)
    content_type: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )
    status: Mapped[NoteStatus] = mapped_column(
        Enum(NoteStatus, create_constraint=True), default=NoteStatus.VISIBLE
    )


class Rating(Base):
    __tablename__ = "ratings"
    __table_args__ = (CheckConstraint("typeof(score) = 'integer' AND score BETWEEN 1 AND 5"),)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    note_id: Mapped[int] = mapped_column(ForeignKey("notes.id"), primary_key=True)
    score: Mapped[int]


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        UniqueConstraint("user_id", "note_id"),
        CheckConstraint("length(trim(reason)) > 0"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    note_id: Mapped[int] = mapped_column(ForeignKey("notes.id"), index=True)
    reason: Mapped[str] = mapped_column(String(500))
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, create_constraint=True), default=ReportStatus.OPEN
    )
