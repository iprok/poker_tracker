"""Minimal Telegram Bot API calls the web app needs: group membership and channel posts."""

import logging
import threading
import time

import httpx

logger = logging.getLogger("poker.telegram")

API_BASE = "https://api.telegram.org"
HTTP_TIMEOUT_SECONDS = 5.0
MEMBER_STATUSES = {"member", "administrator", "creator"}
MEMBERSHIP_TTL_SECONDS = 600.0
# Short, so a Telegram outage or a just-joined player is not locked out for long.
NON_MEMBER_TTL_SECONDS = 60.0


class TelegramBotApi:
    def __init__(self, bot_token: str, transport: httpx.BaseTransport | None = None) -> None:
        self._base = f"{API_BASE}/bot{bot_token}"
        self._transport = transport

    def _call(self, method: str, payload: dict) -> dict | None:
        try:
            with httpx.Client(transport=self._transport, timeout=HTTP_TIMEOUT_SECONDS) as http:
                response = http.post(f"{self._base}/{method}", json=payload)
            body = response.json()
        except (httpx.HTTPError, ValueError):
            # Never log the URL: it contains the bot token.
            logger.warning("telegram.call_failed method=%s", method)
            return None
        if not isinstance(body, dict) or not body.get("ok"):
            return None
        result = body.get("result")
        return result if isinstance(result, dict) else {}

    def chat_member_status(self, chat_id: int, user_id: int) -> str | None:
        result = self._call("getChatMember", {"chat_id": chat_id, "user_id": user_id})
        status = result.get("status") if result else None
        return status if isinstance(status, str) else None

    def send_message(self, chat_id: int, text: str) -> None:
        self._call("sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "HTML"})


class MembershipChecker:
    """Same rule as the bot: a member of the cash-game or the tournament group may act."""

    def __init__(
        self,
        api: TelegramBotApi,
        chat_ids: list[int],
        trusted_user_ids: frozenset[int] = frozenset(),
        outsider_user_ids: frozenset[int] = frozenset(),
    ) -> None:
        self._api = api
        self._chat_ids = list(dict.fromkeys(chat_ids))
        self._trusted = trusted_user_ids
        self._outsiders = outsider_user_ids
        self._cache: dict[int, tuple[bool, float]] = {}
        self._lock = threading.Lock()

    def is_member(self, user_id: int) -> bool:
        if user_id in self._trusted:
            return True
        if user_id in self._outsiders:
            return False
        now = time.monotonic()
        with self._lock:
            cached = self._cache.get(user_id)
            if cached and now < cached[1]:
                return cached[0]
        allowed = any(
            self._api.chat_member_status(chat_id, user_id) in MEMBER_STATUSES
            for chat_id in self._chat_ids
        )
        with self._lock:
            ttl = MEMBERSHIP_TTL_SECONDS if allowed else NON_MEMBER_TTL_SECONDS
            self._cache[user_id] = (allowed, now + ttl)
        return allowed
