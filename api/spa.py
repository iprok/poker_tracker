"""Serves the built Vue SPA: unknown page paths get index.html so client-side routes survive a reload."""

from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.routing import Match, Mount
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

from api.web_paths import WebPaths

# Must revalidate every time, or clients keep running an old release.
NO_CACHE_FILES = {"index.html", "sw.js", "registerSW.js", "manifest.webmanifest"}


class SpaStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            response = await super().get_response(path, scope)
        except HTTPException as exc:
            # A missing asset (has an extension) stays a 404; a missing page is a client route.
            if exc.status_code != 404 or "." in path.rsplit("/", 1)[-1]:
                raise
            response = await super().get_response("index.html", scope)
            path = "index.html"
        name = path.rsplit("/", 1)[-1] or "index.html"
        if name in NO_CACHE_FILES or path in ("", "."):
            response.headers["Cache-Control"] = "no-cache"
        elif path.startswith("assets/"):
            # Vite fingerprints these file names, so they never change in place.
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


class SpaMount(Mount):
    """Leave API 404s, method checks and trailing-slash redirects to FastAPI."""

    def __init__(self, paths: WebPaths, directory: Path) -> None:
        super().__init__(paths.app, SpaStaticFiles(directory=directory, html=True), name="frontend")
        self.paths = paths

    def matches(self, scope: Scope) -> tuple[Match, Scope]:
        if self.paths.is_api(scope.get("path", "")):
            return Match.NONE, {}
        return super().matches(scope)
