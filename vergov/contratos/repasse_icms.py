"""
Contrato Pydantic: repasse de ICMS por criterio (Lei Robin Hood / FJP).

Valida cada linha de transferencia antes de ir pra camada tratada.
Linhas invalidas vao pra tratada.rejeicoes com o motivo.

Padrao: caio-moliveira/sales-pipeline-project (SalesRecord)
        lvgalvao/data-engineering-roadmap (ProdutoSchema)
"""

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import float_flexivel


class RepasseICMS(BaseModel):
    """Uma linha de repasse de ICMS por criterio e mes."""

    cod_ibge: str
    ano: int
    mes: int
    criterio: str
    indice: float = 0.0
    valor_rs: float = 0.0
    fonte: str = "FJP - Lei Robin Hood"

    @field_validator("ano")
    @classmethod
    def validar_ano(cls, v: int) -> int:
        if v < 2000 or v > 2100:
            raise ValueError(f"Ano fora do intervalo: {v}")
        return v

    @field_validator("mes")
    @classmethod
    def validar_mes(cls, v: int) -> int:
        if v < 1 or v > 12:
            raise ValueError(f"Mes invalido: {v}")
        return v

    @field_validator("valor_rs", mode="before")
    @classmethod
    def converter_valor(cls, v: str | float | None) -> float:
        return float_flexivel(v, padrao=0.0)

    @field_validator("indice", mode="before")
    @classmethod
    def converter_indice(cls, v: str | float | None) -> float:
        return float_flexivel(v, padrao=0.0)

    @field_validator("criterio")
    @classmethod
    def validar_criterio(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Criterio nao pode ser vazio")
        return v.strip()
