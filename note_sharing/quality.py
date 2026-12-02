from flask import Blueprint, current_app, flash, g, jsonify, redirect, render_template, request, url_for
from sqlalchemy import func, select, update
from sqlalchemy.dialects.sqlite import insert
from werkzeug.exceptions import BadRequest, Conflict, Forbidden, NotFound

from .auth import login_required
from .contracts import Actor, NoteDetail, NoteRepository, NoteSummary, RatingRepository
from .contracts import ReportRepository, ReportSummary, UserRepository
from .database import Database
from .models import Note, NoteStatus, Rating, Report, ReportStatus, Role

quality_routes = Blueprint("quality", __name__)
HIDE_THRESHOLD = 3


class SqlRatingRepository:
    def upsert(self, session, user_id, note_id, score):
        statement = insert(Rating).values(user_id=user_id, note_id=note_id, score=score)
        session.execute(statement.on_conflict_do_update(
            index_elements=[Rating.user_id, Rating.note_id], set_={"score": statement.excluded.score}
        ))

    def average(self, session, note_id):
        return session.scalar(select(func.avg(Rating.score)).where(Rating.note_id == note_id))

    def summary(self, session, note_id):
        avg, count = session.execute(
            select(func.avg(Rating.score), func.count(Rating.score)).where(Rating.note_id == note_id)
        ).one()
        return avg, count or 0

    def summaries(self, session, note_ids):
        if not note_ids:
            return {}
        rows = session.execute(
            select(Rating.note_id, func.avg(Rating.score), func.count(Rating.score))
            .where(Rating.note_id.in_(note_ids))
            .group_by(Rating.note_id)
        ).all()
        return {note_id: (avg, count) for note_id, avg, count in rows}

    def find_user_score(self, session, user_id, note_id):
        return session.scalar(
            select(Rating.score).where(Rating.user_id == user_id, Rating.note_id == note_id)
        )


class SqlReportRepository:
    def find_by_id(self, session, report_id):
        return session.get(Report, report_id)

    def find_by_pair(self, session, user_id, note_id):
        return session.scalar(select(Report).where(Report.user_id == user_id, Report.note_id == note_id))

    def insert(self, session, report):
        session.add(report)
        session.flush()

    def list_open(self, session):
        return list(session.scalars(
            select(Report).join(Note).where(
                Report.status == ReportStatus.OPEN, Note.status != NoteStatus.REMOVED,
            ).order_by(Report.note_id, Report.id)
        ))

    def count_open(self, session, note_id):
        return session.scalar(select(func.count()).select_from(Report).where(
            Report.note_id == note_id, Report.status == ReportStatus.OPEN,
        ))

    def update_status(self, session, report_id, status):
        session.get(Report, report_id).status = status
        session.flush()

    def close_open(self, session, note_id):
        session.execute(
            update(Report).where(Report.note_id == note_id, Report.status == ReportStatus.OPEN)
            .values(status=ReportStatus.DISMISSED)
        )

    def has_report(self, session, user_id, note_id):
        return self.find_by_pair(session, user_id, note_id) is not None


def require_visible_non_owner(note: Note | None, actor: Actor) -> None:
    if note is None or note.status != NoteStatus.VISIBLE:
        raise NotFound()
    if note.owner_id == actor.user_id:
        raise Forbidden("You cannot rate or report your own note.")


def require_moderator(actor: Actor) -> None:
    if actor.role != Role.MODERATOR:
        raise Forbidden("Moderator access is required.")


class Ratings:
    def __init__(self, database: Database, notes: NoteRepository, ratings: RatingRepository):
        self.database = database
        self.notes = notes
        self.ratings = ratings

    def rate(self, actor: Actor, note_id: int, score: int) -> float:
        if type(score) is not int or not 1 <= score <= 5:
            raise BadRequest("Choose a whole-number rating from 1 to 5.")
        with self.database.transaction(serialize_write=True) as session:
            require_visible_non_owner(self.notes.find_by_id(session, note_id), actor)
            self.ratings.upsert(session, actor.user_id, note_id, score)
            return self.ratings.average(session, note_id)


class Reports:
    def __init__(
        self, database: Database, notes: NoteRepository, reports: ReportRepository,
        users: UserRepository | None = None,
    ):
        self.database = database
        self.notes = notes
        self.reports = reports
        self.users = users

    def create_report(self, actor: Actor, note_id: int, reason: str) -> int:
        reason = reason.strip()
        if not 1 <= len(reason) <= 500:
            raise BadRequest("Enter a report reason of 1–500 characters.")
        with self.database.transaction(serialize_write=True) as session:
            require_visible_non_owner(self.notes.find_by_id(session, note_id), actor)
            if self.reports.find_by_pair(session, actor.user_id, note_id) is not None:
                raise Conflict("You have already reported this note.")
            report = Report(user_id=actor.user_id, note_id=note_id, reason=reason)
            self.reports.insert(session, report)
            if self.reports.count_open(session, note_id) >= HIDE_THRESHOLD:
                self.notes.update_status(session, note_id, NoteStatus.HIDDEN)
            return report.id

    def list_open(self, actor: Actor) -> list[ReportSummary]:
        require_moderator(actor)
        with self.database.transaction() as session:
            entries = self.reports.list_open(session)
            notes = {}
            results = []
            for report in entries:
                if report.note_id not in notes:
                    note = self.notes.find_by_id(session, report.note_id)
                    summary = NoteSummary(
                        note.id, note.owner_id, note.title, note.course_code, note.created_at,
                        content_type=note.content_type,
                    )
                    notes[note.id] = (summary, self.reports.count_open(session, note.id), note.status)
                summary, count, status = notes[report.note_id]
                results.append(ReportSummary(report.id, summary, report.reason, count, status))
            return results

    def inspect_hidden(self, actor: Actor, note_id: int) -> NoteDetail:
        require_moderator(actor)
        with self.database.transaction() as session:
            note = self.notes.find_by_id(session, note_id)
            if note is None or note.status != NoteStatus.HIDDEN:
                raise NotFound()
            owner = self.users.find_by_id(session, note.owner_id) if self.users is not None else None
            owner_label = owner.email.split("@", 1)[0] if owner else ""
            return NoteDetail(
                note.id, note.owner_id, note.title, note.course_code, note.created_at,
                note.description, note.status,
                content_type=note.content_type,
                owner_label=owner_label,
            )

    def review(self, actor: Actor, report_id: int, decision: str) -> NoteStatus:
        require_moderator(actor)
        if decision not in {"accept", "dismiss"}:
            raise BadRequest("Choose accept or dismiss.")
        with self.database.transaction(serialize_write=True) as session:
            report = self.reports.find_by_id(session, report_id)
            if report is None:
                raise NotFound()
            note = self.notes.find_by_id(session, report.note_id)
            if report.status != ReportStatus.OPEN or note.status == NoteStatus.REMOVED:
                raise Conflict("This report is no longer open for review.")
            if decision == "accept":
                self.reports.update_status(session, report.id, ReportStatus.ACCEPTED)
                self.reports.close_open(session, note.id)
                status = NoteStatus.REMOVED
            else:
                self.reports.update_status(session, report.id, ReportStatus.DISMISSED)
                remaining = self.reports.count_open(session, note.id)
                status = NoteStatus.HIDDEN if remaining >= HIDE_THRESHOLD else NoteStatus.VISIBLE
            self.notes.update_status(session, note.id, status)
            return status


@quality_routes.post("/notes/<int:note_id>/ratings")
@login_required
def rate(note_id):
    wants_json = request.headers.get("X-Requested-With") == "fetch"
    score = request.form.get("score", "")
    if score not in {"1", "2", "3", "4", "5"}:
        if wants_json:
            return jsonify(ok=False, error="Choose a whole-number rating from 1 to 5."), 400
        raise BadRequest("Choose a whole-number rating from 1 to 5.")
    try:
        average = current_app.extensions["rating_service"].rate(g.actor, note_id, int(score))
    except (BadRequest, Forbidden, NotFound, Conflict) as error:
        if wants_json:
            return jsonify(ok=False, error=error.description), error.code
        raise
    if wants_json:
        return jsonify(
            ok=True,
            score=int(score),
            average=round(float(average), 1),
            average_label=f"{average:.1f} / 5",
            message=f"Rating saved ({score} / 5).",
        )
    flash("Rating saved.")
    return redirect(url_for("notes.detail", note_id=note_id), code=303)


@quality_routes.post("/notes/<int:note_id>/reports")
@login_required
def report(note_id):
    wants_json = request.headers.get("X-Requested-With") == "fetch"
    try:
        current_app.extensions["report_service"].create_report(
            g.actor, note_id, request.form.get("reason", ""),
        )
    except (BadRequest, Forbidden, NotFound, Conflict) as error:
        if wants_json:
            return jsonify(ok=False, error=error.description), error.code
        raise
    if wants_json:
        return jsonify(
            ok=True,
            message="Report submitted for moderator review.",
            redirect=url_for("discovery.list_notes"),
        )
    flash("Report submitted for moderator review.")
    return redirect(url_for("discovery.list_notes"), code=303)


@quality_routes.get("/moderation/reports")
@login_required
def queue():
    reports = current_app.extensions["report_service"].list_open(g.actor)
    return render_template("moderation.html", reports=reports)


@quality_routes.get("/moderation/notes/<int:note_id>")
@login_required
def inspect_hidden(note_id):
    note = current_app.extensions["report_service"].inspect_hidden(g.actor, note_id)
    return render_template("hidden_note.html", note=note)


@quality_routes.post("/moderation/reports/<int:report_id>/review")
@login_required
def review(report_id):
    status = current_app.extensions["report_service"].review(
        g.actor, report_id, request.form.get("decision", ""),
    )
    flash(f"Decision saved. Note status: {status.value.lower()}.")
    return redirect(url_for("quality.queue"), code=303)
