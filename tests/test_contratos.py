"""
Testes dos contratos Pydantic e do validador.

Testa que:
- Dados validos passam sem erro
- Dados invalidos geram ValidationError com mensagem clara
- O validador grava corretamente nas tabelas Silver

Padrao: lvgalvao/data-engineering-roadmap (test_unitarios.py)
        caio-moliveira/sales-pipeline-project (test_transform.py)
"""

import os

import psycopg2
import pytest
from dotenv import load_dotenv
from pydantic import ValidationError

from vergov.contratos.despesa_funcao import DespesaFuncao
from vergov.contratos.despesa_pessoal import DespesaPessoal

load_dotenv()


# === DESPESA FUNCAO (RREO) ===


class TestDespesaFuncao:
    """Testes do contrato DespesaFuncao."""

    def test_linha_valida(self):
        registro = DespesaFuncao(
            exercicio=2024,
            periodo=3,
            cod_ibge="3162500",
            coluna="DOTACAO INICIAL",
            conta="Educacao",
            valor=1000000.50,
        )
        assert registro.exercicio == 2024
        assert registro.valor == 1000000.50

    def test_cod_ibge_converte_int_para_string(self):
        registro = DespesaFuncao(
            exercicio=2024,
            periodo=1,
            cod_ibge=3162500,
            coluna="DOTACAO INICIAL",
            conta="Saude",
        )
        assert registro.cod_ibge == "3162500"

    def test_valor_none_vira_zero(self):
        registro = DespesaFuncao(
            exercicio=2024,
            periodo=1,
            cod_ibge="3162500",
            coluna="DOTACAO INICIAL",
            conta="Saude",
            valor=None,
        )
        assert registro.valor == 0.0

    def test_valor_formato_brasileiro(self):
        registro = DespesaFuncao(
            exercicio=2024,
            periodo=1,
            cod_ibge="3162500",
            coluna="DOTACAO INICIAL",
            conta="Saude",
            valor="1.234.567,89",
        )
        assert registro.valor == 1234567.89

    def test_exercicio_invalido_rejeita(self):
        with pytest.raises(ValidationError, match="Exercicio fora do intervalo"):
            DespesaFuncao(
                exercicio=1999,
                periodo=1,
                cod_ibge="3162500",
                coluna="X",
                conta="Y",
            )

    def test_bimestre_invalido_rejeita(self):
        with pytest.raises(ValidationError, match="Bimestre deve ser 1-6"):
            DespesaFuncao(
                exercicio=2024,
                periodo=7,
                cod_ibge="3162500",
                coluna="X",
                conta="Y",
            )


# === DESPESA PESSOAL (RGF) ===


class TestDespesaPessoal:
    """Testes do contrato DespesaPessoal."""

    def test_linha_valida(self):
        registro = DespesaPessoal(
            exercicio=2024,
            periodo=2,
            cod_ibge="3162500",
            coluna="TOTAL (ULTIMOS 12 MESES)",
            conta="DESPESA BRUTA COM PESSOAL (I)",
            valor=15000000.00,
            poder="E",
        )
        assert registro.periodo == 2
        assert registro.poder == "E"

    def test_quadrimestre_invalido_rejeita(self):
        with pytest.raises(ValidationError, match="Quadrimestre deve ser 1-3"):
            DespesaPessoal(
                exercicio=2024,
                periodo=4,
                cod_ibge="3162500",
                coluna="X",
                conta="Y",
            )

    def test_valor_string_converte(self):
        registro = DespesaPessoal(
            exercicio=2024,
            periodo=1,
            cod_ibge="3162500",
            coluna="X",
            conta="Y",
            valor="500.000,00",
        )
        assert registro.valor == 500000.00


# === TABELAS SILVER NO BANCO ===


@pytest.fixture
def conexao():
    conn = psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )
    yield conn
    conn.close()


class TestTabelasSilver:
    """Verifica que as tabelas Silver existem e tem dados."""

    def test_despesa_funcao_tem_dados(self, conexao):
        cursor = conexao.cursor()
        cursor.execute("SELECT COUNT(*) FROM tratada.despesa_funcao;")
        total = cursor.fetchone()[0]
        assert total > 0

    def test_despesa_pessoal_tem_dados(self, conexao):
        cursor = conexao.cursor()
        cursor.execute("SELECT COUNT(*) FROM tratada.despesa_pessoal;")
        total = cursor.fetchone()[0]
        assert total > 0

    def test_zero_rejeicoes_nas_fontes_publicas(self, conexao):
        """Fonte publica nao pode ter linha rejeitada (o kit simulado planta rejeicoes
        de proposito, como a ocupacao acima de 100% do T1)."""
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM tratada.rejeicoes r "
            "JOIN bruta.envios e ON e.envio_id = r.envio_id WHERE e.origem = 'publica';"
        )
        total = cursor.fetchone()[0]
        assert total == 0

    def test_despesa_funcao_sjdr_presente(self, conexao):
        cursor = conexao.cursor()
        cursor.execute("SELECT COUNT(*) FROM tratada.despesa_funcao WHERE cod_ibge = '3162500';")
        total = cursor.fetchone()[0]
        assert total > 0
