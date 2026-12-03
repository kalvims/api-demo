from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from api_demo.domain.entities.orgao import Orgao


@dataclass(slots=True)
class Viagem:
    """Viagem a serviço paga com recursos públicos federais.

    `id_externo` é o identificador atribuído pelo Portal da Transparência e é a
    chave natural usada para deduplicar/atualizar os registros a cada coleta.
    """

    id_externo: int
    pcdp: str | None = None
    num_pcdp: str | None = None
    ano: int | None = None
    situacao: str | None = None
    tipo_viagem: str | None = None
    motivo: str | None = None
    urgencia_viagem: str | None = None
    justificativa_urgente: str | None = None

    beneficiario_nome: str | None = None
    beneficiario_cpf: str | None = None
    cargo_descricao: str | None = None
    funcao_descricao: str | None = None

    orgao: Orgao | None = None
    orgao_pagamento: Orgao | None = None
    unidade_gestora_nome: str | None = None
    unidade_gestora_codigo: str | None = None

    data_inicio_afastamento: date | None = None
    data_fim_afastamento: date | None = None

    valor_diarias: Decimal = Decimal("0")
    valor_passagens: Decimal = Decimal("0")
    valor_devolucao: Decimal = Decimal("0")
    valor_restituicao: Decimal = Decimal("0")
    valor_taxa_agenciamento: Decimal = Decimal("0")
    valor_multa: Decimal = Decimal("0")
    valor_total: Decimal = Decimal("0")

    payload_bruto: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.id_externo is None:
            raise ValueError("id_externo é obrigatório")
        if (
            self.data_inicio_afastamento
            and self.data_fim_afastamento
            and self.data_fim_afastamento < self.data_inicio_afastamento
        ):
            raise ValueError(
                f"viagem {self.id_externo}: data de fim anterior à data de início do afastamento"
            )

    @property
    def duracao_dias(self) -> int | None:
        """Duração do afastamento em dias (inclusive)."""
        if not (self.data_inicio_afastamento and self.data_fim_afastamento):
            return None
        return (self.data_fim_afastamento - self.data_inicio_afastamento).days + 1
