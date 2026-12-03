from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from api_demo.domain.ports import PageRequest, UnitOfWork, ViagemFiltros
from tests import factories


@pytest.fixture
def uow_populado(uow: UnitOfWork) -> UnitOfWork:
    with uow as aberta:
        aberta.viagens.upsert_many(
            [
                factories.viagem(
                    1,
                    beneficiario_nome="Ana Lima",
                    data_inicio=date(2026, 1, 5),
                    data_fim=date(2026, 1, 8),
                    valor_total="1000.00",
                    ano=2026,
                ),
                factories.viagem(
                    2,
                    beneficiario_nome="Bruno Costa",
                    data_inicio=date(2026, 6, 10),
                    data_fim=date(2026, 6, 12),
                    valor_total="5000.00",
                    ano=2026,
                    situacao="Cancelada",
                ),
                factories.viagem(
                    3,
                    orgao=factories.SAUDE,
                    beneficiario_nome="Carla Dias",
                    beneficiario_cpf="***.111.222-**",
                    data_inicio=date(2025, 3, 1),
                    data_fim=date(2025, 3, 3),
                    valor_total="2500.00",
                    ano=2025,
                ),
            ]
        )
        aberta.commit()
    return uow


def _listar(uow: UnitOfWork, filtros: ViagemFiltros, tamanho: int = 20):
    with uow as aberta:
        return aberta.viagens.listar(filtros, PageRequest(tamanho=tamanho))


def test_lista_ordenada_por_data_decrescente_por_padrao(uow_populado: UnitOfWork) -> None:
    pagina = _listar(uow_populado, ViagemFiltros())
    assert [v.id_externo for v in pagina.itens] == [2, 1, 3]
    assert pagina.total == 3
    assert pagina.total_paginas == 1


def test_paginacao_calcula_total_de_paginas(uow_populado: UnitOfWork) -> None:
    pagina = _listar(uow_populado, ViagemFiltros(), tamanho=2)
    assert len(pagina.itens) == 2
    assert pagina.total == 3
    assert pagina.total_paginas == 2


def test_filtra_por_orgao(uow_populado: UnitOfWork) -> None:
    pagina = _listar(uow_populado, ViagemFiltros(orgao_siafi="36000"))
    assert [v.id_externo for v in pagina.itens] == [3]


def test_filtra_por_ano_e_situacao(uow_populado: UnitOfWork) -> None:
    assert _listar(uow_populado, ViagemFiltros(ano=2025)).total == 1
    assert _listar(uow_populado, ViagemFiltros(situacao="cancelada")).total == 1


def test_filtra_por_nome_parcial_sem_diferenciar_caixa(uow_populado: UnitOfWork) -> None:
    pagina = _listar(uow_populado, ViagemFiltros(beneficiario="bruno"))
    assert [v.id_externo for v in pagina.itens] == [2]


def test_filtra_por_fragmento_de_cpf_mascarado(uow_populado: UnitOfWork) -> None:
    pagina = _listar(uow_populado, ViagemFiltros(cpf="111222"))
    assert [v.id_externo for v in pagina.itens] == [3]


def test_filtra_por_intervalo_de_datas_e_valor_minimo(uow_populado: UnitOfWork) -> None:
    pagina = _listar(
        uow_populado,
        ViagemFiltros(data_inicio_de=date(2026, 1, 1), valor_total_min=Decimal("2000")),
    )
    assert [v.id_externo for v in pagina.itens] == [2]


def test_ordenacao_por_valor_crescente(uow_populado: UnitOfWork) -> None:
    pagina = _listar(uow_populado, ViagemFiltros(ordenar_por="valor_total", decrescente=False))
    assert [v.id_externo for v in pagina.itens] == [1, 3, 2]


def test_campo_de_ordenacao_invalido_e_rejeitado(uow_populado: UnitOfWork) -> None:
    with pytest.raises(ValueError, match="ordenação inválida"):
        _listar(uow_populado, ViagemFiltros(ordenar_por="valor_total; DROP TABLE viagens"))


def test_buscar_por_id_externo_traz_o_orgao_associado(uow_populado: UnitOfWork) -> None:
    with uow_populado as aberta:
        viagem = aberta.viagens.buscar_por_id_externo(1)
    assert viagem is not None
    assert viagem.orgao is not None and viagem.orgao.sigla == "MEC"
    assert viagem.duracao_dias == 4


def test_buscar_por_id_externo_inexistente_devolve_none(uow_populado: UnitOfWork) -> None:
    with uow_populado as aberta:
        assert aberta.viagens.buscar_por_id_externo(999) is None


def test_estatisticas_consolidam_totais_e_ranking(uow_populado: UnitOfWork) -> None:
    with uow_populado as aberta:
        stats = aberta.viagens.estatisticas()

    assert stats["total_viagens"] == 3
    assert stats["valor_total"] == Decimal("8500.00")
    assert stats["valor_medio_viagem"] == Decimal("2833.33")
    assert stats["primeiro_afastamento"] == date(2025, 3, 1)
    assert [o["codigo_siafi"] for o in stats["por_orgao"]] == ["26000", "36000"]
    assert stats["por_orgao"][0]["total_viagens"] == 2


def test_estatisticas_em_base_vazia(uow: UnitOfWork) -> None:
    with uow as aberta:
        stats = aberta.viagens.estatisticas()
    assert stats["total_viagens"] == 0
    assert stats["valor_total"] == Decimal("0")
    assert stats["valor_medio_viagem"] == Decimal("0")
    assert stats["por_orgao"] == []


def test_upsert_de_lote_vazio_nao_faz_nada(uow: UnitOfWork) -> None:
    with uow as aberta:
        resultado = aberta.viagens.upsert_many([])
    assert resultado.total == 0


def test_sem_commit_nada_e_persistido(uow: UnitOfWork) -> None:
    with uow as aberta:
        aberta.viagens.upsert_many([factories.viagem(1)])
        # sai do bloco sem commit → rollback
    with uow as aberta:
        assert aberta.viagens.listar(ViagemFiltros(), PageRequest()).total == 0


def test_unit_of_work_exige_bloco_with(uow: UnitOfWork) -> None:
    with pytest.raises(RuntimeError, match="fora de um bloco"):
        uow.commit()  # type: ignore[attr-defined]
