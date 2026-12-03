from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def criar_engine(url: str, *, echo: bool = False) -> Engine:
    """Engine com `pool_pre_ping` — reciclar conexões derrubadas pelo Postgres."""
    return create_engine(url, echo=echo, pool_pre_ping=True, future=True)


def criar_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
