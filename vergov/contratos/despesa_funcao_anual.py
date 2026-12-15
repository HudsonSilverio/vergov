"""
Contrato Pydantic: despesa anual por funcao/subfuncao (SICONFI DCA Anexo I-E).

Valida cada linha extraida antes de ir pra camada tratada (Silver).
Linhas invalidas vao pra tratada.rejeicoes com o motivo.

No DCA o campo cod_conta vem sempre "TotalDespesas", entao o codigo da
funcao e da subfuncao e extraido do texto da conta (decisao 010):
    "13 - Cultura"                 -> funcao 13, sem subfuncao
    "23.695 - Turismo"             -> funcao 23, subfuncao 695
    "FU24 - Demais Subfuncoes"     -> funcao 24, subfuncao "demais"

Padrao: caio-moliveira/sales-pipeline-project (SalesRecord)
        lvgalvao/data-engineering-roadmap (ProdutoSchema)
"""

import re

from pydantic import BaseModel, field_validator, model_validator

from vergov.contratos._helpers import float_flexivel

# "13 - Cultura" ou "23.695 - Turismo"
_PADRAO_FUNCAO = re.compile(r"^(\d{2})(?:\.(\d{3}))?\s*-\s*\S")
# "FU24 - Demais Subfuncoes" (subfuncoes nao tipicas da funcao)
_PADRAO_DEMAIS = re.compile(r"^FU(\d{2})\s*-\s*Demais Subfun", re.IGNORECASE)

SUBFUNCAO_DEMAIS = "demais"


def extrair_codigos(conta: str) -> tuple[str, str | None]:
    """Extrai (funcao_codigo, subfuncao_codigo) do texto da conta do DCA.

    Levanta ValueError se a conta nao seguir nenhum dos padroes conhecidos.
    """
    texto = conta.strip()

    achado = _PADRAO_DEMAIS.match(texto)
    if achado:
        return achado.group(1), SUBFUNCAO_DEMAIS

    achado = _PADRAO_FUNCAO.match(texto)
    if achado:
        return achado.group(1), achado.group(2)

    raise ValueError(f"Conta fora do padrao 'NN - Nome' ou 'NN.NNN - Nome': {conta!r}")


class DespesaFuncaoAnual(BaseModel):
    """Uma linha do DCA Anexo I-E: uma conta (funcao ou subfuncao) x uma coluna."""

    exercicio: int
    cod_ibge: int | str
    instituicao: str | None = None
    coluna: str  # Despesas Empenhadas, Liquidadas, Pagas, Restos a Pagar...
    conta: str  # texto da funcao/subfuncao
    valor: float
    populacao: int | None = None
    funcao_codigo: str | None = None
    subfuncao_codigo: str | None = None

    @field_validator("exercicio")
    @classmethod
    def exercicio_valido(cls, v: int) -> int:
        if v < 2000 or v > 2100:
            raise ValueError(f"Exercicio fora do intervalo: {v}")
        return v

    @field_validator("cod_ibge", mode="before")
    @classmethod
    def cod_ibge_texto(cls, v) -> str:
        texto = str(v).strip()
        if not (texto.isdigit() and len(texto) == 7):
            raise ValueError(f"Codigo IBGE deve ter 7 digitos: {v!r}")
        return texto

    @field_validator("coluna", "conta")
    @classmethod
    def texto_preenchido(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Campo de texto vazio")
        return v.strip()

    @field_validator("valor", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        # Sem valor padrao: no DCA, linha sem valor e erro de origem, nao zero.
        convertido = float_flexivel(v, None)
        if convertido is None:
            raise ValueError("Valor ausente")
        return convertido

    @model_validator(mode="after")
    def preencher_codigos(self):
        funcao, subfuncao = extrair_codigos(self.conta)
        self.funcao_codigo = funcao
        self.subfuncao_codigo = subfuncao
        return self
