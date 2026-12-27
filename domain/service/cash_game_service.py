"""Cash game actions for the web: the same rules the Telegram bot enforces.

A player acts only for themselves. Amounts follow the bot: a buy-in is `chip_count`
chips worth `chip_value`, and the web may record up to `max_buyins` of them at once; a quit takes at most
`max_quit_chips` and must be a multiple of half a buy-in and cannot take
more chips than are left in the bank.

Every write takes SQLite's write lock before its checks (`begin_immediate`), so the bot and
the API, which run in separate processes, cannot both pass the same check. A web action names
the game it was confirmed for, and a buy-in, quit or top-up may carry a client operation id
that makes a retry after a lost response a no-op.
"""

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from domain.entity.game import Game
from domain.entity.player_action import PlayerAction
from domain.entity.web_operation import WebOperation
from engine import begin_immediate
from utils import ensure_aware


@dataclass(frozen=True)
class GameRules:
    chip_count: int
    chip_value: float
    currency: str
    max_buyins: int = 10
    max_quit_chips: int = 60000

    @property
    def quit_step(self) -> int:
        return int(self.chip_count / self.chip_value / 2)

    def chips_to_money(self, chips: int) -> float:
        return chips / self.chip_count * self.chip_value


@dataclass(frozen=True)
class Actor:
    user_id: int
    name: str


class CashGameError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class PlayerLine:
    user_id: int
    name: str
    buyin_count: int = 0
    buyin_chips: int = 0
    buyin_amount: float = 0.0
    quit_count: int = 0
    quit_chips: int = 0
    quit_amount: float = 0.0
    last_action: str = "buyin"

    @property
    def in_game(self) -> bool:
        return self.last_action == "buyin"

    @property
    def balance(self) -> float:
        return self.quit_amount - self.buyin_amount


@dataclass
class GameState:
    game_id: int
    start_time: datetime
    duration_seconds: int
    bank_chips: int
    bank_amount: float
    players: list[PlayerLine] = field(default_factory=list)
    ludoman_chips: int = 0
    ludoman_amount: float = 0.0
    # True when the request repeated an operation already recorded, so nothing was written.
    replayed: bool = False


class CashGameService:
    def __init__(
        self,
        session_factory: Callable[[], Session],
        rules: GameRules,
        ludoman: Actor = Actor(999999999, "Ludoman"),
    ) -> None:
        self._session_factory = session_factory
        self.rules = rules
        self.ludoman = ludoman

    def current(self) -> GameState | None:
        with self._session_factory() as session:
            game = _active_game(session)
            return _state(session, game, self.ludoman.user_id) if game else None

    def start(self, actor: Actor) -> GameState:
        with self._session_factory() as session:
            begin_immediate(session)
            if _active_game(session):
                raise CashGameError("game_already_started", "Игра уже начата.")
            now = datetime.now(timezone.utc)
            game = Game(start_time=now)
            session.add(game)
            session.flush()
            session.add(_action(game.id, actor, "start_game", None, None, now))
            session.commit()
            return _state(session, game, self.ludoman.user_id)

    def buyin(
        self,
        actor: Actor,
        count: int = 1,
        game_id: int | None = None,
        operation_id: str | None = None,
    ) -> GameState:
        """Records `count` standard buy-ins in one go, so stats keep counting a buy-in as `chip_count`."""
        if not 1 <= count <= self.rules.max_buyins:
            raise CashGameError(
                "buyin_count_out_of_range",
                f"За раз можно закупиться от 1 до {self.rules.max_buyins} раз.",
            )
        with self._session_factory() as session:
            begin_immediate(session)
            game = _require_game(session, game_id)
            if _already_done(session, game, f"buyin:{actor.user_id}:{count}", operation_id):
                return replace(_state(session, game, self.ludoman.user_id), replayed=True)
            now = datetime.now(timezone.utc)
            session.add_all(
                _action(game.id, actor, "buyin", self.rules.chip_count, self.rules.chip_value, now)
                for _ in range(count)
            )
            session.commit()
            return _state(session, game, self.ludoman.user_id)

    def ludoman_buyin(
        self,
        actor: Actor,
        chips: int,
        game_id: int | None = None,
        operation_id: str | None = None,
    ) -> GameState:
        """Tops up the bank from the fake player when fewer buy-ins were recorded than chips on the table."""
        with self._session_factory() as session:
            begin_immediate(session)
            game = _require_game(session, game_id)
            if _already_done(session, game, f"ludoman:{actor.user_id}:{chips}", operation_id):
                return replace(_state(session, game, self.ludoman.user_id), replayed=True)
            if chips <= 0:
                raise CashGameError("chips_not_positive", "Укажите положительное количество фишек.")
            step = self.rules.quit_step
            if chips % step != 0:
                raise CashGameError("chips_not_multiple", f"Количество фишек должно быть кратно {step}.")
            session.add(
                _action(
                    game.id,
                    self.ludoman,
                    "buyin",
                    chips,
                    self.rules.chips_to_money(chips),
                    datetime.now(timezone.utc),
                )
            )
            session.commit()
            return _state(session, game, self.ludoman.user_id)

    def quit(
        self,
        actor: Actor,
        chips: int,
        game_id: int | None = None,
        operation_id: str | None = None,
    ) -> GameState:
        with self._session_factory() as session:
            begin_immediate(session)
            game = _require_game(session, game_id)
            if _already_done(session, game, f"quit:{actor.user_id}:{chips}", operation_id):
                return replace(_state(session, game, self.ludoman.user_id), replayed=True)
            if not _has_buyin(session, game.id, actor.user_id):
                raise CashGameError("no_buyin", "Нельзя выйти: у вас нет закупов в текущей игре.")
            if chips < 0:
                raise CashGameError("negative_chips", "Количество фишек не может быть меньше 0.")
            step = self.rules.quit_step
            if chips % step != 0:
                raise CashGameError("chips_not_multiple", f"Количество фишек должно быть кратно {step}.")
            if chips > self.rules.max_quit_chips:
                raise CashGameError(
                    "chips_exceed_max",
                    f"За один выход можно вывести не больше {self.rules.max_quit_chips} фишек.",
                )
            bank = _bank_chips(session, game.id)
            if chips > bank:
                raise CashGameError(
                    "chips_exceed_bank",
                    f"Количество фишек не может быть больше доступных в банке: {bank}.",
                )
            session.add(
                _action(
                    game.id,
                    actor,
                    "quit",
                    chips,
                    self.rules.chips_to_money(chips),
                    datetime.now(timezone.utc),
                )
            )
            session.commit()
            return _state(session, game, self.ludoman.user_id)

    def end(self, actor: Actor, game_id: int | None = None) -> GameState:
        with self._session_factory() as session:
            begin_immediate(session)
            game = _require_game(session, game_id)
            now = datetime.now(timezone.utc)
            game.end_time = now
            session.add(_action(game.id, actor, "end_game", None, None, now))
            session.commit()
            return _state(session, game, self.ludoman.user_id)


def _active_game(session: Session) -> Game | None:
    return session.query(Game).filter_by(end_time=None).order_by(Game.id.desc()).first()


def _require_game(session: Session, expected_id: int | None = None) -> Game:
    """The active game; with `expected_id`, only if it is still the game the player confirmed for."""
    game = _active_game(session)
    if game is None:
        raise CashGameError("no_active_game", "Сейчас нет активной игры.")
    if expected_id is not None and game.id != expected_id:
        raise CashGameError(
            "game_changed", "Игра сменилась, пока было открыто подтверждение. Проверьте и повторите."
        )
    return game


def _already_done(session: Session, game: Game, request: str, operation_id: str | None) -> bool:
    """Registers the operation id in the action's transaction; True if it was recorded before.

    `request` is `action:user_id:amount`: an id reused for a different request is refused,
    otherwise the client would take the old result for the new amount.
    """
    if not operation_id:
        return False
    done = session.get(WebOperation, operation_id)
    if done is not None:
        if (done.game_id, done.action) != (game.id, request):
            raise CashGameError(
                "operation_mismatch",
                "Эта операция уже записана с другими данными. Проверьте свою строку и повторите.",
            )
        return True
    session.add(WebOperation(id=operation_id, game_id=game.id, action=request))
    return False


def _has_buyin(session: Session, game_id: int, user_id: int) -> bool:
    return (
        session.query(PlayerAction.id)
        .filter_by(game_id=game_id, user_id=user_id, action="buyin")
        .first()
        is not None
    )


def _sum_chips(session: Session, game_id: int, action: str) -> int:
    return (
        session.query(func.coalesce(func.sum(PlayerAction.chips), 0))
        .filter_by(game_id=game_id, action=action)
        .scalar()
        or 0
    )


def _bank_chips(session: Session, game_id: int) -> int:
    return _sum_chips(session, game_id, "buyin") - _sum_chips(session, game_id, "quit")


def _action(
    game_id: int, actor: Actor, action: str, chips: int | None, amount: float | None, at: datetime
) -> PlayerAction:
    return PlayerAction(
        game_id=game_id,
        user_id=actor.user_id,
        username=actor.name,
        action=action,
        chips=chips,
        amount=amount,
        timestamp=at,
    )


def _state(session: Session, game: Game, ludoman_id: int) -> GameState:
    actions = (
        session.query(PlayerAction)
        .filter(PlayerAction.game_id == game.id, PlayerAction.action.in_(("buyin", "quit")))
        .order_by(PlayerAction.timestamp.asc(), PlayerAction.id.asc())
        .all()
    )
    lines: dict[int, PlayerLine] = {}
    for action in actions:
        line = lines.setdefault(action.user_id, PlayerLine(action.user_id, ""))
        # The latest stored name wins, as in the stats list.
        if action.username:
            line.name = action.username
        line.last_action = action.action
        if action.action == "buyin":
            line.buyin_count += 1
            line.buyin_chips += action.chips or 0
            line.buyin_amount += action.amount or 0.0
        else:
            line.quit_count += 1
            line.quit_chips += action.chips or 0
            line.quit_amount += action.amount or 0.0
    for line in lines.values():
        line.name = line.name or str(line.user_id)

    start = ensure_aware(game.start_time)
    end = ensure_aware(game.end_time) if game.end_time else datetime.now(timezone.utc)
    bank_chips = sum(l.buyin_chips for l in lines.values()) - sum(l.quit_chips for l in lines.values())
    bank_amount = sum(l.buyin_amount for l in lines.values()) - sum(l.quit_amount for l in lines.values())
    # Ludoman's chips are in the bank, but he is not a player and never quits
    ludoman = lines.pop(ludoman_id, None)
    return GameState(
        game_id=game.id,
        start_time=start,
        duration_seconds=max(0, int((end - start).total_seconds())),
        bank_chips=bank_chips,
        bank_amount=round(bank_amount, 2),
        players=list(lines.values()),
        ludoman_chips=ludoman.buyin_chips if ludoman else 0,
        ludoman_amount=round(ludoman.buyin_amount, 2) if ludoman else 0.0,
    )
