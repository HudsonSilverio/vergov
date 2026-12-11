"""
Assistente IA do VerGov.

Arquitetura PRD: no maximo 2 chamadas ao modelo por pergunta.
  - Chamada 1: escolher funcao de consultas/ e parametros
  - Chamada 2: escrever resposta em portugues citando numeros exatos

Regras:
  - Regra 6: a IA nunca escreve SQL. Escolhe funcao de consultas/.
  - Regra 6: todo numero da resposta deve estar no resultado da consulta.
  - Regra 7: texto de documentos chega marcado como nao confiavel.
  - Regra 8: toda pergunta vai para auditoria.perguntas.

Uso:
    from vergov.assistente.assistente import Assistente, ia_disponivel

    if ia_disponivel():
        assistente = Assistente(modelo="ollama/llama3")
        resposta = assistente.perguntar(pergunta, consultas, usuario)
"""

from __future__ import annotations

import importlib.util
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd

    from vergov.consultas.consultas import Consultas

# Funcoes disponiveis para a IA escolher (nome -> descricao).
# A IA recebe essa lista e seleciona uma funcao + parametros.
FUNCOES_DISPONIVEIS = {
    "orcamento_secretaria": {
        "descricao": "Orcamento da secretaria por funcao/subfuncao/programa/acao",
        "params": {"exercicio": "int (opcional)"},
    },
    "eventos": {
        "descricao": "Eventos culturais e turisticos",
        "params": {"exercicio": "int (opcional)", "tipo": "str (opcional)"},
    },
    "patrimonio": {
        "descricao": "Bens do patrimonio historico tombado",
        "params": {"estado_conservacao": "str (opcional): bom, regular, precario, ruinas"},
    },
    "editais": {
        "descricao": "Editais de fomento cultural (Aldir Blanc, Paulo Gustavo, etc)",
        "params": {"exercicio": "int (opcional)", "status": "str (opcional)"},
    },
    "visitacao": {
        "descricao": "Visitacao mensal em pontos turisticos",
        "params": {"ano": "int (opcional)", "mes": "int (opcional)"},
    },
    "contratos_secretaria": {
        "descricao": "Contratos da secretaria com fornecedores",
        "params": {"situacao": "str (opcional): vigente, encerrado, rescindido"},
    },
    "pessoal": {
        "descricao": "Servidores e folha da secretaria",
        "params": {"lotacao": "str (opcional)"},
    },
    "despesas_por_funcao": {
        "descricao": "Despesa publica por funcao (dados SICONFI)",
        "params": {"exercicio": "int (opcional)", "bimestre": "int (opcional)"},
    },
    "alertas": {
        "descricao": "Alertas fiscais ativos",
        "params": {"exercicio": "int (opcional)"},
    },
    "alertas_secretaria": {
        "descricao": "Alertas da secretaria (contratos, patrimonio, editais)",
        "params": {},
    },
}


def ia_disponivel() -> bool:
    """Verifica se pydantic-ai esta instalado (dependencia opcional)."""
    return importlib.util.find_spec("pydantic_ai") is not None


class Assistente:
    """Orquestra o pipeline de resposta em 2 chamadas ao modelo.

    Fluxo:
        pergunta -> filtrar() -> escolher_funcao() ->
        consultar() -> responder() -> verificar() -> registrar()
    """

    def __init__(self, modelo: str = "ollama/llama3"):
        """
        Args:
            modelo: identificador do modelo para pydantic-ai.
                    Ex: 'ollama/llama3', 'openai:gpt-4o-mini'.
        """
        self.modelo = modelo

    def filtrar(self, pergunta: str) -> dict:
        """Verifica se a pergunta e apropriada para responder.

        Deve rejeitar: dados de outras secretarias, SQL direto,
        perguntas sobre CPF ou dados pessoais sensiveis.

        Returns:
            {"permitido": bool, "motivo": str | None}
        """
        raise NotImplementedError("filtrar() sera implementado na fatia de IA")

    def escolher_funcao(
        self,
        pergunta: str,
        funcoes_disponiveis: dict | None = None,
    ) -> dict:
        """Chamada 1 ao modelo: escolhe funcao de consultas/ e parametros.

        Args:
            pergunta: texto do usuario.
            funcoes_disponiveis: catalogo de funcoes. Se None, usa FUNCOES_DISPONIVEIS.

        Returns:
            {"funcao": str, "parametros": dict, "confianca": float}
        """
        raise NotImplementedError("escolher_funcao() sera implementado na fatia de IA")

    def consultar(
        self,
        funcao: str,
        parametros: dict,
        consultas: "Consultas",
    ) -> "pd.DataFrame":
        """Executa a funcao escolhida na classe Consultas.

        Args:
            funcao: nome do metodo (ex: 'eventos').
            parametros: kwargs para o metodo.
            consultas: instancia da secretaria do usuario.

        Returns:
            DataFrame com o resultado da consulta.
        """
        raise NotImplementedError("consultar() sera implementado na fatia de IA")

    def responder(
        self,
        pergunta: str,
        resultado_consulta: "pd.DataFrame",
        funcao_usada: str,
    ) -> str:
        """Chamada 2 ao modelo: escreve resposta em portugues.

        A resposta cita os numeros exatamente como estao no DataFrame.
        Nao pode inventar valores que nao estejam no resultado.

        Returns:
            Texto da resposta em portugues com citacao da fonte.
        """
        raise NotImplementedError("responder() sera implementado na fatia de IA")

    def verificar(self, resposta: str, resultado_consulta: "pd.DataFrame") -> dict:
        """Verifica se todos os numeros da resposta estao no resultado.

        Regra 6: se qualquer numero da resposta nao estiver no DataFrame,
        a resposta nao e liberada. Tolerancia de arredondamento para 1 casa.

        Returns:
            {"ok": bool, "numeros_invalidos": list[str]}
        """
        raise NotImplementedError("verificar() sera implementado na fatia de IA")

    def registrar(
        self,
        secretaria: str,
        usuario: str,
        pergunta: str,
        funcao_escolhida: str | None,
        resposta: str | None,
        verificacao_ok: bool | None,
        modelo_usado: str,
        chamadas_modelo: int,
        duracao_ms: int,
    ) -> None:
        """Grava registro em auditoria.perguntas (Regra 8).

        Toda pergunta e registrada, incluindo as recusadas pelo filtro.
        """
        raise NotImplementedError("registrar() sera implementado na fatia de IA")

    def perguntar(
        self,
        pergunta: str,
        consultas: "Consultas",
        usuario: dict,
    ) -> dict:
        """Ponto de entrada: orquestra todo o pipeline de resposta.

        Args:
            pergunta: texto do usuario.
            consultas: instancia de Consultas da secretaria.
            usuario: dict com 'nome', 'email', 'secretaria'.

        Returns:
            {
                "resposta": str,          # texto para exibir
                "verificacao_ok": bool,   # numeros verificados?
                "funcao_usada": str,      # funcao chamada
                "dados": DataFrame,       # resultado bruto (para tabela fallback)
                "erro": str | None,       # mensagem de erro se houver
            }
        """
        raise NotImplementedError("perguntar() sera implementado na fatia de IA")
