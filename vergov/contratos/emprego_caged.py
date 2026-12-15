"""
Contrato Pydantic: movimentacao de emprego formal (Novo CAGED / MTE).

Uma linha por movimentacao (admissao = +1, desligamento = -1), ja filtrada
pelo coletor para os municipios da demo e pela regra YAML para as
atividades caracteristicas do turismo (CNAE).
"""

import re
from datetime import date

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import int_flexivel


class EmpregoCaged(BaseModel):
    """Uma movimentacao do Novo CAGED."""

    competencia: date
    cod_ibge6: str
    subclasse_cnae: str
    saldo: int
    quantidade: int = 1

    @field_validator("competencia", mode="before")
    @classmethod
    def competencia_aaaamm(cls, v):
        texto = str(v or "").strip()
        if not re.fullmatch(r"\d{6}", texto):
            raise ValueError(f"Competencia deve ser AAAAMM: {v!r}")
        return date(int(texto[:4]), int(texto[4:]), 1)

    @field_validator("cod_ibge6", mode="before")
    @classmethod
    def ibge6(cls, v):
        texto = str(v or "").strip()
        if not re.fullmatch(r"\d{6}", texto):
            raise ValueError(f"Municipio deve ter 6 digitos: {v!r}")
        return texto

    @field_validator("subclasse_cnae", mode="before")
    @classmethod
    def cnae(cls, v):
        # O CSV lido como numero perde o zero da frente ("0151202" -> 151202).
        # Toda subclasse CNAE tem 7 digitos: completa com zeros (bug de 15/12).
        texto = re.sub(r"\D", "", str(v or "")).zfill(7)
        if len(texto) != 7:
            raise ValueError(f"Subclasse CNAE deve ter 7 digitos: {v!r}")
        return texto

    @field_validator("saldo", mode="before")
    @classmethod
    def saldo_mais_ou_menos_um(cls, v):
        valor = int_flexivel(v, None)
        if valor not in (1, -1):
            raise ValueError(f"Saldo da movimentacao deve ser 1 ou -1: {v!r}")
        return valor
