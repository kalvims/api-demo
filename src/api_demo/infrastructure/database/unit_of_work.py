from __future__ import annotations

from types import TracebackType

from sqlalchemy.orm import Session, sessionmaker

from api_demo.domain.ports import UnitOfWork
from api_demo.infrastructure.database.repositories import (
    ColetaExecucaoRepositorySQLAlchemy,
    OrgaoRepositorySQLAlchemy,
    ViagemRepositorySQLAlchemy,
)


class SqlAlchemyUnitOfWork(UnitOfWork):
    """Abre uma sessão (e um conjunto novo de repositórios) por bloco `with`."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None

    def __enter__(self) -> SqlAlchemyUnitOfWork:
        self._session = self._session_factory()
        self.orgaos = OrgaoRepositorySQLAlchemy(self._session)
        self.viagens = ViagemRepositorySQLAlchemy(self._session, self.orgaos)
        self.coletas = ColetaExecucaoRepositorySQLAlchemy(self._session)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        try:
            self.rollback()  # no-op depois de um commit; descarta alterações não confirmadas
        finally:
            if self._session is not None:
                self._session.close()
                self._session = None

    @property
    def session(self) -> Session:
        if self._session is None:
            raise RuntimeError("UnitOfWork usado fora de um bloco 'with'")
        return self._session

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        if self._session is not None:
            self._session.rollback()
