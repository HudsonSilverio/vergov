"""
Contrato Pydantic: repasse de ICMS por criterio (Lei Robin Hood / FJP).

Valida cada linha de transferencia antes de ir pra camada tratada.
Linhas invalidas vao pra tratada.rejeicoes com o motivo.

- Valores vem como texto no padrao brasileiro ("13.633,27").
- Criterios sem indice proprio (ex.: as partes de "Meio Ambiente") ficam
  com indice vazio, nunca zero: zero significaria "nao recebe".
- O codigo IBGE de 7 digitos (do nome do arquivo) precisa bater com o
  ibge6 que vem dentro do dado.

Padrao: caio-moliveira/sales-pipeline-project (SalesRecord)
"""

from pydantic import BaseModel, field_validator, model_validator

from vergov.contratos._helpers import float_flexivel, int_flexivel


class RepasseICMS(BaseModel):
    """Uma linha de repasse de ICMS por criterio e mes."""

    cod_ibge: str
    ano: int
    mes: int
    criterio: str
    indice: float | None = None
    valor_rs: float
    fonte: str = "FJP - Lei Robin Hood"
    ibge6: str | None = None

    @field_validator("cod_ibge", "ibge6", mode="before")
    @classmethod
    def texto(cls, v):
        return None if v is None else str(v).strip()

    @field_validator("cod_ibge")
    @classmethod
    def validar_ibge(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 7:
            raise ValueError(f"Codigo IBGE deve ter 7 digitos: {v!r}")
        return v

    @field_validator("ano", "mes", mode="before")
    @classmethod
    def inteiro(cls, v):
        return int_flexivel(v, None)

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
    def converter_valor(cls, v):
        valor = float_flexivel(v, padrao=None)
        if valor is None:
            raise ValueError("Valor vazio")
        return valor

    @field_validator("indice", mode="before")
    @classmethod
    def converter_indice(cls, v):
        return float_flexivel(v, padrao=None)

    @field_validator("criterio")
    @classmethod
    def validar_criterio(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Criterio nao pode ser vazio")
        return v.strip()

    @model_validator(mode="after")
    def ibge_confere(self):
        if self.ibge6 and self.cod_ibge[:6] != self.ibge6[:6]:
            raise ValueError(
                f"Municipio do arquivo ({self.cod_ibge}) diferente do dado ({self.ibge6})"
            )
        return self
