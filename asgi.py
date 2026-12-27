import logging
from zoneinfo import ZoneInfo
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, RedirectResponse, Response
from api.auth.router import DEV_USERS, build_auth
from api.auth.settings import AuthSettings
from api.auth.telegram_oidc import TelegramOidcClient
from api.errors import install_error_handlers
from api.spa import SpaMount
from api.routes import player_stats_routes, user_routes, tournament_routes
from api.routes.club_routes import build_club_router
from api.routes.game_routes import build_game_router
from api.routes.my_stats_routes import build_my_stats_router
from api.routes.tournament_control_routes import build_tournament_control_router
from api.telegram_bot_api import MembershipChecker, TelegramBotApi
from api.web_paths import WebPaths
from config import (
    ADMIN_IDS,
    AUTH_CONFIG,
    BOT_TOKEN,
    CHANNEL_ID,
    CHANNEL_TOURNAMENT_ID,
    CHIP_COUNT,
    CHIP_VALUE,
    CURRENCY,
    FRONTEND_ORIGINS,
    LUDOMAN_NAME,
    LUDOMAN_USER_ID,
    MAX_BUYINS_AT_ONCE,
    MAX_QUIT_CHIPS,
    STATS_BLOCKED_USER_IDS,
    TIMEZONE,
    URL_PREFIX,
)
from db_init import init_db
from domain.service.cash_game_service import Actor, CashGameService, GameRules
from engine import Session

# The API may start before the bot ever ran: create missing tables (existing ones are untouched).
init_db()

paths = WebPaths.from_config(URL_PREFIX)
auth_settings = AuthSettings.from_config(AUTH_CONFIG)
auth = build_auth(
    auth_settings,
    TelegramOidcClient(
        client_id=auth_settings.telegram_client_id,
        client_secret=auth_settings.telegram_client_secret,
        redirect_uri=auth_settings.telegram_redirect_uri,
    ),
    paths=paths,
)

dev_user_ids = frozenset(
    user.telegram_id for user in DEV_USERS.values()
) if auth_settings.dev_login_enabled else frozenset()


def dev_ids(*names: str) -> frozenset[int]:
    if not auth_settings.dev_login_enabled:
        return frozenset()
    return frozenset(DEV_USERS[name].telegram_id for name in names)


# Local roles: Dev1 is an admin, Dev2 a plain player, Dev3 an outsider who is not in the group.
dev_admin_ids = dev_ids("dev1")
bot_api = TelegramBotApi(BOT_TOKEN)
membership = MembershipChecker(
    bot_api,
    [CHANNEL_ID, CHANNEL_TOURNAMENT_ID],
    trusted_user_ids=dev_ids("dev1", "dev2"),
    outsider_user_ids=dev_ids("dev3"),
)


def is_admin(user_id: int) -> bool:
    # Same rule as the bot's PermissionChecker: no admin list means everyone may manage.
    return not ADMIN_IDS or user_id in ADMIN_IDS or user_id in dev_admin_ids


game_router = build_game_router(
    CashGameService(
        Session,
        GameRules(CHIP_COUNT, CHIP_VALUE, CURRENCY, MAX_BUYINS_AT_ONCE, MAX_QUIT_CHIPS),
        ludoman=Actor(LUDOMAN_USER_ID, LUDOMAN_NAME),
    ),
    auth.require_user,
    membership.is_member,
    notify=lambda text: bot_api.send_message(CHANNEL_ID, text),
    silent_user_ids=dev_user_ids,
    is_admin=is_admin,
)


tournament_control_router = build_tournament_control_router(
    Session,
    auth.require_user,
    membership.is_member,
    is_admin,
    notify=lambda text: bot_api.send_message(CHANNEL_TOURNAMENT_ID, text),
    silent_user_ids=dev_user_ids,
)

app = FastAPI(
    title="Poker Bot API",
    description="Provides player data and statistics from the Telegram Poker Bot",
    version="1.0.0",
)

install_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    # Credentials with a wildcard origin would let any site read data with the user's session.
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api = APIRouter()
api.include_router(auth.router)
api.include_router(build_my_stats_router(Session, auth.require_user))
api.include_router(player_stats_routes.router, dependencies=[auth.require_user])
api.include_router(user_routes.router, dependencies=[auth.require_user])
api.include_router(tournament_routes.router, dependencies=[auth.require_user])
api.include_router(game_router)
api.include_router(tournament_control_router)
api.include_router(
    build_club_router(
        Session,
        ZoneInfo(TIMEZONE),
        CURRENCY,
        LUDOMAN_USER_ID,
        frozenset(STATS_BLOCKED_USER_IDS),
    ),
    dependencies=[auth.require_user],
)
app.include_router(api, prefix=paths.prefix)

# Serving the PWA from the API origin lets one HTTPS endpoint cover both,
# which service workers require, and avoids CORS for the frontend.
FRONTEND_DIST = Path(__file__).parent / "frontend" / "dist"
if FRONTEND_DIST.is_dir():
    app.router.routes.append(SpaMount(paths, FRONTEND_DIST))
else:
    logging.getLogger("poker").warning("frontend/dist is missing: run `npm run build` in frontend/")


@app.get("/", include_in_schema=False)
def read_root() -> Response:
    if not FRONTEND_DIST.is_dir():
        return PlainTextResponse(
            "The web app is not built: run `make frontend`, then restart the API.", status_code=503
        )
    return RedirectResponse(paths.app)
