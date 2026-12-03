from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from api_demo.infrastructure.http.portal_transparencia.mappers import viagem_de_dto
from tests import factories


def test_viagem_de_dto_mapeia_todos_os_campos_relevantes() -> None:
    viagem = viagem_de_dto(factories.viagem_dto(42))

    assert viagem.id_externo == 42
    assert viagem.pcdp == "000123/26"
    assert viagem.ano == 2026
    assert viagem.situacao == "Realizada"
    assert viagem.beneficiario_nome == "João Souza"
    assert viagem.beneficiario_cpf == "***.456.789-**"
    assert viagem.cargo_descricao == "Técnico"
    assert viagem.funcao_descricao is None
    assert viagem.orgao is not None and viagem.orgao.codigo_siafi == "26000"
    assert viagem.orgao.sigla == "MEC"
    assert viagem.data_inicio_afastamento == date(2026, 11, 10)
    assert viagem.data_fim_afastamento == date(2026, 11, 14)
    assert viagem.valor_total == Decimal("3545.5")
    assert viagem.valor_taxa_agenciamento == Decimal("45.5")
    assert viagem.payload_bruto["id"] == 42


def test_viagem_de_dto_exige_id() -> None:
    dto = factories.viagem_dto()
    del dto["id"]
    with pytest.raises(ValueError, match="sem 'id'"):
        viagem_de_dto(dto)


def test_viagem_de_dto_tolera_blocos_ausentes() -> None:
    viagem = viagem_de_dto({"id": 7})
    assert viagem.id_externo == 7
    assert viagem.orgao is None
    assert viagem.valor_total == Decimal("0")


def test_orgao_sem_codigo_siafi_e_descartado() -> None:
    dto = factories.viagem_dto()
    dto["orgao"] = {"nome": "Órgão sem código"}
    assert viagem_de_dto(dto).orgao is None
