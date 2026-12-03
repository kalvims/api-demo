from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, RedirectResponse

from api_demo import __version__
from api_demo.container import Container
from api_demo.domain.exceptions import DominioError, FonteExternaError, RecursoNaoEncontrado
from api_demo.infrastructure.config import get_settings
from api_demo.infrastructure.logging import configurar_logging
from api_demo.presentation.routers import coletas, estatisticas, health, orgaos, viagens

logger = logging.getLogger(__name__)

PREFIXO_API = "/api/v1"

DESCRICAO = """
API de consulta às **viagens a serviço** do Governo Federal.

Os dados são extraídos da [API do Portal da Transparência](https://api.portaldatransparencia.gov.br/swagger-ui/index.html)
(seção *Viagens a serviço*) por um **serviço coletor** independente, que roda em
intervalos configuráveis e grava em PostgreSQL. Esta API apenas **lê** o que já
foi persistido — a separação mantém a consulta rápida e desacoplada da
disponibilidade e dos limites de requisição da fonte de origem.

### Arquitetura

```
Portal da Transparência ──► serviço coletor (APScheduler) ──► PostgreSQL ──► esta API REST
```

### Organização dos endpoints

| Recurso | Para quê |
|---|---|
| `GET /api/v1/viagens` | Lista paginada com filtros combináveis |
| `GET /api/v1/viagens/{id}` | Detalhe de uma viagem |
| `GET /api/v1/orgaos` | Órgãos presentes na base |
| `GET /api/v1/estatisticas` | Indicadores consolidados |
| `GET /api/v1/coletas` | Histórico de execuções do coletor |
| `GET /health` | Saúde do serviço e do banco |
"""

TAGS = [
    {"name": "Viagens", "description": "Consulta das viagens a serviço coletadas."},
    {"name": "Órgãos", "description": "Dimensão de órgãos (código SIAFI)."},
    {"name": "Estatísticas", "description": "Agregações sobre a base local."},
    {"name": "Coletas", "description": "Auditoria das execuções do serviço coletor."},
    {"name": "Infraestrutura", "description": "Healthcheck."},
]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    container: Container = app.state.container
    logger.info("API iniciada | banco=%s", container.settings.postgres_host)
    yield
    container.close()
    logger.info("API encerrada")


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(RecursoNaoEncontrado)
    async def _nao_encontrado(_: Request, exc: RecursoNaoEncontrado) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})

    @app.exception_handler(FonteExternaError)
    async def _fonte_externa(_: Request, exc: FonteExternaError) -> JSONResponse:
        logger.warning("falha na fonte externa: %s", exc)
        return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content={"detail": str(exc)})

    @app.exception_handler(DominioError)
    async def _dominio(_: Request, exc: DominioError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(exc)})

    @app.exception_handler(ValueError)
    async def _valor_invalido(_: Request, exc: ValueError) -> JSONResponse:
        # Regras de validação do domínio (ex.: campo de ordenação não permitido).
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content={"detail": str(exc)}
        )


def create_app(container: Container | None = None) -> FastAPI:
    """Monta a aplicação. `container` permite injetar dependências nos testes."""
    configurar_logging(get_settings().log_level)

    app = FastAPI(
        title="API Demo — Viagens a serviço (Portal da Transparência)",
        version=__version__,
        description=DESCRICAO,
        openapi_tags=TAGS,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        contact={"name": "Repositório", "url": "https://github.com"},
        license_info={"name": "MIT"},
    )

    app.state.container = container or Container()
    registrar_handlers(app)

    app.include_router(health.router)
    for modulo in (viagens, orgaos, estatisticas, coletas):
        app.include_router(modulo.router, prefix=PREFIXO_API)

    @app.get("/", include_in_schema=False)
    async def raiz() -> RedirectResponse:
        return RedirectResponse(url="/docs")

    return app


app = create_app()
