from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class EstatisticaOrgaoOut(BaseModel):
    codigo_siafi: str
    sigla: str | None = None
    nome: str | None = None
    total_viagens: int
    valor_total: Decimal


class EstatisticasOut(BaseModel):
    """Indicadores consolidados sobre as viagens armazenadas."""

    total_viagens: int
    valor_total: Decimal
    valor_total_diarias: Decimal
    valor_total_passagens: Decimal
    valor_medio_viagem: Decimal
    primeiro_afastamento: date | None = None
    ultimo_afastamento: date | None = None
    ultima_coleta_em: datetime | None = None
    por_orgao: list[EstatisticaOrgaoOut] = Field(
        default_factory=list, description="Dez órgãos com maior valor total"
    )

    @classmethod
    def de_dicionario(cls, dados: dict[str, Any]) -> EstatisticasOut:
        return cls.model_validate(dados)
