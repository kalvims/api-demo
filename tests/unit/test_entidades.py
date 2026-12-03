from __future__ import annotations

from datetime import date

import pytest

from api_demo.application.use_cases import JanelaColeta
from api_demo.domain.entities import ResultadoColeta, StatusColeta, Viagem
from tests import factories


def test_duracao_dias_conta_o_periodo_inclusive() -> None:
    viagem = factories.viagem(data_inicio=date(2026, 11, 10), data_fim=date(2026, 11, 14))
    assert viagem.duracao_dias == 5


def test_duracao_dias_e_nula_sem_as_duas_datas() -> None:
    assert factories.viagem(data_fim=None).duracao_dias is None


def test_viagem_rejeita_fim_anterior_ao_inicio() -> None:
    with pytest.raises(ValueError, match="anterior à data de início"):
        Viagem(
            id_externo=1,
            data_inicio_afastamento=date(2026, 11, 14),
            data_fim_afastamento=date(2026, 11, 10),
        )


def test_resultado_coleta_soma_lotes() -> None:
    total = ResultadoColeta(inseridos=3, atualizados=1) + ResultadoColeta(inseridos=2)
    assert (total.inseridos, total.atualizados, total.total) == (5, 1, 6)


def test_janela_coleta_usa_a_mesma_faixa_para_ida_e_retorno() -> None:
    # A origem recusa qualquer um dos dois intervalos com mais de um mês.
    janela = JanelaColeta.ultimos_dias(30, referencia=date(2026, 12, 1))
    assert janela.data_ida_de == date(2026, 11, 1)
    assert janela.data_ida_ate == date(2026, 12, 1)
    assert janela.data_retorno_de == janela.data_ida_de
    assert janela.data_retorno_ate == janela.data_ida_ate


def test_janela_coleta_rejeita_zero_dias() -> None:
    with pytest.raises(ValueError, match="ao menos 1 dia"):
        JanelaColeta.ultimos_dias(0)


def test_janela_coleta_rejeita_periodo_maior_que_um_mes() -> None:
    with pytest.raises(ValueError, match="no máximo 30 dias"):
        JanelaColeta.ultimos_dias(60)


def test_coleta_execucao_registra_duracao_ao_concluir() -> None:
    from api_demo.domain.entities import ColetaExecucao

    execucao = ColetaExecucao()
    assert execucao.status is StatusColeta.EM_ANDAMENTO
    execucao.concluir(StatusColeta.SUCESSO)
    assert execucao.finalizado_em is not None
    assert execucao.duracao_segundos is not None and execucao.duracao_segundos >= 0
