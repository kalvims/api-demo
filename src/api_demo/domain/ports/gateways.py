from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from api_demo.domain.entities import Viagem


class ViagensGateway(ABC):
    """Acesso à fonte externa de viagens a serviço (Portal da Transparência).

    Espelha os três endpoints de *Viagens a serviço* da API de origem.
    """

    @abstractmethod
    def consultar_por_periodo(
        self,
        *,
        codigo_orgao: str,
        data_ida_de: date,
        data_ida_ate: date,
        data_retorno_de: date,
        data_retorno_ate: date,
        pagina: int = 1,
    ) -> list[Viagem]:
        """`GET /api-de-dados/viagens`"""

    @abstractmethod
    def consultar_por_cpf(self, *, cpf: str, pagina: int = 1) -> list[Viagem]:
        """`GET /api-de-dados/viagens-por-cpf`"""

    @abstractmethod
    def consultar_por_id(self, id_externo: int) -> Viagem | None:
        """`GET /api-de-dados/viagens/{id}`"""
