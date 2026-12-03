"""Composition root: monta as dependências concretas da aplicação.

É o único ponto que conhece, ao mesmo tempo, configuração, infraestrutura e
casos de uso — as demais camadas recebem tudo por injeção.
"""

from __future__ import annotations

from functools import cached_property

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from api_demo.application.use_cases import (
    ListarExecucoesColetaUseCase,
    ListarOrgaosUseCase,
    ListarViagensUseCase,
    ObterEstatisticasUseCase,
    ObterViagemUseCase,
    SincronizarViagemPorIdUseCase,
    SincronizarViagensPorCpfUseCase,
    SincronizarViagensUseCase,
)
from api_demo.domain.ports import UnitOfWork, ViagensGateway
from api_demo.infrastructure.config import Settings, get_settings
from api_demo.infrastructure.database import criar_engine, criar_session_factory
from api_demo.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from api_demo.infrastructure.http.portal_transparencia import (
    PortalTransparenciaClient,
    ViagensGatewayPortal,
)


class Container:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    # ── infraestrutura ───────────────────────────────────────────────────────

    @cached_property
    def engine(self) -> Engine:
        return criar_engine(self.settings.sqlalchemy_url, echo=self.settings.db_echo)

    @cached_property
    def session_factory(self) -> sessionmaker[Session]:
        return criar_session_factory(self.engine)

    @cached_property
    def portal_client(self) -> PortalTransparenciaClient:
        return PortalTransparenciaClient(
            api_key=self.settings.portal_api_key,
            base_url=self.settings.portal_base_url,
            timeout_seconds=self.settings.portal_timeout_seconds,
            request_delay_seconds=self.settings.portal_request_delay_seconds,
        )

    @cached_property
    def gateway(self) -> ViagensGateway:
        return ViagensGatewayPortal(self.portal_client)

    def unit_of_work(self) -> UnitOfWork:
        """Nova Unit of Work por operação (não compartilha sessão entre requisições)."""
        return SqlAlchemyUnitOfWork(self.session_factory)

    # ── casos de uso: consulta (API REST) ────────────────────────────────────

    def listar_viagens(self) -> ListarViagensUseCase:
        return ListarViagensUseCase(self.unit_of_work())

    def obter_viagem(self) -> ObterViagemUseCase:
        return ObterViagemUseCase(self.unit_of_work())

    def obter_estatisticas(self) -> ObterEstatisticasUseCase:
        return ObterEstatisticasUseCase(self.unit_of_work())

    def listar_orgaos(self) -> ListarOrgaosUseCase:
        return ListarOrgaosUseCase(self.unit_of_work())

    def listar_coletas(self) -> ListarExecucoesColetaUseCase:
        return ListarExecucoesColetaUseCase(self.unit_of_work())

    # ── casos de uso: coleta (serviço coletor) ───────────────────────────────

    def sincronizar_viagens(self) -> SincronizarViagensUseCase:
        return SincronizarViagensUseCase(
            gateway=self.gateway,
            uow=self.unit_of_work(),
            orgaos=self.settings.collector_orgaos,
            janela_dias=self.settings.collector_janela_dias,
            max_paginas=self.settings.collector_max_paginas,
        )

    def sincronizar_por_cpf(self) -> SincronizarViagensPorCpfUseCase:
        return SincronizarViagensPorCpfUseCase(gateway=self.gateway, uow=self.unit_of_work())

    def sincronizar_por_id(self) -> SincronizarViagemPorIdUseCase:
        return SincronizarViagemPorIdUseCase(gateway=self.gateway, uow=self.unit_of_work())

    def close(self) -> None:
        if "portal_client" in self.__dict__:
            self.portal_client.close()
        if "engine" in self.__dict__:
            self.engine.dispose()
