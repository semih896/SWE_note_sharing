from contextlib import contextmanager
from io import BytesIO
import logging
import re

import pytest
from sqlalchemy import event
from sqlalchemy.exc import OperationalError
from werkzeug.exceptions import BadRequest, Conflict, Forbidden

from note_sharing.cli import DEMO_PNG
from note_sharing.contracts import Actor
from note_sharing.models import Note, NoteStatus, Report, ReportStatus, Role
from note_sharing.quality import Ratings, Reports
from note_sharing.storage import LocalFileStorage

from test_increment_one import DOMAIN, PASSWORD, PDF, register, sign_in, student_client, upload  # noqa: F401


def _csrf(client, path):
    page = client.get(path)
    assert page.status_code == 200
    return re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()


def test_landing_overview_stats_and_featured_excludes_hidden(student_client, app, database):
    visible_path = upload(student_client, title="Linear Algebra Summary", course_code="MATH201").location
    hidden_path = upload(student_client, title="Hidden Draft", course_code="HIST101").location
    hidden_id = int(hidden_path.rsplit("/", 1)[1])
    with database.transaction() as session:
        session.get(Note, hidden_id).status = NoteStatus.HIDDEN

    anon = app.test_client()
    landing = anon.get("/")
    assert landing.status_code == 200
    assert b"Linear Algebra Summary" in landing.data
    assert b"MATH201" in landing.data
    assert b"Hidden Draft" not in landing.data
    assert visible_path.encode() in landing.data
    # Clicking a featured note anonymously still enforces authentication
    assert anon.get(visible_path).location == "/login"


def test_visitor_sees_summaries_but_not_course_content(student_client, app):
    path = upload(
        student_client, title="Graph Theory", course_code="MATH301",
        description="Private walkthrough of Dijkstra",
    ).location

    anon = app.test_client()
    landing = anon.get("/")
    assert b"Graph Theory" in landing.data and b"MATH301" in landing.data
    assert b"Private walkthrough" not in landing.data
    for protected in ("/notes", "/notes?q=MATH301", path, f"{path}/view", f"{path}/download"):
        assert anon.get(protected).location == "/login"


def test_browse_course_chips_and_card_metadata(student_client):
    assert upload(student_client, DEMO_PNG, "diagram.png", title="UML Diagram", course_code="SWE301").status_code == 303
    assert upload(student_client, title="Week 1 Slides", course_code="CS101").status_code == 303

    page = student_client.get("/notes")
    assert page.status_code == 200
    assert b"SWE301" in page.data and b"CS101" in page.data
    assert b"/notes?q=SWE301" in page.data
    assert b"PNG" in page.data and b"PDF" in page.data
    assert b"@student" in page.data


def test_detail_inline_preview_and_br2_notice(student_client, app):
    pdf_path = upload(student_client, title="PDF Handout", course_code="CS102").location
    png_path = upload(student_client, DEMO_PNG, "board.png", title="Board Photo", course_code="CS102").location

    pdf_detail = student_client.get(pdf_path)
    assert pdf_detail.status_code == 200
    assert b"<iframe" in pdf_detail.data
    assert b"BR2" in pdf_detail.data  # owner sees BR2 notice

    png_detail = student_client.get(png_path)
    assert png_detail.status_code == 200
    assert b"<img class=\"ns-preview-img\"" in png_detail.data

    peer = app.test_client()
    assert register(peer, "peer").status_code == 303
    assert sign_in(peer, "peer").status_code == 303
    peer_detail = peer.get(pdf_path)
    assert peer_detail.status_code == 200
    assert b"report-modal-backdrop" in peer_detail.data
    assert b"rating-form" in peer_detail.data


def test_ajax_rating_and_duplicate_report_409_json(student_client, app):
    note_path = upload(student_client, title="Algorithms Sheet", course_code="CS201").location
    peer = app.test_client()
    assert register(peer, "reviewer").status_code == 303
    assert sign_in(peer, "reviewer").status_code == 303

    token = _csrf(peer, note_path)
    headers = {"X-Requested-With": "fetch"}

    r1 = peer.post(f"{note_path}/ratings", data={"csrf_token": token, "score": "4"}, headers=headers)
    assert r1.status_code == 200
    assert r1.get_json()["average_label"] == "4.0 / 5"

    r2 = peer.post(f"{note_path}/ratings", data={"csrf_token": token, "score": "5"}, headers=headers)
    assert r2.status_code == 200
    assert r2.get_json()["average_label"] == "5.0 / 5"

    rep1 = peer.post(
        f"{note_path}/reports",
        data={"csrf_token": token, "reason": "Incorrect theorem proof"},
        headers=headers,
    )
    assert rep1.status_code == 200
    assert rep1.get_json()["ok"] is True

    rep_dup = peer.post(
        f"{note_path}/reports",
        data={"csrf_token": token, "reason": "Duplicate submission"},
        headers=headers,
    )
    assert rep_dup.status_code == 409
    assert rep_dup.get_json()["ok"] is False
    assert "already reported" in rep_dup.get_json()["error"].lower()


def test_database_commit_and_cleanup_failure_logs_safely(student_client, app, database, monkeypatch, caplog):
    storage = app.extensions["file_storage"]

    def fail_commit(session):
        if any(isinstance(row, Note) for row in session.identity_map.values()):
            raise OperationalError("commit", None, RuntimeError("db down"))

    def fail_delete(_key):
        raise OSError("disk read-only")

    monkeypatch.setattr(storage, "delete", fail_delete)
    event.listen(database.sessions, "before_commit", fail_commit)
    try:
        with caplog.at_level(logging.ERROR):
            response = upload(student_client)
    finally:
        event.remove(database.sessions, "before_commit", fail_commit)

    assert response.status_code == 500
    assert b"disk read-only" not in response.data
    assert b"db down" not in response.data
    assert any("Could not clean up upload" in record.message for record in caplog.records)


class _FakeDatabase:
    @contextmanager
    def transaction(self, *, serialize_write: bool = False):
        yield object()


class _FakeNoteRepo:
    def __init__(self, note: Note):
        self.notes = {note.id: note}

    def find_by_id(self, _session, note_id):
        return self.notes.get(note_id)

    def update_status(self, _session, note_id, status):
        self.notes[note_id].status = status


class _FakeRatingRepo:
    def __init__(self):
        self.scores: dict[tuple[int, int], int] = {}

    def upsert(self, _session, user_id, note_id, score):
        self.scores[(user_id, note_id)] = score

    def average(self, _session, note_id):
        values = [s for (_u, n), s in self.scores.items() if n == note_id]
        return sum(values) / len(values) if values else None


class _FakeReportRepo:
    def __init__(self):
        self.reports: list[Report] = []

    def find_by_pair(self, _session, user_id, note_id):
        return next((r for r in self.reports if r.user_id == user_id and r.note_id == note_id), None)

    def insert(self, _session, report):
        report.id = len(self.reports) + 1
        report.status = ReportStatus.OPEN
        self.reports.append(report)

    def count_open(self, _session, note_id):
        return sum(1 for r in self.reports if r.note_id == note_id and r.status == ReportStatus.OPEN)


def test_rating_service_unit_with_fake_repositories():
    note = Note(
        id=1, owner_id=10, title="Unit Test Note", course_code="CS101",
        file_key="a" * 32, content_type="application/pdf", status=NoteStatus.VISIBLE,
    )
    service = Ratings(_FakeDatabase(), _FakeNoteRepo(note), _FakeRatingRepo())
    owner = Actor(10, Role.STUDENT)
    peer_a = Actor(11, Role.STUDENT)
    peer_b = Actor(12, Role.STUDENT)

    with pytest.raises(Forbidden):
        service.rate(owner, 1, 5)
    with pytest.raises(BadRequest):
        service.rate(peer_a, 1, 6)
    assert service.rate(peer_a, 1, 3) == 3.0
    assert service.rate(peer_a, 1, 5) == 5.0
    assert service.rate(peer_b, 1, 2) == 3.5


def test_report_service_unit_with_fake_repositories():
    note = Note(
        id=1, owner_id=10, title="Flagged Note", course_code="CS101",
        file_key="b" * 32, content_type="application/pdf", status=NoteStatus.VISIBLE,
    )
    notes = _FakeNoteRepo(note)
    service = Reports(_FakeDatabase(), notes, _FakeReportRepo())

    with pytest.raises(Forbidden):
        service.create_report(Actor(10, Role.STUDENT), 1, "Self report")
    assert service.create_report(Actor(11, Role.STUDENT), 1, "First") == 1
    with pytest.raises(Conflict):
        service.create_report(Actor(11, Role.STUDENT), 1, "Duplicate")
    assert note.status == NoteStatus.VISIBLE
    assert service.create_report(Actor(12, Role.STUDENT), 1, "Second") == 2
    assert note.status == NoteStatus.VISIBLE
    assert service.create_report(Actor(13, Role.STUDENT), 1, "Third") == 3
    assert note.status == NoteStatus.HIDDEN


def test_increment_one_routes_reject_missing_and_invalid_csrf(student_client, app):
    anon = app.test_client()
    for client, path, data in (
        (anon, "/register", {"email": f"nocsrf@{DOMAIN}", "password": PASSWORD}),
        (anon, "/login", {"email": f"student@{DOMAIN}", "password": PASSWORD}),
        (student_client, "/logout", {}),
        (
            student_client,
            "/notes/new",
            {"title": "Blocked", "course_code": "CS101", "file": (BytesIO(PDF), "x.pdf")},
        ),
    ):
        for extra in ({}, {"csrf_token": "invalid"}):
            payload = {**data, **extra}
            if "file" in payload:
                payload["file"] = (BytesIO(PDF), "x.pdf")
            assert client.post(path, data=payload).status_code == 400


def test_local_storage_cleans_partial_file_on_midstream_error(tmp_path):
    class FailingStream:
        def __init__(self):
            self.chunks = [b"%PDF-1.4\npartial-bytes"]

        def read(self, _size=-1):
            if self.chunks:
                return self.chunks.pop(0)
            raise OSError("simulated mid-stream disk failure")

    storage = LocalFileStorage(tmp_path / "uploads")
    with pytest.raises(OSError, match="simulated mid-stream disk failure"):
        storage.save(FailingStream())
    assert list((tmp_path / "uploads").iterdir()) == []
