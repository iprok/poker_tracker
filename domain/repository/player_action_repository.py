from typing import List

from domain.entity.player_action import PlayerAction
from domain.repository.base_repository import BaseRepository
from sqlalchemy.orm import aliased
from sqlalchemy import or_, func
from domain.model.user_info_entity import UserInfoEntity


class PlayerActionRepository(BaseRepository):
    def __init__(self, db):
        super().__init__(db)
        self.model = PlayerAction

    def add_buyin(
        self,
        game_id: int,
        user_id: int,
        username: str | None,
        chips: int,
        amount: float,
    ) -> None:
        """Flush a buy-in; the caller owns commit and rollback."""
        self.db.add(
            PlayerAction(
                game_id=game_id,
                user_id=user_id,
                username=username,
                action="buyin",
                chips=chips,
                amount=amount,
            )
        )
        self.db.flush()

    def get_game_buyin_totals(self, game_id: int, user_id: int) -> tuple[int, float]:
        count, total = (
            self.db.query(func.count(PlayerAction.id), func.sum(PlayerAction.amount))
            .filter_by(game_id=game_id, user_id=user_id, action="buyin")
            .one()
        )
        return count, total or 0.0

    def find_actions_by_game(self, game_id) -> List[PlayerAction]:
        return (
            self.db.query(PlayerAction)
            .filter(
                PlayerAction.game_id == game_id,
                or_(PlayerAction.action == "buyin", PlayerAction.action == "quit"),
            )
            .all()
        )

    def user_has_actions_in_game(self, user_id: int, game_id: int) -> bool:
        return (
            self.db.query(self.model)
            .filter_by(user_id=user_id, game_id=game_id)
            .limit(1)
            .first()
            is not None
        )

    def count_distinct_games_by_user(self, user_id: int) -> int:
        return (
            self.db.query(func.count(func.distinct(self.model.game_id)))
            .filter_by(user_id=user_id)
            .scalar()
            or 0
        )

    def get_total_buyin_amount(self, user_id: int) -> float:
        return (
            self.db.query(func.coalesce(func.sum(self.model.amount), 0))
            .filter_by(user_id=user_id, action="buyin")
            .scalar()
            or 0
        )

    def get_total_quit_amount(self, user_id: int) -> float:
        return (
            self.db.query(func.coalesce(func.sum(self.model.amount), 0))
            .filter_by(user_id=user_id, action="quit")
            .scalar()
            or 0
        )

    def get_buyin_count(self, user_id: int) -> int:
        return (
            self.db.query(func.count(self.model.id))
            .filter_by(user_id=user_id, action="buyin")
            .scalar()
            or 0
        )

    def get_distinct_users(self) -> list[UserInfoEntity]:
        subquery = (
            self.db.query(
                PlayerAction.user_id,
                func.max(PlayerAction.timestamp).label("latest_time"),
            )
            .group_by(PlayerAction.user_id)
            .subquery()
        )

        # Присоединяем к подзапросу полную таблицу
        alias_action = aliased(PlayerAction)
        rows = (
            self.db.query(alias_action.user_id, alias_action.username)
            .join(
                subquery,
                (alias_action.user_id == subquery.c.user_id)
                & (alias_action.timestamp == subquery.c.latest_time),
            )
            .all()
        )

        # One multi buy-in writes several rows with the same timestamp: keep one row per player
        users: dict[int, UserInfoEntity] = {}
        for user_id, username in rows:
            users.setdefault(user_id, UserInfoEntity(user_id=user_id, username=username))
        return list(users.values())

    def get_all_user_actions(self, user_id: int) -> List[PlayerAction]:
        return (
            self.db.query(self.model)
            .filter_by(user_id=user_id)
            .order_by(self.model.timestamp.asc())
            .all()
        )
