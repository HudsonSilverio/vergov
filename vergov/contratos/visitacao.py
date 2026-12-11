"""
Contrato Pydantic: visitacao em pontos turisticos.

Valida dados mensais de visitacao enviados via CSV pela secretaria.
"""

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import bool_flexivel, float_flexivel, int_flexivel


class Visitacao(BaseModel):
    """Visitacao mensal de um ponto turistico."""

    ponto_id_externo: str | None = None
    nome: str
    tipo: str
    mes: int
    ano: int
    visitantes: int = 0
    receita_ingresso: float = 0.0
    horario_funcionamento: str | None = None
    necessita_manutencao: bool = False

    @field_validator("tipo")
    @classmethod
    def tipo_valido(cls, v):
        tipos = {
            "museu",
            "igreja",
            "natureza",
            "gastronomia",
            "historico",
            "monumento",
            "passeio",
            "mirante",
            "praca",
            "outro",
        }
        if v.lower() not in tipos:
            raise ValueError(f"Tipo invalido: {v}. Esperado: {tipos}")
        return v.lower()

    @field_validator("mes", mode="before")
    @classmethod
    def mes_valido(cls, v):
        v = int_flexivel(v, None)
        if v is None or v < 1 or v > 12:
            raise ValueError(f"Mes deve ser 1-12, recebeu: {v}")
        return v

    @field_validator("ano", mode="before")
    @classmethod
    def ano_valido(cls, v):
        v = int_flexivel(v, None)
        if v is None or v < 2000 or v > 2030:
            raise ValueError(f"Ano fora do intervalo: {v}")
        return v

    @field_validator("visitantes", mode="before")
    @classmethod
    def inteiro(cls, v):
        return int_flexivel(v, 0)

    @field_validator("receita_ingresso", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, 0.0)

    @field_validator("necessita_manutencao", mode="before")
    @classmethod
    def manutencao_bool(cls, v):
        return bool_flexivel(v)
