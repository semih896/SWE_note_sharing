from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import OperationalError
from werkzeug.exceptions import Conflict, NotFound
from werkzeug.security import generate_password_hash

from note_sharing.contracts import Actor
from note_sharing.models import Note, NoteStatus, Rating, Report, ReportStatus, Role, User

from test_increment_one import DOMAIN, PASSWORD, post_form, sign_in, upload


@pytest.fixture
def scenario(app, database):
    password_hash = generate_password_hash(PASSWORD)
    actors = []
    with database.transaction() as session:
        for index in range(6):
            role = Role.MODERATOR if index == 5 else Role.STUDENT
            user = User(email=f"person{index}@{DOMAIN}", password_hash=password_hash, role=role)
            session.add(user)
            session.flush()
            actors.append(Actor(user.id, role))

    clients = [app.test_client() for _ in actors]
    for client, actor in zip(clients[:-1], actors[:-1]):
        with client.session_transaction() as cookie:
            cookie["user_id"] = actor.user_id
    assert sign_in(clients[-1], "person5").status_code == 303
    created = upload(clients[0], description="Private metadata example")
    assert created.status_code == 303
    return clients, actors, int(created.location.rsplit("/", 1)[1])


def note_state(database, note_id):
    with database.transaction() as session:
        return session.get(Note, note_id).status


def reports_for(database, note_id):
    with database.transaction() as session:
        return list(session.scalars(select(Report).where(Report.note_id == note_id).order_by(Report.id)))


def report(client, note_id, reason="Needs review"):
    return post_form(client, f"/notes/{note_id}/reports", {"reason": reason}, form_path="/notes")


def review(client, report_id, decision):
    return post_form(client, f"/moderation/reports/{report_id}/review",
                     {"decision": decision}, form_path="/notes")


def test_rating_upsert_average_and_rules(scenario, database):
    clients, _, note_id = scenario
    path = f"/notes/{note_id}"
    assert b"No ratings yet" in clients[0].get(path).data
    for client, score, expected in (
        (clients[0], "5", 403),
        (clients[1], "6", 400),
        (clients[1], "0", 400),
        (clients[1], "3.5", 400),
        (clients[1], "3", 303),
        (clients[1], "5", 303),
        (clients[2], "2", 303),
    ):
        result = post_form(client, f"{path}/ratings", {"score": score}, form_path="/notes")
        assert result.status_code == expected
    assert b"3.5 / 5" in clients[0].get(path).data
    with database.transaction() as session:
        assert sorted(session.scalars(select(Rating.score)).all()) == [2, 5]
        session.get(Note, note_id).status = NoteStatus.HIDDEN
    assert post_form(clients[1], f"{path}/ratings", {"score": "1"}, form_path="/notes").status_code == 404
    with database.transaction() as session:
        session.get(Note, note_id).status = NoteStatus.REMOVED
    assert post_form(clients[1], f"{path}/ratings", {"score": "1"}, form_path="/notes").status_code == 404


def test_reporting_visibility_dismiss_and_accept(scenario, database, app):
    clients, _, note_id = scenario
    owner, first, second, third, fourth, moderator = clients
    path = f"/notes/{note_id}"
    assert report(owner, note_id).status_code == 403
    assert report(first, note_id, "   ").status_code == 400
    assert report(first, note_id, "x" * 501).status_code == 400
    assert report(first, note_id, "  Needs review  ").status_code == 303
    assert report(first, note_id).status_code == 409
    assert note_state(database, note_id) == NoteStatus.VISIBLE
    assert report(second, note_id).status_code == 303
    assert note_state(database, note_id) == NoteStatus.VISIBLE
    assert report(third, note_id).status_code == 303
    assert note_state(database, note_id) == NoteStatus.HIDDEN
    assert report(fourth, note_id).status_code == 404
    assert report(first, note_id).status_code == 404
    records = reports_for(database, note_id)
    assert len(records) == 3 and records[0].reason == "Needs review"

    assert path.encode() not in first.get("/notes").data
    for suffix in ("", "/view", "/download"):
        assert first.get(path + suffix).status_code == 404
        assert moderator.get(path + suffix).status_code == 404
    assert first.get("/moderation/reports").status_code == 403
    assert first.get(f"/moderation/notes/{note_id}").status_code == 403
    assert review(first, records[0].id, "accept").status_code == 403
    assert app.test_client().get("/moderation/reports").location == "/login"
    queue = moderator.get("/moderation/reports")
    assert queue.status_code == 200
    assert queue.data.count(b"3 open") == 3
    assert b"Needs review" in queue.data
    inspection = moderator.get(f"/moderation/notes/{note_id}")
    assert inspection.status_code == 200 and b"Private metadata example" in inspection.data
    assert b"Download" not in inspection.data
    assert review(moderator, records[0].id, "other").status_code == 400
    assert review(moderator, records[0].id, "dismiss").status_code == 303
    assert note_state(database, note_id) == NoteStatus.VISIBLE
    assert first.get(path).status_code == 200
    assert report(first, note_id).status_code == 409
    assert review(moderator, records[0].id, "dismiss").status_code == 409
    assert review(moderator, records[1].id, "accept").status_code == 303
    assert note_state(database, note_id) == NoteStatus.REMOVED
    assert [item.status for item in reports_for(database, note_id)] == [
        ReportStatus.DISMISSED, ReportStatus.ACCEPTED, ReportStatus.DISMISSED,
    ]
    assert review(moderator, records[2].id, "dismiss").status_code == 409
    assert note_state(database, note_id) == NoteStatus.REMOVED
    assert b"No open reports" in moderator.get("/moderation/reports").data
    assert moderator.get(f"/moderation/notes/{note_id}").status_code == 404
    assert moderator.get(path + "/download").status_code == 404


def test_dismissal_at_threshold_and_direct_moderator_removal(scenario, database):
    clients, actors, note_id = scenario
    moderator = clients[-1]
    with database.transaction() as session:
        session.get(Note, note_id).status = NoteStatus.HIDDEN
        session.add_all([
            Report(user_id=actor.user_id, note_id=note_id, reason="Seeded historical report")
            for actor in actors[1:5]
        ])
    first = reports_for(database, note_id)[0]
    assert review(moderator, first.id, "dismiss").status_code == 303
    assert note_state(database, note_id) == NoteStatus.HIDDEN
    assert post_form(
        moderator, f"/notes/{note_id}/remove", {}, form_path=f"/moderation/notes/{note_id}",
    ).status_code == 303
    assert note_state(database, note_id) == NoteStatus.REMOVED
    assert all(item.status == ReportStatus.DISMISSED for item in reports_for(database, note_id))


def test_new_mutations_require_csrf(scenario, database):
    clients, _, note_id = scenario
    assert report(clients[1], note_id).status_code == 303
    report_id = reports_for(database, note_id)[0].id
    for client, path, data in (
        (clients[2], f"/notes/{note_id}/ratings", {"score": "4"}),
        (clients[2], f"/notes/{note_id}/reports", {"reason": "Example"}),
        (clients[-1], f"/moderation/reports/{report_id}/review", {"decision": "accept"}),
    ):
        for extra in ({}, {"csrf_token": "invalid"}):
            assert client.post(path, data={**data, **extra}).status_code == 400
    assert note_state(database, note_id) == NoteStatus.VISIBLE
    assert len(reports_for(database, note_id)) == 1
    with database.transaction() as session:
        assert session.scalars(select(Rating)).first() is None


def race_report_requests(service, note_id, actors):
    barrier = Barrier(len(actors))

    def submit(actor):
        barrier.wait(timeout=5)
        try:
            service.create_report(actor, note_id, "Concurrent report")
        except (Conflict, NotFound) as error:
            return error.code
        return 303

    with ThreadPoolExecutor(max_workers=len(actors)) as pool:
        return sorted(pool.map(submit, actors))


def test_concurrent_reports_preserve_uniqueness_and_threshold(scenario, app, database):
    _, actors, note_id = scenario
    service = app.extensions["report_service"]
    assert race_report_requests(service, note_id, [actors[1], actors[1]]) == [303, 409]
    assert len(reports_for(database, note_id)) == 1
    service.create_report(actors[2], note_id, "Second report")
    assert race_report_requests(service, note_id, [actors[3], actors[4]]) == [303, 404]
    assert len(reports_for(database, note_id)) == 3
    assert note_state(database, note_id) == NoteStatus.HIDDEN


def test_report_and_review_rollback_together(scenario, database):
    clients, _, note_id = scenario
    assert report(clients[1], note_id).status_code == 303
    assert report(clients[2], note_id).status_code == 303

    def fail(session):
        if any(isinstance(row, Note) for row in session.dirty):
            raise OperationalError("commit", None, RuntimeError("injected persistence failure"))

    event.listen(database.sessions, "before_commit", fail)
    try:
        assert report(clients[3], note_id).status_code == 500
        assert note_state(database, note_id) == NoteStatus.VISIBLE
        records = reports_for(database, note_id)
        assert len(records) == 2 and all(row.status == ReportStatus.OPEN for row in records)
        assert review(clients[-1], records[0].id, "accept").status_code == 500
        assert note_state(database, note_id) == NoteStatus.VISIBLE
        assert all(row.status == ReportStatus.OPEN for row in reports_for(database, note_id))
    finally:
        event.remove(database.sessions, "before_commit", fail)
