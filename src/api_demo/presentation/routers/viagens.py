from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path

from api_demo.application.use_cases import ListarViagensUseCase, ObterViagemUseCase
from api_demo.domain.ports import PageRequest, ViagemFiltros
from api_demo.presentation.dependencies import (
    ORDENACOES_DISPONIVEIS,
    get_filtros_viagem,
    get_listar_viagens,
    get_obter_viagem,
    get_paginacao,
)
from api_demo.presentation.schemas import ErroOut, PaginaOut, ViagemOut

router = APIRouter(prefix="/viagens", tags=["Viagens"])


@router.get(
    "",
    response_model=PaginaOut[ViagemOut],
    summary="Lista viagens a serviço",
    description=(
        "Consulta as viagens coletadas do Portal da Transparência, com filtros "
        "combináveis e paginação.\n\n"
        f"Campos aceitos em `ordenar_por`: `{'`, `'.join(ORDENACOES_DISPONIVEIS)}`."
    ),
)
def listar_viagens(
    filtros: Annotated[ViagemFiltros, Depends(get_filtros_viagem)],
    paginacao: Annotated[PageRequest, Depends(get_paginacao)],
    use_case: Annotated[ListarViagensUseCase, Depends(get_listar_viagens)],
) -> PaginaOut[ViagemOut]:
    pagina = use_case.execute(filtros, paginacao)
    return PaginaOut.de_page(pagina, ViagemOut.de_entidade)


@router.get(
    "/{id_externo}",
    response_model=ViagemOut,
    summary="Detalha uma viagem",
    responses={404: {"model": ErroOut, "description": "Viagem não encontrada na base local"}},
)
def obter_viagem(
    id_externo: Annotated[
        int, Path(ge=1, description="Identificador da viagem no Portal da Transparência")
    ],
    use_case: Annotated[ObterViagemUseCase, Depends(get_obter_viagem)],
) -> ViagemOut:
    return ViagemOut.de_entidade(use_case.execute(id_externo))
