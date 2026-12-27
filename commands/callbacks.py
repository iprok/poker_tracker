"""callback_data для inline-кнопок меню бота.

Кнопки не шлют текст команды в чат, а приходят как CallbackQuery и
маршрутизируются в те же обработчики, что и текстовые команды."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import BadRequest

CB_MENU = "menu"
CB_MENU_BACK = "menu_back"
CB_GAME_MENU = "game_menu"
CB_TOURNAMENT_MENU = "tournament_menu"
CB_CLOSE_MENU = "close_menu"
CB_START_GAME = "startgame"
CB_END_GAME = "endgame"
CB_SUMMARY = "summary"
CB_SUMMARY_GAMES = "summarygames"
CB_LOG = "log"
CB_HELP = "help"
CB_SUMMARY_TOURNAMENT = "summary_tournament"
CB_START_TOURNAMENT = "start_tournament"
CB_END_TOURNAMENT = "end_tournament"
CB_SHUFFLE_PLAYERS = "shuffle_players"
CB_BUYIN = "buyin"
CB_QUIT_GAME = "quitgame"
CB_MY_STATS = "mystats"
CB_JOIN_TOURNAMENT = "join_tournament"
CB_LEAVE_TOURNAMENT = "leave_tournament"
CB_KICK_PLAYER_PREFIX = "kick_player:"

# Сумма зашита в callback_data, чтобы нажатие на устаревшее подтверждение
# не вывело сумму, выбранную позже.
CB_QUIT_AMOUNT_PREFIX = "quit:"
CB_QUIT_CONFIRM_PREFIX = "quit_confirm:"
CB_QUIT_CANCEL = "quit_cancel"
CB_BUYIN_AMOUNT_PREFIX = "buyin:"
CB_BUYIN_CONFIRM_PREFIX = "buyin_confirm:"
CB_BUYIN_CANCEL = "buyin_cancel"
CB_ENDGAME_CONFIRM = "endgame_confirm"
CB_ENDGAME_CANCEL = "endgame_cancel"


def menu_markup() -> InlineKeyboardMarkup:
    """Кнопка "Меню" под ответом — чтобы быстро вернуться к меню."""
    return InlineKeyboardMarkup([[InlineKeyboardButton("Меню", callback_data=CB_MENU)]])


def answer_callback(handler):
    """Гасит "часики" на кнопке до выполнения обработчика."""

    async def wrapper(update: Update, context):
        try:
            await update.callback_query.answer()
        except BadRequest:
            # Нажатие старше ~15 с (например, пока бот перезапускался) Telegram
            # уже не даёт подтвердить, но само действие выполнить нужно.
            pass
        await handler(update, context)

    return wrapper


def callback_amount(update: Update, prefix: str) -> int:
    return int(update.callback_query.data.removeprefix(prefix))
