from __future__ import annotations


class DominioError(Exception):
    """Erro de regra de negócio da aplicação."""


class RecursoNaoEncontrado(DominioError):
    def __init__(self, recurso: str, identificador: object) -> None:
        self.recurso = recurso
        self.identificador = identificador
        super().__init__(f"{recurso} '{identificador}' não encontrado")


class FonteExternaError(DominioError):
    """Falha ao consumir a API do Portal da Transparência."""

    def __init__(self, mensagem: str, *, status_code: int | None = None) -> None:
        self.status_code = status_code
        super().__init__(mensagem)


class AutenticacaoFonteExternaError(FonteExternaError):
    """Chave de API ausente, inválida ou sem permissão."""
