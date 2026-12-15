"""
Testes de integracao do banco de dados.
Verifica que as migracoes criam a estrutura esperada
e que o dbt produz os modelos corretamente.

Padrao: lvgalvao/data-engineering-roadmap (test_unitarios.py + test_integration.py)
"""

import os

import psycopg2
import pytest
from dotenv import load_dotenv

load_dotenv()


@pytest.fixture
def conexao():
    """Fixture que cria e fecha uma conexao com o banco."""
    conn = psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )
    yield conn
    conn.close()


class TestEsquemas:
    """Verifica que os esquemas (camadas) existem no banco."""

    def test_esquema_bruta_existe(self, conexao):
        cursor = conexao.cursor()
        cursor.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name = 'bruta';")
        assert cursor.fetchone() is not None

    def test_esquema_tratada_existe(self, conexao):
        cursor = conexao.cursor()
        cursor.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name = 'tratada';")
        assert cursor.fetchone() is not None

    def test_esquema_pronta_existe(self, conexao):
        cursor = conexao.cursor()
        cursor.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name = 'pronta';")
        assert cursor.fetchone() is not None

    def test_esquema_auditoria_existe(self, conexao):
        cursor = conexao.cursor()
        cursor.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name = 'auditoria';")
        assert cursor.fetchone() is not None


class TestTabelaEnvios:
    """Verifica que a tabela bruta.envios existe e tem a estrutura certa."""

    def test_tabela_envios_existe(self, conexao):
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = 'bruta' AND table_name = 'envios';"
        )
        assert cursor.fetchone() is not None

    def test_hash_unico(self, conexao):
        """O indice unico no hash impede arquivo duplicado."""
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT indexdef FROM pg_indexes "
            "WHERE tablename = 'envios' AND indexname = 'idx_envios_hash';"
        )
        resultado = cursor.fetchone()
        assert resultado is not None
        assert "UNIQUE" in resultado[0].upper()


class TestDbtDimMunicipio:
    """Verifica que o dbt criou a dim_municipio corretamente."""

    def test_dim_municipio_existe(self, conexao):
        cursor = conexao.cursor()
        cursor.execute("SELECT count(*) FROM pronta.dim_municipio;")
        total = cursor.fetchone()[0]
        assert total == 853  # todos os municipios de MG (IBGE, decisao 018)

    def test_sjdr_presente(self, conexao):
        """Sao Joao del-Rei (piloto) deve estar na dimensao, com o nome oficial do IBGE."""
        cursor = conexao.cursor()
        cursor.execute("SELECT nome FROM pronta.dim_municipio WHERE cod_ibge = '3162500';")
        resultado = cursor.fetchone()
        assert resultado is not None
        assert resultado[0] == "São João del Rei"

    def test_populacao_censo_2022(self, conexao):
        """Tiradentes: 7.744 habitantes no Censo 2022 (demo, secao 1)."""
        cursor = conexao.cursor()
        cursor.execute("SELECT populacao FROM pronta.dim_municipio WHERE cod_ibge = '3168804';")
        assert cursor.fetchone()[0] == 7744


class TestMigracoes:
    """Verifica que o sistema de migracoes funciona."""

    def test_tabela_controle_existe(self, conexao):
        cursor = conexao.cursor()
        cursor.execute("SELECT count(*) FROM migracoes_aplicadas;")
        total = cursor.fetchone()[0]
        assert total >= 3  # pelo menos 3 migracoes aplicadas

    def test_migracoes_nao_duplicam(self, conexao):
        """Cada migracao aparece so uma vez."""
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT arquivo, count(*) FROM migracoes_aplicadas "
            "GROUP BY arquivo HAVING count(*) > 1;"
        )
        duplicadas = cursor.fetchall()
        assert len(duplicadas) == 0
