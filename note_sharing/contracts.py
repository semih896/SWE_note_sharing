from dataclasses import dataclass, field
from datetime import datetime
from typing import BinaryIO, Protocol

from sqlalchemy.orm import Session

from .models import Note, NoteStatus, Report, ReportStatus, Role, User


@dataclass(frozen=True)
class Actor:
    user_id: int
    role: Role


@dataclass(frozen=True)
class NoteSummary:
    id: int
    owner_id: int
    title: str
    course_code: str
    created_at: datetime
    content_type: str = field(default="application/pdf", kw_only=True)
    file_size: int | None = field(default=None, kw_only=True)
    owner_label: str = field(default="", kw_only=True)
    average: float | None = field(default=None, kw_only=True)
    rating_count: int = field(default=0, kw_only=True)


@dataclass(frozen=True)
class OwnedNote(NoteSummary):
    status: NoteStatus


@dataclass(frozen=True)
class NoteDetail(NoteSummary):
    description: str | None
    status: NoteStatus
    user_rating: int | None = field(default=None, kw_only=True)
    has_reported: bool = field(default=False, kw_only=True)


@dataclass(frozen=True)
class LandingOverview:
    visible_notes: int
    course_count: int
    contributor_count: int
    featured_notes: list[NoteSummary]


@dataclass(frozen=True)
class NoteFile:
    stream: BinaryIO
    content_type: str


@dataclass(frozen=True)
class ReportSummary:
    id: int
    note: NoteSummary
    reason: str
    open_count: int
    note_status: NoteStatus


class AuthService(Protocol):
    def register(self, email: str, password: str) -> Actor: ...
    def login(self, email: str, password: str) -> Actor: ...
    def current_actor(self, session_user_id: int) -> Actor | None: ...


class NoteService(Protocol):
    def upload(
        self, actor: Actor, title: str, course_code: str, description: str | None,
        filename: str, file: BinaryIO,
    ) -> NoteSummary: ...
    def get_visible(self, actor: Actor, note_id: int) -> NoteDetail: ...
    def download(self, actor: Actor, note_id: int) -> NoteFile: ...
    def remove(self, actor: Actor, note_id: int) -> None: ...
    def search_visible(self, actor: Actor, query: str) -> list[NoteSummary]: ...
    def list_owned(self, actor: Actor) -> list[OwnedNote]: ...
    def list_visible_courses(self, actor: Actor) -> list[str]: ...
    def landing_overview(self, limit: int = 6) -> LandingOverview: ...


class RatingService(Protocol):
    def rate(self, actor: Actor, note_id: int, score: int) -> float: ...


class ReportService(Protocol):
    def create_report(self, actor: Actor, note_id: int, reason: str) -> int: ...
    def list_open(self, actor: Actor) -> list[ReportSummary]: ...
    def inspect_hidden(self, actor: Actor, note_id: int) -> NoteDetail: ...
    def review(self, actor: Actor, report_id: int, decision: str) -> NoteStatus: ...


class UserRepository(Protocol):
    def find_by_id(self, session: Session, user_id: int) -> User | None: ...
    def find_by_email(self, session: Session, email: str) -> User | None: ...
    def insert(self, session: Session, user: User) -> None: ...
    def find_emails(self, session: Session, user_ids: set[int]) -> dict[int, str]: ...


class NoteRepository(Protocol):
    def find_by_id(self, session: Session, note_id: int) -> Note | None: ...
    def save(self, session: Session, note: Note) -> None: ...
    def search_visible(self, session: Session, query: str) -> list[Note]: ...
    def list_owned(self, session: Session, owner_id: int) -> list[Note]: ...
    def update_status(self, session: Session, note_id: int, status: NoteStatus) -> None: ...
    def list_visible_courses(self, session: Session) -> list[str]: ...
    def visible_counts(self, session: Session) -> tuple[int, int, int]: ...
    def recent_visible(self, session: Session, limit: int) -> list[Note]: ...


class RatingRepository(Protocol):
    def upsert(self, session: Session, user_id: int, note_id: int, score: int) -> None: ...
    def average(self, session: Session, note_id: int) -> float | None: ...
    def stats(self, session: Session, note_ids: list[int]) -> dict[int, tuple[float, int]]: ...
    def find_score(self, session: Session, user_id: int, note_id: int) -> int | None: ...


class OpenReportCloser(Protocol):
    def close_open(self, session: Session, note_id: int) -> None: ...


class ReportRepository(OpenReportCloser, Protocol):
    def find_by_id(self, session: Session, report_id: int) -> Report | None: ...
    def find_by_pair(self, session: Session, user_id: int, note_id: int) -> Report | None: ...
    def insert(self, session: Session, report: Report) -> None: ...
    def list_open(self, session: Session) -> list[Report]: ...
    def count_open(self, session: Session, note_id: int) -> int: ...
    def update_status(
        self, session: Session, report_id: int, status: ReportStatus,
    ) -> None: ...
