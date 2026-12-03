from __future__ import annotations

from typing import Any

from api_demo.domain.entities import Viagem
from api_demo.domain.exceptions import RecursoNaoEncontrado
from api_demo.domain.ports import Page, PageRequest, UnitOfWork, ViagemFiltros


class ListarViagensUseCase:
    """Lista viagens persistidas aplicando filtros e paginação."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self, filtros: ViagemFiltros, pagina: PageRequest) -> Page[Viagem]:
        with self._uow as uow:
            return uow.viagens.listar(filtros, pagina)


class ObterViagemUseCase:
    """Recupera uma viagem pelo identificador de origem (`id` do Portal)."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self, id_externo: int) -> Viagem:
        with self._uow as uow:
            viagem = uow.viagens.buscar_por_id_externo(id_externo)
        if viagem is None:
            raise RecursoNaoEncontrado("Viagem", id_externo)
        return viagem


class ObterEstatisticasUseCase:
    """Consolida indicadores sobre as viagens armazenadas."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self) -> dict[str, Any]:
        with self._uow as uow:
            return uow.viagens.estatisticas()
