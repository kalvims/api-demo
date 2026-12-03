from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from api_demo.application.use_cases import ListarExecucoesColetaUseCase
from api_demo.presentation.dependencies import get_listar_coletas
from api_demo.presentation.schemas import ColetaExecucaoOut

router = APIRouter(prefix="/coletas", tags=["Coletas"])


@router.get(
    "",
    response_model=list[ColetaExecucaoOut],
    summary="Histórico de execuções da coleta",
    description=(
        "Auditoria do serviço coletor: quando rodou, quais órgãos consultou, "
        "quantos registros entraram e eventuais erros."
    ),
)
def listar_coletas(
    use_case: Annotated[ListarExecucoesColetaUseCase, Depends(get_listar_coletas)],
    limite: Annotated[int, Query(ge=1, le=100, description="Execuções a retornar")] = 20,
) -> list[ColetaExecucaoOut]:
    return [ColetaExecucaoOut.de_entidade(e) for e in use_case.execute(limite)]
