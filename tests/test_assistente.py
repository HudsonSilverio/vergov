"""
Testes do modulo vergov/assistente/assistente.py.

Garante que:
- ia_disponivel() retorna bool corretamente
- Classe Assistente instancia com modelo
- Todos os metodos skeleton levantam NotImplementedError
- Catalogo FUNCOES_DISPONIVEIS esta completo
"""

import pytest

from vergov.assistente.assistente import (
    FUNCOES_DISPONIVEIS,
    Assistente,
    ia_disponivel,
)


class TestIaDisponivel:
    """Testes da funcao ia_disponivel()."""

    def test_retorna_bool(self):
        resultado = ia_disponivel()
        assert isinstance(resultado, bool)

    def test_reflete_presenca_pydantic_ai(self):
        """Se pydantic_ai nao esta instalado, deve retornar False."""
        # Em ambiente de teste sem --extra ia, deve ser False
        import importlib.util

        spec = importlib.util.find_spec("pydantic_ai")
        assert ia_disponivel() == (spec is not None)


class TestAssistenteInstancia:
    """Testes de criacao da classe Assistente."""

    def test_cria_com_modelo_padrao(self):
        a = Assistente()
        assert a.modelo == "ollama/llama3"

    def test_cria_com_modelo_custom(self):
        a = Assistente(modelo="openai:gpt-4o-mini")
        assert a.modelo == "openai:gpt-4o-mini"


class TestAssistenteSkeleton:
    """Todos os metodos devem levantar NotImplementedError."""

    @pytest.fixture
    def assistente(self):
        return Assistente()

    def test_filtrar_nao_implementado(self, assistente):
        with pytest.raises(NotImplementedError):
            assistente.filtrar("Qual o orcamento?")

    def test_escolher_funcao_nao_implementado(self, assistente):
        with pytest.raises(NotImplementedError):
            assistente.escolher_funcao("Qual o orcamento?")

    def test_consultar_nao_implementado(self, assistente):
        with pytest.raises(NotImplementedError):
            assistente.consultar("eventos", {}, None)

    def test_responder_nao_implementado(self, assistente):
        with pytest.raises(NotImplementedError):
            assistente.responder("pergunta", None, "eventos")

    def test_verificar_nao_implementado(self, assistente):
        with pytest.raises(NotImplementedError):
            assistente.verificar("resposta", None)

    def test_registrar_nao_implementado(self, assistente):
        with pytest.raises(NotImplementedError):
            assistente.registrar(
                secretaria="cultura_turismo",
                usuario="teste@teste.gov.br",
                pergunta="teste",
                funcao_escolhida=None,
                resposta=None,
                verificacao_ok=None,
                modelo_usado="ollama/llama3",
                chamadas_modelo=0,
                duracao_ms=0,
            )

    def test_perguntar_nao_implementado(self, assistente):
        with pytest.raises(NotImplementedError):
            assistente.perguntar("Qual o orcamento?", None, {"nome": "Teste"})


class TestCatalogoFuncoes:
    """Catalogo FUNCOES_DISPONIVEIS deve estar completo."""

    def test_tem_10_funcoes(self):
        assert len(FUNCOES_DISPONIVEIS) == 10

    @pytest.mark.parametrize(
        "funcao",
        [
            "orcamento_secretaria",
            "eventos",
            "patrimonio",
            "editais",
            "visitacao",
            "contratos_secretaria",
            "pessoal",
            "despesas_por_funcao",
            "alertas",
            "alertas_secretaria",
        ],
    )
    def test_funcao_no_catalogo(self, funcao):
        assert funcao in FUNCOES_DISPONIVEIS

    def test_cada_funcao_tem_descricao_e_params(self):
        for nome, info in FUNCOES_DISPONIVEIS.items():
            assert "descricao" in info, f"{nome} sem descricao"
            assert "params" in info, f"{nome} sem params"
            assert isinstance(info["descricao"], str)
            assert isinstance(info["params"], dict)
