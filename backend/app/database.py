"""SQLite connection, session helpers and table creation."""
import asyncio

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

# check_same_thread=False because sessions are used from worker threads.
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    from app import models  # noqa: F401  (registers the tables)

    Base.metadata.create_all(engine)


def get_db():
    """FastAPI dependency: one session per request."""
    with SessionLocal() as db:
        yield db


async def run_db(func, *args):
    """Run a blocking database function in a worker thread so the event loop never waits on disk.

    `func` receives a fresh session as its first argument.
    """

    def call():
        with SessionLocal() as db:
            return func(db, *args)

    return await asyncio.to_thread(call)
