from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session as OrmSession, declarative_base, sessionmaker

Base = declarative_base()
Engine = create_engine("sqlite:///poker_bot.db")
Session = sessionmaker(bind=Engine)
session = Session()


def begin_immediate(db: OrmSession) -> None:
    """Takes SQLite's write lock before the first read.

    The bot and the API are separate processes: without it both can pass the same bank
    check and then both write. Call it first in the session, before any query.
    """
    db.connection().exec_driver_sql("BEGIN IMMEDIATE")


@contextmanager
def write_transaction(db: OrmSession) -> Iterator[None]:
    """One write transaction on a long-lived session: commits at the end, rolls back on error.

    Do not call Telegram inside: the block holds SQLite's write lock.
    """
    # Drops what earlier reads left in the session: another process may have changed it.
    db.rollback()
    begin_immediate(db)
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise
