"""
Contrato Pydantic: pontuacao do ICMS Patrimonio Cultural (IEPHA-MG).

Uma linha por municipio por exercicio, lida do PDF da pontuacao definitiva.
Numeros vem como texto brasileiro ("32,00"); celula vazia vale zero.

Conciliacao por linha: o total precisa ser a soma das partes
(I-A + I-B + II-A + tombamentos + registros + III), com tolerancia de
1 centavo (arredondamento do PDF). Se nao bater, a linha e rejeitada.
"""

from pydantic import BaseModel, field_validator, model_validator

from vergov.contratos._helpers import float_flexivel, int_flexivel

PARTES = (
    "politica_cultural",
    "investimentos",
    "inventario",
    "soma_tombamentos",
    "soma_registros",
    "educacao_difusao",
)


class PontuacaoPatrimonio(BaseModel):
    """Pontuacao de um municipio no ICMS Patrimonio Cultural."""

    exercicio: int
    municipio: str
    politica_cultural: float = 0.0
    investimentos: float = 0.0
    inventario: float = 0.0
    protecao_municipal: float = 0.0
    soma_tombamentos: float = 0.0
    soma_registros: float = 0.0
    educacao_difusao: float = 0.0
    pontuacao_total: float

    @field_validator("exercicio", mode="before")
    @classmethod
    def exercicio_valido(cls, v):
        valor = int_flexivel(v, None)
        if valor is None or not 2000 <= valor <= 2100:
            raise ValueError(f"Exercicio invalido: {v!r}")
        return valor

    @field_validator("municipio")
    @classmethod
    def municipio_preenchido(cls, v):
        if not v or not v.strip():
            raise ValueError("Municipio vazio")
        return " ".join(v.split())

    @field_validator(*PARTES, "protecao_municipal", mode="before")
    @classmethod
    def numero(cls, v):
        return float_flexivel(v, 0.0)

    @field_validator("pontuacao_total", mode="before")
    @classmethod
    def total(cls, v):
        valor = float_flexivel(v, None)
        if valor is None:
            raise ValueError("Pontuacao total vazia")
        return valor

    @model_validator(mode="after")
    def total_bate_com_partes(self):
        soma = round(sum(getattr(self, parte) for parte in PARTES), 2)
        if abs(soma - self.pontuacao_total) > 0.011:
            raise ValueError(
                f"Total {self.pontuacao_total:.2f} diferente da soma das partes {soma:.2f}"
            )
        return self
