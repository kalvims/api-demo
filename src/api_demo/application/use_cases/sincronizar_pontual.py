from __future__ import annotations

import logging

from api_demo.domain.entities import ResultadoColeta
from api_demo.domain.exceptions import RecursoNaoEncontrado
from api_demo.domain.ports import UnitOfWork, ViagensGateway

logger = logging.getLogger(__name__)


class SincronizarViagensPorCpfUseCase:
    """Importa todas as viagens de um CPF (`GET /api-de-dados/viagens-por-cpf`)."""

    def __init__(self, *, gateway: ViagensGateway, uow: UnitOfWork, max_paginas: int = 20) -> None:
        self._gateway = gateway
        self._uow = uow
        self._max_paginas = max_paginas

    def execute(self, cpf: str) -> ResultadoColeta:
        resultado = ResultadoColeta()
        for pagina in range(1, self._max_paginas + 1):
            viagens = self._gateway.consultar_por_cpf(cpf=cpf, pagina=pagina)
            if not viagens:
                break
            with self._uow as uow:
                resultado += uow.viagens.upsert_many(viagens)
                uow.commit()
        logger.info(
            "coleta por CPF concluída: %d inseridos, %d atualizados",
            resultado.inseridos,
            resultado.atualizados,
        )
        return resultado


class SincronizarViagemPorIdUseCase:
    """Importa/atualiza uma viagem específica (`GET /api-de-dados/viagens/{id}`)."""

    def __init__(self, *, gateway: ViagensGateway, uow: UnitOfWork) -> None:
        self._gateway = gateway
        self._uow = uow

    def execute(self, id_externo: int) -> ResultadoColeta:
        viagem = self._gateway.consultar_por_id(id_externo)
        if viagem is None:
            raise RecursoNaoEncontrado("Viagem na origem", id_externo)
        with self._uow as uow:
            resultado = uow.viagens.upsert_many([viagem])
            uow.commit()
        return resultado
