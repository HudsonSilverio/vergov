"""
Contrato Pydantic: pessoal da secretaria.

Valida cada servidor da secretaria enviado via CSV.
"""

from datetime import date

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import bool_flexivel, data_flexivel, float_flexivel, str_flexivel


class Pessoal(BaseModel):
    """Um servidor da secretaria."""

    matricula: str
    cargo: str
    vinculo: str
    lotacao: str
    salario_bruto: float = 0.0
    data_admissao: date | None = None
    ativo: bool = True

    @field_validator("matricula", mode="before")
    @classmethod
    def matricula_str(cls, v):
        return str_flexivel(v)

    @field_validator("vinculo")
    @classmethod
    def vinculo_valido(cls, v):
        validos = {"efetivo", "comissionado", "temporario", "estagiario"}
        if v.lower() not in validos:
            raise ValueError(f"Vinculo invalido: {v}. Esperado: {validos}")
        return v.lower()

    @field_validator("salario_bruto", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, 0.0)

    @field_validator("ativo", mode="before")
    @classmethod
    def ativo_bool(cls, v):
        return bool_flexivel(v)

    @field_validator("data_admissao", mode="before")
    @classmethod
    def data_ou_nulo(cls, v):
        return data_flexivel(v)
