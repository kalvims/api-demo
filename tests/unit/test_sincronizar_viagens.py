"""Testes do caso de uso de coleta, com gateway falso e banco SQLite real."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from api_demo.application.use_cases import SincronizarViagensUseCase
from api_demo.domain.entities import StatusColeta
from api_demo.domain.exceptions import AutenticacaoFonteExternaError
from api_demo.domain.ports import PageRequest, UnitOfWork, ViagemFiltros
from tests import factories
from tests.fakes import FakeViagensGateway, gateway_indisponivel

REFERENCIA = date(2026, 12, 1)


def _use_case(
    gateway: FakeViagensGateway, uow: UnitOfWork, **kwargs: object
) -> SincronizarViagensUseCase:
    parametros: dict = {"orgaos": ["26000"], "janela_dias": 30, "max_paginas": 5}
    parametros.update(kwargs)
    return SincronizarViagensUseCase(gateway=gateway, uow=uow, **parametros)  # type: ignore[arg-type]


def _total_persistido(uow: UnitOfWork) -> int:
    with uow as aberta:
        return aberta.viagens.listar(ViagemFiltros(), PageRequest()).total


def test_exige_ao_menos_um_orgao(uow: UnitOfWork) -> None:
    with pytest.raises(ValueError, match="ao menos um código de órgão"):
        _use_case(FakeViagensGateway(), uow, orgaos=[])


def test_percorre_as_paginas_ate_a_resposta_vazia(uow: UnitOfWork) -> None:
    gateway = FakeViagensGateway(
        {"26000": [[factories.viagem(1), factories.viagem(2)], [factories.viagem(3)]]}
    )

    execucao = _use_case(gateway, uow).execute(referencia=REFERENCIA)

    assert execucao.status is StatusColeta.SUCESSO
    assert execucao.paginas_lidas == 2
    assert execucao.registros_recebidos == 3
    assert execucao.registros_inseridos == 3
    assert execucao.registros_atualizados == 0
    # Páginas 1 e 2 com dados + página 3 vazia, que encerra o laço.
    assert gateway.chamadas == [("26000", 1), ("26000", 2), ("26000", 3)]
    assert _total_persistido(uow) == 3


def test_respeita_o_teto_de_paginas(uow: UnitOfWork) -> None:
    gateway = FakeViagensGateway({"26000": [[factories.viagem(i)] for i in range(1, 11)]})

    execucao = _use_case(gateway, uow, max_paginas=3).execute(referencia=REFERENCIA)

    assert execucao.paginas_lidas == 3
    assert _total_persistido(uow) == 3


def test_reexecucao_atualiza_em_vez_de_duplicar(uow: UnitOfWork) -> None:
    gateway = FakeViagensGateway({"26000": [[factories.viagem(1, valor_total="100.00")]]})
    _use_case(gateway, uow).execute(referencia=REFERENCIA)

    gateway_atualizado = FakeViagensGateway(
        {"26000": [[factories.viagem(1, valor_total="999.00", situacao="Cancelada")]]}
    )
    execucao = _use_case(gateway_atualizado, uow).execute(referencia=REFERENCIA)

    assert execucao.registros_inseridos == 0
    assert execucao.registros_atualizados == 1
    assert _total_persistido(uow) == 1

    with uow as aberta:
        viagem = aberta.viagens.buscar_por_id_externo(1)
    assert viagem is not None
    assert viagem.valor_total == Decimal("999.00")
    assert viagem.situacao == "Cancelada"


def test_lote_com_id_repetido_grava_uma_vez(uow: UnitOfWork) -> None:
    gateway = FakeViagensGateway(
        {
            "26000": [
                [
                    factories.viagem(1, valor_total="1.00"),
                    factories.viagem(1, valor_total="2.00"),
                ]
            ]
        }
    )

    execucao = _use_case(gateway, uow).execute(referencia=REFERENCIA)

    assert execucao.registros_inseridos == 1
    with uow as aberta:
        viagem = aberta.viagens.buscar_por_id_externo(1)
    assert viagem is not None and viagem.valor_total == Decimal("2.00")


def test_orgao_e_deduplicado_entre_viagens(uow: UnitOfWork) -> None:
    gateway = FakeViagensGateway(
        {
            "26000": [[factories.viagem(1), factories.viagem(2)]],
            "36000": [[factories.viagem(3, orgao=factories.SAUDE)]],
        }
    )

    _use_case(gateway, uow, orgaos=["26000", "36000"]).execute(referencia=REFERENCIA)

    with uow as aberta:
        orgaos = aberta.orgaos.listar()
    assert sorted(o.codigo_siafi for o in orgaos) == ["26000", "36000"]


def test_falha_em_um_orgao_mantem_o_outro_e_marca_parcial(uow: UnitOfWork) -> None:
    gateway = FakeViagensGateway(
        {"26000": [[factories.viagem(1)]]},
        erros={"36000": gateway_indisponivel()},
    )

    execucao = _use_case(gateway, uow, orgaos=["26000", "36000"]).execute(referencia=REFERENCIA)

    assert execucao.status is StatusColeta.PARCIAL
    assert execucao.mensagem_erro is not None and "36000" in execucao.mensagem_erro
    assert _total_persistido(uow) == 1


def test_falha_em_todos_os_orgaos_marca_erro(uow: UnitOfWork) -> None:
    gateway = FakeViagensGateway(erros={"26000": gateway_indisponivel()})

    execucao = _use_case(gateway, uow).execute(referencia=REFERENCIA)

    assert execucao.status is StatusColeta.ERRO
    assert _total_persistido(uow) == 0


def test_chave_invalida_interrompe_a_coleta(uow: UnitOfWork) -> None:
    gateway = FakeViagensGateway(
        erros={"26000": AutenticacaoFonteExternaError("chave recusada", status_code=401)}
    )

    with pytest.raises(AutenticacaoFonteExternaError):
        _use_case(gateway, uow, orgaos=["26000", "36000"]).execute(referencia=REFERENCIA)

    # Aborta no primeiro órgão: não insiste no segundo.
    assert gateway.chamadas == [("26000", 1)]


def test_execucao_fica_registrada_para_auditoria(uow: UnitOfWork) -> None:
    gateway = FakeViagensGateway({"26000": [[factories.viagem(1)]]})

    _use_case(gateway, uow).execute(referencia=REFERENCIA)

    with uow as aberta:
        execucoes = aberta.coletas.listar_recentes()
    assert len(execucoes) == 1
    assert execucoes[0].status is StatusColeta.SUCESSO
    assert execucoes[0].orgaos_consultados == ["26000"]
    assert execucoes[0].data_ida_de == "01/11/2026"
    assert execucoes[0].duracao_segundos is not None
