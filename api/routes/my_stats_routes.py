"""The signed-in player's own results: finished tournaments with place and field size."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from api.auth.tokens import SessionUser
from domain.entity.player import Player
from domain.entity.player_tournament_action import PlayerTournamentAction
from domain.entity.tournament import Tournament

MAX_TOURNAMENTS = 500


class MyTournamentOut(BaseModel):
    tournament_id: int
    start_time: datetime | None
    end_time: datetime
    rank: int
    total_players: int
    duration_seconds: int | None


class MyTournamentsOut(BaseModel):
    tournaments: list[MyTournamentOut]


def build_my_stats_router(
    session_factory: sessionmaker[Session], user_dependency: Any
) -> APIRouter:
    router = APIRouter(prefix="/api/stats/me", tags=["Statistics"])
    CurrentUser = Annotated[SessionUser, user_dependency]

    @router.get("/tournaments")
    def my_tournaments(user: CurrentUser) -> MyTournamentsOut:
        field_size = (
            select(func.count(PlayerTournamentAction.id))
            .where(PlayerTournamentAction.tournament_id == Tournament.id)
            .correlate(Tournament)
            .scalar_subquery()
        )
        query = (
            select(
                Tournament.id,
                Tournament.start_time,
                Tournament.end_time,
                PlayerTournamentAction.rank,
                field_size,
                PlayerTournamentAction.duration_seconds,
            )
            .join(PlayerTournamentAction, PlayerTournamentAction.tournament_id == Tournament.id)
            .join(Player, Player.id == PlayerTournamentAction.player_id)
            .where(
                Player.telegram_id == user.telegram_id,
                Tournament.end_time.is_not(None),
                PlayerTournamentAction.rank.is_not(None),
            )
            .order_by(Tournament.end_time.desc())
            .limit(MAX_TOURNAMENTS)
        )
        with session_factory() as session:
            rows = session.execute(query).all()
        return MyTournamentsOut(
            tournaments=[
                MyTournamentOut(
                    tournament_id=tid,
                    start_time=start,
                    end_time=end,
                    rank=rank,
                    total_players=total,
                    duration_seconds=duration,
                )
                for tid, start, end, rank, total, duration in rows
            ]
        )

    return router
