"""
Contrato Pydantic: contrato da secretaria.

Valida cada contrato com fornecedor enviado via CSV pela secretaria.
"""

from datetime import date

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import data_flexivel, float_flexivel


class ContratoSecretaria(BaseModel):
    """Um contrato da secretaria com fornecedor."""

    contrato_id_externo: str | None = None
    fornecedor: str
    cnpj: str | None = None
    objeto: str
    tipo: str
    valor: float = 0.0
    data_inicio: date | None = None
    data_fim: date | None = None
    evento_relacionado: str | None = None
    situacao: str = "vigente"

    @field_validator("tipo")
    @classmethod
    def tipo_valido(cls, v):
        tipos = {"servico", "material", "locacao", "obra"}
        if v.lower() not in tipos:
            raise ValueError(f"Tipo invalido: {v}. Esperado: {tipos}")
        return v.lower()

    @field_validator("situacao")
    @classmethod
    def situacao_valida(cls, v):
        validas = {"vigente", "encerrado", "rescindido"}
        if v.lower() not in validas:
            raise ValueError(f"Situacao invalida: {v}. Esperado: {validas}")
        return v.lower()

    @field_validator("valor", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, 0.0)

    @field_validator("data_inicio", "data_fim", mode="before")
    @classmethod
    def data_ou_nulo(cls, v):
        return data_flexivel(v)
