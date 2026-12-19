"""Cash game over HTTP: start, buy-in, quit and end with the bot's rules, on a throwaway SQLite."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path


def setUpModule():
    global TestClient, FastAPI, sessionmaker, create_engine
    global build_auth, AuthSettings, TelegramOidcClient, DEV_USERS
    global build_game_router, CashGameService, GameRules, engine_module, PlayerAction, Game
    global install_error_handlers
    temporary = tempfile.TemporaryDirectory(prefix="poker-web-tests-")
    unittest.addModuleCleanup(temporary.cleanup)
    # Application modules read config.json on import; when this suite runs alone, give them a fake one.
    if "config" not in sys.modules:
        original = Path.cwd()
        unittest.addModuleCleanup(os.chdir, original)
        os.chdir(temporary.name)
        Path("config.json").write_text(
            json.dumps(
                {
                    "bot_token": "123456:TEST_ONLY",
                    "channel_id": -1001,
                    "channel_tournament_id": -1002,
                    "chip_value": 1,
                    "chip_count": 3000,
                    "currency": "EUR",
                    "timezone": "UTC",
                    "show_summary_on_buyin": False,
                    "show_summary_on_quit": False,
                }
            )
        )
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    import engine as engine_module
    from api.auth.router import DEV_USERS, build_auth
    from api.auth.settings import AuthSettings
    from api.auth.telegram_oidc import TelegramOidcClient
    from api.errors import install_error_handlers
    from api.routes.game_routes import build_game_router
    from domain.entity.game import Game
    from domain.entity.player_action import PlayerAction
    from domain.service.cash_game_service import CashGameService, GameRules

    global DB_PATH
    DB_PATH = Path(temporary.name) / "web-game.db"


class GameApiTests(unittest.TestCase):
    def setUp(self):
        db = create_engine(f"sqlite:///{DB_PATH}")
        self.addCleanup(db.dispose)
        engine_module.Base.metadata.drop_all(db)
        engine_module.Base.metadata.create_all(db)
        self.Session = sessionmaker(bind=db)
        self.members = {d.telegram_id for d in DEV_USERS.values()}
        self.admins = {DEV_USERS["dev1"].telegram_id}
        self.messages = []

        settings = AuthSettings(jwt_secret="s" * 64, cookie_secure=False, dev_login_enabled=True)
        auth = build_auth(settings, TelegramOidcClient(client_id="", client_secret="", redirect_uri=""))
        app = FastAPI()
        install_error_handlers(app)
        app.include_router(auth.router)
        app.include_router(
            build_game_router(
                CashGameService(self.Session, GameRules(3000, 1, "EUR")),
                auth.require_user,
                lambda user_id: user_id in self.members,
                notify=self.messages.append,
                silent_user_ids=frozenset({DEV_USERS["dev2"].telegram_id}),
                is_admin=lambda user_id: user_id in self.admins,
            )
        )
        self.app = app
        self.dev1 = self.client("dev1")
        self.dev2 = self.client("dev2")

    def client(self, user):
        client = TestClient(self.app)
        self.assertEqual(client.post("/api/auth/dev-login", json={"user": user}).status_code, 200)
        return client

    def actions(self, kind):
        with self.Session() as session:
            return session.query(PlayerAction).filter_by(action=kind).all()

    def test_requires_login(self):
        self.assertEqual(TestClient(self.app).get("/api/game").status_code, 401)

    def test_no_game_until_started(self):
        body = self.dev1.get("/api/game").json()
        self.assertIsNone(body["game"])
        self.assertEqual(body["rules"], {
                "chip_count": 3000,
                "chip_value": 1.0,
                "currency": "EUR",
                "quit_step": 1500,
                "max_buyins": 10,
                "max_quit_chips": 60000,
            },
        )
        self.assertTrue(body["me"]["can_act"])
        self.assertEqual(self.dev1.post("/api/game/buyin").json()["error"]["code"], "no_active_game")

    def test_only_one_active_game(self):
        self.assertEqual(self.dev1.post("/api/game/start").status_code, 200)
        res = self.dev2.post("/api/game/start")
        self.assertEqual((res.status_code, res.json()["error"]["code"]), (409, "game_already_started"))
        self.assertEqual(len(self.actions("start_game")), 1)

    def test_buyins_and_quits_settle_the_bank(self):
        self.dev1.post("/api/game/start")
        self.dev1.post("/api/game/buyin")
        self.dev1.post("/api/game/buyin")
        self.dev2.post("/api/game/buyin")

        body = self.dev2.post("/api/game/quit", json={"chips": 7500}).json()

        game = body["game"]
        self.assertEqual((game["bank_chips"], game["bank_amount"]), (1500, 0.5))
        players = {p["name"]: p for p in game["players"]}
        self.assertEqual(
            (players["Dev1"]["buyin_count"], players["Dev1"]["buyin_amount"], players["Dev1"]["in_game"]),
            (2, 2.0, True),
        )
        self.assertEqual(
            (players["Dev2"]["quit_chips"], players["Dev2"]["balance"], players["Dev2"]["in_game"]),
            (7500, 1.5, False),
        )

    def test_multi_buyin_records_standard_buyins(self):
        self.dev1.post("/api/game/start")
        body = self.dev1.post("/api/game/buyin", json={"count": 4}).json()
        me = body["game"]["players"][0]
        self.assertEqual((me["buyin_count"], me["buyin_chips"], me["buyin_amount"]), (4, 12000, 4.0))
        self.assertEqual(body["game"]["bank_chips"], 12000)
        rows = self.actions("buyin")
        self.assertEqual(len(rows), 4)
        self.assertTrue(all((r.chips, r.amount) == (3000, 1.0) for r in rows))

    def test_multi_buyin_lists_the_player_once(self):
        from domain.repository.player_action_repository import PlayerActionRepository

        self.dev1.post("/api/game/start")
        self.dev1.post("/api/game/buyin", json={"count": 5})
        with self.Session() as session:
            users = PlayerActionRepository(session).get_distinct_users()
        self.assertEqual([u.username for u in users], ["Dev1"])

    def test_multi_buyin_is_bounded(self):
        self.dev1.post("/api/game/start")
        for count in (0, 11):
            res = self.dev1.post("/api/game/buyin", json={"count": count})
            self.assertEqual(res.status_code, 422, count)
        res = self.dev1.post("/api/game/buyin", json={"count": 11})
        self.assertEqual(res.json()["error"]["code"], "buyin_count_out_of_range")
        self.assertEqual(self.actions("buyin"), [])
        self.assertEqual(self.dev1.post("/api/game/buyin", json={"count": 10}).status_code, 200)
        self.assertEqual(len(self.actions("buyin")), 10)

    def test_quit_rules_match_the_bot(self):
        self.dev1.post("/api/game/start")
        self.assertEqual(
            self.dev1.post("/api/game/quit", json={"chips": 0}).json()["error"]["code"], "no_buyin"
        )
        self.dev1.post("/api/game/buyin")
        cases = {1000: "chips_not_multiple", 4500: "chips_exceed_bank"}
        for chips, code in cases.items():
            res = self.dev1.post("/api/game/quit", json={"chips": chips})
            self.assertEqual((res.status_code, res.json()["error"]["code"]), (422, code))
        self.assertEqual(self.dev1.post("/api/game/quit", json={"chips": -1500}).status_code, 422)
        self.assertEqual(self.actions("quit"), [])
        self.assertEqual(self.dev1.post("/api/game/quit", json={"chips": 0}).status_code, 200)

    def test_quit_is_capped(self):
        self.dev1.post("/api/game/start")
        self.dev1.post("/api/game/buyin", json={"count": 10})
        self.dev2.post("/api/game/buyin", json={"count": 10})
        self.dev2.post("/api/game/buyin", json={"count": 1})
        res = self.dev1.post("/api/game/quit", json={"chips": 61500})
        self.assertEqual((res.status_code, res.json()["error"]["code"]), (422, "chips_exceed_max"))
        self.assertEqual(self.actions("quit"), [])
        self.assertEqual(self.dev1.post("/api/game/quit", json={"chips": 60000}).status_code, 200)
        # A stack over the cap leaves in several quits, no new buy-in needed
        body = self.dev1.post("/api/game/quit", json={"chips": 3000}).json()
        me = next(p for p in body["game"]["players"] if p["name"] == "Dev1")
        self.assertEqual((me["quit_count"], me["quit_chips"]), (2, 63000))

    def test_end_closes_the_game(self):
        self.dev1.post("/api/game/start")
        body = self.dev2.post("/api/game/end").json()
        self.assertIsNone(body["game"])
        with self.Session() as session:
            self.assertIsNotNone(session.query(Game).one().end_time)
        self.assertEqual(self.dev1.post("/api/game/end").json()["error"]["code"], "no_active_game")
        self.assertEqual(self.dev1.post("/api/game/start").status_code, 200)

    def test_non_members_can_watch_but_not_act(self):
        self.members.discard(DEV_USERS["dev2"].telegram_id)
        self.dev1.post("/api/game/start")
        self.assertFalse(self.dev2.get("/api/game").json()["me"]["can_act"])
        res = self.dev2.post("/api/game/buyin")
        self.assertEqual((res.status_code, res.json()["error"]["code"]), (403, "not_member"))
        self.assertEqual(self.actions("buyin"), [])

    def test_group_is_notified_except_for_silent_users(self):
        self.dev1.post("/api/game/start")
        self.dev1.post("/api/game/buyin")
        self.dev2.post("/api/game/buyin")
        self.assertEqual(len(self.messages), 2)
        self.assertIn("Закуп на 3000 фишек", self.messages[1])
        self.dev1.post("/api/game/buyin", json={"count": 3})
        self.assertIn("Закуп на 9000 фишек (3.00 EUR)", self.messages[2])
        self.assertIn("Всего закупов в игре: 4 на 4.00 EUR", self.messages[2])


    def test_ludoman_tops_up_the_bank_for_a_short_quit(self):
        self.dev1.post("/api/game/start")
        self.dev2.post("/api/game/buyin")
        # dev2 holds 4500 chips but only 3000 were bought in
        self.assertEqual(
            self.dev2.post("/api/game/quit", json={"chips": 4500}).json()["error"]["code"],
            "chips_exceed_bank",
        )

        body = self.dev1.post("/api/game/ludoman", json={"chips": 1500}).json()

        game = body["game"]
        self.assertEqual((game["bank_chips"], game["ludoman_chips"], game["ludoman_amount"]), (4500, 1500, 0.5))
        self.assertEqual([p["name"] for p in game["players"]], ["Dev2"])
        with self.Session() as session:
            row = session.query(PlayerAction).filter_by(user_id=999999999).one()
            self.assertEqual((row.username, row.action, row.chips, row.amount), ("Ludoman", "buyin", 1500, 0.5))
        self.assertIn("Ludoman докупил 1500 фишек", self.messages[-1])
        self.assertEqual(self.dev2.post("/api/game/quit", json={"chips": 4500}).status_code, 200)

    def test_ludoman_is_admin_only_and_follows_the_quit_step(self):
        self.dev1.post("/api/game/start")
        self.assertTrue(self.dev1.get("/api/game").json()["me"]["is_admin"])
        self.assertFalse(self.dev2.get("/api/game").json()["me"]["is_admin"])
        res = self.dev2.post("/api/game/ludoman", json={"chips": 1500})
        self.assertEqual((res.status_code, res.json()["error"]["code"]), (403, "not_admin"))
        res = self.dev1.post("/api/game/ludoman", json={"chips": 1000})
        self.assertEqual((res.status_code, res.json()["error"]["code"]), (422, "chips_not_multiple"))
        self.assertEqual(self.dev1.post("/api/game/ludoman", json={"chips": 0}).status_code, 422)
        self.assertEqual(self.actions("buyin"), [])

    def test_ludoman_needs_an_active_game(self):
        res = self.dev1.post("/api/game/ludoman", json={"chips": 1500})
        self.assertEqual((res.status_code, res.json()["error"]["code"]), (409, "no_active_game"))


if __name__ == "__main__":
    unittest.main()
