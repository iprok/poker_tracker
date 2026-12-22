from datetime import datetime, timezone
from engine import Session, begin_immediate
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from domain.entity.game import Game
from domain.entity.player_action import PlayerAction
from domain.repository.game_repository import GameRepository
from domain.service.message_sender import MessageSender
from telegram.ext import ContextTypes
from decorators import restrict_to_members_and_private
from config import CHANNEL_ID
import re
from commands.player_actions import (
    PlayerActions,
    STALE_CONFIRMATION_TEXT,
    active_game_id,
)
from utils import get_user_info


class GameManagement:

    @staticmethod
    @restrict_to_members_and_private
    async def start_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
        # Telegram is called before the write transaction: it holds SQLite's write lock.
        user_info = (
            await get_user_info(update.effective_user.id, context)
            if update.effective_user
            else None
        )

        with Session() as session:
            # One active game: the check and the insert must not interleave with the web.
            begin_immediate(session)
            current_game = GameRepository(session).find_active_game()
            if current_game is None:
                now = datetime.now(timezone.utc)
                new_game = Game(start_time=now)
                session.add(new_game)
                session.flush()
                if update.effective_user:
                    session.add(
                        PlayerAction(
                            game_id=new_game.id,
                            user_id=update.effective_user.id,
                            username=user_info,
                            action="start_game",
                            timestamp=now,
                        )
                    )
                session.commit()
                game_id = new_game.id
            else:
                game_id = current_game.id

        if current_game is not None:
            # The web app can end and start games too, so the in-memory id may be stale.
            restored = context.bot_data.get("current_game_id") != game_id
            context.bot_data["current_game_id"] = game_id
            if update.message:
                await update.message.reply_text(
                    "Игра уже начата! Это восстановленная игра." if restored else "Игра уже начата!"
                )
            return

        context.bot_data["current_game_id"] = game_id
        if update.message:
            await update.message.reply_text("Игра начата! Закупки открыты.")
        await context.bot.send_message(CHANNEL_ID, "Игра начата! Закупки открыты.")

    @staticmethod
    @restrict_to_members_and_private
    async def end_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await GameManagement._end_game(update, context)

    @staticmethod
    async def _end_game(
        update: Update, context: ContextTypes.DEFAULT_TYPE, expected_game_id: int | None = None
    ):
        """With `expected_game_id`, ends only the game the confirmation was shown for."""
        user_info = (
            await get_user_info(update.effective_user.id, context)
            if update.effective_user
            else None
        )

        stale = False
        with Session() as session:
            begin_immediate(session)
            current_game = GameRepository(session).find_active_game()
            if expected_game_id is not None and (
                current_game is None or current_game.id != expected_game_id
            ):
                stale = True
            elif current_game is not None:
                now = datetime.now(timezone.utc)
                current_game.end_time = now  # type: ignore
                if update.effective_user:
                    session.add(
                        PlayerAction(
                            game_id=current_game.id,
                            user_id=update.effective_user.id,
                            username=user_info,
                            action="end_game",
                            timestamp=now,
                        )
                    )
                session.commit()

        if stale:
            await MessageSender.send_to_current_channel(
                update, context, STALE_CONFIRMATION_TEXT
            )
            return

        context.bot_data.pop("current_game_id", None)
        if current_game is None:
            if update.message:
                await update.message.reply_text("Игра не начата.")
            return

        if update.message:
            await update.message.reply_text("Игра завершена.")

        await context.bot.send_message(CHANNEL_ID, "Игра завершена.")

    @staticmethod
    @restrict_to_members_and_private
    async def handle_endgame_command(update, context):
        match = re.search(r"(?:@\w+\s+)?/endgame", update.message.text)

        if match:
            game_id = active_game_id()
            if game_id is None:
                await MessageSender.send_to_current_channel(
                    update, context, "Игра не начата."
                )
                return

            # Подтверждение действует только для игры, активной при показе кнопок
            context.user_data["pending_endgame"] = game_id

            # Создаем клавиатуру подтверждения
            confirm_keyboard = [
                [
                    KeyboardButton("Да, завершить игру"),
                    KeyboardButton("Нет, продолжить играть"),
                ],
            ]
            reply_markup = ReplyKeyboardMarkup(confirm_keyboard, resize_keyboard=True)

            await MessageSender.send_to_current_channel(
                update,
                context,
                "Вы уверены, что хотите завершить игру?",
                reply_markup=reply_markup,
            )

    @staticmethod
    @restrict_to_members_and_private
    async def handle_confirmation(update, context):
        if "pending_endgame" in context.user_data:
            if "Да, завершить игру" in update.message.text:
                game_id = context.user_data.pop("pending_endgame")
                await GameManagement._end_game(update, context, game_id)
            elif "Нет, продолжить играть" in update.message.text:
                context.user_data.pop("pending_endgame", None)
                await MessageSender.send_to_current_channel(
                    update,
                    context,
                    "Отмена завершения игры.",
                    reply_markup=ReplyKeyboardRemove(),
                )
        else:
            await MessageSender.send_to_current_channel(
                update, context, "Не найдено ожидающих подтверждения действий."
            )

        # Возвращаем основное меню
        await PlayerActions.close_menu(update, context)
