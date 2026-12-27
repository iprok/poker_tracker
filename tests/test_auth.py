"""Web login: dev login, session cookie and the Telegram OIDC flow against a fake provider."""

import json
import time
import unittest
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jwt.algorithms import RSAAlgorithm

# Deliberately no config/engine imports: test_cash_game needs them unimported.
from api.auth.router import build_auth, sanitize_redirect
from api.auth.settings import AuthSettings
from api.auth.telegram_oidc import ISSUER, JWKS_URI, TOKEN_ENDPOINT, TelegramOidcClient
from api.web_paths import WebPaths

SECRET = "x" * 64
CLIENT_ID = "123456"
TELEGRAM_USER_ID = 424242


class FakeTelegram:
    def __init__(self) -> None:
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.nonce: str | None = None
        self.token_status = 200

    def id_token(self) -> str:
        now = int(time.time())
        claims = {
            "iss": ISSUER,
            "aud": CLIENT_ID,
            "sub": "opaque-subject",
            "id": TELEGRAM_USER_ID,
            "name": "Alice",
            "preferred_username": "alice",
            "iat": now,
            "exp": now + 300,
        }
        if self.nonce is not None:
            claims["nonce"] = self.nonce
        return jwt.encode(claims, self.key, algorithm="RS256", headers={"kid": "k1"})

    def handler(self, request: httpx.Request) -> httpx.Response:
        if str(request.url) == TOKEN_ENDPOINT:
            if self.token_status != 200:
                return httpx.Response(self.token_status, json={"error": "invalid_grant"})
            return httpx.Response(200, json={"id_token": self.id_token()})
        if str(request.url) == JWKS_URI:
            jwk = json.loads(RSAAlgorithm.to_jwk(self.key.public_key()))
            jwk.update(kid="k1", alg="RS256", use="sig")
            return httpx.Response(200, json={"keys": [jwk]})
        return httpx.Response(404)


def make_client(
    *,
    dev: bool = True,
    telegram: bool = True,
    fake: FakeTelegram | None = None,
    paths: WebPaths = WebPaths(),
) -> TestClient:
    settings = AuthSettings(
        jwt_secret=SECRET,
        telegram_client_id=CLIENT_ID if telegram else "",
        telegram_client_secret="client-secret" if telegram else "",
        telegram_redirect_uri=f"https://poker.example{paths.callback}" if telegram else "",
        cookie_secure=False,
        dev_login_enabled=dev,
    )
    fake = fake or FakeTelegram()
    oidc = TelegramOidcClient(
        client_id=settings.telegram_client_id,
        client_secret=settings.telegram_client_secret,
        redirect_uri=settings.telegram_redirect_uri,
        transport=httpx.MockTransport(fake.handler),
    )
    auth = build_auth(settings, oidc, paths=paths)
    app = FastAPI()
    app.include_router(auth.router, prefix=paths.prefix)

    @app.get(f"{paths.api}/users", dependencies=[auth.require_user])
    def users():
        return {"users": []}

    return TestClient(app, follow_redirects=False)


class DevLoginTests(unittest.TestCase):
    def test_api_requires_session(self):
        client = make_client()
        self.assertEqual(client.get("/api/users").status_code, 401)
        self.assertEqual(client.get("/api/auth/me").status_code, 401)

    def test_dev1_and_dev2_log_in_as_distinct_users(self):
        client = make_client()
        res = client.post("/api/auth/dev-login", json={"user": "dev1"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(client.get("/api/auth/me").json()["name"], "Dev1")
        self.assertEqual(client.get("/api/users").status_code, 200)

        client.post("/api/auth/dev-login", json={"user": "dev2"})
        me = client.get("/api/auth/me").json()
        self.assertEqual((me["name"], me["telegram_id"]), ("Dev2", 9_000_000_000_002))

    def test_unknown_dev_user_is_rejected(self):
        res = make_client().post("/api/auth/dev-login", json={"user": "admin"})
        self.assertEqual(res.status_code, 422)

    def test_dev_login_absent_when_disabled(self):
        client = make_client(dev=False)
        self.assertEqual(client.post("/api/auth/dev-login", json={"user": "dev1"}).status_code, 404)
        config = client.get("/api/auth/config").json()
        self.assertEqual((config["dev_login_enabled"], config["dev_users"]), (False, []))

    def test_logout_ends_session(self):
        client = make_client()
        client.post("/api/auth/dev-login", json={"user": "dev1"})
        self.assertEqual(client.post("/api/auth/logout").status_code, 204)
        self.assertEqual(client.get("/api/users").status_code, 401)

    def test_session_signed_with_other_secret_is_rejected(self):
        client = make_client()
        forged = jwt.encode(
            {"sub": "1", "aud": "poker-session", "exp": int(time.time()) + 60},
            "y" * 64,
            algorithm="HS256",
        )
        client.cookies.set("poker_session", forged)
        self.assertEqual(client.get("/api/users").status_code, 401)


class TelegramLoginTests(unittest.TestCase):
    def start(self, client: TestClient, fake: FakeTelegram, redirect: str = "/app/tournaments.html"):
        res = client.get("/api/auth/telegram/start", params={"redirect": redirect})
        self.assertEqual(res.status_code, 302)
        location = urlsplit(res.headers["location"])
        self.assertEqual(f"{location.scheme}://{location.netloc}{location.path}", f"{ISSUER}/auth")
        query = {k: v[0] for k, v in parse_qs(location.query).items()}
        self.assertEqual(query["code_challenge_method"], "S256")
        fake.nonce = query["nonce"]
        return query["state"]

    def test_full_login_sets_session_and_returns_to_page(self):
        fake = FakeTelegram()
        client = make_client(fake=fake)
        state = self.start(client, fake)

        res = client.get("/api/auth/telegram/callback", params={"code": "c", "state": state})

        self.assertEqual((res.status_code, res.headers["location"]), (302, "/app/tournaments.html"))
        me = client.get("/api/auth/me").json()
        self.assertEqual(me, {"telegram_id": TELEGRAM_USER_ID, "name": "Alice", "username": "alice"})

    def test_prefixed_telegram_login_and_logout(self):
        client = make_client(paths=WebPaths.from_config("/poker/"))
        page = "/poker/tournaments/7?tab=players"
        callback = "/poker/api/auth/telegram/callback"
        start = client.get("/poker/api/auth/telegram/start", params={"redirect": page})
        query = parse_qs(urlsplit(start.headers["location"]).query)
        self.assertEqual(query["redirect_uri"], [f"https://poker.example{callback}"])
        self.assertEqual([cookie.path for cookie in client.cookies.jar], [callback])

        res = client.get(callback, params={"code": "c", "state": query["state"][0]})
        self.assertEqual(res.headers["location"], page)
        self.assertEqual([cookie.path for cookie in client.cookies.jar], ["/poker/api"])
        self.assertEqual(client.get("/poker/api/users").status_code, 200)
        self.assertEqual(client.post("/poker/api/auth/logout").status_code, 204)
        self.assertEqual(client.get("/poker/api/users").status_code, 401)
        self.assertEqual(client.get(callback).headers["location"], "/poker/login?error=state_mismatch")

    def test_prefixed_return_path_stays_in_the_app(self):
        paths = WebPaths.from_config("/poker")
        for path in ("/app/", "/poker2/", "/poker/../", "/poker/%2E%2e/other", "/poker/api/auth/me"):
            self.assertEqual(sanitize_redirect(path, paths), "/poker/", path)

    def test_state_mismatch_is_refused(self):
        fake = FakeTelegram()
        client = make_client(fake=fake)
        self.start(client, fake)
        res = client.get("/api/auth/telegram/callback", params={"code": "c", "state": "forged"})
        self.assertEqual(res.headers["location"], "/app/login?error=state_mismatch")
        self.assertEqual(client.get("/api/auth/me").status_code, 401)

    def test_callback_without_start_cookie_is_refused(self):
        res = make_client().get("/api/auth/telegram/callback", params={"code": "c", "state": "s"})
        self.assertEqual(res.headers["location"], "/app/login?error=state_mismatch")

    def test_nonce_mismatch_is_refused(self):
        fake = FakeTelegram()
        client = make_client(fake=fake)
        state = self.start(client, fake)
        fake.nonce = "other"
        res = client.get("/api/auth/telegram/callback", params={"code": "c", "state": state})
        self.assertEqual(res.headers["location"], "/app/login?error=invalid_token")

    def test_reused_code_is_refused(self):
        fake = FakeTelegram()
        client = make_client(fake=fake)
        state = self.start(client, fake)
        fake.token_status = 400
        res = client.get("/api/auth/telegram/callback", params={"code": "c", "state": state})
        self.assertEqual(res.headers["location"], "/app/login?error=invalid_token")

    def test_user_denial_is_reported(self):
        fake = FakeTelegram()
        client = make_client(fake=fake)
        state = self.start(client, fake)
        res = client.get("/api/auth/telegram/callback", params={"error": "access_denied", "state": state})
        self.assertEqual(res.headers["location"], "/app/login?error=denied")

    def test_start_without_credentials_returns_to_login(self):
        res = make_client(telegram=False).get("/api/auth/telegram/start")
        self.assertEqual(res.headers["location"], "/app/login?error=telegram_not_configured")


class RedirectAndSettingsTests(unittest.TestCase):
    def test_only_app_paths_are_kept(self):
        self.assertEqual(sanitize_redirect("/app/tournament.html?id=3"), "/app/tournament.html?id=3")
        for unsafe in (None, "", "https://evil.example/", "//evil.example", "/app//evil", "/docs", "/app/\\x", "/app/\n"):
            self.assertEqual(sanitize_redirect(unsafe), "/app/", unsafe)

    def test_short_jwt_secret_is_rejected(self):
        with self.assertRaises(RuntimeError):
            AuthSettings.from_config({"jwt_secret": "short"})

    def test_quoted_flags_are_rejected(self):
        for key in ("dev_login_enabled", "cookie_secure"):
            for value in ("false", "true", 0, 1, None):
                with self.assertRaises(RuntimeError, msg=f"{key}={value!r}"):
                    AuthSettings.from_config({"jwt_secret": SECRET, key: value})

    def test_flags_take_json_booleans(self):
        settings = AuthSettings.from_config({"jwt_secret": SECRET, "dev_login_enabled": True, "cookie_secure": False})
        self.assertEqual((settings.dev_login_enabled, settings.cookie_secure), (True, False))
        self.assertFalse(AuthSettings.from_config({"jwt_secret": SECRET}).dev_login_enabled)

    def test_plain_http_redirect_uri_is_rejected(self):
        with self.assertRaises(RuntimeError):
            AuthSettings.from_config({"jwt_secret": SECRET, "telegram_redirect_uri": "http://x/cb"})


if __name__ == "__main__":
    unittest.main()
