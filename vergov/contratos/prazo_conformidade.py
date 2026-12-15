"""
Contrato Pydantic: prazo de conformidade (ICMS Turismo, ICMS Patrimonio
Cultural, prestacao de contas de editais).

Toda data tem fonte (demo, secao 6). Data que ainda nao foi conferida fica
vazia com situacao 'a_confirmar': a VerGov nunca inventa prazo.
"""

from datetime import date

from pydantic import BaseModel, field_validator, model_validator

from vergov.contratos._helpers import data_flexivel


class PrazoConformidade(BaseModel):
    """Um prazo de um programa estadual ou municipal."""

    programa: str
    etapa: str
    data_limite: date | None = None
    responsavel: str | None = None
    fonte: str
    situacao_fonte: str = "confirmada"
    observacao: str | None = None

    @field_validator("programa", "etapa", "fonte")
    @classmethod
    def obrigatorio(cls, v):
        if not v or not str(v).strip():
            raise ValueError("Campo obrigatorio vazio")
        return str(v).strip()

    @field_validator("data_limite", mode="before")
    @classmethod
    def data(cls, v):
        return data_flexivel(v)

    @field_validator("situacao_fonte")
    @classmethod
    def situacao_valida(cls, v):
        if v not in ("confirmada", "a_confirmar"):
            raise ValueError("situacao_fonte deve ser 'confirmada' ou 'a_confirmar'")
        return v

    @model_validator(mode="after")
    def data_confirmada_tem_data(self):
        if self.situacao_fonte == "confirmada" and self.data_limite is None:
            raise ValueError("Prazo 'confirmado' precisa de data_limite")
        return self
