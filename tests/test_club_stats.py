"""Club analytics: bank balance, ratings, evenings across midnight, records and activity."""

import unittest
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from domain.service.club_stats_service import ActionRow, build_club_stats, longest_runs

TZ = ZoneInfo("Europe/Sofia")
LUDOMAN = 999


def utc(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=None)


def buyin(game, user, when, name=None, amount=1.0):
    return ActionRow(game, user, name or f"P{user}", "buyin", 3000, amount, utc(when))


def quit_(game, user, when, amount, name=None):
    return ActionRow(game, user, name or f"P{user}", "quit", int(amount * 3000), amount, utc(when))


class ClubStatsTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            # Tuesday 2026-11-10, 19:00 Sofia; game 1 runs past midnight local time
            buyin(1, 1, "2026-11-10T17:00:00"),
            buyin(1, 1, "2026-11-10T17:05:00"),
            buyin(1, 2, "2026-11-10T17:10:00"),
            buyin(1, LUDOMAN, "2026-11-10T20:00:00", name="Ludoman", amount=0.5),
            quit_(1, 2, "2026-11-10T22:30:00", 3.0),  # 00:30 local, still Tuesday's evening
            quit_(1, 1, "2026-11-10T22:31:00", 0.0),
            # Friday 2026-11-13: two games the same evening
            buyin(2, 1, "2026-11-13T17:00:00"),
            ActionRow(2, 1, "P1", "end_game", None, None, utc("2026-11-13T18:00:00")),
            buyin(3, 1, "2026-11-13T19:00:00"),
            buyin(3, 2, "2026-11-13T19:00:00"),
            quit_(3, 1, "2026-11-13T21:00:00", 2.5),
        ]

    def stats(self, **kwargs):
        return build_club_stats(self.rows, TZ, LUDOMAN, **kwargs)

    def test_bank_balances_with_ludoman_outside_ratings(self):
        overview = self.stats()["overview"]
        self.assertEqual(overview["buyin_sum"], 6.0)
        self.assertEqual(overview["quit_sum"], 5.5)
        self.assertEqual(overview["ludoman_sum"], 0.5)
        self.assertEqual(overview["bank_left"], 1.0)
        self.assertEqual(overview["players_pl"], -0.5)
        self.assertEqual(overview["players"], 2)
        self.assertEqual((overview["games"], overview["evenings"]), (3, 2))
        self.assertNotIn(LUDOMAN, [p["user_id"] for p in self.stats()["players"]])

    def test_rating_per_player(self):
        players = {p["user_id"]: p for p in self.stats()["players"]}
        self.assertEqual(
            {k: players[2][k] for k in ("games", "buyin_sum", "quit_sum", "pl", "roi", "win_rate")},
            {"games": 2, "buyin_sum": 2.0, "quit_sum": 3.0, "pl": 1.0, "roi": 50.0, "win_rate": 50.0},
        )
        self.assertEqual(players[1]["pl"], -1.5)
        self.assertEqual([p["user_id"] for p in self.stats()["players"]], [2, 1])

    def test_evenings_cross_midnight_and_merge_restarted_games(self):
        records = self.stats()["records"]
        self.assertEqual(
            records["top_win_evenings"][0],
            {"user_id": 2, "name": "P2", "date": "2026-11-10", "pl": 2.0},
        )
        self.assertEqual(records["top_loss_evenings"][0]["date"], "2026-11-10")
        self.assertEqual(records["biggest_bank"], {"date": "2026-11-10", "amount": 3.5, "players": 2})
        self.assertEqual(records["biggest_quit"]["amount"], 3.0)
        self.assertEqual(self.stats()["activity"]["weekdays"], [0, 1, 0, 0, 1, 0, 0])

    def test_activity_uses_local_time(self):
        activity = self.stats()["activity"]
        self.assertEqual(activity["hours"][19], 4)
        self.assertEqual(activity["months"], [{"month": "2026-11", "buyin_sum": 6.5, "evenings": 2}])

    def test_period_and_hidden_players(self):
        stats = self.stats(date_from=date(2026, 11, 12))
        self.assertEqual(stats["overview"]["evenings"], 1)
        self.assertEqual(stats["period"], {"from": "2026-11-13", "to": "2026-11-13"})
        hidden = self.stats(hidden_ids=frozenset({2}))
        self.assertEqual([p["user_id"] for p in hidden["players"]], [1])
        self.assertEqual(hidden["overview"]["buyin_sum"], 6.0)

    def test_period_keeps_games_past_midnight_whole(self):
        tuesday = self.stats(date_from=date(2026, 11, 10), date_to=date(2026, 11, 10))["overview"]
        self.assertEqual((tuesday["games"], tuesday["quit_count"]), (1, 2))
        self.assertEqual((tuesday["buyin_sum"], tuesday["quit_sum"], tuesday["bank_left"]), (3.0, 3.0, 0.5))
        wednesday = self.stats(date_from=date(2026, 11, 11), date_to=date(2026, 11, 11))["overview"]
        self.assertEqual((wednesday["games"], wednesday["operations"], wednesday["bank_left"]), (0, 0, 0.0))

    def test_empty_history(self):
        empty = build_club_stats([], TZ, LUDOMAN)
        self.assertEqual(empty["overview"]["evenings"], 0)
        self.assertIsNone(empty["records"]["biggest_bank"])

    def test_streaks_break_on_even_evenings(self):
        self.assertEqual(longest_runs([1, 2, 0, 3, -1, -2, -3]), (2, 3))


if __name__ == "__main__":
    unittest.main()
