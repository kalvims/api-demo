from __future__ import annotations

from api_demo.domain.entities import ColetaExecucao, Orgao, StatusColeta, Viagem
from api_demo.infrastructure.database.models import ColetaExecucaoModel, OrgaoModel, ViagemModel


def orgao_para_entidade(model: OrgaoModel | None) -> Orgao | None:
    if model is None:
        return None
    return Orgao(
        codigo_siafi=model.codigo_siafi,
        nome=model.nome,
        sigla=model.sigla,
        cnpj=model.cnpj,
        descricao_poder=model.descricao_poder,
    )


def viagem_para_entidade(model: ViagemModel) -> Viagem:
    return Viagem(
        id_externo=model.id_externo,
        pcdp=model.pcdp,
        num_pcdp=model.num_pcdp,
        ano=model.ano,
        situacao=model.situacao,
        tipo_viagem=model.tipo_viagem,
        motivo=model.motivo,
        urgencia_viagem=model.urgencia_viagem,
        justificativa_urgente=model.justificativa_urgente,
        beneficiario_nome=model.beneficiario_nome,
        beneficiario_cpf=model.beneficiario_cpf,
        cargo_descricao=model.cargo_descricao,
        funcao_descricao=model.funcao_descricao,
        orgao=orgao_para_entidade(model.orgao),
        orgao_pagamento=orgao_para_entidade(model.orgao_pagamento),
        unidade_gestora_codigo=model.unidade_gestora_codigo,
        unidade_gestora_nome=model.unidade_gestora_nome,
        data_inicio_afastamento=model.data_inicio_afastamento,
        data_fim_afastamento=model.data_fim_afastamento,
        valor_diarias=model.valor_diarias,
        valor_passagens=model.valor_passagens,
        valor_devolucao=model.valor_devolucao,
        valor_restituicao=model.valor_restituicao,
        valor_taxa_agenciamento=model.valor_taxa_agenciamento,
        valor_multa=model.valor_multa,
        valor_total=model.valor_total,
        payload_bruto=model.payload_bruto or {},
    )


def aplicar_viagem(
    viagem: Viagem,
    model: ViagemModel,
    *,
    orgao_id: int | None,
    orgao_pagamento_id: int | None,
) -> ViagemModel:
    """Copia os dados da entidade para o model (usado tanto no insert quanto no update)."""
    model.id_externo = viagem.id_externo
    model.pcdp = viagem.pcdp
    model.num_pcdp = viagem.num_pcdp
    model.ano = viagem.ano
    model.situacao = viagem.situacao
    model.tipo_viagem = viagem.tipo_viagem
    model.motivo = viagem.motivo
    model.urgencia_viagem = viagem.urgencia_viagem
    model.justificativa_urgente = viagem.justificativa_urgente
    model.beneficiario_nome = viagem.beneficiario_nome
    model.beneficiario_cpf = viagem.beneficiario_cpf
    model.cargo_descricao = viagem.cargo_descricao
    model.funcao_descricao = viagem.funcao_descricao
    model.orgao_id = orgao_id
    model.orgao_pagamento_id = orgao_pagamento_id
    model.unidade_gestora_codigo = viagem.unidade_gestora_codigo
    model.unidade_gestora_nome = viagem.unidade_gestora_nome
    model.data_inicio_afastamento = viagem.data_inicio_afastamento
    model.data_fim_afastamento = viagem.data_fim_afastamento
    model.valor_diarias = viagem.valor_diarias
    model.valor_passagens = viagem.valor_passagens
    model.valor_devolucao = viagem.valor_devolucao
    model.valor_restituicao = viagem.valor_restituicao
    model.valor_taxa_agenciamento = viagem.valor_taxa_agenciamento
    model.valor_multa = viagem.valor_multa
    model.valor_total = viagem.valor_total
    model.payload_bruto = viagem.payload_bruto
    return model


def coleta_para_entidade(model: ColetaExecucaoModel) -> ColetaExecucao:
    return ColetaExecucao(
        id=model.id,
        iniciado_em=model.iniciado_em,
        finalizado_em=model.finalizado_em,
        status=StatusColeta(model.status),
        orgaos_consultados=list(model.orgaos_consultados or []),
        data_ida_de=model.data_ida_de,
        data_ida_ate=model.data_ida_ate,
        paginas_lidas=model.paginas_lidas,
        registros_recebidos=model.registros_recebidos,
        registros_inseridos=model.registros_inseridos,
        registros_atualizados=model.registros_atualizados,
        mensagem_erro=model.mensagem_erro,
    )


def aplicar_coleta(execucao: ColetaExecucao, model: ColetaExecucaoModel) -> ColetaExecucaoModel:
    model.iniciado_em = execucao.iniciado_em
    model.finalizado_em = execucao.finalizado_em
    model.status = execucao.status.value
    model.orgaos_consultados = list(execucao.orgaos_consultados)
    model.data_ida_de = execucao.data_ida_de
    model.data_ida_ate = execucao.data_ida_ate
    model.paginas_lidas = execucao.paginas_lidas
    model.registros_recebidos = execucao.registros_recebidos
    model.registros_inseridos = execucao.registros_inseridos
    model.registros_atualizados = execucao.registros_atualizados
    model.mensagem_erro = execucao.mensagem_erro
    return model
