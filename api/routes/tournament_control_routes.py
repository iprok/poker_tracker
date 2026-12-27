"""Running a tournament from the web over the same use cases as the bot's tournament commands."""

import asyncio
from collections.abc import Awaitable, Callable
from html import escape
from typing import Annotated, Any, Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, sessionmaker

from api.auth.tokens import SessionUser
from api.routes.tournament_routes import tournament_detail
from domain.repository.player_repository import PlayerRepository
from domain.repository.player_tournament_action_repository import (
    PlayerTournamentActionRepository,
)
from domain.repository.tournament_repository import TournamentRepository
from domain.scheme.player_data import PlayerData
from domain.scheme.tournament_scheme import TournamentDetailResponse
from domain.use_cases.Tournament.eliminate_player_use_case import EliminatePlayerUseCase
from domain.use_cases.Tournament.end_tournament_use_case import EndTournamentUseCase
from domain.use_cases.Tournament.kick_player_use_case import KickPlayerUseCase
from domain.use_cases.Tournament.register_player_use_case import RegisterPlayerUseCase
from domain.use_cases.Tournament.shuffle_players_use_case import ShufflePlayersUseCase
from domain.use_cases.Tournament.start_tournament_use_case import StartTournamentUseCase
from engine import begin_immediate

Notify = Callable[[str], None]


class TournamentMeOut(BaseModel):
    user_id: int
    can_act: bool
    is_admin: bool


class TournamentEnvelope(BaseModel):
    me: TournamentMeOut
    tournament: TournamentDetailResponse | None


Stage = Literal["registration", "running"]


class TournamentActionIn(BaseModel):
    """What the confirmation was opened for: the same action means something else at another
    stage (leave cancels a registration but records a bust-out once seated)."""

    tournament_id: int
    stage: Stage


def stage_of(tournament: Any) -> Stage:
    return "running" if tournament.is_tournament_started() else "registration"


class UseCases:
    """Use cases bound to one request's DB session, wired like the bot's container."""

    def __init__(self, session: Session) -> None:
        self.tournaments = TournamentRepository(session)
        self.players = PlayerRepository(session)
        self.actions = PlayerTournamentActionRepository(session)
        self.eliminate = EliminatePlayerUseCase(self.tournaments, self.players, self.actions)
        self.start = StartTournamentUseCase(self.tournaments, self.players)
        self.register = RegisterPlayerUseCase(self.tournaments, self.players, self.actions)
        self.shuffle = ShufflePlayersUseCase(self.tournaments, self.actions)
        self.end = EndTournamentUseCase(self.tournaments, self.players, self.actions)
        self.kick = KickPlayerUseCase(self.eliminate, self.players)


def player_data(user: SessionUser) -> PlayerData:
    return PlayerData(telegram_id=user.telegram_id, username=user.username, name=user.name)


def display_name(user: SessionUser) -> str:
    return user.name or (f"@{user.username}" if user.username else str(user.telegram_id))


def person(name: str | None, username: str | None) -> str:
    label = f"<b>{escape(name or username or '?')}</b>"
    return f"{label} (@{escape(username)})" if username else label


def place(rank: int | None) -> str:
    return f"{'🏆' if rank and rank <= 3 else '🏅'} Место: {rank}"


def build_tournament_control_router(
    session_factory: sessionmaker[Session],
    user_dependency: Any,
    is_member: Callable[[int], bool],
    is_admin: Callable[[int], bool],
    notify: Notify | None = None,
    silent_user_ids: frozenset[int] = frozenset(),
) -> APIRouter:
    router = APIRouter(prefix="/api/tournament", tags=["Tournament control"])
    CurrentUser = Annotated[SessionUser, user_dependency]
    # Two taps in this process queue here instead of waiting on SQLite's lock in the event loop.
    write_lock = asyncio.Lock()

    def envelope(session: Session, user: SessionUser) -> TournamentEnvelope:
        active = TournamentRepository(session).find_active_tournament()
        return TournamentEnvelope(
            me=TournamentMeOut(
                user_id=user.telegram_id,
                can_act=is_member(user.telegram_id),
                is_admin=is_admin(user.telegram_id),
            ),
            tournament=tournament_detail(session, active) if active else None,
        )

    def forbid(code: str, message: str) -> HTTPException:
        return HTTPException(status.HTTP_403_FORBIDDEN, {"code": code, "message": message})

    def conflict(code: str, message: str) -> HTTPException:
        return HTTPException(status.HTTP_409_CONFLICT, {"code": code, "message": message})

    async def act(
        user: SessionUser,
        run: Callable[[UseCases], Awaitable[str | None]],
        tasks: BackgroundTasks,
        expected: TournamentActionIn | None = None,
        admin: bool = False,
    ) -> TournamentEnvelope:
        if admin and not is_admin(user.telegram_id):
            raise forbid("not_admin", "Управлять турниром могут только администраторы.")
        if not is_member(user.telegram_id):
            raise forbid("not_member", "Действие доступно только участникам группы.")
        async with write_lock:
            with session_factory() as session:
                # The bot runs the same use cases in another process.
                begin_immediate(session)
                if expected is not None:
                    active = TournamentRepository(session).find_active_tournament()
                    if (
                        active is None
                        or active.id != expected.tournament_id
                        or stage_of(active) != expected.stage
                    ):
                        raise conflict(
                            "tournament_changed",
                            "Турнир изменился, пока было открыто подтверждение. Проверьте и повторите.",
                        )
                try:
                    text = await run(UseCases(session))
                    session.commit()
                except RuntimeError as exc:
                    session.rollback()
                    raise conflict("tournament_rule", str(exc)) from None
                result = envelope(session, user)
        # Dev users are local test identities: keep them out of the real tournament chat.
        if text and notify and user.telegram_id not in silent_user_ids:
            tasks.add_task(notify, text)
        return result

    @router.get("")
    def current(user: CurrentUser) -> TournamentEnvelope:
        with session_factory() as session:
            return envelope(session, user)

    @router.post("/start")
    async def start(user: CurrentUser, tasks: BackgroundTasks) -> TournamentEnvelope:
        async def run(uc: UseCases) -> str:
            tournament = await uc.start.execute(player_data(user))
            return (
                f"Регистрация на 🏆 <b>Турнир #{tournament.id}</b> открыта (веб).\n"
                "Вступить можно в приложении или кнопкой в личном чате с ботом."
            )

        return await act(user, run, tasks, admin=True)

    @router.post("/join")
    async def join(
        body: TournamentActionIn, user: CurrentUser, tasks: BackgroundTasks
    ) -> TournamentEnvelope:
        async def run(uc: UseCases) -> str:
            action = await uc.register.execute(player_data(user))
            player = action.get_player()
            return (
                f"✅ Игрок {person(player.name, player.username)} "
                "зарегистрирован в турнире (веб)!"
            )

        return await act(user, run, tasks, body)

    @router.post("/leave")
    async def leave(
        body: TournamentActionIn, user: CurrentUser, tasks: BackgroundTasks
    ) -> TournamentEnvelope:
        async def run(uc: UseCases) -> str:
            action = await uc.eliminate.execute(player_data(user))
            if action is None:
                return (
                    f"Игрок {person(user.name, user.username)} "
                    "отменил свою регистрацию в турнире (веб)."
                )
            player = action.get_player()
            return (
                f"☠️ Игрок {person(player.name, player.username)} выбыл из турнира (веб).\n"
                f"{place(action.rank)}\n⏱️ Время в игре: {action.get_duration_str()}"
            )

        return await act(user, run, tasks, body)

    @router.post("/shuffle")
    async def shuffle(
        body: TournamentActionIn, user: CurrentUser, tasks: BackgroundTasks
    ) -> TournamentEnvelope:
        async def run(uc: UseCases) -> str:
            result = await uc.shuffle.execute()
            lines = [
                "⏳ <b>Турнир начался! Регистрация закрыта.</b>\n",
                f"🎲 <b>Рассадка игроков (Турнир #{result['tournament_id']})</b>\n",
            ]
            for table, players in enumerate(result["tables"], 1):
                lines.append(f"<b>Стол №{table}</b>")
                lines += [
                    f"🪑 {seat}: {person(p.name, p.username)}"
                    for seat, p in enumerate(players, 1)
                ]
                lines.append("")
            return "\n".join(lines)

        return await act(user, run, tasks, body, admin=True)

    @router.post("/kick/{telegram_id}")
    async def kick(
        telegram_id: int, body: TournamentActionIn, user: CurrentUser, tasks: BackgroundTasks
    ) -> TournamentEnvelope:
        async def run(uc: UseCases) -> str:
            player, action = await uc.kick.execute(telegram_id)
            if action is None:
                return (
                    f"🚫 Игрок {person(player.name, player.username)} "
                    "удалён из списка участников администратором (веб)."
                )
            return (
                f"☠️ Игрок {person(player.name, player.username)} выбыл из турнира "
                f"(администратором, веб).\n{place(action.rank)}\n"
                f"⏱️ Время в игре: {action.get_duration_str()}"
            )

        return await act(user, run, tasks, body, admin=True)

    @router.post("/end")
    async def end(
        body: TournamentActionIn, user: CurrentUser, tasks: BackgroundTasks
    ) -> TournamentEnvelope:
        async def run(uc: UseCases) -> str:
            active = uc.tournaments.find_active_tournament()
            if active:
                left = len(uc.actions.find_active_player_entities(active.id))
                # The use case's own message lists bot-only /kick commands
                if left and active.is_tournament_started():
                    raise RuntimeError(
                        f"Нельзя завершить турнир: в игре ещё {left}. "
                        "Отметьте выбывших, последний оставшийся займёт 1-е место."
                    )
                if left:
                    raise RuntimeError(
                        f"Нельзя завершить турнир: зарегистрировано {left}. "
                        "Сначала уберите их из списка участников."
                    )
            tournament = await uc.end.execute(player_data(user))
            return f"🛑 Турнир завершён.\n⏱️ Длительность: {tournament.get_duration_str()}"

        return await act(user, run, tasks, body, admin=True)

    return router
