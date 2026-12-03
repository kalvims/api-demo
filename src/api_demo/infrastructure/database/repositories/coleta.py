from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from api_demo.domain.entities import ColetaExecucao
from api_demo.domain.exceptions import RecursoNaoEncontrado
from api_demo.domain.ports import ColetaExecucaoRepository
from api_demo.infrastructure.database.mappers import aplicar_coleta, coleta_para_entidade
from api_demo.infrastructure.database.models import ColetaExecucaoModel


class ColetaExecucaoRepositorySQLAlchemy(ColetaExecucaoRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def registrar(self, execucao: ColetaExecucao) -> ColetaExecucao:
        model = aplicar_coleta(execucao, ColetaExecucaoModel())
        self._session.add(model)
        self._session.flush()
        execucao.id = model.id
        return execucao

    def atualizar(self, execucao: ColetaExecucao) -> ColetaExecucao:
        if execucao.id is None:
            raise ValueError("execução sem id não pode ser atualizada")
        model = self._session.get(ColetaExecucaoModel, execucao.id)
        if model is None:
            raise RecursoNaoEncontrado("ColetaExecucao", execucao.id)
        aplicar_coleta(execucao, model)
        self._session.flush()
        return execucao

    def listar_recentes(self, limite: int = 20) -> list[ColetaExecucao]:
        stmt = (
            select(ColetaExecucaoModel)
            .order_by(ColetaExecucaoModel.iniciado_em.desc())
            .limit(limite)
        )
        return [coleta_para_entidade(m) for m in self._session.scalars(stmt)]
