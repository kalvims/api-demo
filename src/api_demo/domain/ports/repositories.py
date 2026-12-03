from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from api_demo.domain.entities import ColetaExecucao, Orgao, ResultadoColeta, Viagem
from api_demo.domain.ports.pagination import Page, PageRequest


@dataclass(frozen=True, slots=True)
class ViagemFiltros:
    """Critérios de consulta de viagens já persistidas."""

    orgao_siafi: str | None = None
    ano: int | None = None
    situacao: str | None = None
    beneficiario: str | None = None
    cpf: str | None = None
    data_inicio_de: date | None = None
    data_inicio_ate: date | None = None
    valor_total_min: Decimal | None = None
    ordenar_por: str = "data_inicio_afastamento"
    decrescente: bool = True


class ViagemRepository(ABC):
    """Persistência de viagens."""

    @abstractmethod
    def upsert_many(self, viagens: list[Viagem]) -> ResultadoColeta:
        """Insere ou atualiza viagens usando `id_externo` como chave natural."""

    @abstractmethod
    def buscar_por_id_externo(self, id_externo: int) -> Viagem | None: ...

    @abstractmethod
    def listar(self, filtros: ViagemFiltros, pagina: PageRequest) -> Page[Viagem]: ...

    @abstractmethod
    def estatisticas(self) -> dict[str, Any]:
        """Agregações consolidadas (totais e quebra por órgão)."""


class OrgaoRepository(ABC):
    """Persistência de órgãos."""

    @abstractmethod
    def listar(self) -> list[Orgao]: ...

    @abstractmethod
    def buscar_por_codigo(self, codigo_siafi: str) -> Orgao | None: ...


class ColetaExecucaoRepository(ABC):
    """Persistência do histórico de execuções da coleta."""

    @abstractmethod
    def registrar(self, execucao: ColetaExecucao) -> ColetaExecucao: ...

    @abstractmethod
    def atualizar(self, execucao: ColetaExecucao) -> ColetaExecucao: ...

    @abstractmethod
    def listar_recentes(self, limite: int = 20) -> list[ColetaExecucao]: ...
