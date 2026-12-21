"""Club-wide cash-game analytics: overview, player ratings, records and activity over a period."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BUYIN = "buyin"
QUIT = "quit"
TOP = 10
# Games run into the night: a buy-in at 01:30 belongs to the previous evening.
EVENING_CUTOFF = timedelta(hours=6)


@dataclass(frozen=True)
class ActionRow:
    game_id: int
    user_id: int
    username: str | None
    action: str
    chips: int | None
    amount: float | None
    timestamp: datetime


@dataclass
class PlayerTotals:
    user_id: int
    name: str
    buyin_count: int = 0
    quit_count: int = 0
    buyin_sum: float = 0.0
    quit_sum: float = 0.0
    game_results: dict[int, float] = field(default_factory=dict)
    evening_results: dict[date, float] = field(default_factory=dict)


def money(value: float) -> float:
    return round(value + 0.0, 2) or 0.0


def as_utc(moment: datetime) -> datetime:
    # SQLite returns the stored UTC timestamps without tzinfo
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment


def longest_runs(results: list[float]) -> tuple[int, int]:
    """Longest streaks of evenings in plus and in minus; an even evening breaks both."""
    best_win = best_loss = win = loss = 0
    for value in results:
        win = win + 1 if value > 0 else 0
        loss = loss + 1 if value < 0 else 0
        best_win, best_loss = max(best_win, win), max(best_loss, loss)
    return best_win, best_loss


def build_club_stats(
    rows: Iterable[ActionRow],
    tz: ZoneInfo,
    ludoman_id: int,
    hidden_ids: frozenset[int] = frozenset(),
    date_from: date | None = None,
    date_to: date | None = None,
) -> dict[str, object]:
    """Aggregates buy-ins and quits; Ludoman feeds the bank but never appears among players."""
    players: dict[int, PlayerTotals] = {}
    game_evening: dict[int, date] = {}
    evening_bank: dict[date, float] = defaultdict(float)
    evening_players: dict[date, set[int]] = defaultdict(set)
    months: dict[str, dict[str, float]] = defaultdict(lambda: {"buyin_sum": 0.0, "evenings": 0})
    hours = [0] * 24
    ludoman_sum = 0.0
    ludoman_count = 0
    biggest_quit: dict[str, object] | None = None
    biggest_quit_amount = 0.0
    first: datetime | None = None
    last: datetime | None = None

    money_rows = sorted(
        (r for r in rows if r.action in (BUYIN, QUIT)), key=lambda r: as_utc(r.timestamp)
    )
    # A game belongs to the evening of its first operation, and the period keeps or drops whole
    # games: cutting at midnight would leave buy-ins without their quits.
    for row in money_rows:
        if row.game_id not in game_evening:
            local = as_utc(row.timestamp).astimezone(tz)
            game_evening[row.game_id] = (local - EVENING_CUTOFF).date()
    game_evening = {
        game: evening
        for game, evening in game_evening.items()
        if not (date_from and evening < date_from) and not (date_to and evening > date_to)
    }

    for row in money_rows:
        if row.game_id not in game_evening:
            continue
        local = as_utc(row.timestamp).astimezone(tz)
        amount = row.amount or 0.0
        first = first or local
        last = local
        evening = game_evening[row.game_id]

        if row.action == BUYIN:
            evening_bank[evening] += amount
            months[f"{local:%Y-%m}"]["buyin_sum"] += amount
            hours[local.hour] += 1

        if row.user_id == ludoman_id:
            if row.action == BUYIN:
                ludoman_sum += amount
                ludoman_count += 1
            continue

        totals = players.get(row.user_id)
        if totals is None:
            totals = players[row.user_id] = PlayerTotals(row.user_id, row.username or str(row.user_id))
        elif row.username:
            totals.name = row.username
        sign = -1.0 if row.action == BUYIN else 1.0
        totals.game_results[row.game_id] = totals.game_results.get(row.game_id, 0.0) + sign * amount
        totals.evening_results[evening] = totals.evening_results.get(evening, 0.0) + sign * amount
        if row.action == BUYIN:
            totals.buyin_count += 1
            totals.buyin_sum += amount
            evening_players[evening].add(row.user_id)
        else:
            totals.quit_count += 1
            totals.quit_sum += amount
            if row.user_id not in hidden_ids and amount > biggest_quit_amount:
                biggest_quit_amount = amount
                biggest_quit = {
                    "user_id": row.user_id,
                    "name": totals.name,
                    "date": evening.isoformat(),
                    "amount": money(amount),
                    "chips": row.chips,
                }

    evenings = sorted(set(game_evening.values()))
    for day in evenings:
        months[f"{day:%Y-%m}"]["evenings"] += 1
    weekdays = [0] * 7
    for day in evenings:
        weekdays[day.weekday()] += 1

    buyin_sum = sum(p.buyin_sum for p in players.values())
    quit_sum = sum(p.quit_sum for p in players.values())
    buyin_count = sum(p.buyin_count for p in players.values())
    quit_count = sum(p.quit_count for p in players.values())
    player_games = sum(len(p.game_results) for p in players.values())

    visible = [p for p in players.values() if p.user_id not in hidden_ids]
    rating = []
    win_streaks = []
    loss_streaks = []
    evening_rows = []
    for p in visible:
        games = len(p.game_results)
        won = sum(1 for v in p.game_results.values() if v > 0)
        pl = p.quit_sum - p.buyin_sum
        rating.append(
            {
                "user_id": p.user_id,
                "name": p.name,
                "games": games,
                "evenings": len(p.evening_results),
                "buyin_count": p.buyin_count,
                "quit_count": p.quit_count,
                "buyin_sum": money(p.buyin_sum),
                "quit_sum": money(p.quit_sum),
                "pl": money(pl),
                "roi": round(pl / p.buyin_sum * 100, 1) if p.buyin_sum else 0.0,
                "win_rate": round(won / games * 100, 1) if games else 0.0,
                "buyin_per_game": money(p.buyin_sum / games) if games else 0.0,
            }
        )
        ordered = [p.evening_results[d] for d in sorted(p.evening_results)]
        win, loss = longest_runs(ordered)
        win_streaks.append({"user_id": p.user_id, "name": p.name, "length": win})
        loss_streaks.append({"user_id": p.user_id, "name": p.name, "length": loss})
        evening_rows += [
            {"user_id": p.user_id, "name": p.name, "date": d.isoformat(), "pl": money(v)}
            for d, v in p.evening_results.items()
        ]
    rating.sort(key=lambda r: (-float(str(r["pl"])), str(r["name"])))

    def top_streaks(items: list[dict[str, object]]) -> list[dict[str, object]]:
        found = [s for s in items if int(str(s["length"])) > 0]
        return sorted(found, key=lambda s: (-int(str(s["length"])), str(s["name"])))[:3]

    biggest_bank = max(evening_bank.items(), key=lambda kv: kv[1], default=None)
    most_players = max(evening_players.items(), key=lambda kv: len(kv[1]), default=None)

    return {
        "period": {
            "from": first.date().isoformat() if first else None,
            "to": last.date().isoformat() if last else None,
        },
        "overview": {
            "evenings": len(evenings),
            "games": len(game_evening),
            "players": len(players),
            "buyin_count": buyin_count,
            "quit_count": quit_count,
            "operations": buyin_count + quit_count,
            "buyin_sum": money(buyin_sum),
            "quit_sum": money(quit_sum),
            "ludoman_sum": money(ludoman_sum),
            "ludoman_count": ludoman_count,
            "bank_left": money(buyin_sum + ludoman_sum - quit_sum),
            "players_pl": money(quit_sum - buyin_sum),
            "avg_buyins_per_player_game": round(buyin_count / player_games, 2) if player_games else 0.0,
            "avg_buyin": money(buyin_sum / buyin_count) if buyin_count else 0.0,
            "avg_players_per_evening": (
                round(sum(len(s) for s in evening_players.values()) / len(evenings), 1)
                if evenings
                else 0.0
            ),
            "avg_bank_per_evening": money(sum(evening_bank.values()) / len(evenings)) if evenings else 0.0,
        },
        "players": rating,
        "records": {
            "top_win_evenings": sorted(evening_rows, key=lambda r: -float(str(r["pl"])))[:TOP],
            "top_loss_evenings": sorted(evening_rows, key=lambda r: float(str(r["pl"])))[:TOP],
            "biggest_quit": biggest_quit,
            "biggest_bank": (
                {
                    "date": biggest_bank[0].isoformat(),
                    "amount": money(biggest_bank[1]),
                    "players": len(evening_players.get(biggest_bank[0], set())),
                }
                if biggest_bank
                else None
            ),
            "most_players": (
                {"date": most_players[0].isoformat(), "players": len(most_players[1])}
                if most_players
                else None
            ),
            "win_streaks": top_streaks(win_streaks),
            "loss_streaks": top_streaks(loss_streaks),
        },
        "activity": {
            "months": [
                {"month": m, "buyin_sum": money(v["buyin_sum"]), "evenings": int(v["evenings"])}
                for m, v in sorted(months.items())
            ],
            "weekdays": weekdays,
            "hours": hours,
        },
    }
