# Club analytics (the «Клуб» tab)

`/app/club` is an interactive version of the club infographic (`stats-images/`), computed live from the bot's database
instead of a one-off chat export.

- `GET /api/club?from=YYYY-MM-DD&to=YYYY-MM-DD` (login required) returns overview, every player's totals, records,
  activity and data checks for the period. Aggregation lives in `domain/service/club_stats_service.py`
  (pure function, tested in `tests/test_club_stats.py`); results are cached for 60 s per period.
- Only `buyin` and `quit` actions count. Dates and hours are in the club's `timezone` from `config.json`.
- An **evening** groups every game started on the same local date, shifted by 6 hours, so play after midnight
  and games restarted the same night count as one evening (records, streaks, weekdays).
- The period filter (`from` / `to`) keeps or drops whole games by their evening: a game that started on
  10 November counts in full for that date, quits after midnight included.
- **Ludoman** (`ludoman_user_id`) feeds the bank but never appears among players. So
  players' total P/L = Ludoman top-ups − what is left in the bank.
- `stats_blocked_user_ids` are left out of every per-player list but still count in club totals.
- The minimum-games filter (Все / 5+ / 10+ / 15+) is applied on the client to the rating, P/L chart and tops.
  «Лучший ROI» always needs 15+ games, as in the infographic.

The chat-export history (before the bot stored actions in the database, leva amounts, merged nicknames)
is not imported: the tab shows what the database holds.
