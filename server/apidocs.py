"""API testing page for development: http://localhost:5173/api/docs (or :3001/api/docs).

Lists every /api route with a "Try it out" button. The routes read their JSON bodies by hand
(see api.parse_body), so the schema is built here from the route table, and each body's example
fields are read from the handler's own `get(b, "field")` calls, which keeps it in step with the code.
Never enabled in production.
"""
from __future__ import annotations

import inspect
import re

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse

from .api import api

DOCS_URL = "/api/docs"
SCHEMA_URL = "/api/openapi.json"

# Swagger UI loads its script and styles from the jsDelivr CDN and starts with an inline script.
DOCS_CSP = ";".join([
    "default-src 'self'",
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
    "img-src 'self' data: https:",
    "connect-src 'self'",
    "frame-ancestors 'none'",
    "object-src 'none'",
])

# Values that make the examples work as-is where a blank string would not.
EXAMPLE_VALUES = {
    "email": "admin@example.com", "password": "", "name": "Test Person", "testId": "",
    "candidateIds": [], "duration": 30, "passMark": 50, "bankId": "QB-101", "examId": "",
    "startTime": "2026-12-31T10:00:00+05:30", "loadDemo": False,
}

_FIELD = re.compile(r"""get\(\s*b\s*,\s*["']([A-Za-z_][A-Za-z0-9_]*)["']""")
_PARAM = re.compile(r"{([^}:]+)(?::[^}]*)?}")


def _body_fields(endpoint) -> list[str]:
    fn = inspect.unwrap(endpoint)
    try:
        source = inspect.getsource(fn)
    except (OSError, TypeError):
        return []
    return list(dict.fromkeys(_FIELD.findall(source)))


def _schema() -> dict:
    paths: dict = {}
    for r in api.routes:
        path = getattr(r, "path", "")
        if not path or "{rest" in path:
            continue
        full = "/api" + path
        tag = path.strip("/").split("/")[0] or "health"
        endpoint = getattr(r, "endpoint", None)
        doc = (inspect.getdoc(inspect.unwrap(endpoint)) or "").split("\n\n")[0] if endpoint else ""
        for method in sorted(r.methods - {"HEAD"}):
            op: dict = {"tags": [tag], "summary": f"{method} {full}", "responses": {"200": {"description": "OK"}}}
            if doc:
                op["description"] = doc
            params = [{"name": p, "in": "path", "required": True, "schema": {"type": "string"}} for p in _PARAM.findall(path)]
            if path == "/data":
                params.append({"name": "only", "in": "query", "required": False, "schema": {"type": "string"},
                               "description": "candidates, exams, banks, results, auditLogs, ... (leave blank for all)"})
            if params:
                op["parameters"] = params
            if method in ("POST", "PUT", "PATCH"):
                example = {f: EXAMPLE_VALUES.get(f, "") for f in _body_fields(endpoint)}
                op["requestBody"] = {"required": False, "content": {"application/json": {
                    "schema": {"type": "object"}, "example": example}}}
            paths.setdefault(full, {})[method.lower()] = op
    return {
        "openapi": "3.1.0",
        "info": {"title": "Oversee API (development)", "version": "1.0",
                 "description": "Sign in first with **auth → POST /api/auth/login** (or candidate → POST /api/candidate/signin). "
                                "The sign-in cookie is kept, so the other routes then work."},
        "paths": dict(sorted(paths.items())),
    }


def add_api_docs(app: FastAPI) -> None:
    """Call before the /api router is included, so these routes are matched first."""

    @app.get(SCHEMA_URL, include_in_schema=False)
    async def openapi_json():
        return JSONResponse(_schema())

    @app.get(DOCS_URL, include_in_schema=False)
    async def docs() -> HTMLResponse:
        page = get_swagger_ui_html(openapi_url=SCHEMA_URL, title="Oversee API – testing",
                                   swagger_ui_parameters={"persistAuthorization": True, "tryItOutEnabled": True,
                                                          "docExpansion": "none", "withCredentials": True})
        page.headers["Content-Security-Policy"] = DOCS_CSP
        return page
