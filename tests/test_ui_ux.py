import logging
import re

from sqlalchemy import event
from sqlalchemy.exc import OperationalError

from note_sharing.cli import DEMO_PNG
from note_sharing.models import Note, NoteStatus

from test_increment_one import register, sign_in, student_client, upload  # noqa: F401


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


def test_landing_overview_uses_injected_repositories():
    from contextlib import contextmanager
    from datetime import datetime

    from note_sharing.notes import Notes

    class FakeDatabase:
        @contextmanager
        def transaction(self, **_):
            yield None

    note = Note(id=7, owner_id=1, title="Fake", course_code="CS999", file_key="0" * 32,
                content_type="image/png", created_at=datetime(2026, 12, 1), status=NoteStatus.VISIBLE)

    class FakeNotes:
        def visible_counts(self, _):
            return 1, 1, 1

        def recent_visible(self, _, limit):
            return [note][:limit]

    class FakeRatings:
        def stats(self, _, note_ids):
            return {7: (4.5, 2)} if 7 in note_ids else {}

    class FailingStorage:
        def size(self, _):
            raise AssertionError("landing must not stat files")

    service = Notes(FakeDatabase(), FakeNotes(), None, None, FakeRatings(), FailingStorage(), 10)
    overview = service.landing_overview(limit=6)
    assert (overview.visible_notes, overview.course_count, overview.contributor_count) == (1, 1, 1)
    assert overview.featured_notes[0].average == 4.5
    assert overview.featured_notes[0].rating_count == 2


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
