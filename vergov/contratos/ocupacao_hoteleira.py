"""
Contrato Pydantic: Boletim de Ocupacao Hoteleira (BOH).

Valida dados mensais de ocupacao enviados via planilha pela secretaria.
"""

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import float_flexivel, int_flexivel


class OcupacaoHoteleira(BaseModel):
    """Ocupacao mensal de uma pousada/hotel."""

    pousada: str
    uh_disponiveis: int = 0
    uh_ocupadas_uteis: int = 0
    uh_ocupadas_fds: int | None = 0
    diarias_vendidas: int | None = 0
    hospedes: int | None = 0
    receita_hospedagem: float = 0.0
    uf_origem_principal: str | None = None

    @field_validator("uh_disponiveis", "uh_ocupadas_uteis", mode="before")
    @classmethod
    def inteiro_obrigatorio(cls, v):
        return int_flexivel(v, 0)

    @field_validator("uh_ocupadas_fds", "diarias_vendidas", "hospedes", mode="before")
    @classmethod
    def inteiro_opcional(cls, v):
        return int_flexivel(v, 0)

    @field_validator("receita_hospedagem", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, 0.0)
