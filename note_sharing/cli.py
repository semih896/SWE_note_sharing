from io import BytesIO

import click
from sqlalchemy import select
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash

from .models import Base, Note, Role, User


# Complete 1 × 1 PNG used as private demo content.
DEMO_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000d49444154789c6360606060000000050001a5f645400000000049454e44ae426082"
)


def _demo_user(session: Session, email: str, role: Role, password: str) -> User:
    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, role=role, password_hash=generate_password_hash(password))
        session.add(user)
        session.flush()
    elif user.role != role:
        raise click.ClickException(f"Demo account conflicts with an existing role: {email}")
    return user


def init_app(app) -> None:
    @app.cli.command("init-db")
    def init_db():
        Base.metadata.create_all(app.extensions["database"].engine)
        click.echo("Database initialized.")

    @app.cli.command("seed-demo")
    def seed_demo():
        if not app.config["ENABLE_DEMO"]:
            raise click.ClickException("Set NOTE_ENABLE_DEMO=1 for a disposable local database.")
        password = app.config["DEMO_PASSWORD"]
        if not password or not 8 <= len(password) <= 128:
            raise click.ClickException("Set NOTE_DEMO_PASSWORD to 8–128 characters.")

        database = app.extensions["database"]
        storage = app.extensions["file_storage"]
        domain = app.config["UNIVERSITY_DOMAIN"]
        key = None
        try:
            with database.transaction(serialize_write=True) as session:
                student = _demo_user(session, f"demo.student@{domain}", Role.STUDENT, password)
                _demo_user(session, f"demo.moderator@{domain}", Role.MODERATOR, password)
                existing = session.scalar(select(Note.id).where(
                    Note.owner_id == student.id, Note.title == "Demo lecture note",
                    Note.course_code == "CS101",
                ))
                if existing is None:
                    key = storage.save(BytesIO(DEMO_PNG))
                    session.add(Note(
                        owner_id=student.id, title="Demo lecture note", course_code="CS101",
                        file_key=key, content_type="image/png",
                    ))
        except Exception:
            if key is not None:
                try:
                    storage.delete(key)
                except (OSError, ValueError):
                    app.logger.exception("Could not clean up demo seed file")
            raise
        click.echo("Demo data ready.")
