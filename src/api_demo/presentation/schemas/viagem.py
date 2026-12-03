from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from api_demo.domain.entities import Viagem
from api_demo.presentation.schemas.orgao import OrgaoOut


class ViagemOut(BaseModel):
    """Viagem a serviço como exposta pela API de consulta."""

    model_config = ConfigDict(from_attributes=True)

    id_externo: int = Field(description="Identificador da viagem no Portal da Transparência")
    pcdp: str | None = Field(
        default=None, description="Proposta de Concessão de Diárias e Passagens"
    )
    num_pcdp: str | None = None
    ano: int | None = None
    situacao: str | None = Field(default=None, examples=["Realizada"])
    tipo_viagem: str | None = None
    motivo: str | None = None
    urgencia_viagem: str | None = None
    justificativa_urgente: str | None = None

    beneficiario_nome: str | None = None
    beneficiario_cpf: str | None = Field(
        default=None,
        description="CPF parcialmente mascarado pela fonte de origem",
        examples=["***.456.789-**"],
    )
    cargo_descricao: str | None = None
    funcao_descricao: str | None = None

    orgao: OrgaoOut | None = None
    orgao_pagamento: OrgaoOut | None = None
    unidade_gestora_codigo: str | None = None
    unidade_gestora_nome: str | None = None

    data_inicio_afastamento: date | None = None
    data_fim_afastamento: date | None = None
    duracao_dias: int | None = Field(default=None, description="Dias de afastamento (inclusive)")

    valor_diarias: Decimal
    valor_passagens: Decimal
    valor_devolucao: Decimal
    valor_restituicao: Decimal
    valor_taxa_agenciamento: Decimal
    valor_multa: Decimal
    valor_total: Decimal

    @classmethod
    def de_entidade(cls, viagem: Viagem) -> ViagemOut:
        return cls.model_validate(viagem)
