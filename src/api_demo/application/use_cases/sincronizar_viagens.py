from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, timedelta

from api_demo.domain.entities import ColetaExecucao, ResultadoColeta, StatusColeta
from api_demo.domain.exceptions import AutenticacaoFonteExternaError, FonteExternaError
from api_demo.domain.ports import UnitOfWork, ViagensGateway

logger = logging.getLogger(__name__)


MAX_JANELA_DIAS = 30


@dataclass(frozen=True, slots=True)
class JanelaColeta:
    """Intervalo de datas enviado à API de origem.

    O endpoint `/viagens` exige as quatro datas (ida e retorno) e recusa, com
    HTTP 400, qualquer um dos dois intervalos maior que um mês — daí o limite de
    `MAX_JANELA_DIAS` e o uso da mesma janela para ida e retorno.

    Uma viagem que parte dentro da janela mas retorna depois dela fica de fora
    desta execução; como a janela desliza a cada coleta e o upsert é idempotente,
    ela entra numa execução seguinte.
    """

    data_ida_de: date
    data_ida_ate: date
    data_retorno_de: date
    data_retorno_ate: date

    @classmethod
    def ultimos_dias(cls, dias: int, *, referencia: date | None = None) -> JanelaColeta:
        if dias < 1:
            raise ValueError("a janela de coleta deve ter ao menos 1 dia")
        if dias > MAX_JANELA_DIAS:
            raise ValueError(
                f"a API de origem aceita no máximo {MAX_JANELA_DIAS} dias por consulta "
                f"(recebido: {dias})"
            )
        hoje = referencia or date.today()
        inicio = hoje - timedelta(days=dias)
        return cls(
            data_ida_de=inicio,
            data_ida_ate=hoje,
            data_retorno_de=inicio,
            data_retorno_ate=hoje,
        )


class SincronizarViagensUseCase:
    """Extrai viagens da API de origem e as persiste de forma idempotente.

    Para cada órgão configurado, pagina a API de origem até esgotar os
    resultados (ou atingir `max_paginas`) e grava cada página em sua própria
    transação: uma falha no meio da coleta preserva o que já foi gravado.
    Reexecuções não duplicam dados — `id_externo` é a chave natural do upsert.
    """

    def __init__(
        self,
        *,
        gateway: ViagensGateway,
        uow: UnitOfWork,
        orgaos: list[str],
        janela_dias: int = 30,
        max_paginas: int = 5,
    ) -> None:
        if not orgaos:
            raise ValueError("é preciso configurar ao menos um código de órgão (COLLECTOR_ORGAOS)")
        self._gateway = gateway
        self._uow = uow
        self._orgaos = orgaos
        self._janela_dias = janela_dias
        self._max_paginas = max_paginas

    def execute(self, *, referencia: date | None = None) -> ColetaExecucao:
        janela = JanelaColeta.ultimos_dias(self._janela_dias, referencia=referencia)
        execucao = self._iniciar_execucao(janela)
        resultado = ResultadoColeta()
        falhas: list[str] = []

        logger.info(
            "coleta iniciada",
            extra={
                "execucao_id": execucao.id,
                "orgaos": self._orgaos,
                "janela": f"{janela.data_ida_de:%d/%m/%Y} a {janela.data_ida_ate:%d/%m/%Y}",
            },
        )

        for codigo_orgao in self._orgaos:
            try:
                resultado += self._coletar_orgao(codigo_orgao, janela, execucao)
            except AutenticacaoFonteExternaError:
                # Sem chave válida nenhum órgão será coletado: aborta imediatamente.
                raise
            except FonteExternaError as exc:
                logger.warning("falha ao coletar órgão %s: %s", codigo_orgao, exc)
                falhas.append(f"órgão {codigo_orgao}: {exc}")

        execucao.registros_inseridos = resultado.inseridos
        execucao.registros_atualizados = resultado.atualizados
        execucao.concluir(
            status=self._status_final(falhas),
            mensagem_erro=" | ".join(falhas) or None,
        )
        self._persistir_execucao(execucao)

        logger.info(
            "coleta finalizada: status=%s recebidos=%d inseridos=%d atualizados=%d em %.1fs",
            execucao.status,
            execucao.registros_recebidos,
            execucao.registros_inseridos,
            execucao.registros_atualizados,
            execucao.duracao_segundos or 0.0,
        )
        return execucao

    def _coletar_orgao(
        self, codigo_orgao: str, janela: JanelaColeta, execucao: ColetaExecucao
    ) -> ResultadoColeta:
        resultado = ResultadoColeta()

        for pagina in range(1, self._max_paginas + 1):
            viagens = self._gateway.consultar_por_periodo(
                codigo_orgao=codigo_orgao,
                data_ida_de=janela.data_ida_de,
                data_ida_ate=janela.data_ida_ate,
                data_retorno_de=janela.data_retorno_de,
                data_retorno_ate=janela.data_retorno_ate,
                pagina=pagina,
            )
            if not viagens:
                break

            execucao.paginas_lidas += 1
            execucao.registros_recebidos += len(viagens)

            with self._uow as uow:
                parcial = uow.viagens.upsert_many(viagens)
                uow.commit()
            resultado += parcial

            logger.debug(
                "órgão %s página %d: %d recebidos, %d inseridos, %d atualizados",
                codigo_orgao,
                pagina,
                len(viagens),
                parcial.inseridos,
                parcial.atualizados,
            )
        else:
            logger.warning(
                "órgão %s atingiu o teto de %d páginas; podem haver registros não coletados",
                codigo_orgao,
                self._max_paginas,
            )

        return resultado

    def _status_final(self, falhas: list[str]) -> StatusColeta:
        if not falhas:
            return StatusColeta.SUCESSO
        if len(falhas) == len(self._orgaos):
            return StatusColeta.ERRO
        return StatusColeta.PARCIAL

    def _iniciar_execucao(self, janela: JanelaColeta) -> ColetaExecucao:
        execucao = ColetaExecucao(
            orgaos_consultados=list(self._orgaos),
            data_ida_de=f"{janela.data_ida_de:%d/%m/%Y}",
            data_ida_ate=f"{janela.data_ida_ate:%d/%m/%Y}",
        )
        with self._uow as uow:
            execucao = uow.coletas.registrar(execucao)
            uow.commit()
        return execucao

    def _persistir_execucao(self, execucao: ColetaExecucao) -> None:
        with self._uow as uow:
            uow.coletas.atualizar(execucao)
            uow.commit()
