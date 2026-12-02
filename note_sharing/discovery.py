from flask import Blueprint, current_app, g, render_template, request
from werkzeug.exceptions import BadRequest

from .auth import login_required

discovery_routes = Blueprint("discovery", __name__)


@discovery_routes.get("/notes")
@login_required
def list_notes():
    query = request.args.get("q", "")
    service = current_app.extensions["note_service"]
    courses = service.list_visible_courses(g.actor) if hasattr(service, "list_visible_courses") else []
    try:
        notes = service.search_visible(g.actor, query)
    except BadRequest as error:
        return render_template(
            "list.html", query=query, notes=[], courses=courses, error=error.description,
        ), 400
    return render_template("list.html", query=query, notes=notes, courses=courses)
