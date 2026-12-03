from __future__ import annotations

from functools import lru_cache
from typing import Annotated
from urllib.parse import quote_plus

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração da aplicação, carregada de variáveis de ambiente / `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Banco de dados
    postgres_user: str = "api_demo"
    postgres_password: str = "api_demo"
    postgres_db: str = "api_demo"
    postgres_host: str = "db"
    postgres_port: int = 5432
    # Preenchido apenas quando se quer ignorar os campos acima (ex.: SQLite nos testes)
    database_url: str | None = None
    db_echo: bool = False

    # API do Portal da Transparência
    portal_api_key: str = ""
    portal_base_url: str = "https://api.portaldatransparencia.gov.br"
    portal_timeout_seconds: float = 30.0
    portal_request_delay_seconds: float = 0.2

    # Serviço coletor
    # `NoDecode`: sem isso o pydantic-settings tentaria fazer JSON-decode do valor
    # vindo do ambiente; aqui o formato aceito é a lista separada por vírgula.
    collector_orgaos: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["26000"])
    # A API de origem recusa períodos maiores que 1 mês (ver JanelaColeta).
    collector_janela_dias: int = Field(default=30, ge=1, le=30)
    collector_max_paginas: int = Field(default=5, ge=1, le=500)
    collector_interval_minutes: int = Field(default=60, ge=1)
    collector_run_on_startup: bool = True

    # Aplicação
    log_level: str = "INFO"
    api_port: int = 8000

    @field_validator("collector_orgaos", mode="before")
    @classmethod
    def _parse_orgaos(cls, valor: object) -> object:
        """Aceita `COLLECTOR_ORGAOS=26000,36000` (lista separada por vírgula)."""
        if isinstance(valor, str):
            return [codigo.strip() for codigo in valor.split(",") if codigo.strip()]
        return valor

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalizar_log_level(cls, valor: object) -> object:
        return valor.upper() if isinstance(valor, str) else valor

    @property
    def sqlalchemy_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg://{quote_plus(self.postgres_user)}:"
            f"{quote_plus(self.postgres_password)}@"
            f"{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    """Instância única de configuração (cacheada por processo)."""
    return Settings()
