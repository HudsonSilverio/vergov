"""
Contrato Pydantic: edital de fomento cultural.

Valida cada edital (Lei Aldir Blanc, Paulo Gustavo, etc.)
enviado via CSV pela secretaria.
"""

from datetime import date

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import data_flexivel, float_flexivel, int_flexivel


class EditalFomento(BaseModel):
    """Um edital de fomento cultural."""

    edital_id_externo: str | None = None
    nome_edital: str
    lei_base: str
    valor_total: float = 0.0
    vagas: int = 0
    data_abertura: date | None = None
    data_encerramento: date | None = None
    inscritos: int = 0
    aprovados: int = 0
    valor_por_projeto: float = 0.0
    valor_pago: float | None = None
    prazo_prestacao_contas: date | None = None
    status: str = "aberto"

    @field_validator("valor_pago", mode="before")
    @classmethod
    def valor_ou_nulo(cls, v):
        return float_flexivel(v, None)

    @field_validator("prazo_prestacao_contas", mode="before")
    @classmethod
    def prazo_ou_nulo(cls, v):
        return data_flexivel(v)

    @field_validator("lei_base")
    @classmethod
    def lei_valida(cls, v):
        validas = {"aldir_blanc", "paulo_gustavo", "municipal", "pnab", "estadual"}
        if v.lower().replace(" ", "_") not in validas:
            raise ValueError(f"Lei base invalida: {v}. Esperado: {validas}")
        return v.lower().replace(" ", "_")

    @field_validator("status")
    @classmethod
    def status_valido(cls, v):
        validos = {"aberto", "encerrado", "em_execucao", "prestacao_contas"}
        if v.lower().replace(" ", "_") not in validos:
            raise ValueError(f"Status invalido: {v}. Esperado: {validos}")
        return v.lower().replace(" ", "_")

    @field_validator("valor_total", "valor_por_projeto", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, 0.0)

    @field_validator("vagas", "inscritos", "aprovados", mode="before")
    @classmethod
    def inteiro(cls, v):
        return int_flexivel(v, 0)

    @field_validator("data_abertura", "data_encerramento", mode="before")
    @classmethod
    def data_ou_nulo(cls, v):
        return data_flexivel(v)
