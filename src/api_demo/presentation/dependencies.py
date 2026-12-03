from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import Depends, Query, Request

from api_demo.application.use_cases import (
    ListarExecucoesColetaUseCase,
    ListarOrgaosUseCase,
    ListarViagensUseCase,
    ObterEstatisticasUseCase,
    ObterViagemUseCase,
)
from api_demo.container import Container
from api_demo.domain.ports import PageRequest, ViagemFiltros
from api_demo.domain.ports.pagination import MAX_PAGE_SIZE
from api_demo.infrastructure.database.repositories.viagem import CAMPOS_ORDENACAO


def get_container(request: Request) -> Container:
    """Container criado no `create_app` e guardado em `app.state`.

    Um por aplicação (engine e pool de conexões compartilhados), e substituível
    via `dependency_overrides` nos testes.
    """
    return request.app.state.container


ContainerDep = Annotated[Container, Depends(get_container)]


def get_listar_viagens(container: ContainerDep) -> ListarViagensUseCase:
    return container.listar_viagens()


def get_obter_viagem(container: ContainerDep) -> ObterViagemUseCase:
    return container.obter_viagem()


def get_obter_estatisticas(container: ContainerDep) -> ObterEstatisticasUseCase:
    return container.obter_estatisticas()


def get_listar_orgaos(container: ContainerDep) -> ListarOrgaosUseCase:
    return container.listar_orgaos()


def get_listar_coletas(container: ContainerDep) -> ListarExecucoesColetaUseCase:
    return container.listar_coletas()


def get_paginacao(
    pagina: Annotated[int, Query(ge=1, description="Página (1-indexada)")] = 1,
    tamanho: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE, description="Registros por página")] = 20,
) -> PageRequest:
    return PageRequest(pagina=pagina, tamanho=tamanho)


def get_filtros_viagem(
    orgao_siafi: Annotated[
        str | None, Query(description="Código SIAFI do órgão", examples=["26000"])
    ] = None,
    ano: Annotated[int | None, Query(ge=1990, le=2100, description="Ano da PCDP")] = None,
    situacao: Annotated[str | None, Query(description="Situação da viagem")] = None,
    beneficiario: Annotated[
        str | None, Query(min_length=2, description="Parte do nome do beneficiário")
    ] = None,
    cpf: Annotated[
        str | None,
        Query(
            min_length=2,
            description="Fragmento do CPF (a origem mascara o CPF, então a busca é parcial)",
        ),
    ] = None,
    data_inicio_de: Annotated[
        date | None, Query(description="Afastamento iniciado a partir de (AAAA-MM-DD)")
    ] = None,
    data_inicio_ate: Annotated[
        date | None, Query(description="Afastamento iniciado até (AAAA-MM-DD)")
    ] = None,
    valor_total_min: Annotated[
        Decimal | None, Query(ge=0, description="Valor total mínimo da viagem")
    ] = None,
    ordenar_por: Annotated[str, Query(description="Campo de ordenação")] = (
        "data_inicio_afastamento"
    ),
    decrescente: Annotated[bool, Query(description="Ordem decrescente")] = True,
) -> ViagemFiltros:
    return ViagemFiltros(
        orgao_siafi=orgao_siafi,
        ano=ano,
        situacao=situacao,
        beneficiario=beneficiario,
        cpf=cpf,
        data_inicio_de=data_inicio_de,
        data_inicio_ate=data_inicio_ate,
        valor_total_min=valor_total_min,
        ordenar_por=ordenar_por,
        decrescente=decrescente,
    )


# Exposto na documentação do endpoint de listagem.
ORDENACOES_DISPONIVEIS = sorted(CAMPOS_ORDENACAO)
