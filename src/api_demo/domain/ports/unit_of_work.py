from __future__ import annotations

from abc import ABC, abstractmethod
from types import TracebackType

from api_demo.domain.ports.repositories import (
    ColetaExecucaoRepository,
    OrgaoRepository,
    ViagemRepository,
)


class UnitOfWork(ABC):
    """Agrupa repositórios em uma única transação.

    Usado como context manager: um `with` que termina sem exceção e sem
    `commit()` explícito faz rollback, evitando persistência acidental.
    """

    viagens: ViagemRepository
    orgaos: OrgaoRepository
    coletas: ColetaExecucaoRepository

    def __enter__(self) -> UnitOfWork:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.rollback()

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...
