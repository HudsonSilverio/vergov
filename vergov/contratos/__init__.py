"""Contratos Pydantic para validacao de dados."""

from vergov.contratos.contrato_secretaria import ContratoSecretaria
from vergov.contratos.despesa_funcao import DespesaFuncao
from vergov.contratos.despesa_funcao_anual import DespesaFuncaoAnual
from vergov.contratos.despesa_pessoal import DespesaPessoal
from vergov.contratos.edital_fomento import EditalFomento
from vergov.contratos.evento import Evento
from vergov.contratos.orcamento_secretaria import OrcamentoSecretaria
from vergov.contratos.patrimonio import Patrimonio
from vergov.contratos.pessoal import Pessoal
from vergov.contratos.visitacao import Visitacao

__all__ = [
    "ContratoSecretaria",
    "DespesaFuncao",
    "DespesaFuncaoAnual",
    "DespesaPessoal",
    "EditalFomento",
    "Evento",
    "OrcamentoSecretaria",
    "Patrimonio",
    "Pessoal",
    "Visitacao",
]
