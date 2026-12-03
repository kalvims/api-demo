"""Construtores de dados de teste (entidades e DTOs da origem)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from api_demo.domain.entities import Orgao, Viagem

MEC = Orgao(
    codigo_siafi="26000",
    nome="Ministério da Educação",
    sigla="MEC",
    cnpj="00394445000109",
    descricao_poder="Executivo",
)
SAUDE = Orgao(
    codigo_siafi="36000",
    nome="Ministério da Saúde",
    sigla="MS",
    descricao_poder="Executivo",
)


def viagem(
    id_externo: int = 1,
    *,
    orgao: Orgao | None = MEC,
    beneficiario_nome: str = "Maria da Silva",
    beneficiario_cpf: str = "***.456.789-**",
    ano: int = 2026,
    situacao: str = "Realizada",
    data_inicio: date | None = date(2026, 11, 10),
    data_fim: date | None = date(2026, 11, 14),
    valor_total: str = "3500.00",
) -> Viagem:
    return Viagem(
        id_externo=id_externo,
        pcdp=f"{id_externo:06d}/26",
        num_pcdp=str(id_externo),
        ano=ano,
        situacao=situacao,
        tipo_viagem="Nacional",
        motivo="Reunião técnica",
        beneficiario_nome=beneficiario_nome,
        beneficiario_cpf=beneficiario_cpf,
        cargo_descricao="Analista",
        orgao=orgao,
        orgao_pagamento=orgao,
        unidade_gestora_codigo="152080",
        unidade_gestora_nome="Coordenação-Geral",
        data_inicio_afastamento=data_inicio,
        data_fim_afastamento=data_fim,
        valor_diarias=Decimal("1500.00"),
        valor_passagens=Decimal("2000.00"),
        valor_total=Decimal(valor_total),
        payload_bruto={"id": id_externo},
    )


def viagem_dto(id_externo: int = 42) -> dict[str, Any]:
    """Resposta da API de origem, no formato do `ViagemDTO` documentado."""
    return {
        "id": id_externo,
        "viagem": {
            "motivo": "Participação em seminário",
            "pcdp": "000123/26",
            "ano": 2026,
            "numPcdp": "123",
            "justificativaUrgente": None,
            "urgenciaViagem": "Não",
        },
        "situacao": "Realizada",
        "beneficiario": {"cpfFormatado": "***.456.789-**", "nis": None, "nome": "João Souza"},
        "cargo": {"codigoSIAPE": "1234", "descricao": "Técnico"},
        "funcao": {"codigoSIAPE": None, "descricao": None},
        "tipoViagem": "Nacional",
        "orgao": {
            "nome": "Ministério da Educação",
            "codigoSIAFI": "26000",
            "cnpj": "00394445000109",
            "sigla": "MEC",
            "descricaoPoder": "Executivo",
        },
        "orgaoPagamento": {
            "nome": "Ministério da Educação",
            "codigoSIAFI": "26000",
            "sigla": "MEC",
        },
        "unidadeGestoraResponsavel": {"codigo": "152080", "nome": "Coordenação-Geral"},
        "dataInicioAfastamento": "2026-11-10",
        "dataFimAfastamento": "2026-11-14",
        "valorTotalRestituicao": 0,
        "valorTotalTaxaAgenciamento": 45.5,
        "valorMulta": 0,
        "valorTotalDiarias": 1500.0,
        "valorTotalPassagem": 2000.0,
        "valorTotalViagem": 3545.5,
        "valorTotalDevolucao": 0,
    }
