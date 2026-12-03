from __future__ import annotations

from api_demo.domain.entities import Orgao
from api_demo.domain.ports import UnitOfWork


class ListarOrgaosUseCase:
    """Lista os órgãos já identificados pelas coletas."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(self) -> list[Orgao]:
        with self._uow as uow:
            return uow.orgaos.listar()
