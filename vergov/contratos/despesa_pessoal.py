"""
Contrato Pydantic: despesa com pessoal (RGF Anexo 01).

Valida cada linha extraida antes de ir pra camada tratada (Silver).
Linhas invalidas vao pra tratada.rejeicoes com o motivo.

Padrao: caio-moliveira/sales-pipeline-project (SalesRecord)
        lvgalvao/data-engineering-roadmap (ProdutoSchema)
"""

from pydantic import BaseModel, field_validator

from vergov.contratos._helpers import float_flexivel


class DespesaPessoal(BaseModel):
    """Uma linha de despesa com pessoal / RCL do RGF."""

    exercicio: int
    periodo: int  # quadrimestre (1-3)
    cod_ibge: int | str
    coluna: str  # tipo de valor
    conta: str  # conta RGF (DespesaComPessoalBruta, etc.)
    cod_conta: str | None = None
    valor: float | None = None
    populacao: int | None = None
    poder: str | None = None  # E=Executivo, L=Legislativo
    instituicao: str | None = None

    @field_validator("exercicio")
    @classmethod
    def exercicio_valido(cls, v):
        if v < 2000 or v > 2030:
            raise ValueError(f"Exercicio fora do intervalo: {v}")
        return v

    @field_validator("periodo")
    @classmethod
    def periodo_valido(cls, v):
        if v < 1 or v > 3:
            raise ValueError(f"Quadrimestre deve ser 1-3, recebeu: {v}")
        return v

    @field_validator("cod_ibge", mode="before")
    @classmethod
    def cod_ibge_string(cls, v):
        return str(v)

    @field_validator("valor", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, 0.0)
