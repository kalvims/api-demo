"""Dublês de teste para os ports do domínio."""

from __future__ import annotations

from datetime import date

from api_demo.domain.entities import Viagem
from api_demo.domain.exceptions import FonteExternaError
from api_demo.domain.ports import ViagensGateway


class FakeViagensGateway(ViagensGateway):
    """Gateway em memória: devolve páginas pré-programadas por órgão.

    `erros` permite simular indisponibilidade da origem para um órgão específico.
    """

    def __init__(
        self,
        paginas_por_orgao: dict[str, list[list[Viagem]]] | None = None,
        *,
        erros: dict[str, Exception] | None = None,
        por_cpf: list[list[Viagem]] | None = None,
        por_id: dict[int, Viagem] | None = None,
    ) -> None:
        self._paginas = paginas_por_orgao or {}
        self._erros = erros or {}
        self._por_cpf = por_cpf or []
        self._por_id = por_id or {}
        self.chamadas: list[tuple[str, int]] = []

    def consultar_por_periodo(
        self,
        *,
        codigo_orgao: str,
        data_ida_de: date,
        data_ida_ate: date,
        data_retorno_de: date,
        data_retorno_ate: date,
        pagina: int = 1,
    ) -> list[Viagem]:
        self.chamadas.append((codigo_orgao, pagina))
        if codigo_orgao in self._erros:
            raise self._erros[codigo_orgao]
        paginas = self._paginas.get(codigo_orgao, [])
        return paginas[pagina - 1] if pagina <= len(paginas) else []

    def consultar_por_cpf(self, *, cpf: str, pagina: int = 1) -> list[Viagem]:
        self.chamadas.append((f"cpf:{cpf}", pagina))
        return self._por_cpf[pagina - 1] if pagina <= len(self._por_cpf) else []

    def consultar_por_id(self, id_externo: int) -> Viagem | None:
        self.chamadas.append((f"id:{id_externo}", 1))
        return self._por_id.get(id_externo)


def gateway_indisponivel(mensagem: str = "origem fora do ar") -> FonteExternaError:
    return FonteExternaError(mensagem, status_code=503)
