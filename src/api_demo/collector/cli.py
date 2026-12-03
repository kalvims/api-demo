"""Ponto de entrada do serviço coletor.

python -m api_demo.collector.cli agendar          # rotina contínua (container)
python -m api_demo.collector.cli coletar          # uma coleta por período
python -m api_demo.collector.cli por-cpf CPF      # importa as viagens de um CPF
python -m api_demo.collector.cli por-id ID        # (re)importa uma viagem
"""

from __future__ import annotations

import argparse
import logging
import sys

from api_demo.container import Container
from api_demo.domain.exceptions import DominioError
from api_demo.infrastructure.logging import configurar_logging

logger = logging.getLogger("api_demo.collector")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="collector",
        description="Coletor de viagens a serviço do Portal da Transparência",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    sub.add_parser("agendar", help="roda a coleta periodicamente (modo serviço)")
    sub.add_parser("coletar", help="executa uma única coleta por período e sai")

    por_cpf = sub.add_parser("por-cpf", help="importa as viagens de um CPF")
    por_cpf.add_argument("cpf", help="CPF do beneficiário (11 dígitos)")

    por_id = sub.add_parser("por-id", help="importa/atualiza uma viagem pelo id de origem")
    por_id.add_argument("id", type=int, help="id da viagem no Portal da Transparência")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    container = Container()
    configurar_logging(container.settings.log_level)

    try:
        if args.comando == "agendar":
            from api_demo.collector.scheduler import iniciar_scheduler

            iniciar_scheduler(container)
            return 0

        if args.comando == "coletar":
            execucao = container.sincronizar_viagens().execute()
            return 0 if execucao.status != "erro" else 1

        if args.comando == "por-cpf":
            resultado = container.sincronizar_por_cpf().execute(args.cpf)
        else:
            resultado = container.sincronizar_por_id().execute(args.id)

        logger.info(
            "concluído: %d inseridos, %d atualizados", resultado.inseridos, resultado.atualizados
        )
        return 0
    except DominioError as exc:
        logger.error("%s", exc)
        return 1
    except ValueError as exc:
        logger.error("entrada inválida: %s", exc)
        return 2
    finally:
        if args.comando != "agendar":
            container.close()


if __name__ == "__main__":
    sys.exit(main())
