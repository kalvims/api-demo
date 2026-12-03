from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from api_demo.application.use_cases import ListarOrgaosUseCase
from api_demo.presentation.dependencies import get_listar_orgaos
from api_demo.presentation.schemas import OrgaoOut

router = APIRouter(prefix="/orgaos", tags=["Órgãos"])


@router.get(
    "",
    response_model=list[OrgaoOut],
    summary="Lista os órgãos presentes na base",
    description="Órgãos identificados a partir das viagens já coletadas.",
)
def listar_orgaos(
    use_case: Annotated[ListarOrgaosUseCase, Depends(get_listar_orgaos)],
) -> list[OrgaoOut]:
    return [OrgaoOut.de_entidade(orgao) for orgao in use_case.execute()]
