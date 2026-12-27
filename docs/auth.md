# Web login

Every `/api/*` data endpoint requires a session. The frontend sends users without one to `/app/login`.

## Configuration (`config.json` → `auth`)

```json
"auth": {
    "jwt_secret": "<openssl rand -hex 32>",
    "jwt_ttl_days": 30,
    "cookie_secure": true,
    "dev_login_enabled": false,
    "telegram_client_id": "<from @BotFather>",
    "telegram_client_secret": "<from @BotFather>",
    "telegram_redirect_uri": "https://<domain>/api/auth/telegram/callback"
}
```

`frontend_origins` (top level) lists the origins allowed by CORS.

`cookie_secure` and `dev_login_enabled` must be JSON `true` / `false`. Anything else, e.g. a quoted `"false"`, stops the API with a configuration error: `bool("false")` is true in Python and would quietly turn on the admin dev login.

## Updating and running

1. Pull the code, add `auth.jwt_secret` to `config.json` (at least 32 characters: `openssl rand -hex 32`). The API refuses to start without it.
2. Build the web app: `make frontend` (`npm ci && npm run build` in `frontend/`). Neither `make up` nor the Docker image builds it, and without `frontend/dist` the API answers `/` with 503 and `/app/` with 404. Rebuild after every update, or the API keeps serving the old build.
3. Start or restart the API and the bot (`make up`). On start both create missing tables; existing ones and their data are left as they are.

## Serving under a URL prefix

The default paths are `/app/` for the PWA and `/api/` for the API. To serve both under
`https://example.org/poker/`, set the top-level `"url_prefix": "/poker"` in `config.json`.
A trailing slash is optional. Set `auth.telegram_redirect_uri` to
`https://example.org/poker/api/auth/telegram/callback` and register that exact URL with @BotFather.
Keep `frontend_origins` as origins without paths.

Run `make frontend` after changing the prefix and restart the API. Vite reads the prefix at
build time. The PWA starts at `/poker/`, login is at `/poker/login` and API calls use `/poker/api/`.

Forward the full path to FastAPI. Replace any separate static alias and API rewrite for this prefix.
Keep existing access checks in the shared location.

```nginx
location = /poker { return 301 /poker/; }
location ^~ /poker/ {
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_pass http://127.0.0.1:8000;
}
```

## Local development

Set `"cookie_secure": false` and `"dev_login_enabled": true`. Then open http://localhost:8000/app/ and click **Dev1**, **Dev2** or **Dev3**.
The dev users have synthetic Telegram ids `9000000000001`–`9000000000003` and one role each:

| User | Group member | Admin |
|---|---|---|
| Dev1 | yes | yes |
| Dev2 | yes | no |
| Dev3 | no — can only watch, like someone outside the group | no |

Telegram is never asked about dev users. Their actions are not announced in the groups.
Never enable dev login on a public server: it lets anyone sign in without Telegram.

## Telegram login

The flow is Telegram OIDC (authorization code + PKCE, `state` and `nonce` in a signed short-lived cookie):

1. `GET /api/auth/telegram/start?redirect=/app/...` redirects to `oauth.telegram.org`.
2. `GET /api/auth/telegram/callback` exchanges the code, verifies the `id_token` (RS256 against Telegram's JWKS), sets the session cookie and redirects back.

Telegram requires an HTTPS redirect URI that is registered in @BotFather, so this flow only works through a public HTTPS origin (a domain or an ngrok tunnel). Use dev login on localhost.

Sessions are stateless JWTs. Logout clears the cookie on that device only; rotating `jwt_secret` logs everyone out.

## Cash game from the web

The **Игра** tab (`/app/`) uses `/api/game` (`GET` state, `POST /start`, `/buyin`, `/quit`, `/ludoman`, `/end`) and enforces the bot's rules: one active game, a buy-in of `chip_count` chips, quits in multiples of half a buy-in and never more than the bank holds.

Every action but `/start` names the game its confirmation was opened for: `{"game_id": N, ...}`. If another game is active by then (the game was ended and a new one started from another phone or the bot), the server writes nothing and returns `409 game_changed`; without an active game it is `409 no_active_game`. The app then closes the confirmation, refreshes the screen and lets the player decide again.

`/buyin`, `/quit` and `/ludoman` also take an optional `operation_id` (8–64 characters). The app makes one when a confirmation opens and keeps it while the confirmation stays open after a lost response, so confirming again repeats the same operation: if it was already recorded, the server returns the current state without writing or announcing it again. After a lost response the app also locks the amount, so only the original request can be repeated; changing the amount takes a new confirmation. After an answer from the server (the action was refused) the app starts a new operation. Recorded ids live in the `web_operations` table with the game and the request (`action:user_id:amount`); an id that comes back with a different game, player, action or amount writes nothing and gets `409 operation_mismatch`.

The bot's confirmations (`/quit N`, `/endgame`) follow the same rule as the web's: the bot remembers the game active when it showed the buttons and checks it inside the write transaction. If that game has ended or another one is active, it writes nothing, drops the confirmation and asks to repeat the command.

Bot and API are separate processes over one SQLite file. Each write (web and bot: start, buy-in, Ludoman top-up, quit, end) runs its checks and the insert in one transaction that starts with `BEGIN IMMEDIATE` (`engine.begin_immediate`), so two quits cannot both pass the same bank check. Telegram calls (names, group messages) happen outside that transaction.

Buy-in size: `POST /buyin {"game_id": G, "count": N}` records N standard buy-ins (`chip_count` chips for `chip_value` each) in one transaction, 1 ≤ N ≤ `max_buyins_at_once` from `config.json` (default 10, i.e. 3000–30000 chips). N rows rather than one big row keep every count — players' buy-ins, stats, Club, the bot's reports — in units of a standard buy-in. Out of range → `422 buyin_count_out_of_range`. The web picks N with a slider (`rules.max_buyins` in `GET /api/game`). The bot still records one buy-in per command.

Quit cap: one quit takes at most `max_quit_chips` from `config.json` (default 60000); more → `422 chips_exceed_max`, checked before the bank limit. The quit slider always spans 0 to this cap. A bigger stack leaves in several quits: a quit needs a buy-in in the game, not a seat at the table. The bot's quit command has no such cap.

`POST /api/game/ludoman {"chips": N}` (admins only, like the bot's `/ludoman`) tops the bank up from the fake
Ludoman player (`ludoman_user_id`, `ludoman_name`) when fewer buy-ins were recorded than chips on the table, so
the last player can quit in full. Chips must be positive and a multiple of the quit step. Ludoman is not listed
among the game's players: the state carries `ludoman_chips` / `ludoman_amount` instead, and `me.is_admin` tells
the client whether to offer the top-up. The quit sheet picks chips with a slider from 0 to `max_quit_chips` in quit steps; past the bank it warns
and suggests the exact shortfall.

Any logged-in user can watch. Only members of `channel_id` or `channel_tournament_id` can act; the server checks this with the bot token through `getChatMember`. With dev login on, Dev1 and Dev2 count as members and Dev3 as an outsider.

Web actions are announced in `channel_id` through the bot, except those by dev users.

## Tournaments from the web

The **Турниры** tab (`/app/tournaments`) uses `/api/tournament` over the bot's own tournament use cases (`domain/use_cases/Tournament/`), so both clients follow the same rules:

| Endpoint | Who | What |
|---|---|---|
| `GET /api/tournament` | any logged-in user | the open tournament (registration or running) or `null`, plus `me.can_act` / `me.is_admin` |
| `POST /start` | admin | open registration (one open tournament at a time) |
| `POST /join` | member | register yourself while registration is open |
| `POST /leave` | member | before the start: cancel your registration; after: bust out and take the next place (the last player left takes 1st) |
| `POST /shuffle` | admin | seat players randomly, up to 9 per table, and start; registration closes |
| `POST /kick/{telegram_id}` | admin | remove a registered player, or bust a player out during the game |
| `POST /end` | admin | close the tournament once every place is assigned (or nobody registered) |

Every action but `/start` names what its confirmation was opened for: `{"tournament_id": N, "stage": "registration" | "running"}`. The same action means different things at different stages (`/leave` cancels a registration before the seating and records a bust-out with a place after it), so if the open tournament or its stage differs, the server writes nothing and returns `409 tournament_changed`; the app refreshes and asks again.

Tournament repositories only `flush()`; the caller commits once. The API and the bot (`engine.write_transaction`) both take `BEGIN IMMEDIATE` before the first check and hold it until the result is written, so a seating cannot slip in between a `/leave` stage check and its write.

The navigation shows a gold dot on **Турниры** while registration is open or the tournament runs, like the dot on **Игра** for an active game; the layout loads both states once on start, and each tab keeps polling its own.

Admins are `admin_ids` from `config.json`; an empty list means everyone, as in the bot. With dev login on, Dev1 counts as an admin and Dev2 is a plain player, so both roles can be tried locally (unless `admin_ids` is empty: then everyone is an admin).
Rule violations come back as `409 {"error": {"code": "tournament_rule", "message": ...}}`; the message is the use case's own text and the web shows it as is.
Actions are announced in `channel_tournament_id`, except those by dev users. The bot's command menu (`setMyCommands`) is refreshed only by the bot's own `/start_tournament` and `/end_tournament`.

## My statistics

**Статистика** has two views: **Игроки** (the cash-game table of everyone) and **Моя статистика** — the signed-in player's own results, cash game and tournaments shown separately. Both views share the period selector.

- Cash game: computed in the browser from `GET /api/stats/{user_id}/actions` with the same rules as the players table (profit, ROI, games, buy-ins, ROI by day), plus win streaks: the current and the best run of games finished in profit (quits − buy-ins > 0; break-even or a loss ends it). Also the biggest win and the biggest loss in a single game (quits − buy-ins of that game, with its date; a tie keeps the earlier game). The game still in progress is left out of streaks and records because it has no result yet. The period keeps or drops whole games by their evening (the local date of the game's first action, shifted by 6 hours, as in Club), so a quit after midnight stays with its buy-ins.
- Tournaments: `GET /api/stats/me/tournaments` (any logged-in user, only their own data, newest first, at most 500) returns finished tournaments where the player has a place: `rank`, `total_players`, `duration_seconds`. Tournaments have no money, so the web shows places instead of profit: played, wins, top-3 finishes, average and best place, share of opponents outlasted, average time in game, the current and the best run of 1st places, and the latest results. A tournament counts in the period by its end time; streaks are counted inside the selected period too.
