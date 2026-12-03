from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from api_demo.domain.entities import Orgao
from api_demo.domain.ports import OrgaoRepository
from api_demo.infrastructure.database.mappers import orgao_para_entidade
from api_demo.infrastructure.database.models import OrgaoModel


class OrgaoRepositorySQLAlchemy(OrgaoRepository):
    def __init__(self, session: Session) -> None:
        self._session = session
        # Cache por transação: evita um SELECT por viagem durante a coleta.
        self._cache: dict[str, OrgaoModel] = {}

    def listar(self) -> list[Orgao]:
        stmt = select(OrgaoModel).order_by(OrgaoModel.nome, OrgaoModel.codigo_siafi)
        return [orgao_para_entidade(m) for m in self._session.scalars(stmt)]  # type: ignore[misc]

    def buscar_por_codigo(self, codigo_siafi: str) -> Orgao | None:
        model = self._buscar_model(codigo_siafi)
        return orgao_para_entidade(model)

    def obter_ou_criar(self, orgao: Orgao | None) -> OrgaoModel | None:
        """Resolve o órgão para o model persistido, criando-o na primeira ocorrência.

        Os dados mais recentes sobrescrevem os anteriores — a API de origem pode
        corrigir nome/sigla ao longo do tempo.
        """
        if orgao is None:
            return None

        model = self._buscar_model(orgao.codigo_siafi)
        if model is None:
            model = OrgaoModel(codigo_siafi=orgao.codigo_siafi)
            self._session.add(model)

        model.nome = orgao.nome or model.nome
        model.sigla = orgao.sigla or model.sigla
        model.cnpj = orgao.cnpj or model.cnpj
        model.descricao_poder = orgao.descricao_poder or model.descricao_poder

        self._session.flush()
        self._cache[orgao.codigo_siafi] = model
        return model

    def _buscar_model(self, codigo_siafi: str) -> OrgaoModel | None:
        if codigo_siafi in self._cache:
            return self._cache[codigo_siafi]
        stmt = select(OrgaoModel).where(OrgaoModel.codigo_siafi == codigo_siafi)
        model = self._session.scalars(stmt).first()
        if model is not None:
            self._cache[codigo_siafi] = model
        return model
