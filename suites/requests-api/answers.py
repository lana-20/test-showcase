"""Checks on an answer. Each shows the body when it fails."""

INVALID = "Some fields are missing or wrong."
TITLES = {
    400: "Bad request", 401: "Not signed in", 402: "Payment declined", 404: "Not found", 405: "Method not allowed",
    409: "Conflict", 413: "Body too large", 415: "Unsupported media type", 422: "Invalid data",
}


def ok(response, status=200):
    """Checks the status, and gives the body."""
    assert response.status_code == status, response.text
    return response.json() if response.content else None


def problem(response, status, detail, errors=None):
    """Checks the whole error answer: its status, its media type and exactly these fields."""
    want = {"type": "about:blank", "title": TITLES[status], "status": status, "detail": detail}
    if errors:
        want["errors"] = errors
    assert response.status_code == status, response.text
    assert response.headers["content-type"] == "application/problem+json; charset=utf-8"
    assert response.json() == want


def shows(body, **fields):
    """Checks these fields of a body, and leaves the others alone."""
    assert {name: body[name] for name in fields} == fields
