"""The signed-in player's tournament results over HTTP, on a throwaway SQLite."""

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path


def setUpModule():
    global TestClient, FastAPI, sessionmaker, create_engine, engine_module
    global build_auth, AuthSettings, TelegramOidcClient, DEV_USERS
    global build_my_stats_router, Player, Tournament, PlayerTournamentAction, DB_PATH
    temporary = tempfile.TemporaryDirectory(prefix="poker-my-stats-tests-")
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
    from api.routes.my_stats_routes import build_my_stats_router
    from domain.entity.player import Player
    from domain.entity.player_tournament_action import PlayerTournamentAction
    from domain.entity.tournament import Tournament

    DB_PATH = Path(temporary.name) / "my-stats.db"


class MyTournamentsTests(unittest.TestCase):
    def setUp(self):
        db = create_engine(f"sqlite:///{DB_PATH}")
        self.addCleanup(db.dispose)
        engine_module.Base.metadata.drop_all(db)
        engine_module.Base.metadata.create_all(db)
        self.Session = sessionmaker(bind=db)

        settings = AuthSettings(jwt_secret="s" * 64, cookie_secure=False, dev_login_enabled=True)
        auth = build_auth(settings, TelegramOidcClient(client_id="", client_secret="", redirect_uri=""))
        app = FastAPI()
        app.include_router(auth.router)
        app.include_router(build_my_stats_router(self.Session, auth.require_user))
        self.app = app

        with self.Session() as session:
            me = Player(telegram_id=DEV_USERS["dev1"].telegram_id, name="Dev1")
            other = Player(telegram_id=DEV_USERS["dev2"].telegram_id, name="Dev2")
            third = Player(telegram_id=42, name="Third")
            session.add_all([me, other, third])
            session.flush()
            start = datetime(2026, 3, 1, 19, tzinfo=timezone.utc)

            def tournament(day, ranks, ended=True):
                t = Tournament(
                    start_time=start + timedelta(days=day),
                    end_time=start + timedelta(days=day, hours=3) if ended else None,
                    is_shuffled=True,
                )
                session.add(t)
                session.flush()
                for player, rank in ranks:
                    session.add(
                        PlayerTournamentAction(
                            tournament_id=t.id,
                            player_id=player.id,
                            rank=rank,
                            duration_seconds=rank and 3600 * (4 - rank),
                        )
                    )
                return t.id

            self.won = tournament(0, [(me, 1), (other, 2), (third, 3)])
            self.lost = tournament(7, [(me, 2), (other, 1)])
            tournament(14, [(other, 2), (third, 1)])
            tournament(21, [(me, None), (other, None)], ended=False)
            session.commit()

    def client(self, user):
        client = TestClient(self.app)
        self.assertEqual(client.post("/api/auth/dev-login", json={"user": user}).status_code, 200)
        return client

    def test_requires_login(self):
        self.assertEqual(TestClient(self.app).get("/api/stats/me/tournaments").status_code, 401)

    def test_only_my_finished_tournaments_newest_first(self):
        body = self.client("dev1").get("/api/stats/me/tournaments").json()
        rows = body["tournaments"]
        self.assertEqual([r["tournament_id"] for r in rows], [self.lost, self.won])
        self.assertEqual(
            [(r["rank"], r["total_players"], r["duration_seconds"]) for r in rows],
            [(2, 2, 7200), (1, 3, 10800)],
        )

    def test_player_without_tournaments_gets_empty_list(self):
        with self.Session() as session:
            session.query(PlayerTournamentAction).delete()
            session.commit()
        self.assertEqual(self.client("dev2").get("/api/stats/me/tournaments").json(), {"tournaments": []})


if __name__ == "__main__":
    unittest.main()
