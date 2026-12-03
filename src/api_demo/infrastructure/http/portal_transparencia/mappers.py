from __future__ import annotations

from typing import Any

from api_demo.domain.entities import Orgao, Viagem
from api_demo.infrastructure.http.portal_transparencia import parsers


def _orgao(dto: dict[str, Any] | None) -> Orgao | None:
    """Converte `OrgaoDTO`. Sem código SIAFI não há chave natural — descarta."""
    if not dto:
        return None
    codigo = parsers.texto(dto.get("codigoSIAFI"))
    if not codigo:
        return None
    return Orgao(
        codigo_siafi=codigo,
        nome=parsers.texto(dto.get("nome")),
        sigla=parsers.texto(dto.get("sigla")),
        cnpj=parsers.texto(dto.get("cnpj")),
        descricao_poder=parsers.texto(dto.get("descricaoPoder")),
    )


def viagem_de_dto(dto: dict[str, Any]) -> Viagem:
    """Converte um `ViagemDTO` da API de origem na entidade de domínio."""
    id_externo = parsers.inteiro(dto.get("id"))
    if id_externo is None:
        raise ValueError(f"ViagemDTO sem 'id': {dto!r:.200}")

    viagem_dto: dict[str, Any] = dto.get("viagem") or {}
    beneficiario: dict[str, Any] = dto.get("beneficiario") or {}
    cargo: dict[str, Any] = dto.get("cargo") or {}
    funcao: dict[str, Any] = dto.get("funcao") or {}
    unidade: dict[str, Any] = dto.get("unidadeGestoraResponsavel") or {}

    return Viagem(
        id_externo=id_externo,
        pcdp=parsers.texto(viagem_dto.get("pcdp")),
        num_pcdp=parsers.texto(viagem_dto.get("numPcdp")),
        ano=parsers.inteiro(viagem_dto.get("ano")),
        situacao=parsers.texto(dto.get("situacao")),
        tipo_viagem=parsers.texto(dto.get("tipoViagem")),
        motivo=parsers.texto(viagem_dto.get("motivo")),
        urgencia_viagem=parsers.texto(viagem_dto.get("urgenciaViagem")),
        justificativa_urgente=parsers.texto(viagem_dto.get("justificativaUrgente")),
        beneficiario_nome=parsers.texto(beneficiario.get("nome")),
        beneficiario_cpf=parsers.texto(beneficiario.get("cpfFormatado")),
        cargo_descricao=parsers.texto(cargo.get("descricao")),
        funcao_descricao=parsers.texto(funcao.get("descricao")),
        orgao=_orgao(dto.get("orgao")),
        orgao_pagamento=_orgao(dto.get("orgaoPagamento")),
        unidade_gestora_codigo=parsers.texto(unidade.get("codigo")),
        unidade_gestora_nome=parsers.texto(unidade.get("nome")),
        data_inicio_afastamento=parsers.data(dto.get("dataInicioAfastamento")),
        data_fim_afastamento=parsers.data(dto.get("dataFimAfastamento")),
        valor_diarias=parsers.dinheiro(dto.get("valorTotalDiarias")),
        valor_passagens=parsers.dinheiro(dto.get("valorTotalPassagem")),
        valor_devolucao=parsers.dinheiro(dto.get("valorTotalDevolucao")),
        valor_restituicao=parsers.dinheiro(dto.get("valorTotalRestituicao")),
        valor_taxa_agenciamento=parsers.dinheiro(dto.get("valorTotalTaxaAgenciamento")),
        valor_multa=parsers.dinheiro(dto.get("valorMulta")),
        valor_total=parsers.dinheiro(dto.get("valorTotalViagem")),
        payload_bruto=dto,
    )
