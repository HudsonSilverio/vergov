"""
Contrato Pydantic: evento cultural/turistico.

Valida cada linha de evento enviada via CSV pela secretaria.
"""

from datetime import date

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import data_flexivel, float_flexivel, int_flexivel


class Evento(BaseModel):
    """Um evento do calendario da secretaria."""

    evento_id_externo: str | None = None
    nome: str
    tipo: str
    data_inicio: date | None = None
    data_fim: date | None = None
    orcamento_previsto: float = 0.0
    despesa_realizada: float = 0.0
    publico_estimado: int | None = None
    publico_real: int | None = None
    patrocinio_captado: float = 0.0
    local: str | None = None
    status: str = "planejado"
    origem_recurso: str | None = None  # proprio, icms, pnab, incentivo
    situacao_prestacao_contas: str | None = None

    @field_validator("origem_recurso", "situacao_prestacao_contas", mode="before")
    @classmethod
    def texto_minusculo(cls, v):
        if v is None or str(v).strip() == "":
            return None
        return str(v).strip().lower().replace(" ", "_")

    @field_validator("tipo")
    @classmethod
    def tipo_valido(cls, v):
        tipos = {"festival", "feira", "religioso", "esportivo", "exposicao", "outro"}
        if v.lower() not in tipos:
            raise ValueError(f"Tipo invalido: {v}. Esperado: {tipos}")
        return v.lower()

    @field_validator("status")
    @classmethod
    def status_valido(cls, v):
        validos = {"realizado", "cancelado", "planejado", "em_andamento"}
        if v.lower() not in validos:
            raise ValueError(f"Status invalido: {v}. Esperado: {validos}")
        return v.lower()

    @field_validator("orcamento_previsto", "despesa_realizada", "patrocinio_captado", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, 0.0)

    @field_validator("publico_estimado", "publico_real", mode="before")
    @classmethod
    def inteiro_ou_nulo(cls, v):
        return int_flexivel(v, None)

    @field_validator("data_inicio", "data_fim", mode="before")
    @classmethod
    def data_ou_nulo(cls, v):
        return data_flexivel(v)
