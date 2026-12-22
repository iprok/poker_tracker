from dataclasses import dataclass
from typing import Any


def _flag(raw: dict[str, Any], key: str, default: bool) -> bool:
    # bool("false") is True: a quoted value would silently turn on the admin dev login.
    value = raw.get(key, default)
    if not isinstance(value, bool):
        raise RuntimeError(f'config.json: "auth.{key}" must be true or false without quotes')
    return value


@dataclass(frozen=True)
class AuthSettings:
    jwt_secret: str
    telegram_client_id: str = ""
    telegram_client_secret: str = ""
    telegram_redirect_uri: str = ""
    jwt_ttl_days: int = 30
    cookie_secure: bool = True
    dev_login_enabled: bool = False

    @property
    def telegram_enabled(self) -> bool:
        return bool(
            self.telegram_client_id
            and self.telegram_client_secret
            and self.telegram_redirect_uri
        )

    @property
    def session_cookie_name(self) -> str:
        # The __Secure- prefix is rejected by browsers unless the cookie is Secure.
        return "__Secure-poker_session" if self.cookie_secure else "poker_session"

    @property
    def oauth_cookie_name(self) -> str:
        return "__Secure-poker_oauth" if self.cookie_secure else "poker_oauth"

    @classmethod
    def from_config(cls, raw: dict[str, Any]) -> "AuthSettings":
        secret = str(raw.get("jwt_secret", ""))
        if len(secret) < 32:
            raise RuntimeError(
                'config.json: "auth.jwt_secret" must be at least 32 characters '
                "(generate one with: openssl rand -hex 32)"
            )
        settings = cls(
            jwt_secret=secret,
            telegram_client_id=str(raw.get("telegram_client_id", "")),
            telegram_client_secret=str(raw.get("telegram_client_secret", "")),
            telegram_redirect_uri=str(raw.get("telegram_redirect_uri", "")),
            jwt_ttl_days=int(raw.get("jwt_ttl_days", 30)),
            cookie_secure=_flag(raw, "cookie_secure", True),
            dev_login_enabled=_flag(raw, "dev_login_enabled", False),
        )
        if settings.telegram_redirect_uri and not settings.telegram_redirect_uri.startswith("https://"):
            raise RuntimeError('config.json: "auth.telegram_redirect_uri" must be https://')
        if settings.jwt_secret == settings.telegram_client_secret:
            raise RuntimeError('config.json: "auth.jwt_secret" must differ from the Telegram client secret')
        return settings
