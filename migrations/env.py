"""Ambiente de execução das migrations do Alembic."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from api_demo.infrastructure.config import get_settings
from api_demo.infrastructure.database import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadados usados pelo `--autogenerate`.
target_metadata = Base.metadata


def _url() -> str:
    """URL do banco: `-x url=...` tem prioridade, depois as variáveis de ambiente."""
    forcada = context.get_x_argument(as_dictionary=True).get("url")
    return forcada or get_settings().sqlalchemy_url


def run_migrations_offline() -> None:
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # NullPool: a migration é um processo efêmero, não vale manter pool aberto.
    engine = create_engine(_url(), poolclass=pool.NullPool, future=True)

    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()

    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
