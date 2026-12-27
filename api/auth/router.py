"""Auth endpoints under /api/auth: Telegram OIDC login, dev login, current user and logout."""

import base64
import hashlib
import logging
import secrets
from dataclasses import dataclass
from hmac import compare_digest
from typing import Annotated, Any, Literal
from urllib.parse import quote, unquote, urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from api.auth.errors import LoginError
from api.auth.settings import AuthSettings
from api.auth.telegram_oidc import TelegramOidcClient
from api.auth.tokens import OAuthState, SessionUser, TokenCodec
from api.web_paths import WebPaths

logger = logging.getLogger("poker.auth")

OAUTH_COOKIE_MAX_AGE = 600
SECONDS_PER_DAY = 86400

# Synthetic Telegram ids far above real ones, so dev users never collide with players.
DEV_USERS: dict[str, SessionUser] = {
    "dev1": SessionUser(telegram_id=9_000_000_000_001, name="Dev1", username=None),
    "dev2": SessionUser(telegram_id=9_000_000_000_002, name="Dev2", username=None),
    "dev3": SessionUser(telegram_id=9_000_000_000_003, name="Dev3", username=None),
}


class UserOut(BaseModel):
    telegram_id: int
    name: str
    username: str | None

    @classmethod
    def of(cls, user: SessionUser) -> "UserOut":
        return cls(telegram_id=user.telegram_id, name=user.name, username=user.username)


class AuthConfigOut(BaseModel):
    telegram_enabled: bool
    dev_login_enabled: bool
    dev_users: list[str]


class DevLoginIn(BaseModel):
    user: Literal["dev1", "dev2", "dev3"]


def sanitize_redirect(value: str | None, paths: WebPaths = WebPaths()) -> str:
    """Only same-origin paths inside the app are allowed: no open redirect via `redirect=`."""
    if (
        not value
        or not value.startswith(paths.app)
        or "//" in value
        or "\\" in value
        or any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value)
    ):
        return paths.app
    # Browsers normalize encoded dot segments before navigating.
    path = unquote(urlsplit(value).path)
    if paths.is_api(path) or any(part in (".", "..") for part in path.split("/")):
        return paths.app
    return value


def _same(left: str, right: str) -> bool:
    return compare_digest(left.encode(), right.encode())


@dataclass
class Auth:
    router: APIRouter
    require_user: Any


def build_auth(
    settings: AuthSettings, oidc: TelegramOidcClient, *, paths: WebPaths = WebPaths()
) -> Auth:
    tokens = TokenCodec(settings)
    router = APIRouter(prefix="/api/auth", tags=["Auth"])

    def set_session_cookie(response: Response, user: SessionUser) -> None:
        response.set_cookie(
            settings.session_cookie_name,
            tokens.issue_session(user),
            max_age=settings.jwt_ttl_days * SECONDS_PER_DAY,
            path=paths.api,
            secure=settings.cookie_secure,
            httponly=True,
            samesite="lax",
        )

    def clear_oauth_cookie(response: Response) -> None:
        response.delete_cookie(
            settings.oauth_cookie_name,
            path=paths.callback,
            secure=settings.cookie_secure,
            httponly=True,
            samesite="lax",
        )

    def login_error(code: str) -> RedirectResponse:
        logger.warning("auth.login_failed reason=%s", code)
        response = RedirectResponse(
            f"{paths.app}login?error={quote(code)}", status_code=status.HTTP_302_FOUND
        )
        clear_oauth_cookie(response)
        response.headers["Cache-Control"] = "no-store"
        return response

    def current_user(request: Request) -> SessionUser:
        token = request.cookies.get(settings.session_cookie_name)
        user = tokens.read_session(token) if token else None
        if user is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
        return user

    @router.get("/config")
    def auth_config() -> AuthConfigOut:
        return AuthConfigOut(
            telegram_enabled=oidc.configured,
            dev_login_enabled=settings.dev_login_enabled,
            dev_users=list(DEV_USERS) if settings.dev_login_enabled else [],
        )

    @router.get("/me")
    def me(user: Annotated[SessionUser, Depends(current_user)]) -> UserOut:
        return UserOut.of(user)

    @router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
    def logout() -> Response:
        response = Response(status_code=status.HTTP_204_NO_CONTENT)
        response.delete_cookie(
            settings.session_cookie_name,
            path=paths.api,
            secure=settings.cookie_secure,
            httponly=True,
            samesite="lax",
        )
        return response

    # Both GETs are top-level navigations; state + PKCE + nonce protect them from login CSRF.
    @router.get("/telegram/start")
    def telegram_start(redirect: str | None = None) -> RedirectResponse:
        payload = OAuthState(
            state=secrets.token_urlsafe(32),
            nonce=secrets.token_urlsafe(32),
            code_verifier=secrets.token_urlsafe(64),
            redirect=sanitize_redirect(redirect, paths),
        )
        digest = hashlib.sha256(payload.code_verifier.encode("ascii")).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        try:
            url = oidc.authorization_url(
                state=payload.state, nonce=payload.nonce, code_challenge=challenge
            )
        except LoginError as exc:
            return login_error(exc.code)
        response = RedirectResponse(url, status_code=status.HTTP_302_FOUND)
        # Lax, not Strict: the cookie must survive the top-level redirect back from Telegram.
        response.set_cookie(
            settings.oauth_cookie_name,
            tokens.issue_oauth_state(payload),
            max_age=OAUTH_COOKIE_MAX_AGE,
            path=paths.callback,
            secure=settings.cookie_secure,
            httponly=True,
            samesite="lax",
        )
        return response

    @router.get("/telegram/callback")
    async def telegram_callback(
        request: Request,
        code: str | None = None,
        state: str | None = None,
        error: str | None = None,
    ) -> RedirectResponse:
        try:
            cookie = request.cookies.get(settings.oauth_cookie_name)
            if not cookie:
                raise LoginError("state_mismatch")
            payload = tokens.read_oauth_state(cookie)
            # State before `error`: only accept a denial that answers our own request.
            if state is None or not _same(state, payload.state):
                raise LoginError("state_mismatch")
            if error is not None:
                raise LoginError("denied")
            if not code:
                raise LoginError("state_mismatch")
            identity = await oidc.exchange_code(code, payload.code_verifier)
            # Telegram may omit `nonce`; then state + PKCE are the protection.
            if identity.nonce is not None and not _same(identity.nonce, payload.nonce):
                raise LoginError("invalid_token")
        except LoginError as exc:
            return login_error(exc.code)
        user = SessionUser(identity.telegram_id, identity.name, identity.username)
        logger.info("auth.login_succeeded method=telegram")
        response = RedirectResponse(
            sanitize_redirect(payload.redirect, paths), status_code=status.HTTP_302_FOUND
        )
        set_session_cookie(response, user)
        clear_oauth_cookie(response)
        response.headers["Cache-Control"] = "no-store"
        return response

    if settings.dev_login_enabled:

        @router.post("/dev-login")
        def dev_login(body: DevLoginIn, response: Response) -> UserOut:
            user = DEV_USERS[body.user]
            set_session_cookie(response, user)
            logger.info("auth.login_succeeded method=dev user=%s", body.user)
            return UserOut.of(user)

    return Auth(router=router, require_user=Depends(current_user))
