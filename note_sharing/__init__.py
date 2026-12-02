import os
from pathlib import Path

from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from .auth import AccountService, SqlUserRepository, auth_routes

from .cli import init_app
from .database import Database
from .discovery import discovery_routes
from .notes import Notes, SqlNoteRepository, note_routes
from .quality import Ratings, Reports, SqlRatingRepository, SqlReportRepository, quality_routes
from .storage import FileStorage, LocalFileStorage


def create_app(
    config: dict | None = None, *, storage: FileStorage | None = None,
    auth_service=None, note_service=None, rating_service=None, report_service=None,
) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    instance = Path(app.instance_path)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("NOTE_SECRET_KEY"),
        UNIVERSITY_DOMAIN=os.getenv("NOTE_UNIVERSITY_DOMAIN", "mail2.gantep.edu.tr"),
        ENABLE_DEMO=os.getenv("NOTE_ENABLE_DEMO") == "1",
        DEMO_PASSWORD=os.getenv("NOTE_DEMO_PASSWORD"),
        DATABASE_PATH=instance / "notes.sqlite3",
        UPLOAD_ROOT=instance / "uploads",
        MAX_FILE_BYTES=10_000_000,
        MAX_CONTENT_LENGTH=11_000_000,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.config.update(config or {})
    if not app.secret_key:
        raise RuntimeError("Set NOTE_SECRET_KEY before starting the application.")

    database_path = Path(app.config["DATABASE_PATH"]).resolve()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    database = Database(database_path)
    app.extensions["database"] = database
    if storage is None:
        storage = LocalFileStorage(Path(app.config["UPLOAD_ROOT"]))
    app.extensions["file_storage"] = storage
    if auth_service is None:
        auth_service = AccountService(database, SqlUserRepository(), app.config["UNIVERSITY_DOMAIN"])
    notes = SqlNoteRepository()
    ratings = SqlRatingRepository()
    reports = SqlReportRepository()
    if note_service is None:
        note_service = Notes(database, notes, reports, ratings, storage, app.config["MAX_FILE_BYTES"])
    if rating_service is None:
        rating_service = Ratings(database, notes, ratings)
    if report_service is None:
        report_service = Reports(database, notes, reports)
    app.extensions.update(
        auth_service=auth_service, note_service=note_service,
        rating_service=rating_service, report_service=report_service,
    )
    CSRFProtect(app)
    init_app(app)
    app.register_blueprint(auth_routes)
    app.register_blueprint(note_routes)
    app.register_blueprint(discovery_routes)
    app.register_blueprint(quality_routes)

    @app.errorhandler(HTTPException)
    def http_error(error):
        if error.code >= 500:
            app.logger.error("Request failed", exc_info=error)
        response = error.get_response()
        response.set_data(render_template("error.html", error=error))
        response.mimetype = "text/html"
        return response

    @app.errorhandler(SQLAlchemyError)
    def persistence_error(error):
        app.logger.error("Database operation failed", exc_info=error)
        return render_template("error.html", error=None), 500

    @app.template_filter("format_bytes")
    def format_bytes(size: int | None) -> str:
        if size is None:
            return ""
        if size < 1024:
            return f"{size} B"
        if size < 1_000_000:
            return f"{size / 1024:.1f} KB"
        return f"{size / 1_000_000:.2f} MB"

    @app.template_filter("file_badge")
    def file_badge(content_type: str | None) -> str:
        return {
            "application/pdf": "PDF",
            "image/jpeg": "JPG",
            "image/png": "PNG",
        }.get(content_type or "", "FILE")

    @app.get("/")
    def index():
        service = app.extensions["note_service"]
        overview = service.landing_overview(limit=6) if hasattr(service, "landing_overview") else None
        return render_template("index.html", overview=overview)

    return app
