"""Tournament control over HTTP: registration, seating, bust-outs and the end, on a throwaway SQLite."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


def setUpModule():
    global TestClient, FastAPI, sessionmaker, create_engine, engine_module
    global build_auth, AuthSettings, TelegramOidcClient, DEV_USERS, install_error_handlers
    global build_tournament_control_router, Tournament, DB_PATH
    temporary = tempfile.TemporaryDirectory(prefix="poker-tournament-tests-")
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
    from api.routes.tournament_control_routes import build_tournament_control_router
    from domain.entity.tournament import Tournament

    DB_PATH = Path(temporary.name) / "web-tournament.db"


class TournamentApiTests(unittest.TestCase):
    def setUp(self):
        db = create_engine(f"sqlite:///{DB_PATH}")
        self.addCleanup(db.dispose)
        engine_module.Base.metadata.drop_all(db)
        engine_module.Base.metadata.create_all(db)
        self.Session = sessionmaker(bind=db)
        self.dev1_id = DEV_USERS["dev1"].telegram_id
        self.dev2_id = DEV_USERS["dev2"].telegram_id
        self.members = {self.dev1_id, self.dev2_id}
        self.admins = {self.dev1_id}
        self.messages = []

        settings = AuthSettings(jwt_secret="s" * 64, cookie_secure=False, dev_login_enabled=True)
        auth = build_auth(settings, TelegramOidcClient(client_id="", client_secret="", redirect_uri=""))
        app = FastAPI()
        install_error_handlers(app)
        app.include_router(auth.router)
        app.include_router(
            build_tournament_control_router(
                self.Session,
                auth.require_user,
                lambda user_id: user_id in self.members,
                lambda user_id: user_id in self.admins,
                notify=self.messages.append,
                silent_user_ids=frozenset({self.dev2_id}),
            )
        )
        self.app = app
        self.admin = self.client("dev1")
        self.player = self.client("dev2")

    def client(self, user):
        client = TestClient(self.app)
        self.assertEqual(client.post("/api/auth/dev-login", json={"user": user}).status_code, 200)
        return client

    def act(self, client, path):
        """Posts an action for the tournament and stage the client sees, as the app's confirmation does."""
        if path == "start":
            return client.post("/api/tournament/start")
        current = client.get("/api/tournament").json()["tournament"]
        return client.post(f"/api/tournament/{path}", json={
            "tournament_id": current["id"] if current else 0,
            "stage": "running" if current and current["status"] == "Active" else "registration",
        })

    def error(self, res):
        return res.status_code, res.json()["error"]["code"]

    def participants(self, body):
        return {p["telegram_id"]: p for p in body["tournament"]["participants"]}

    def test_requires_login(self):
        self.assertEqual(TestClient(self.app).get("/api/tournament").status_code, 401)

    def test_nothing_active_until_registration_opens(self):
        body = self.player.get("/api/tournament").json()
        self.assertIsNone(body["tournament"])
        self.assertEqual(body["me"], {"user_id": self.dev2_id, "can_act": True, "is_admin": False})
        self.assertEqual(self.error(self.act(self.player, "join")), (409, "tournament_changed"))

    def test_only_admins_manage(self):
        for path in ("start", "shuffle", "end", f"kick/{self.dev1_id}"):
            self.assertEqual(
                self.error(self.act(self.player, path)), (403, "not_admin"), path
            )
        with self.Session() as session:
            self.assertEqual(session.query(Tournament).count(), 0)

    def test_non_members_cannot_join(self):
        self.admin.post("/api/tournament/start")
        self.members.discard(self.dev2_id)
        self.assertFalse(self.player.get("/api/tournament").json()["me"]["can_act"])
        self.assertEqual(self.error(self.act(self.player, "join")), (403, "not_member"))

    def test_registration_and_cancel_before_start(self):
        self.admin.post("/api/tournament/start")
        self.assertEqual(self.act(self.player, "join").status_code, 200)
        self.assertEqual(self.error(self.act(self.player, "join")), (409, "tournament_rule"))

        body = self.act(self.player, "leave").json()
        self.assertEqual(body["tournament"]["participants"], [])
        self.assertEqual(body["tournament"]["status"], "Pending")

    def test_full_tournament(self):
        self.assertEqual(self.admin.post("/api/tournament/start").status_code, 200)
        self.act(self.admin, "join")
        self.act(self.player, "join")

        body = self.act(self.admin, "shuffle").json()
        self.assertEqual(body["tournament"]["status"], "Active")
        seats = {(p["table_number"], p["position_number"]) for p in self.participants(body).values()}
        self.assertEqual(seats, {(1, 1), (1, 2)})
        self.assertEqual(self.error(self.act(self.player, "join")), (409, "tournament_rule"))

        res = self.act(self.admin, "end")
        self.assertEqual(self.error(res), (409, "tournament_rule"))
        self.assertIn("в игре ещё 2", res.json()["error"]["message"])

        self.act(self.player, "leave")
        body = self.act(self.admin, f"kick/{self.dev1_id}").json()
        ranks = {tid: p["rank"] for tid, p in self.participants(body).items()}
        self.assertEqual(ranks, {self.dev2_id: 2, self.dev1_id: 1})

        body = self.act(self.admin, "end").json()
        self.assertIsNone(body["tournament"])
        with self.Session() as session:
            self.assertIsNotNone(session.query(Tournament).one().end_time)

    def test_end_refuses_with_registered_players(self):
        self.admin.post("/api/tournament/start")
        self.act(self.player, "join")
        res = self.act(self.admin, "end")
        self.assertIn("зарегистрировано 1", res.json()["error"]["message"])
        self.act(self.admin, f"kick/{self.dev2_id}")
        self.assertIsNone(self.act(self.admin, "end").json()["tournament"])

    def test_only_one_open_tournament(self):
        self.admin.post("/api/tournament/start")
        self.assertEqual(self.error(self.admin.post("/api/tournament/start")), (409, "tournament_rule"))

    def test_stale_confirmation_does_not_act_at_another_stage(self):
        self.admin.post("/api/tournament/start")
        self.act(self.admin, "join")
        self.act(self.player, "join")
        seen = self.player.get("/api/tournament").json()["tournament"]
        # The player opens "cancel registration", the admin seats everyone meanwhile.
        self.act(self.admin, "shuffle")

        res = self.player.post(
            "/api/tournament/leave", json={"tournament_id": seen["id"], "stage": "registration"}
        )
        self.assertEqual(self.error(res), (409, "tournament_changed"))
        ranks = {p["rank"] for p in self.participants(self.player.get("/api/tournament").json()).values()}
        self.assertEqual(ranks, {None})

    def test_seating_cannot_slip_into_a_leave(self):
        """Another connection tries to write right after the player is saved inside `/leave`."""
        from sqlalchemy import create_engine, text
        from sqlalchemy.exc import OperationalError

        from domain.repository.player_repository import PlayerRepository

        self.admin.post("/api/tournament/start")
        self.act(self.admin, "join")
        self.act(self.player, "join")
        other = create_engine(f"sqlite:///{DB_PATH}", connect_args={"timeout": 0})
        self.addCleanup(other.dispose)
        original = PlayerRepository.get_or_create
        blocked = []

        def get_or_create(repository, data):
            player = original(repository, data)
            try:
                with other.begin() as connection:
                    connection.execute(
                        text("UPDATE tournaments SET is_shuffled = 1, start_time = created_at")
                    )
                blocked.append(False)
            except OperationalError:
                blocked.append(True)
            return player

        with patch.object(PlayerRepository, "get_or_create", get_or_create):
            res = self.act(self.player, "leave")

        self.assertEqual(blocked, [True])
        self.assertEqual(res.status_code, 200)
        self.assertEqual(list(self.participants(res.json())), [self.dev1_id])
        self.assertEqual(res.json()["tournament"]["status"], "Pending")

    def test_stale_confirmation_does_not_act_on_the_next_tournament(self):
        self.admin.post("/api/tournament/start")
        first = self.admin.get("/api/tournament").json()["tournament"]["id"]
        self.act(self.admin, "end")
        self.admin.post("/api/tournament/start")
        res = self.admin.post("/api/tournament/end", json={"tournament_id": first, "stage": "registration"})
        self.assertEqual(self.error(res), (409, "tournament_changed"))
        self.assertIsNotNone(self.admin.get("/api/tournament").json()["tournament"])
        self.assertEqual(self.admin.post("/api/tournament/end").status_code, 422)

    def test_channel_is_notified_except_for_silent_users(self):
        self.admin.post("/api/tournament/start")
        self.act(self.admin, "join")
        self.act(self.player, "join")
        self.act(self.admin, "shuffle")
        self.assertEqual(len(self.messages), 3)
        self.assertIn("Регистрация на 🏆 <b>Турнир #1</b> открыта", self.messages[0])
        self.assertIn("Стол №1", self.messages[2])


if __name__ == "__main__":
    unittest.main()
