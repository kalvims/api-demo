from __future__ import annotations

from collections.abc import Callable
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

from api_demo.domain.ports import Page

T = TypeVar("T")
E = TypeVar("E")


class PaginaOut(BaseModel, Generic[T]):
    """Envelope de resposta paginada."""

    itens: list[T]
    total: int = Field(description="Total de registros que satisfazem o filtro")
    pagina: int
    tamanho: int
    total_paginas: int

    @classmethod
    def de_page(cls, page: Page[E], conversor: Callable[[E], T]) -> PaginaOut[T]:
        return cls(
            itens=[conversor(item) for item in page.itens],
            total=page.total,
            pagina=page.pagina,
            tamanho=page.tamanho,
            total_paginas=page.total_paginas,
        )


class ErroOut(BaseModel):
    """Corpo padrão das respostas de erro."""

    detail: str = Field(examples=["Viagem '123' não encontrado"])
