import pytest

from note_sharing import create_app
from note_sharing.models import Base


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-only",
        "UNIVERSITY_DOMAIN": "mail2.gantep.edu.tr",
        "ENABLE_DEMO": False,
        "DATABASE_PATH": tmp_path / "notes.sqlite3",
        "UPLOAD_ROOT": tmp_path / "uploads",
    })
    database = app.extensions["database"]
    yield app
    database.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def database(app):
    database = app.extensions["database"]
    Base.metadata.create_all(database.engine)
    return database
