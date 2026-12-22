"""Telegram OIDC client: authorization URL, code exchange and id_token verification.

Errors are always LoginError, never raw httpx/jwt exceptions: "provider_error" when
Telegram is unreachable or the client is not configured, "invalid_token" when the
token (or a reused/expired code) cannot be trusted.
"""

import asyncio
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote, urlencode

import httpx
import jwt
from jwt.algorithms import RSAAlgorithm

from api.auth.errors import LoginError

ISSUER = "https://oauth.telegram.org"
AUTHORIZATION_ENDPOINT = f"{ISSUER}/auth"
TOKEN_ENDPOINT = f"{ISSUER}/token"
JWKS_URI = f"{ISSUER}/.well-known/jwks.json"
HTTP_TIMEOUT_SECONDS = 5.0
JWKS_TTL_SECONDS = 3600.0
# Stops a random unknown `kid` from forcing a JWKS refetch on every request.
JWKS_MIN_REFETCH_SECONDS = 60.0
CLOCK_LEEWAY_SECONDS = 30
ALLOWED_ALGORITHMS = ["RS256"]
REQUIRED_CLAIMS = ["exp", "iat", "sub", "aud", "iss"]
MAX_TELEGRAM_ID = 2**63 - 1


@dataclass(frozen=True)
class TelegramIdentity:
    telegram_id: int
    name: str
    username: str | None
    nonce: str | None


class TelegramOidcClient:
    def __init__(
        self,
        *,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._redirect_uri = redirect_uri
        self._transport = transport
        self._keys: dict[str, Any] = {}
        self._attempted_at: float | None = None
        self._last_failed = False
        self._refresh_lock = asyncio.Lock()

    @property
    def configured(self) -> bool:
        return bool(self._client_id and self._client_secret and self._redirect_uri)

    def authorization_url(self, *, state: str, nonce: str, code_challenge: str) -> str:
        if not self.configured:
            raise LoginError("telegram_not_configured")
        query = urlencode(
            {
                "client_id": self._client_id,
                "redirect_uri": self._redirect_uri,
                "response_type": "code",
                "scope": "openid profile",
                "state": state,
                "nonce": nonce,
                "code_challenge": code_challenge,
                "code_challenge_method": "S256",
            },
            quote_via=quote,
        )
        return f"{AUTHORIZATION_ENDPOINT}?{query}"

    async def exchange_code(self, code: str, verifier: str) -> TelegramIdentity:
        if not self.configured:
            raise LoginError("telegram_not_configured")
        async with httpx.AsyncClient(
            transport=self._transport, timeout=httpx.Timeout(HTTP_TIMEOUT_SECONDS)
        ) as http:
            id_token = await self._request_id_token(http, code, verifier)
            key = await self._signing_key(http, id_token)
        return self._verify(id_token, key)

    async def _request_id_token(self, http: httpx.AsyncClient, code: str, verifier: str) -> str:
        try:
            response = await http.post(
                TOKEN_ENDPOINT,
                auth=httpx.BasicAuth(self._client_id, self._client_secret),
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self._redirect_uri,
                    "code_verifier": verifier,
                },
                headers={"Accept": "application/json"},
            )
        except httpx.HTTPError:
            raise LoginError("provider_error") from None
        body = _json_object(response)
        if response.status_code == httpx.codes.BAD_REQUEST and body.get("error") == "invalid_grant":
            raise LoginError("invalid_token")
        id_token = body.get("id_token")
        if response.status_code != httpx.codes.OK or not isinstance(id_token, str) or not id_token:
            raise LoginError("provider_error")
        return id_token

    async def _signing_key(self, http: httpx.AsyncClient, id_token: str) -> Any:
        try:
            header = jwt.get_unverified_header(id_token)
        except jwt.PyJWTError:
            raise LoginError("invalid_token") from None
        kid = header.get("kid")
        # Checked before touching keys to rule out algorithm confusion.
        if header.get("alg") not in ALLOWED_ALGORITHMS or not isinstance(kid, str):
            raise LoginError("invalid_token")
        if self._should_refresh(kid):
            async with self._refresh_lock:
                if self._should_refresh(kid):
                    await self._refresh_keys_or_keep_cache(http)
        if kid in self._keys:
            return self._keys[kid]
        if self._last_failed:
            raise LoginError("provider_error")
        raise LoginError("invalid_token")

    def _should_refresh(self, kid: str) -> bool:
        if self._attempted_at is None:
            return True
        age = time.monotonic() - self._attempted_at
        return age >= JWKS_TTL_SECONDS or (kid not in self._keys and age >= JWKS_MIN_REFETCH_SECONDS)

    async def _refresh_keys_or_keep_cache(self, http: httpx.AsyncClient) -> None:
        try:
            await self._refresh_keys(http)
        except LoginError:
            self._last_failed = True
        else:
            self._last_failed = False
        finally:
            self._attempted_at = time.monotonic()

    async def _refresh_keys(self, http: httpx.AsyncClient) -> None:
        try:
            response = await http.get(JWKS_URI)
        except httpx.HTTPError:
            raise LoginError("provider_error") from None
        raw_keys = _json_object(response).get("keys")
        if response.status_code != httpx.codes.OK or not isinstance(raw_keys, list):
            raise LoginError("provider_error")
        keys: dict[str, Any] = {}
        for raw in raw_keys:
            if isinstance(raw, dict) and raw.get("kty") == "RSA" and isinstance(raw.get("kid"), str):
                try:
                    keys[raw["kid"]] = RSAAlgorithm.from_jwk(raw)
                except jwt.PyJWTError:
                    continue
        self._keys = keys

    def _verify(self, id_token: str, key: Any) -> TelegramIdentity:
        try:
            claims = jwt.decode(
                id_token,
                key,
                algorithms=ALLOWED_ALGORITHMS,
                audience=self._client_id,
                issuer=ISSUER,
                leeway=CLOCK_LEEWAY_SECONDS,
                options={"require": REQUIRED_CLAIMS},
            )
        except jwt.PyJWTError:
            raise LoginError("invalid_token") from None
        # `sub` is not guaranteed to be the Telegram user id; the `id` claim is.
        telegram_id = _telegram_id(claims.get("id"))
        if telegram_id is None:
            raise LoginError("invalid_token")
        return TelegramIdentity(
            telegram_id=telegram_id,
            name=_str_or_none(claims.get("name")) or "",
            username=_str_or_none(claims.get("preferred_username")),
            nonce=_str_or_none(claims.get("nonce")),
        )


def _telegram_id(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 19:
        value = int(value)
    if isinstance(value, int) and 0 < value <= MAX_TELEGRAM_ID:
        return value
    return None


def _json_object(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _str_or_none(value: object) -> str | None:
    return value if isinstance(value, str) and value else None
