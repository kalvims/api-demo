from __future__ import annotations

import logging

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from api_demo.container import Container
from api_demo.domain.exceptions import AutenticacaoFonteExternaError

logger = logging.getLogger(__name__)

JOB_ID = "sincronizar-viagens"


def executar_coleta(container: Container) -> None:
    """Uma execução da rotina. Erros são registrados e não derrubam o agendador."""
    try:
        container.sincronizar_viagens().execute()
    except AutenticacaoFonteExternaError:
        # Sem chave válida toda execução futura falharia igual: encerra o serviço
        # para que o orquestrador (Docker/K8s) sinalize a configuração incorreta.
        logger.exception("chave de API inválida ou ausente; encerrando o coletor")
        raise
    except Exception:
        logger.exception("falha na execução da coleta; a próxima tentativa segue agendada")


def iniciar_scheduler(container: Container | None = None) -> None:
    """Sobe o agendador em modo *blocking* (processo dedicado do container)."""
    container = container or Container()
    settings = container.settings
    intervalo = settings.collector_interval_minutes

    scheduler = BlockingScheduler(timezone="America/Sao_Paulo")
    scheduler.add_job(
        executar_coleta,
        trigger=IntervalTrigger(minutes=intervalo),
        args=[container],
        id=JOB_ID,
        name="Sincronizar viagens a serviço",
        max_instances=1,  # nunca duas coletas simultâneas
        coalesce=True,  # execuções perdidas viram uma só
        misfire_grace_time=300,
    )

    logger.info(
        "coletor iniciado | intervalo=%dmin | órgãos=%s | janela=%d dias | max_páginas=%d",
        intervalo,
        ",".join(settings.collector_orgaos),
        settings.collector_janela_dias,
        settings.collector_max_paginas,
    )

    if settings.collector_run_on_startup:
        logger.info("executando coleta inicial antes de entrar no ciclo agendado")
        executar_coleta(container)

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("coletor encerrado")
    finally:
        container.close()
