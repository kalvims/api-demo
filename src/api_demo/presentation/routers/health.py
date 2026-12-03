from __future__ import annotations

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text

from api_demo.container import Container
from api_demo.presentation.dependencies import get_container

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Infraestrutura"])


class SaudeOut(BaseModel):
    status: Literal["ok", "degradado"]
    banco: Literal["ok", "indisponivel"]
    versao: str


@router.get(
    "/health",
    response_model=SaudeOut,
    summary="Verificação de saúde",
    description="Usado pelo healthcheck do Docker: confirma processo de pé e banco acessível.",
)
def health(
    resposta: Response,
    container: Annotated[Container, Depends(get_container)],
) -> SaudeOut:
    from api_demo import __version__

    try:
        with container.engine.connect() as conexao:
            conexao.execute(text("SELECT 1"))
        banco: Literal["ok", "indisponivel"] = "ok"
    except Exception:
        logger.exception("healthcheck: banco de dados inacessível")
        banco = "indisponivel"
        resposta.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return SaudeOut(status="ok" if banco == "ok" else "degradado", banco=banco, versao=__version__)
