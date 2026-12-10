"""
Contrato Pydantic: despesa por funcao (RREO Anexo 02).

Valida cada linha extraida antes de ir pra camada tratada (Silver).
Linhas invalidas vao pra tratada.rejeicoes com o motivo.

Padrao: caio-moliveira/sales-pipeline-project (SalesRecord)
        lvgalvao/data-engineering-roadmap (ProdutoSchema)
"""

from pydantic import BaseModel, field_validator


class DespesaFuncao(BaseModel):
    """Uma linha de despesa por funcao/subfuncao do RREO."""

    exercicio: int
    periodo: int                     # bimestre (1-6)
    cod_ibge: int | str
    coluna: str                      # tipo de valor (dotacao, empenhado, etc.)
    conta: str                       # funcao ou subfuncao
    cod_conta: str | None = None
    valor: float | None = None
    rotulo: str | None = None
    populacao: int | None = None

    @field_validator("exercicio")
    @classmethod
    def exercicio_valido(cls, v):
        if v < 2000 or v > 2030:
            raise ValueError(f"Exercicio fora do intervalo: {v}")
        return v

    @field_validator("periodo")
    @classmethod
    def periodo_valido(cls, v):
        if v < 1 or v > 6:
            raise ValueError(f"Bimestre deve ser 1-6, recebeu: {v}")
        return v

    @field_validator("cod_ibge", mode="before")
    @classmethod
    def cod_ibge_string(cls, v):
        return str(v)

    @field_validator("valor", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        if v is None:
            return 0.0
        if isinstance(v, str):
            # Formato brasileiro: "1.234,56" -> 1234.56
            v = v.replace(".", "").replace(",", ".")
        return float(v)
