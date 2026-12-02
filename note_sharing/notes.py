import logging
from pathlib import PurePath
from typing import BinaryIO

from flask import Blueprint, current_app, g, redirect, render_template, request, send_file, url_for
from sqlalchemy import func, or_, select
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import BadRequest, Forbidden, InternalServerError, NotFound

from .auth import login_required
from .contracts import (
    Actor, LandingOverview, NoteDetail, NoteFile, NoteRepository, NoteSummary,
    OpenReportCloser, OwnedNote, RatingRepository,
)
from .database import Database
from .models import Note, NoteStatus, Rating, Report, Role, User
from .storage import FileStorage

note_routes = Blueprint("notes", __name__, url_prefix="/notes")
logger = logging.getLogger(__name__)
FORMATS = {
    ".pdf": ("application/pdf", b"%PDF-"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
}
DOWNLOAD_EXTENSIONS = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "image/png": ".png"}


class SqlNoteRepository:
    def find_by_id(self, session, note_id):
        return session.get(Note, note_id)

    def save(self, session, note):
        session.add(note)
        session.flush()

    def search_visible(self, session, query):
        statement = select(Note).where(Note.status == NoteStatus.VISIBLE)
        if query:
            statement = statement.where(or_(
                func.unicode_casefold(Note.title).contains(query.casefold(), autoescape=True),
                func.unicode_casefold(Note.course_code).contains(query.casefold(), autoescape=True),
            ))
        return list(session.scalars(statement.order_by(Note.created_at.desc(), Note.id.desc())))

    def update_status(self, session, note_id, status):
        note = self.find_by_id(session, note_id)
        note.status = status

    def list_owned(self, session, owner_id):
        return list(session.scalars(
            select(Note).where(Note.owner_id == owner_id, Note.status != NoteStatus.REMOVED)
            .order_by(Note.created_at.desc(), Note.id.desc())
        ))


class Notes:
    def __init__(
        self, database: Database, repository: NoteRepository,
        reports: OpenReportCloser, ratings: RatingRepository, storage: FileStorage, max_bytes: int,
    ):
        self.database = database
        self.repository = repository
        self.reports = reports
        self.ratings = ratings
        self.storage = storage
        self.max_bytes = max_bytes

    def upload(
        self, actor: Actor, title: str, course_code: str, description: str | None,
        filename: str, file: BinaryIO,
    ) -> NoteSummary:
        title, course_code = title.strip(), course_code.strip().upper()
        description = (description or "").strip()
        if not 1 <= len(title) <= 200 or not 1 <= len(course_code) <= 32 or len(description) > 2000:
            raise BadRequest("Enter a title and course code within the stated lengths.")
        format_info = FORMATS.get(PurePath(filename).suffix.lower())
        if format_info is None:
            raise BadRequest("Choose a PDF, JPG or PNG file.")
        content_type, signature = format_info
        if file.read(len(signature)) != signature:
            raise BadRequest("File content does not match its extension.")
        file.seek(0, 2)
        if file.tell() > self.max_bytes:
            raise BadRequest("File exceeds the allowed size.")
        file.seek(0)
        try:
            key = self.storage.save(file)
        except (OSError, ValueError) as error:
            raise InternalServerError() from error
        note = Note(
            owner_id=actor.user_id, title=title, course_code=course_code,
            description=description or None, file_key=key, content_type=content_type,
        )
        try:
            with self.database.transaction() as session:
                self.repository.save(session, note)
        except SQLAlchemyError:
            try:
                self.storage.delete(key)
            except (OSError, ValueError):
                logger.exception("Could not clean up upload %s", key)
            raise
        return self._summary(note)

    @staticmethod
    def _owner_label(email: str | None) -> str:
        if not email:
            return ""
        return email.split("@", 1)[0]

    def _file_size(self, file_key: str) -> int | None:
        sizer = getattr(self.storage, "size", None)
        return sizer(file_key) if callable(sizer) else None

    def _batch_metadata(self, session, notes: list[Note]):
        if not notes:
            return {}, {}
        owner_ids = {note.owner_id for note in notes}
        note_ids = [note.id for note in notes]
        owner_rows = session.execute(
            select(User.id, User.email).where(User.id.in_(owner_ids))
        ).all()
        owners = {user_id: self._owner_label(email) for user_id, email in owner_rows}
        rating_rows = session.execute(
            select(Rating.note_id, func.avg(Rating.score), func.count(Rating.score))
            .where(Rating.note_id.in_(note_ids))
            .group_by(Rating.note_id)
        ).all()
        ratings = {note_id: (avg, count) for note_id, avg, count in rating_rows}
        return owners, ratings

    def _summary(
        self, note: Note, *, owner_label: str = "", average: float | None = None,
        rating_count: int = 0, include_size: bool = True,
    ) -> NoteSummary:
        return NoteSummary(
            note.id, note.owner_id, note.title, note.course_code, note.created_at,
            content_type=note.content_type,
            file_size=self._file_size(note.file_key) if include_size else None,
            owner_label=owner_label,
            average=average,
            rating_count=rating_count,
        )

    def _visible(self, session, note_id: int) -> Note:
        note = self.repository.find_by_id(session, note_id)
        if note is None or note.status != NoteStatus.VISIBLE:
            raise NotFound()
        return note

    def get_visible(self, actor: Actor, note_id: int) -> NoteDetail:
        with self.database.transaction() as session:
            note = self._visible(session, note_id)
            owner_email = session.scalar(select(User.email).where(User.id == note.owner_id))
            rating_row = session.execute(
                select(func.avg(Rating.score), func.count(Rating.score))
                .where(Rating.note_id == note.id)
            ).one()
            average, rating_count = rating_row[0], rating_row[1] or 0
            user_rating = session.scalar(
                select(Rating.score).where(Rating.user_id == actor.user_id, Rating.note_id == note.id)
            )
            has_reported = session.scalar(
                select(Report.id).where(Report.user_id == actor.user_id, Report.note_id == note.id)
            ) is not None
            return NoteDetail(
                note.id, note.owner_id, note.title, note.course_code, note.created_at,
                note.description, note.status,
                content_type=note.content_type,
                file_size=self._file_size(note.file_key),
                owner_label=self._owner_label(owner_email),
                average=average,
                rating_count=rating_count,
                user_rating=user_rating,
                has_reported=has_reported,
            )

    def download(self, actor: Actor, note_id: int) -> NoteFile:
        with self.database.sessions() as session:
            note = self._visible(session, note_id)
            try:
                return NoteFile(self.storage.open(note.file_key), note.content_type)
            except (OSError, ValueError) as error:
                raise InternalServerError() from error

    def remove(self, actor: Actor, note_id: int) -> None:
        with self.database.transaction(serialize_write=True) as session:
            note = self.repository.find_by_id(session, note_id)
            if note is None or note.status == NoteStatus.REMOVED:
                raise NotFound()
            if note.owner_id != actor.user_id and actor.role != Role.MODERATOR:
                if note.status == NoteStatus.HIDDEN:
                    raise NotFound()
                raise Forbidden()
            self.repository.update_status(session, note_id, NoteStatus.REMOVED)
            self.reports.close_open(session, note_id)

    def search_visible(self, actor: Actor, query: str) -> list[NoteSummary]:
        query = query.strip()
        if len(query) > 200:
            raise BadRequest("Search queries must be 200 characters or fewer.")
        with self.database.transaction() as session:
            notes = self.repository.search_visible(session, query)
            owners, ratings = self._batch_metadata(session, notes)
            return [
                self._summary(
                    note,
                    owner_label=owners.get(note.owner_id, ""),
                    average=ratings.get(note.id, (None, 0))[0],
                    rating_count=ratings.get(note.id, (None, 0))[1],
                )
                for note in notes
            ]

    def list_visible_courses(self, actor: Actor) -> list[str]:
        with self.database.transaction() as session:
            return list(session.scalars(
                select(Note.course_code)
                .where(Note.status == NoteStatus.VISIBLE)
                .distinct()
                .order_by(Note.course_code)
            ))

    def list_owned(self, actor: Actor) -> list[OwnedNote]:
        with self.database.transaction() as session:
            notes = self.repository.list_owned(session, actor.user_id)
            _, ratings = self._batch_metadata(session, notes)
            return [
                OwnedNote(
                    note.id, note.owner_id, note.title, note.course_code, note.created_at,
                    note.status,
                    content_type=note.content_type,
                    file_size=self._file_size(note.file_key),
                    average=ratings.get(note.id, (None, 0))[0],
                    rating_count=ratings.get(note.id, (None, 0))[1],
                )
                for note in notes
            ]

    def landing_overview(self, limit: int = 6) -> LandingOverview:
        try:
            with self.database.transaction() as session:
                visible_notes = session.scalar(
                    select(func.count(Note.id)).where(Note.status == NoteStatus.VISIBLE)
                ) or 0
                course_count = session.scalar(
                    select(func.count(func.distinct(Note.course_code)))
                    .where(Note.status == NoteStatus.VISIBLE)
                ) or 0
                contributor_count = session.scalar(
                    select(func.count(func.distinct(Note.owner_id)))
                    .where(Note.status == NoteStatus.VISIBLE)
                ) or 0
                recent = list(session.scalars(
                    select(Note)
                    .where(Note.status == NoteStatus.VISIBLE)
                    .order_by(Note.created_at.desc(), Note.id.desc())
                    .limit(limit)
                ))
                _, ratings = self._batch_metadata(session, recent)
                featured = [
                    self._summary(
                        note,
                        average=ratings.get(note.id, (None, 0))[0],
                        rating_count=ratings.get(note.id, (None, 0))[1],
                    )
                    for note in recent
                ]
                return LandingOverview(
                    visible_notes=visible_notes,
                    course_count=course_count,
                    contributor_count=contributor_count,
                    featured_notes=featured,
                )
        except SQLAlchemyError:
            return LandingOverview(0, 0, 0, [])


@note_routes.get("/mine")
@login_required
def mine():
    notes = current_app.extensions["note_service"].list_owned(g.actor)
    return render_template("my_notes.html", notes=notes)


@note_routes.route("/new", methods=["GET", "POST"])
@login_required
def new():
    if request.method == "POST":
        try:
            upload = request.files.get("file")
            if upload is None or not upload.filename:
                raise BadRequest("Choose a file to upload.")
            note = current_app.extensions["note_service"].upload(
                g.actor, request.form.get("title", ""), request.form.get("course_code", ""),
                request.form.get("description"), upload.filename, upload.stream,
            )
        except BadRequest as error:
            return render_template("upload.html", error=error.description), 400
        return redirect(url_for("notes.detail", note_id=note.id), code=303)
    return render_template("upload.html")


@note_routes.get("/<int:note_id>")
@login_required
def detail(note_id):
    note = current_app.extensions["note_service"].get_visible(g.actor, note_id)
    return render_template("detail.html", note=note)


def send_note(note_id, *, attachment):
    file = current_app.extensions["note_service"].download(g.actor, note_id)
    response = send_file(
        file.stream, mimetype=file.content_type, as_attachment=attachment,
        download_name=f"note-{note_id}{DOWNLOAD_EXTENSIONS[file.content_type]}",
        conditional=False,
    )
    response.cache_control.private = True
    response.cache_control.no_store = True
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@note_routes.get("/<int:note_id>/view")
@login_required
def view(note_id):
    return send_note(note_id, attachment=False)


@note_routes.get("/<int:note_id>/download")
@login_required
def download(note_id):
    return send_note(note_id, attachment=True)


@note_routes.post("/<int:note_id>/remove")
@login_required
def remove(note_id):
    current_app.extensions["note_service"].remove(g.actor, note_id)
    destination = "notes.mine" if request.form.get("return_to") == "mine" else "discovery.list_notes"
    return redirect(url_for(destination), code=303)
