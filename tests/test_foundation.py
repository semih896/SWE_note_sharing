from io import BytesIO

import pytest
from flask import session
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash

from note_sharing.auth_context import current_actor, end_session, start_session
from note_sharing.contracts import Actor
from note_sharing.models import Note, Role, User


def test_startup_and_database_initialization(app, client):
    assert client.get("/").status_code == 200
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    assert set(inspect(app.extensions["database"].engine).get_table_names()) == {
        "users", "notes", "ratings", "reports",
    }


def test_seed_is_opt_in_and_repeatable(app, database, client):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed-demo"]).exit_code == 1
    app.config.update(ENABLE_DEMO=True, DEMO_PASSWORD="demo-test-password")
    for _ in range(2):
        result = runner.invoke(args=["seed-demo"])
        assert result.exit_code == 0, result.output
    with database.transaction() as db:
        users = db.scalars(select(User)).all()
        assert {user.email: user.role for user in users} == {
            "demo.student@mail2.gantep.edu.tr": Role.STUDENT,
            "demo.moderator@mail2.gantep.edu.tr": Role.MODERATOR,
        }
        for user in users:
            assert check_password_hash(user.password_hash, "demo-test-password")
        note = db.scalars(select(Note)).one()
    with app.extensions["file_storage"].open(note.file_key) as stored:
        assert stored.read().startswith(b"\x89PNG")
    assert client.get(f"/uploads/{note.file_key}").status_code == 404


def test_foreign_key_validation(database):
    with pytest.raises(IntegrityError), database.transaction() as db:
        db.add(Note(
            owner_id=999, title="Orphan", course_code="CS101",
            file_key="a" * 32, content_type="application/pdf",
        ))
    with database.transaction() as db:
        assert db.scalars(select(Note)).all() == []


def test_storage_uses_distinct_private_keys(app):
    storage = app.extensions["file_storage"]
    first = storage.save(BytesIO(b"first"))
    second = storage.save(BytesIO(b"second"))
    assert first != second
    with storage.open(first) as file:
        assert file.read() == b"first"
    with pytest.raises(ValueError):
        storage.open("../notes.sqlite3")
    storage.delete(first)
    storage.delete(first)
    with pytest.raises(FileNotFoundError):
        storage.open(first)


def test_session_resolves_role_from_auth_service(app):
    class FakeAuth:
        def current_actor(self, user_id):
            return Actor(user_id, Role.STUDENT)

    with app.test_request_context():
        start_session(Actor(10, Role.MODERATOR))
        assert dict(session) == {"user_id": 10}
        assert current_actor(FakeAuth()) == Actor(10, Role.STUDENT)
        end_session()
        assert current_actor(FakeAuth()) is None


def test_csrf_protects_post_without_token(app, client):
    @app.post("/test-form")
    def submit():
        return "accepted"

    assert client.post("/test-form").status_code == 400
