from __future__ import annotations

import logging
from datetime import date
from typing import Any

from api_demo.domain.entities import Viagem
from api_demo.domain.exceptions import FonteExternaError
from api_demo.domain.ports import ViagensGateway
from api_demo.infrastructure.http.portal_transparencia.client import PortalTransparenciaClient
from api_demo.infrastructure.http.portal_transparencia.mappers import viagem_de_dto

logger = logging.getLogger(__name__)

ROTA_VIAGENS = "/api-de-dados/viagens"
ROTA_VIAGENS_POR_CPF = "/api-de-dados/viagens-por-cpf"

FORMATO_DATA_ORIGEM = "%d/%m/%Y"


class ViagensGatewayPortal(ViagensGateway):
    """Implementa os três endpoints de *Viagens a serviço* do Portal da Transparência."""

    def __init__(self, client: PortalTransparenciaClient) -> None:
        self._client = client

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
        params = {
            "dataIdaDe": data_ida_de.strftime(FORMATO_DATA_ORIGEM),
            "dataIdaAte": data_ida_ate.strftime(FORMATO_DATA_ORIGEM),
            "dataRetornoDe": data_retorno_de.strftime(FORMATO_DATA_ORIGEM),
            "dataRetornoAte": data_retorno_ate.strftime(FORMATO_DATA_ORIGEM),
            "codigoOrgao": codigo_orgao,
            "pagina": pagina,
        }
        return self._mapear_lista(self._client.get(ROTA_VIAGENS, params), origem=ROTA_VIAGENS)

    def consultar_por_cpf(self, *, cpf: str, pagina: int = 1) -> list[Viagem]:
        apenas_digitos = "".join(c for c in cpf if c.isdigit())
        if len(apenas_digitos) != 11:
            raise ValueError(f"CPF inválido: '{cpf}' (esperados 11 dígitos)")
        params = {"cpf": apenas_digitos, "pagina": pagina}
        return self._mapear_lista(
            self._client.get(ROTA_VIAGENS_POR_CPF, params), origem=ROTA_VIAGENS_POR_CPF
        )

    def consultar_por_id(self, id_externo: int) -> Viagem | None:
        dto = self._client.get(f"{ROTA_VIAGENS}/{id_externo}")
        if not dto:
            return None
        if not isinstance(dto, dict):
            raise FonteExternaError(f"resposta inesperada para viagem {id_externo}: {type(dto)}")
        return viagem_de_dto(dto)

    @staticmethod
    def _mapear_lista(payload: Any, *, origem: str) -> list[Viagem]:
        if payload is None:
            return []
        if not isinstance(payload, list):
            raise FonteExternaError(
                f"esperada lista em {origem}, recebido {type(payload).__name__}"
            )

        viagens: list[Viagem] = []
        for item in payload:
            if not isinstance(item, dict):
                logger.warning("item ignorado em %s: não é objeto JSON", origem)
                continue
            try:
                viagens.append(viagem_de_dto(item))
            except ValueError as exc:
                # Um registro inconsistente na origem não deve abortar a página inteira.
                logger.warning("registro ignorado em %s: %s", origem, exc)
        return viagens
