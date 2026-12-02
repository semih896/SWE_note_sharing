from werkzeug.exceptions import HTTPException


class InvalidCredentials(HTTPException):
    code = 401
    description = "Email or password is incorrect."
