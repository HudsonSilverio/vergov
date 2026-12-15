"""Contratos Pydantic para validacao de dados."""

from vergov.contratos.atendimento_cat import AtendimentoCAT
from vergov.contratos.contrato_secretaria import ContratoSecretaria
from vergov.contratos.despesa_funcao import DespesaFuncao
from vergov.contratos.despesa_funcao_anual import DespesaFuncaoAnual
from vergov.contratos.despesa_pessoal import DespesaPessoal
from vergov.contratos.edital_fomento import EditalFomento
from vergov.contratos.emprego_caged import EmpregoCaged
from vergov.contratos.evento import Evento
from vergov.contratos.ocupacao_hoteleira import OcupacaoHoteleira
from vergov.contratos.oferta_cadastur import OfertaCadastur
from vergov.contratos.orcamento_secretaria import OrcamentoSecretaria
from vergov.contratos.patrimonio import Patrimonio
from vergov.contratos.pessoal import Pessoal
from vergov.contratos.pontuacao_patrimonio import PontuacaoPatrimonio
from vergov.contratos.prazo_conformidade import PrazoConformidade
from vergov.contratos.repasse_icms import RepasseICMS
from vergov.contratos.visitacao import Visitacao

__all__ = [
    "AtendimentoCAT",
    "ContratoSecretaria",
    "DespesaFuncao",
    "DespesaFuncaoAnual",
    "DespesaPessoal",
    "EditalFomento",
    "EmpregoCaged",
    "Evento",
    "OcupacaoHoteleira",
    "OfertaCadastur",
    "OrcamentoSecretaria",
    "Patrimonio",
    "Pessoal",
    "PontuacaoPatrimonio",
    "PrazoConformidade",
    "RepasseICMS",
    "Visitacao",
]
