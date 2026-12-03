from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from api_demo.domain.entities import Orgao


class OrgaoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    codigo_siafi: str = Field(examples=["26000"], description="Código do órgão no SIAFI")
    nome: str | None = Field(default=None, examples=["Ministério da Educação"])
    sigla: str | None = Field(default=None, examples=["MEC"])
    cnpj: str | None = None
    descricao_poder: str | None = Field(default=None, examples=["Executivo"])

    @classmethod
    def de_entidade(cls, orgao: Orgao) -> OrgaoOut:
        return cls.model_validate(orgao)
