"""Club analytics over the cash-game history."""

from datetime import date
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from cachetools import TTLCache
from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from domain.entity.player_action import PlayerAction
from domain.service.club_stats_service import BUYIN, QUIT, ActionRow, build_club_stats


def build_club_router(
    session_factory: sessionmaker[Session],
    tz: ZoneInfo,
    currency: str,
    ludoman_id: int,
    hidden_ids: frozenset[int] = frozenset(),
    cache_seconds: int = 60,
) -> APIRouter:
    router = APIRouter(prefix="/api/club", tags=["Club"])
    # Whole-history aggregation reads every buy-in and quit: keep it off the hot path of polling tabs.
    cache: TTLCache[tuple[date | None, date | None], dict[str, Any]] = TTLCache(
        maxsize=32, ttl=cache_seconds
    )

    def load() -> list[ActionRow]:
        query = select(
            PlayerAction.game_id,
            PlayerAction.user_id,
            PlayerAction.username,
            PlayerAction.action,
            PlayerAction.chips,
            PlayerAction.amount,
            PlayerAction.timestamp,
        ).where(PlayerAction.action.in_((BUYIN, QUIT)))
        with session_factory() as session:
            return [ActionRow(*row) for row in session.execute(query)]

    @router.get("")
    def club(
        date_from: Annotated[date | None, Query(alias="from")] = None,
        date_to: Annotated[date | None, Query(alias="to")] = None,
    ) -> dict[str, Any]:
        if date_from and date_to and date_from > date_to:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                {"code": "invalid_period", "message": "Начало периода позже конца."},
            )
        key = (date_from, date_to)
        if key not in cache:
            stats = build_club_stats(load(), tz, ludoman_id, hidden_ids, date_from, date_to)
            cache[key] = {"currency": currency, **stats}
        return cache[key]

    return router
