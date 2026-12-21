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
