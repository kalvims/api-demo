from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# JSONB no PostgreSQL (indexável), JSON genérico nos demais bancos (SQLite nos testes).
JSONType = JSON().with_variant(JSONB(), "postgresql")

VALOR = Numeric(15, 2)


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class OrgaoModel(TimestampMixin, Base):
    """Dimensão de órgãos, deduplicada pelo código SIAFI."""

    __tablename__ = "orgaos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo_siafi: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    nome: Mapped[str | None] = mapped_column(String(255))
    sigla: Mapped[str | None] = mapped_column(String(50))
    cnpj: Mapped[str | None] = mapped_column(String(20))
    descricao_poder: Mapped[str | None] = mapped_column(String(100))

    def __repr__(self) -> str:  # pragma: no cover - auxílio a debug
        return f"<Orgao {self.codigo_siafi} {self.sigla or self.nome}>"


class ViagemModel(TimestampMixin, Base):
    """Fato: uma viagem a serviço, identificada pelo `id` da API de origem."""

    __tablename__ = "viagens"
    __table_args__ = (
        CheckConstraint(
            "data_fim_afastamento IS NULL"
            " OR data_inicio_afastamento IS NULL"
            " OR data_fim_afastamento >= data_inicio_afastamento",
            name="ck_viagens_periodo_afastamento",
        ),
        Index("ix_viagens_orgao_ano", "orgao_id", "ano"),
        Index("ix_viagens_inicio_afastamento", "data_inicio_afastamento"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Chave natural vinda do Portal da Transparência: base do upsert idempotente.
    id_externo: Mapped[int] = mapped_column(BigInteger, nullable=False, unique=True, index=True)

    pcdp: Mapped[str | None] = mapped_column(String(60), index=True)
    num_pcdp: Mapped[str | None] = mapped_column(String(60))
    ano: Mapped[int | None] = mapped_column(Integer, index=True)
    situacao: Mapped[str | None] = mapped_column(String(100), index=True)
    tipo_viagem: Mapped[str | None] = mapped_column(String(100))
    motivo: Mapped[str | None] = mapped_column(Text)
    urgencia_viagem: Mapped[str | None] = mapped_column(String(50))
    justificativa_urgente: Mapped[str | None] = mapped_column(Text)

    beneficiario_nome: Mapped[str | None] = mapped_column(String(255), index=True)
    beneficiario_cpf: Mapped[str | None] = mapped_column(String(20), index=True)
    cargo_descricao: Mapped[str | None] = mapped_column(String(255))
    funcao_descricao: Mapped[str | None] = mapped_column(String(255))

    orgao_id: Mapped[int | None] = mapped_column(
        ForeignKey("orgaos.id", ondelete="RESTRICT"), index=True
    )
    orgao_pagamento_id: Mapped[int | None] = mapped_column(
        ForeignKey("orgaos.id", ondelete="RESTRICT")
    )
    unidade_gestora_codigo: Mapped[str | None] = mapped_column(String(50))
    unidade_gestora_nome: Mapped[str | None] = mapped_column(String(255))

    data_inicio_afastamento: Mapped[date | None] = mapped_column(Date)
    data_fim_afastamento: Mapped[date | None] = mapped_column(Date)

    valor_diarias: Mapped[Decimal] = mapped_column(VALOR, nullable=False, default=Decimal("0"))
    valor_passagens: Mapped[Decimal] = mapped_column(VALOR, nullable=False, default=Decimal("0"))
    valor_devolucao: Mapped[Decimal] = mapped_column(VALOR, nullable=False, default=Decimal("0"))
    valor_restituicao: Mapped[Decimal] = mapped_column(VALOR, nullable=False, default=Decimal("0"))
    valor_taxa_agenciamento: Mapped[Decimal] = mapped_column(
        VALOR, nullable=False, default=Decimal("0")
    )
    valor_multa: Mapped[Decimal] = mapped_column(VALOR, nullable=False, default=Decimal("0"))
    valor_total: Mapped[Decimal] = mapped_column(
        VALOR, nullable=False, default=Decimal("0"), index=True
    )

    # Resposta original preservada para auditoria/reprocessamento.
    payload_bruto: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    coletado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    orgao: Mapped[OrgaoModel | None] = relationship(foreign_keys=[orgao_id], lazy="joined")
    orgao_pagamento: Mapped[OrgaoModel | None] = relationship(
        foreign_keys=[orgao_pagamento_id], lazy="joined"
    )

    def __repr__(self) -> str:  # pragma: no cover - auxílio a debug
        return f"<Viagem id_externo={self.id_externo} pcdp={self.pcdp}>"


class ColetaExecucaoModel(Base):
    """Auditoria das execuções da rotina de coleta."""

    __tablename__ = "coleta_execucoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    iniciado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finalizado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    orgaos_consultados: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    data_ida_de: Mapped[str | None] = mapped_column(String(10))
    data_ida_ate: Mapped[str | None] = mapped_column(String(10))
    paginas_lidas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    registros_recebidos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    registros_inseridos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    registros_atualizados: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mensagem_erro: Mapped[str | None] = mapped_column(Text)

    def __repr__(self) -> str:  # pragma: no cover - auxílio a debug
        return f"<ColetaExecucao {self.id} {self.status}>"
