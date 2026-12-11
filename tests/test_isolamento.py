"""
Testes de isolamento entre secretarias.

Testa que:
- O schema sec_cultura_turismo so mostra dados de Tiradentes
- O role sec_cultura_turismo_ro nao acessa outros schemas
- Views filtram corretamente por cod_ibge

Regra 5 do CLAUDE.md: "Isolamento garantido pelo banco."
"""

import os

import psycopg2
import pytest
from dotenv import load_dotenv

load_dotenv()


def _conectar():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )


@pytest.mark.isolamento
class TestIsolamentoViews:
    """Testa que as views filtram apenas dados de Tiradentes."""

    def test_view_despesa_funcao_so_tiradentes(self):
        conn = _conectar()
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT cod_ibge FROM sec_cultura_turismo.v_despesa_funcao;")
        municipios = [r[0] for r in cur.fetchall()]
        conn.close()

        # Se tem dados, so deve ser Tiradentes
        for m in municipios:
            assert m == "3168804", f"View expoe dados de outro municipio: {m}"

    def test_view_execucao_funcao_so_tiradentes(self):
        conn = _conectar()
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT cod_ibge FROM sec_cultura_turismo.v_execucao_funcao;")
        municipios = [r[0] for r in cur.fetchall()]
        conn.close()

        for m in municipios:
            assert m == "3168804"

    def test_view_municipio_so_tiradentes(self):
        conn = _conectar()
        cur = conn.cursor()
        cur.execute("SELECT cod_ibge, nome FROM sec_cultura_turismo.v_municipio;")
        resultado = cur.fetchall()
        conn.close()

        assert len(resultado) == 1
        assert str(resultado[0][0]) == "3168804"
        assert resultado[0][1] == "Tiradentes"

    def test_views_nao_expoem_sjdr(self):
        """SJDR (3162500) nao deve aparecer nas views da secretaria."""
        conn = _conectar()
        cur = conn.cursor()

        for view in [
            "v_despesa_funcao",
            "v_despesa_pessoal",
            "v_indicador_pessoal_rcl",
            "v_execucao_funcao",
            "v_alertas",
        ]:
            cur.execute(
                f"SELECT count(*) FROM sec_cultura_turismo.{view} WHERE cod_ibge = '3162500';"
            )
            total = cur.fetchone()[0]
            assert total == 0, f"View {view} expoe dados de SJDR!"

        conn.close()


@pytest.mark.isolamento
class TestIsolamentoRole:
    """Testa que o role sec_cultura_turismo_ro nao acessa outros schemas."""

    def test_role_existe(self):
        conn = _conectar()
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = 'sec_cultura_turismo_ro';")
        assert cur.fetchone() is not None
        conn.close()

    def test_role_tem_select_no_schema(self):
        conn = _conectar()
        cur = conn.cursor()
        cur.execute(
            "SELECT has_schema_privilege('sec_cultura_turismo_ro', 'sec_cultura_turismo', 'USAGE');"
        )
        assert cur.fetchone()[0] is True
        conn.close()

    def test_role_sem_acesso_bruta(self):
        conn = _conectar()
        cur = conn.cursor()
        cur.execute("SELECT has_schema_privilege('sec_cultura_turismo_ro', 'bruta', 'USAGE');")
        assert cur.fetchone()[0] is False
        conn.close()

    def test_role_sem_acesso_pronta(self):
        conn = _conectar()
        cur = conn.cursor()
        cur.execute("SELECT has_schema_privilege('sec_cultura_turismo_ro', 'pronta', 'USAGE');")
        assert cur.fetchone()[0] is False
        conn.close()
