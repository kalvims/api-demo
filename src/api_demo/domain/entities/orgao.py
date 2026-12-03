from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Orgao:
    """Órgão público da estrutura do Governo Federal (dimensão)."""

    codigo_siafi: str
    nome: str | None = None
    sigla: str | None = None
    cnpj: str | None = None
    descricao_poder: str | None = None

    def __post_init__(self) -> None:
        if not self.codigo_siafi:
            raise ValueError("codigo_siafi é obrigatório")
