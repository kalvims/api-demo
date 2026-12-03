from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")

MAX_PAGE_SIZE = 100


@dataclass(frozen=True, slots=True)
class PageRequest:
    """Paginação solicitada (1-indexada, como na API de origem)."""

    pagina: int = 1
    tamanho: int = 20

    def __post_init__(self) -> None:
        if self.pagina < 1:
            raise ValueError("pagina deve ser >= 1")
        if not 1 <= self.tamanho <= MAX_PAGE_SIZE:
            raise ValueError(f"tamanho deve estar entre 1 e {MAX_PAGE_SIZE}")

    @property
    def offset(self) -> int:
        return (self.pagina - 1) * self.tamanho


@dataclass(frozen=True, slots=True)
class Page(Generic[T]):
    """Fatia de resultados acompanhada dos metadados de paginação."""

    itens: list[T]
    total: int
    pagina: int
    tamanho: int

    @property
    def total_paginas(self) -> int:
        if self.tamanho <= 0:
            return 0
        return -(-self.total // self.tamanho)  # divisão com arredondamento para cima
