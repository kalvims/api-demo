from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class StatusColeta(StrEnum):
    EM_ANDAMENTO = "em_andamento"
    SUCESSO = "sucesso"
    PARCIAL = "parcial"
    ERRO = "erro"


@dataclass(frozen=True, slots=True)
class ResultadoColeta:
    """Resultado da persistência de um lote de viagens."""

    inseridos: int = 0
    atualizados: int = 0

    @property
    def total(self) -> int:
        return self.inseridos + self.atualizados

    def __add__(self, other: ResultadoColeta) -> ResultadoColeta:
        return ResultadoColeta(
            inseridos=self.inseridos + other.inseridos,
            atualizados=self.atualizados + other.atualizados,
        )


@dataclass(slots=True)
class ColetaExecucao:
    """Registro de auditoria de uma execução da rotina de coleta."""

    id: int | None = None
    iniciado_em: datetime = field(default_factory=lambda: datetime.now(UTC))
    finalizado_em: datetime | None = None
    status: StatusColeta = StatusColeta.EM_ANDAMENTO
    orgaos_consultados: list[str] = field(default_factory=list)
    data_ida_de: str | None = None
    data_ida_ate: str | None = None
    paginas_lidas: int = 0
    registros_recebidos: int = 0
    registros_inseridos: int = 0
    registros_atualizados: int = 0
    mensagem_erro: str | None = None

    def concluir(self, status: StatusColeta, mensagem_erro: str | None = None) -> None:
        self.status = status
        self.mensagem_erro = mensagem_erro
        self.finalizado_em = datetime.now(UTC)

    @property
    def duracao_segundos(self) -> float | None:
        if not self.finalizado_em:
            return None
        return (self.finalizado_em - self.iniciado_em).total_seconds()
