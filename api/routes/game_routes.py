"""Cash game from the web: current state, start, buy-in, quit and end."""

from collections.abc import Callable
from datetime import datetime
from html import escape
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from pydantic import BaseModel, Field

from api.auth.tokens import SessionUser
from domain.service.cash_game_service import (
    Actor,
    CashGameError,
    CashGameService,
    GameState,
    PlayerLine,
)

# Rule violations the player can fix by changing input; the rest are state conflicts.
VALIDATION_CODES = {
    "buyin_count_out_of_range",
    "negative_chips",
    "chips_not_positive",
    "chips_not_multiple",
    "chips_exceed_bank",
    "chips_exceed_max",
}

Notify = Callable[[str], None]


class RulesOut(BaseModel):
    chip_count: int
    chip_value: float
    currency: str
    quit_step: int
    max_buyins: int
    max_quit_chips: int


class PlayerOut(BaseModel):
    user_id: int
    name: str
    buyin_count: int
    buyin_chips: int
    buyin_amount: float
    quit_count: int
    quit_chips: int
    quit_amount: float
    balance: float
    in_game: bool

    @classmethod
    def of(cls, line: PlayerLine) -> "PlayerOut":
        return cls(
            user_id=line.user_id,
            name=line.name,
            buyin_count=line.buyin_count,
            buyin_chips=line.buyin_chips,
            buyin_amount=round(line.buyin_amount, 2),
            quit_count=line.quit_count,
            quit_chips=line.quit_chips,
            quit_amount=round(line.quit_amount, 2),
            balance=round(line.balance, 2),
            in_game=line.in_game,
        )


class GameOut(BaseModel):
    id: int
    start_time: datetime
    duration_seconds: int
    bank_chips: int
    bank_amount: float
    players: list[PlayerOut]
    ludoman_chips: int
    ludoman_amount: float

    @classmethod
    def of(cls, state: GameState) -> "GameOut":
        return cls(
            id=state.game_id,
            start_time=state.start_time,
            duration_seconds=state.duration_seconds,
            bank_chips=state.bank_chips,
            bank_amount=state.bank_amount,
            players=[PlayerOut.of(line) for line in state.players],
            ludoman_chips=state.ludoman_chips,
            ludoman_amount=state.ludoman_amount,
        )


class MeOut(BaseModel):
    user_id: int
    name: str
    can_act: bool
    is_admin: bool


class GameEnvelope(BaseModel):
    rules: RulesOut
    me: MeOut
    game: GameOut | None


class GameActionIn(BaseModel):
    """The game the confirmation was opened for: a stale one must not act on the next game."""

    game_id: int


class RetryableActionIn(GameActionIn):
    # Generated when the confirmation opens; a retry after a lost response reuses it.
    operation_id: str | None = Field(default=None, min_length=8, max_length=64)


class BuyinIn(RetryableActionIn):
    count: int = Field(default=1, ge=1, le=1000)


class QuitIn(RetryableActionIn):
    chips: int = Field(ge=0, le=100_000_000)


class LudomanIn(RetryableActionIn):
    chips: int = Field(gt=0, le=100_000_000)


def display_name(user: SessionUser) -> str:
    return user.name or (f"@{user.username}" if user.username else str(user.telegram_id))


def build_game_router(
    service: CashGameService,
    user_dependency: Any,
    is_member: Callable[[int], bool],
    notify: Notify | None = None,
    silent_user_ids: frozenset[int] = frozenset(),
    is_admin: Callable[[int], bool] = lambda _user_id: False,
) -> APIRouter:
    router = APIRouter(prefix="/api/game", tags=["Cash game"])
    CurrentUser = Annotated[SessionUser, user_dependency]
    rules = service.rules

    def envelope(user: SessionUser, state: GameState | None, can_act: bool) -> GameEnvelope:
        return GameEnvelope(
            rules=RulesOut(
                chip_count=rules.chip_count,
                chip_value=rules.chip_value,
                currency=rules.currency,
                quit_step=rules.quit_step,
                max_buyins=rules.max_buyins,
                max_quit_chips=rules.max_quit_chips,
            ),
            me=MeOut(
                user_id=user.telegram_id,
                name=display_name(user),
                can_act=can_act,
                is_admin=is_admin(user.telegram_id),
            ),
            game=GameOut.of(state) if state else None,
        )

    def act(user: SessionUser, run: Callable[[Actor], GameState]) -> GameState:
        if not is_member(user.telegram_id):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                {"code": "not_member", "message": "Действие доступно только участникам группы."},
            )
        try:
            return run(Actor(user.telegram_id, display_name(user)))
        except CashGameError as exc:
            code = (
                status.HTTP_422_UNPROCESSABLE_ENTITY
                if exc.code in VALIDATION_CODES
                else status.HTTP_409_CONFLICT
            )
            raise HTTPException(code, {"code": exc.code, "message": exc.message}) from None

    def announce(
        tasks: BackgroundTasks, user: SessionUser, text: str, state: GameState | None = None
    ) -> None:
        # A replayed retry was announced the first time.
        if state is not None and state.replayed:
            return
        # Dev users are local test identities: keep them out of the real group chat.
        if notify and user.telegram_id not in silent_user_ids:
            tasks.add_task(notify, text)

    def money(value: float) -> str:
        return f"{value:.2f} {rules.currency}"

    def mine(state: GameState, user: SessionUser) -> PlayerLine | None:
        return next((p for p in state.players if p.user_id == user.telegram_id), None)

    @router.get("")
    def current(user: CurrentUser) -> GameEnvelope:
        return envelope(user, service.current(), is_member(user.telegram_id))

    @router.post("/start")
    def start(user: CurrentUser, tasks: BackgroundTasks) -> GameEnvelope:
        state = act(user, service.start)
        announce(tasks, user, f"<b>{escape(display_name(user))}</b> (веб): Игра начата! Закупки открыты.")
        return envelope(user, state, True)

    @router.post("/buyin")
    def buyin(body: BuyinIn, user: CurrentUser, tasks: BackgroundTasks) -> GameEnvelope:
        times = body.count
        state = act(
            user, lambda actor: service.buyin(actor, times, body.game_id, body.operation_id)
        )
        line = mine(state, user)
        count = line.buyin_count if line else times
        total = line.buyin_amount if line else rules.chip_value * times
        announce(
            tasks,
            user,
            f"<b>{escape(display_name(user))}</b> (веб): Закуп на {rules.chip_count * times} фишек "
            f"({money(rules.chip_value * times)}) записан. "
            f"Всего закупов в игре: {count} на {money(total)}.",
            state,
        )
        return envelope(user, state, True)

    @router.post("/quit")
    def quit_game(body: QuitIn, user: CurrentUser, tasks: BackgroundTasks) -> GameEnvelope:
        state = act(
            user, lambda actor: service.quit(actor, body.chips, body.game_id, body.operation_id)
        )
        line = mine(state, user)
        balance = line.balance if line else 0.0
        if balance < 0:
            outcome = f"Должен в банк {money(-balance)}."
        elif balance > 0:
            outcome = f"Банк должен {money(balance)}."
        else:
            outcome = "Никто никому ничего не должен."
        announce(
            tasks,
            user,
            f"<b>{escape(display_name(user))}</b> (веб): Выход записан, {body.chips} фишек "
            f"({money(rules.chips_to_money(body.chips))}). {outcome}",
            state,
        )
        return envelope(user, state, True)

    @router.post("/ludoman")
    def ludoman(body: LudomanIn, user: CurrentUser, tasks: BackgroundTasks) -> GameEnvelope:
        if not is_admin(user.telegram_id):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                {"code": "not_admin", "message": "Добор от Ludoman доступен только администраторам."},
            )
        state = act(
            user,
            lambda actor: service.ludoman_buyin(
                actor, body.chips, body.game_id, body.operation_id
            ),
        )
        name = escape(service.ludoman.name)
        announce(
            tasks,
            user,
            f"<b>{name}</b>: 🎰 {name} докупил {body.chips} фишек "
            f"({money(rules.chips_to_money(body.chips))}) в банк "
            f"(веб, {escape(display_name(user))}).\n"
            f"Всего от {name} в этой игре: {state.ludoman_chips} фишек ({money(state.ludoman_amount)}).",
            state,
        )
        return envelope(user, state, True)

    @router.post("/end")
    def end(body: GameActionIn, user: CurrentUser, tasks: BackgroundTasks) -> GameEnvelope:
        state = act(user, lambda actor: service.end(actor, body.game_id))
        announce(
            tasks,
            user,
            f"<b>{escape(display_name(user))}</b> (веб): Игра завершена. "
            f"В банке осталось {money(state.bank_amount)}.",
        )
        return envelope(user, None, True)

    return router
