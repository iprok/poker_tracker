import json

with open("config.json", "r") as file:
    config = json.load(file)

BOT_TOKEN = config["bot_token"]
CHANNEL_ID = config["channel_id"]
CHANNEL_TOURNAMENT_ID = config["channel_tournament_id"]
CHIP_VALUE = config["chip_value"]
CHIP_COUNT = config["chip_count"]
CURRENCY = config["currency"]
# Web: how many standard buy-ins one tap may record (buy-in slider upper bound)
MAX_BUYINS_AT_ONCE = config.get("max_buyins_at_once", 10)
# Web: the most chips one quit may take (quit slider upper bound)
MAX_QUIT_CHIPS = config.get("max_quit_chips", 60000)
TIMEZONE = config["timezone"]
USE_TABLE = config.get("use_table", True)
SHOW_SUMMARY_ON_BUYIN = config["show_summary_on_buyin"]
SHOW_SUMMARY_ON_QUIT = config["show_summary_on_quit"]
LOG_AMOUNT_LAST_GAMES = config.get("log_amount_last_games", 3)
LOG_AMOUNT_LAST_ACTIONS = config.get("log_amount_last_actions", 20)
STATS_BLOCKED_USER_IDS = config.get("stats_blocked_user_ids", [])
ADMIN_IDS = config.get("admin_ids", [])
# Фейковый игрок для добора недостающих фишек в банк (команда /ludoman)
LUDOMAN_USER_ID = config.get("ludoman_user_id", 999999999)
LUDOMAN_NAME = config.get("ludoman_name", "Ludoman")

ANNOUNCE_GAME_DURATION = config.get("announce_game_duration", False)

# Web login: Telegram OIDC credentials, session JWT secret, dev login switch
AUTH_CONFIG = config.get("auth", {})
URL_PREFIX = config.get("url_prefix", "")
FRONTEND_ORIGINS = config.get("frontend_origins", [])
