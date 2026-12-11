"""
Contrato Pydantic: orcamento da secretaria.

Valida cada linha de orcamento (funcao/subfuncao/programa/acao)
enviada via CSV pela secretaria.
"""

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import float_flexivel, int_flexivel


class OrcamentoSecretaria(BaseModel):
    """Uma linha de orcamento da secretaria."""

    exercicio: int
    funcao: str
    subfuncao: str
    programa: str
    acao: str
    dotacao_inicial: float = 0.0
    credito_adicional: float = 0.0
    dotacao_atualizada: float = 0.0
    empenhado: float = 0.0
    liquidado: float = 0.0
    pago: float = 0.0

    @field_validator("exercicio", mode="before")
    @classmethod
    def exercicio_inteiro(cls, v):
        return int_flexivel(v, None)

    @field_validator("exercicio")
    @classmethod
    def exercicio_valido(cls, v):
        if v < 2000 or v > 2030:
            raise ValueError(f"Exercicio fora do intervalo: {v}")
        return v

    @field_validator(
        "dotacao_inicial",
        "credito_adicional",
        "dotacao_atualizada",
        "empenhado",
        "liquidado",
        "pago",
        mode="before",
    )
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, 0.0)
