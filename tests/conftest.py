from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from api_demo.container import Container
from api_demo.domain.ports import UnitOfWork
from api_demo.infrastructure.config import Settings
from api_demo.infrastructure.database import Base, criar_session_factory
from api_demo.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork


@pytest.fixture
def engine() -> Iterator[Engine]:
    """SQLite em memória compartilhado entre sessões (`StaticPool`).

    Mantém os testes rápidos e sem dependência externa; o esquema é criado a
    partir dos mesmos modelos que alimentam as migrations.
    """
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> sessionmaker[Session]:
    return criar_session_factory(engine)


@pytest.fixture
def uow(session_factory: sessionmaker[Session]) -> UnitOfWork:
    return SqlAlchemyUnitOfWork(session_factory)


@pytest.fixture
def settings() -> Settings:
    return Settings(
        database_url="sqlite+pysqlite:///:memory:",
        portal_api_key="chave-de-teste",
        collector_orgaos=["26000"],
        collector_janela_dias=7,
        collector_max_paginas=3,
    )


@pytest.fixture
def container(settings: Settings, engine: Engine, session_factory: sessionmaker[Session]):
    """Container apontado para o banco de teste (sobrescreve as `cached_property`)."""
    container = Container(settings)
    container.__dict__["engine"] = engine
    container.__dict__["session_factory"] = session_factory
    return container


@pytest.fixture
def client(container: Container) -> Iterator[TestClient]:
    from api_demo.presentation.main import create_app

    app = create_app(container)
    with TestClient(app) as cliente:
        yield cliente
