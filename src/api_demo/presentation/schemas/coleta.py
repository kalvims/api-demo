from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from api_demo.domain.entities import ColetaExecucao, StatusColeta


class ColetaExecucaoOut(BaseModel):
    """Execução da rotina de coleta (auditoria do pipeline)."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    status: StatusColeta
    iniciado_em: datetime
    finalizado_em: datetime | None = None
    duracao_segundos: float | None = None
    orgaos_consultados: list[str] = Field(default_factory=list)
    data_ida_de: str | None = Field(default=None, examples=["01/11/2026"])
    data_ida_ate: str | None = Field(default=None, examples=["01/12/2026"])
    paginas_lidas: int
    registros_recebidos: int
    registros_inseridos: int
    registros_atualizados: int
    mensagem_erro: str | None = None

    @classmethod
    def de_entidade(cls, execucao: ColetaExecucao) -> ColetaExecucaoOut:
        return cls.model_validate(execucao)
