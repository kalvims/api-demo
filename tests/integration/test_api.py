"""Testes de ponta a ponta da API REST (FastAPI + repositórios + SQLite)."""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from api_demo.domain.ports import UnitOfWork
from tests import factories

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def dados(uow: UnitOfWork) -> None:
    with uow as aberta:
        aberta.viagens.upsert_many(
            [
                factories.viagem(101, beneficiario_nome="Ana Lima", valor_total="1000.00"),
                factories.viagem(
                    102,
                    orgao=factories.SAUDE,
                    beneficiario_nome="Bruno Costa",
                    data_inicio=date(2026, 5, 1),
                    data_fim=date(2026, 5, 4),
                    valor_total="7000.00",
                    ano=2026,
                ),
            ]
        )
        aberta.commit()


def test_health_reporta_banco_ok(client: TestClient) -> None:
    resposta = client.get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok", "banco": "ok", "versao": "1.0.0"}


def test_raiz_redireciona_para_o_swagger(client: TestClient) -> None:
    resposta = client.get("/", follow_redirects=False)
    assert resposta.status_code == 307
    assert resposta.headers["location"] == "/docs"


def test_openapi_documenta_os_endpoints(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    assert "/api/v1/viagens" in schema["paths"]
    assert "/api/v1/viagens/{id_externo}" in schema["paths"]
    assert "/api/v1/estatisticas" in schema["paths"]


def test_listar_viagens_retorna_envelope_paginado(client: TestClient) -> None:
    corpo = client.get("/api/v1/viagens").json()
    assert corpo["total"] == 2
    assert corpo["pagina"] == 1
    assert corpo["total_paginas"] == 1
    assert {v["id_externo"] for v in corpo["itens"]} == {101, 102}


def test_listar_viagens_com_filtros(client: TestClient) -> None:
    corpo = client.get("/api/v1/viagens", params={"orgao_siafi": "36000"}).json()
    assert [v["id_externo"] for v in corpo["itens"]] == [102]
    assert corpo["itens"][0]["orgao"]["sigla"] == "MS"
    assert corpo["itens"][0]["duracao_dias"] == 4


def test_listar_viagens_ordenado_por_valor(client: TestClient) -> None:
    corpo = client.get(
        "/api/v1/viagens", params={"ordenar_por": "valor_total", "decrescente": False}
    ).json()
    assert [v["id_externo"] for v in corpo["itens"]] == [101, 102]


def test_ordenacao_invalida_retorna_422(client: TestClient) -> None:
    resposta = client.get("/api/v1/viagens", params={"ordenar_por": "tabela_inexistente"})
    assert resposta.status_code == 422
    assert "ordenação inválida" in resposta.json()["detail"]


def test_tamanho_de_pagina_acima_do_limite_retorna_422(client: TestClient) -> None:
    assert client.get("/api/v1/viagens", params={"tamanho": 500}).status_code == 422


def test_obter_viagem_existente(client: TestClient) -> None:
    corpo = client.get("/api/v1/viagens/101").json()
    assert corpo["id_externo"] == 101
    assert corpo["beneficiario_nome"] == "Ana Lima"
    assert corpo["valor_total"] == "1000.00"


def test_obter_viagem_inexistente_retorna_404(client: TestClient) -> None:
    resposta = client.get("/api/v1/viagens/999999")
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Viagem '999999' não encontrado"


def test_listar_orgaos(client: TestClient) -> None:
    corpo = client.get("/api/v1/orgaos").json()
    assert sorted(o["codigo_siafi"] for o in corpo) == ["26000", "36000"]


def test_estatisticas(client: TestClient) -> None:
    corpo = client.get("/api/v1/estatisticas").json()
    assert corpo["total_viagens"] == 2
    assert corpo["valor_total"] == "8000.00"
    assert len(corpo["por_orgao"]) == 2


def test_coletas_vazias_quando_o_coletor_nao_rodou(client: TestClient) -> None:
    assert client.get("/api/v1/coletas").json() == []
