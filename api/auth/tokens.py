"""HS256 tokens signed with `jwt_secret`: the session cookie and the short-lived OAuth state."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt

from api.auth.errors import LoginError
from api.auth.settings import AuthSettings

ALGORITHM = "HS256"
# Distinct audiences stop an OAuth-state token from being replayed as a session.
SESSION_AUDIENCE = "poker-session"
OAUTH_STATE_AUDIENCE = "poker-oauth-state"
OAUTH_STATE_TTL = timedelta(minutes=10)


@dataclass(frozen=True)
class SessionUser:
    telegram_id: int
    name: str
    username: str | None


@dataclass(frozen=True)
class OAuthState:
    state: str
    nonce: str
    code_verifier: str
    redirect: str


class TokenCodec:
    def __init__(self, settings: AuthSettings) -> None:
        self._secret = settings.jwt_secret
        self._session_ttl = timedelta(days=settings.jwt_ttl_days)

    def issue_session(self, user: SessionUser) -> str:
        now = datetime.now(timezone.utc)
        return jwt.encode(
            {
                "sub": str(user.telegram_id),
                "name": user.name,
                "username": user.username,
                "aud": SESSION_AUDIENCE,
                "iat": now,
                "exp": now + self._session_ttl,
            },
            self._secret,
            algorithm=ALGORITHM,
        )

    def read_session(self, token: str) -> SessionUser | None:
        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[ALGORITHM],
                audience=SESSION_AUDIENCE,
                options={"require": ["sub", "exp", "aud"]},
            )
            telegram_id = int(claims["sub"])
        except (jwt.PyJWTError, ValueError):
            return None
        name = claims.get("name")
        username = claims.get("username")
        return SessionUser(
            telegram_id=telegram_id,
            name=name if isinstance(name, str) else "",
            username=username if isinstance(username, str) else None,
        )

    def issue_oauth_state(self, payload: OAuthState) -> str:
        return jwt.encode(
            {
                "state": payload.state,
                "nonce": payload.nonce,
                "verifier": payload.code_verifier,
                "redirect": payload.redirect,
                "aud": OAUTH_STATE_AUDIENCE,
                "exp": datetime.now(timezone.utc) + OAUTH_STATE_TTL,
            },
            self._secret,
            algorithm=ALGORITHM,
        )

    def read_oauth_state(self, token: str) -> OAuthState:
        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[ALGORITHM],
                audience=OAUTH_STATE_AUDIENCE,
                options={"require": ["state", "nonce", "verifier", "redirect", "exp"]},
            )
        except jwt.PyJWTError:
            raise LoginError("state_mismatch") from None
        return OAuthState(
            state=str(claims["state"]),
            nonce=str(claims["nonce"]),
            code_verifier=str(claims["verifier"]),
            redirect=str(claims["redirect"]),
        )
