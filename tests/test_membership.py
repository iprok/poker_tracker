"""Group membership for web actions, with Telegram's getChatMember faked."""

import json
import unittest

import httpx

from api.telegram_bot_api import MembershipChecker, TelegramBotApi

MEMBER, ADMIN, OUTSIDER, STRANGER, TRUSTED = 1, 2, 3, 4, 5
STATUSES = {MEMBER: "member", ADMIN: "administrator", STRANGER: "left"}


class MembershipTests(unittest.TestCase):
    def setUp(self):
        self.calls = []

        def handler(request: httpx.Request) -> httpx.Response:
            user_id = json.loads(request.content)["user_id"]
            self.calls.append(user_id)
            status = STATUSES.get(user_id)
            if status is None:
                return httpx.Response(400, json={"ok": False, "description": "user not found"})
            return httpx.Response(200, json={"ok": True, "result": {"status": status}})

        api = TelegramBotApi("123456:TEST_ONLY", transport=httpx.MockTransport(handler))
        self.checker = MembershipChecker(
            api,
            [-1001],
            trusted_user_ids=frozenset({TRUSTED}),
            outsider_user_ids=frozenset({OUTSIDER}),
        )

    def test_members_and_admins_may_act(self):
        self.assertTrue(self.checker.is_member(MEMBER))
        self.assertTrue(self.checker.is_member(ADMIN))
        self.assertFalse(self.checker.is_member(STRANGER))

    def test_dev_outsider_is_refused_without_asking_telegram(self):
        self.assertFalse(self.checker.is_member(OUTSIDER))
        self.assertTrue(self.checker.is_member(TRUSTED))
        self.assertEqual(self.calls, [])

    def test_answers_are_cached(self):
        self.checker.is_member(MEMBER)
        self.checker.is_member(MEMBER)
        self.assertEqual(self.calls, [MEMBER])


if __name__ == "__main__":
    unittest.main()
