from flask import session

from .contracts import Actor, AuthService


def current_actor(auth: AuthService) -> Actor | None:
    user_id = session.get("user_id")
    if type(user_id) is not int:
        return None
    return auth.current_actor(user_id)


def start_session(actor: Actor) -> None:
    session.clear()
    session["user_id"] = actor.user_id


def end_session() -> None:
    session.clear()
