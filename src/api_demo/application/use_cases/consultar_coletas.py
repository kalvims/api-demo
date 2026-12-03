from __future__ import annotations

from api_demo.domain.entities import ColetaExecucao
from api_demo.domain.ports import UnitOfWork


class ListarExecucoesColetaUseCase:
    """Expõe o histórico de execuções da rotina de coleta (observabilidade)."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self, limite: int = 20) -> list[ColetaExecucao]:
        with self._uow as uow:
            return uow.coletas.listar_recentes(limite)
