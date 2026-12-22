from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from engine import Base


class WebOperation(Base):
    """A web action already recorded: a retry with the same client id must not write again."""

    __tablename__ = "web_operations"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    game_id: Mapped[int] = mapped_column(Integer, nullable=False)
    # `action:user_id:amount`, compared when the id comes again
    action: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
