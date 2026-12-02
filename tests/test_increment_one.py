import re
from io import BytesIO
from time import perf_counter

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import OperationalError
from werkzeug.security import check_password_hash

from note_sharing.cli import DEMO_PNG
from note_sharing.models import Note, NoteStatus, Report, ReportStatus, Role, User

DOMAIN = "mail2.gantep.edu.tr"
PASSWORD = "sample-test-password"
PDF = b"%PDF-1.4\n%%EOF\n"


def post_form(client, path, fields, *, form_path=None):
    page = client.get(form_path or path)
    assert page.status_code == 200
    token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()
    return client.post(path, data={"csrf_token": token, **fields})


def register(client, name="student", **overrides):
    return post_form(client, "/register", {
        "email": f"{name}@{DOMAIN}", "password": PASSWORD, **overrides,
    })


def sign_in(client, name="student", password=PASSWORD):
    return post_form(client, "/login", {"email": f"{name}@{DOMAIN}", "password": password})


@pytest.fixture
def student_client(client, database):
    assert register(client).status_code == 303
    assert sign_in(client).status_code == 303
    return client


def upload(client, payload=PDF, filename="notes.pdf", **overrides):
    fields = {
        "title": "Étude Notes", "course_code": "cs101",
        "file": (BytesIO(payload), filename), **overrides,
    }
    return post_form(client, "/notes/new", fields)


def test_core_journey_and_logout(student_client):
    client = student_client
    created = upload(client)
    assert created.status_code == 303
    path = created.location
    for query in ("Cs101", "ÉTUDE"):
        assert path.encode() in client.get("/notes", query_string={"q": query}).data
    assert b"CS101" in client.get(path).data
    for action, disposition in (("view", "inline"), ("download", "attachment")):
        with client.get(f"{path}/{action}") as response:
            assert response.status_code == 200
            assert response.data == PDF
            assert response.mimetype == "application/pdf"
            assert response.headers["Content-Disposition"].startswith(disposition)
            assert response.cache_control.private and response.cache_control.no_store
    assert post_form(client, "/logout", {}, form_path="/notes").status_code == 303
    assert client.get(path).location == "/login"
    assert client.get(f"{path}/download").location == "/login"


def test_registration_credentials_and_role(client, database):
    assert register(client, email=f"   Example@{DOMAIN.upper()}  ", role="MODERATOR").status_code == 303
    assert client.get("/notes").location == "/login"
    assert register(client, email=f"EXAMPLE@{DOMAIN}").status_code == 409
    assert sign_in(client, "example", "wrong-password").status_code == 401
    assert client.get("/notes").location == "/login"
    assert sign_in(client, "example").status_code == 303
    with database.transaction() as session:
        user = session.scalars(select(User)).one()
        assert user.email == f"example@{DOMAIN}"
        assert user.role == Role.STUDENT
        assert user.password_hash != PASSWORD
        assert check_password_hash(user.password_hash, PASSWORD)


@pytest.mark.parametrize("fields", [
    {"email": f"student@{DOMAIN}.example"},
    {"email": f"@{DOMAIN}"},
    {"email": f"student@@{DOMAIN}"},
    {"password": ""},
])
def test_registration_validation(client, database, fields):
    assert register(client, **fields).status_code == 400
    with database.transaction() as session:
        assert session.scalars(select(User)).first() is None


@pytest.mark.parametrize("payload, filename, overrides", [
    (b"MZ", "fake.pdf", {}),
    (PDF, "file.exe", {}),
    (PDF, "file.pdf", {"title": " "}),
    (PDF, "file.pdf", {"course_code": ""}),
    (PDF, "file.pdf", {"file": ""}),
    (PDF, "file.pdf", {"description": "a" * 2001}),
])
def test_invalid_upload_has_no_side_effects(
    student_client, database, app, payload, filename, overrides
):
    assert upload(student_client, payload, filename, **overrides).status_code == 400
    with database.transaction() as session:
        assert session.scalars(select(Note)).first() is None
    assert not list(app.config["UPLOAD_ROOT"].iterdir())


def test_exact_size_boundary(student_client, database, app):
    boundary = 10_000_000
    payload = PDF + b" " * (boundary - len(PDF))
    assert upload(student_client, payload).status_code == 303
    assert upload(student_client, payload + b" ").status_code == 400
    with database.transaction() as session:
        assert len(list(session.scalars(select(Note)))) == 1
    assert [file.stat().st_size for file in app.config["UPLOAD_ROOT"].iterdir()] == [boundary]


def test_supported_images_use_private_unique_keys(student_client, database):
    assert upload(student_client, DEMO_PNG, "../../same.PNG").status_code == 303
    assert upload(student_client, b"\xff\xd8\xff\xe0", "../../same.jpg").status_code == 303
    with database.transaction() as session:
        notes = list(session.scalars(select(Note)))
        assert {note.content_type for note in notes} == {"image/png", "image/jpeg"}
        assert len({note.file_key for note in notes}) == 2
        for note in notes:
            assert "/" not in note.file_key
            assert student_client.get(f"/static/{note.file_key}").status_code == 404


def test_search_hidden_and_owner_removal(student_client, app, database):
    owner = student_client
    visible = upload(owner, title="Algorithms 100%").location
    second = upload(owner, title="More Algorithms").location
    hidden = upload(owner, title="Hidden Algorithms").location
    assert upload(owner, title="Geography").status_code == 303
    hidden_id = int(hidden.rsplit("/", 1)[1])
    with database.transaction() as session:
        session.get(Note, hidden_id).status = NoteStatus.HIDDEN
    result = owner.get("/notes", query_string={"q": "algorithms"}).data
    assert visible.encode() in result and second.encode() in result and hidden.encode() not in result
    assert b"Geography" not in result
    assert b"More Algorithms" not in owner.get("/notes", query_string={"q": "%"}).data
    assert b"No notes match" in owner.get("/notes?q=astronomy").data
    for suffix in ("", "/view", "/download"):
        assert owner.get(hidden + suffix).status_code == 404

    outsider = app.test_client()
    assert register(outsider, "other").status_code == 303
    assert sign_in(outsider, "other").status_code == 303
    with database.transaction() as session:
        reporter_id = session.scalar(select(User.id).where(User.email == f"other@{DOMAIN}"))
        session.add(Report(user_id=reporter_id, note_id=hidden_id, reason="Seeded report"))
    assert post_form(outsider, visible + "/remove", {}, form_path="/notes").status_code == 403
    assert owner.post(visible + "/remove").status_code == 400
    assert post_form(owner, visible + "/remove", {}, form_path=visible).status_code == 303
    assert post_form(owner, hidden + "/remove", {}, form_path="/notes").status_code == 303
    for suffix in ("", "/view", "/download"):
        assert owner.get(visible + suffix).status_code == 404
    with database.transaction() as session:
        assert session.get(Note, hidden_id).status == NoteStatus.REMOVED
        assert session.scalars(select(Report)).one().status == ReportStatus.DISMISSED
    assert len(list(app.config["UPLOAD_ROOT"].iterdir())) == 4


def test_storage_failure_rolls_back(student_client, app, database, monkeypatch):
    storage = app.extensions["file_storage"]

    def fail(_file):
        raise OSError("internal storage details")

    monkeypatch.setattr(storage, "save", fail)
    response = upload(student_client)
    assert response.status_code == 500
    assert b"internal storage details" not in response.data
    with database.transaction() as session:
        assert session.scalars(select(Note)).first() is None


def test_my_notes_lists_only_owned_active_uploads(student_client, app, database):
    owner = student_client
    assert b"haven't uploaded" in owner.get("/notes/mine").data
    visible = upload(owner, title="My visible note").location
    hidden = upload(owner, title="My hidden note").location
    hidden_id = int(hidden.rsplit("/", 1)[1])
    with database.transaction() as session:
        session.get(Note, hidden_id).status = NoteStatus.HIDDEN

    outsider = app.test_client()
    assert outsider.get("/notes/mine").location == "/login"
    assert register(outsider, "other").status_code == 303
    assert sign_in(outsider, "other").status_code == 303
    assert upload(outsider, title="Someone else's note").status_code == 303
    assert b"My hidden note" not in outsider.get("/notes/mine").data
    assert b"My visible note" not in outsider.get("/notes/mine").data

    response = owner.get("/notes/mine")
    assert response.status_code == 200
    assert b"My visible note" in response.data and b"My hidden note" in response.data
    assert b"Someone else" not in response.data
    assert f'href="{hidden}"'.encode() not in response.data
    assert owner.get(f"{hidden}/download").status_code == 404
    assert owner.post(f"{hidden}/remove", data={"return_to": "mine"}).status_code == 400
    for path in (hidden, visible):
        removal = post_form(owner, f"{path}/remove", {"return_to": "mine"}, form_path="/notes/mine")
        assert removal.status_code == 303
        assert removal.location == "/notes/mine"
    assert b"haven't uploaded" in owner.get("/notes/mine").data


def test_database_commit_failure_cleans_file(student_client, app, database):
    def fail(session):
        if any(isinstance(row, Note) for row in session.identity_map.values()):
            raise OperationalError("commit", None, RuntimeError("database unavailable"))

    event.listen(database.sessions, "before_commit", fail)
    try:
        response = upload(student_client)
    finally:
        event.remove(database.sessions, "before_commit", fail)
    assert response.status_code == 500
    assert b"database unavailable" not in response.data
    assert not list(app.config["UPLOAD_ROOT"].iterdir())
    with database.transaction() as session:
        assert session.scalars(select(Note)).first() is None


def test_search_timing_with_100_seeded_notes(student_client, database):
    with database.transaction() as session:
        owner = session.scalar(select(User.id))
        session.add_all([
            Note(owner_id=owner, title=f"Lecture {index}", course_code="CS101",
                 file_key=f"{index:032x}", content_type="application/pdf")
            for index in range(100)
        ])
    timings = []
    for _ in range(10):
        start = perf_counter()
        response = student_client.get("/notes?q=CS101")
        timings.append(perf_counter() - start)
        assert response.status_code == 200
        assert response.data.count(b"Lecture ") == 100
    print("Search seconds:", ", ".join(f"{duration:.4f}" for duration in timings))
    assert max(timings) < 2
