from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from api_demo.application.use_cases import ObterEstatisticasUseCase
from api_demo.presentation.dependencies import get_obter_estatisticas
from api_demo.presentation.schemas import EstatisticasOut

router = APIRouter(prefix="/estatisticas", tags=["Estatísticas"])


@router.get(
    "",
    response_model=EstatisticasOut,
    summary="Indicadores consolidados",
    description="Totais, médias, período coberto e ranking de órgãos por valor.",
)
def obter_estatisticas(
    use_case: Annotated[ObterEstatisticasUseCase, Depends(get_obter_estatisticas)],
) -> EstatisticasOut:
    return EstatisticasOut.de_dicionario(use_case.execute())
