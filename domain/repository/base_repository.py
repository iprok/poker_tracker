from sqlalchemy.orm import Session
from abc import ABC


class BaseRepository(ABC):
    """Repositories only flush: the caller owns the transaction and commits it once, so the
    write lock taken before a use case's checks is held until its last write."""

    db: Session

    def __init__(self, db: Session):
        self.db = db
        self.model = None  # позже будет переопределён в потомках

    def save(self, model):
        self.db.add(model)
        self.db.flush()

    def delete(self, model):
        self.db.delete(model)
        self.db.flush()
