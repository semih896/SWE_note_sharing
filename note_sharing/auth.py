import re
from functools import wraps

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import BadRequest, Conflict
from werkzeug.security import check_password_hash, generate_password_hash

from .auth_context import current_actor, end_session, start_session
from .contracts import Actor, UserRepository
from .database import Database
from .errors import InvalidCredentials
from .models import Role, User

auth_routes = Blueprint("auth", __name__)


class SqlUserRepository:
    def find_by_id(self, session, user_id):
        return session.get(User, user_id)

    def find_by_email(self, session, email):
        return session.scalar(select(User).where(User.email == email))

    def find_emails_by_ids(self, session, user_ids):
        if not user_ids:
            return {}
        rows = session.execute(select(User.id, User.email).where(User.id.in_(user_ids))).all()
        return {user_id: email for user_id, email in rows}

    def insert(self, session, user):
        session.add(user)
        session.flush()


class AccountService:
    def __init__(self, database: Database, users: UserRepository, domain: str):
        self.database = database
        self.users = users
        self.domain = domain.strip().lower()
        self.dummy_hash = generate_password_hash("unused-password-for-timing")

    def register(self, email: str, password: str) -> Actor:
        email = email.strip().lower()
        if (
            len(email) > 254
            or not re.fullmatch(r"[^@\s]+@[^@\s]+", email)
            or email.rsplit("@", 1)[1] != self.domain
        ):
            raise BadRequest(f"Use a valid @{self.domain} email address.")
        if not 8 <= len(password) <= 128:
            raise BadRequest("Password must be 8–128 characters.")
        user = User(email=email, password_hash=generate_password_hash(password), role=Role.STUDENT)
        try:
            with self.database.transaction() as session:
                self.users.insert(session, user)
        except IntegrityError as error:
            with self.database.transaction() as session:
                if self.users.find_by_email(session, email) is not None:
                    raise Conflict("An account already exists for this email.") from error
            raise
        return Actor(user.id, user.role)

    def login(self, email: str, password: str) -> Actor:
        email = email.strip().lower()
        if not email or len(email) > 254 or not 8 <= len(password) <= 128:
            raise InvalidCredentials()
        with self.database.transaction() as session:
            user = self.users.find_by_email(session, email)
            password_hash = self.dummy_hash if user is None else user.password_hash
        if not check_password_hash(password_hash, password) or user is None:
            raise InvalidCredentials()
        return Actor(user.id, user.role)

    def current_actor(self, session_user_id: int) -> Actor | None:
        with self.database.transaction() as session:
            user = self.users.find_by_id(session, session_user_id)
            if user is None:
                return None
            return Actor(user.id, user.role)


@auth_routes.before_app_request
def resolve_actor():
    g.actor = current_actor(current_app.extensions["auth_service"])


def login_required(view):
    @wraps(view)
    def protected(*args, **kwargs):
        if g.actor is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return protected


@auth_routes.route("/register", methods=["GET", "POST"])
def register():
    email = request.form.get("email", "")
    if request.method == "POST":
        try:
            current_app.extensions["auth_service"].register(email, request.form.get("password", ""))
        except (BadRequest, Conflict) as error:
            return render_template("account.html", register=True, email=email, error=error.description), error.code
        flash("Account created. Sign in to continue.")
        return redirect(url_for("auth.login"), code=303)
    return render_template("account.html", register=True, email=email)


@auth_routes.route("/login", methods=["GET", "POST"])
def login():
    email = request.form.get("email", "")
    if request.method == "POST":
        try:
            actor = current_app.extensions["auth_service"].login(email, request.form.get("password", ""))
        except InvalidCredentials as error:
            return render_template("account.html", register=False, email=email, error=error.description), error.code
        start_session(actor)
        return redirect(url_for("discovery.list_notes"), code=303)
    return render_template("account.html", register=False, email=email)


@auth_routes.post("/logout")
def logout():
    end_session()
    return redirect(url_for("auth.login"), code=303)
