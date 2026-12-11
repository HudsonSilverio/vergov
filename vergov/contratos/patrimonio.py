"""
Contrato Pydantic: patrimonio historico tombado.

Valida cada bem do patrimonio enviado via CSV pela secretaria.
"""

from datetime import date

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import bool_flexivel, data_flexivel, float_flexivel, int_flexivel


class Patrimonio(BaseModel):
    """Um bem do patrimonio historico."""

    bem_id_externo: str | None = None
    nome: str
    tipo: str
    endereco: str | None = None
    tombamento: str
    ano_tombamento: int | None = None
    estado_conservacao: str
    ultima_vistoria: date | None = None
    intervencao_necessaria: bool = False
    custo_estimado_restauro: float = 0.0
    responsavel: str | None = None

    @field_validator("tipo")
    @classmethod
    def tipo_valido(cls, v):
        tipos = {"edificacao", "conjunto", "paisagem", "bem_movel"}
        if v.lower() not in tipos:
            raise ValueError(f"Tipo invalido: {v}. Esperado: {tipos}")
        return v.lower()

    @field_validator("tombamento")
    @classmethod
    def tombamento_valido(cls, v):
        validos = {"municipal", "estadual", "federal"}
        if v.lower() not in validos:
            raise ValueError(f"Tombamento invalido: {v}. Esperado: {validos}")
        return v.lower()

    @field_validator("estado_conservacao")
    @classmethod
    def estado_valido(cls, v):
        validos = {"bom", "regular", "precario", "ruinas"}
        if v.lower() not in validos:
            raise ValueError(f"Estado invalido: {v}. Esperado: {validos}")
        return v.lower()

    @field_validator("ano_tombamento", mode="before")
    @classmethod
    def ano_ou_nulo(cls, v):
        return int_flexivel(v, None)

    @field_validator("intervencao_necessaria", mode="before")
    @classmethod
    def intervencao_bool(cls, v):
        return bool_flexivel(v)

    @field_validator("custo_estimado_restauro", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, 0.0)

    @field_validator("ultima_vistoria", mode="before")
    @classmethod
    def data_ou_nulo(cls, v):
        return data_flexivel(v)
