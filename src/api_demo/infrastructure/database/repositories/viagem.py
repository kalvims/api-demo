from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.orm import Session

from api_demo.domain.entities import ResultadoColeta, Viagem
from api_demo.domain.ports import Page, PageRequest, ViagemFiltros, ViagemRepository
from api_demo.infrastructure.database.mappers import aplicar_viagem, viagem_para_entidade
from api_demo.infrastructure.database.models import OrgaoModel, ViagemModel
from api_demo.infrastructure.database.repositories.orgao import OrgaoRepositorySQLAlchemy

# Campos aceitos em `ordenar_por`: evita injeção via parâmetro de ordenação.
CAMPOS_ORDENACAO: dict[str, Any] = {
    "data_inicio_afastamento": ViagemModel.data_inicio_afastamento,
    "valor_total": ViagemModel.valor_total,
    "ano": ViagemModel.ano,
    "beneficiario_nome": ViagemModel.beneficiario_nome,
    "id_externo": ViagemModel.id_externo,
}

_ZERO = Decimal("0")


def _somente_digitos(coluna: ColumnElement[str | None]) -> ColumnElement[str | None]:
    """Remove pontuação e máscara do CPF para permitir busca por fragmento."""
    sem_ponto = func.replace(coluna, ".", "")
    sem_hifen = func.replace(sem_ponto, "-", "")
    return func.replace(sem_hifen, "*", "")


class ViagemRepositorySQLAlchemy(ViagemRepository):
    def __init__(self, session: Session, orgaos: OrgaoRepositorySQLAlchemy) -> None:
        self._session = session
        self._orgaos = orgaos

    # ── escrita ──────────────────────────────────────────────────────────────

    def upsert_many(self, viagens: list[Viagem]) -> ResultadoColeta:
        if not viagens:
            return ResultadoColeta()

        # Último registro vence quando a mesma viagem vem repetida no lote.
        por_id: dict[int, Viagem] = {v.id_externo: v for v in viagens}
        existentes = self._carregar_existentes(list(por_id))

        inseridos = atualizados = 0
        for id_externo, viagem in por_id.items():
            orgao = self._orgaos.obter_ou_criar(viagem.orgao)
            orgao_pagamento = self._orgaos.obter_ou_criar(viagem.orgao_pagamento)

            model = existentes.get(id_externo)
            if model is None:
                model = ViagemModel()
                self._session.add(model)
                inseridos += 1
            else:
                atualizados += 1

            aplicar_viagem(
                viagem,
                model,
                orgao_id=orgao.id if orgao else None,
                orgao_pagamento_id=orgao_pagamento.id if orgao_pagamento else None,
            )

        self._session.flush()
        return ResultadoColeta(inseridos=inseridos, atualizados=atualizados)

    def _carregar_existentes(self, ids_externos: list[int]) -> dict[int, ViagemModel]:
        stmt = select(ViagemModel).where(ViagemModel.id_externo.in_(ids_externos))
        return {m.id_externo: m for m in self._session.scalars(stmt).unique()}

    # ── leitura ──────────────────────────────────────────────────────────────

    def buscar_por_id_externo(self, id_externo: int) -> Viagem | None:
        stmt = select(ViagemModel).where(ViagemModel.id_externo == id_externo)
        model = self._session.scalars(stmt).unique().first()
        return viagem_para_entidade(model) if model else None

    def listar(self, filtros: ViagemFiltros, pagina: PageRequest) -> Page[Viagem]:
        condicoes = self._condicoes(filtros)

        total = self._session.scalar(
            select(func.count())
            .select_from(ViagemModel)
            .join(OrgaoModel, ViagemModel.orgao_id == OrgaoModel.id, isouter=True)
            .where(*condicoes)
        )

        coluna = CAMPOS_ORDENACAO[filtros.ordenar_por]
        ordem = coluna.desc() if filtros.decrescente else coluna.asc()

        stmt: Select[tuple[ViagemModel]] = (
            select(ViagemModel)
            .join(OrgaoModel, ViagemModel.orgao_id == OrgaoModel.id, isouter=True)
            .where(*condicoes)
            # `id_externo` como critério de desempate garante paginação estável.
            .order_by(ordem.nullslast(), ViagemModel.id_externo.desc())
            .offset(pagina.offset)
            .limit(pagina.tamanho)
        )

        itens = [viagem_para_entidade(m) for m in self._session.scalars(stmt).unique()]
        return Page(itens=itens, total=total or 0, pagina=pagina.pagina, tamanho=pagina.tamanho)

    def _condicoes(self, filtros: ViagemFiltros) -> list[Any]:
        if filtros.ordenar_por not in CAMPOS_ORDENACAO:
            raise ValueError(
                f"ordenação inválida: '{filtros.ordenar_por}'. "
                f"Use um de: {', '.join(sorted(CAMPOS_ORDENACAO))}"
            )

        condicoes: list[Any] = []
        if filtros.orgao_siafi:
            condicoes.append(OrgaoModel.codigo_siafi == filtros.orgao_siafi)
        if filtros.ano:
            condicoes.append(ViagemModel.ano == filtros.ano)
        if filtros.situacao:
            condicoes.append(ViagemModel.situacao.ilike(filtros.situacao))
        if filtros.beneficiario:
            condicoes.append(ViagemModel.beneficiario_nome.ilike(f"%{filtros.beneficiario}%"))
        if filtros.cpf:
            # A origem mascara o CPF (`***.456.789-**`), por isso a busca é por fragmento.
            fragmento = "".join(c for c in filtros.cpf if c.isdigit())
            if fragmento:
                condicoes.append(
                    _somente_digitos(ViagemModel.beneficiario_cpf).like(f"%{fragmento}%")
                )
        if filtros.data_inicio_de:
            condicoes.append(ViagemModel.data_inicio_afastamento >= filtros.data_inicio_de)
        if filtros.data_inicio_ate:
            condicoes.append(ViagemModel.data_inicio_afastamento <= filtros.data_inicio_ate)
        if filtros.valor_total_min is not None:
            condicoes.append(ViagemModel.valor_total >= filtros.valor_total_min)
        return condicoes

    def estatisticas(self) -> dict[str, Any]:
        totais = self._session.execute(
            select(
                func.count(ViagemModel.id),
                func.coalesce(func.sum(ViagemModel.valor_total), _ZERO),
                func.coalesce(func.sum(ViagemModel.valor_diarias), _ZERO),
                func.coalesce(func.sum(ViagemModel.valor_passagens), _ZERO),
                func.min(ViagemModel.data_inicio_afastamento),
                func.max(ViagemModel.data_fim_afastamento),
                func.max(ViagemModel.coletado_em),
            )
        ).one()

        por_orgao = self._session.execute(
            select(
                OrgaoModel.codigo_siafi,
                OrgaoModel.sigla,
                OrgaoModel.nome,
                func.count(ViagemModel.id),
                func.coalesce(func.sum(ViagemModel.valor_total), _ZERO),
            )
            .join(ViagemModel, ViagemModel.orgao_id == OrgaoModel.id)
            .group_by(OrgaoModel.codigo_siafi, OrgaoModel.sigla, OrgaoModel.nome)
            .order_by(func.coalesce(func.sum(ViagemModel.valor_total), _ZERO).desc())
            .limit(10)
        ).all()

        quantidade, valor_total, diarias, passagens, inicio, fim, coletado_em = totais
        return {
            "total_viagens": quantidade,
            "valor_total": Decimal(valor_total),
            "valor_total_diarias": Decimal(diarias),
            "valor_total_passagens": Decimal(passagens),
            "valor_medio_viagem": (
                (Decimal(valor_total) / quantidade).quantize(Decimal("0.01"))
                if quantidade
                else _ZERO
            ),
            "primeiro_afastamento": inicio,
            "ultimo_afastamento": fim,
            "ultima_coleta_em": coletado_em,
            "por_orgao": [
                {
                    "codigo_siafi": codigo,
                    "sigla": sigla,
                    "nome": nome,
                    "total_viagens": total,
                    "valor_total": Decimal(valor),
                }
                for codigo, sigla, nome, total, valor in por_orgao
            ],
        }
