"""
Contrato Pydantic: atendimento do CAT (Centro de Atendimento ao Turista).

Valida dados diarios de atendimento enviados via CSV pela secretaria.
"""

from datetime import date

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import data_flexivel, int_flexivel


class AtendimentoCAT(BaseModel):
    """Atendimento diario em um ponto do CAT."""

    data: date
    ponto_atendimento: str
    tipo_publico: str
    uf_pais_origem: str | None = None
    quantidade: int = 0

    @field_validator("data", mode="before")
    @classmethod
    def data_valida(cls, v):
        v = data_flexivel(v)
        if v is None:
            raise ValueError("Data e obrigatoria")
        return v

    @field_validator("quantidade", mode="before")
    @classmethod
    def quantidade_valida(cls, v):
        return int_flexivel(v, 0)
