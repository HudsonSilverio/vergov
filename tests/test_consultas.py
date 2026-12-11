"""
Testes do modulo de consultas (porta unica de leitura).

Testa que:
- Consultas retornam DataFrames com as colunas esperadas
- Filtros de exercicio e bimestre funcionam
- Timeout de 3s esta configurado
- Consultas so retornam dados de Tiradentes (isolamento)
"""

import pandas as pd
import pytest

from vergov.consultas.consultas import TIMEOUT_MS, Consultas


@pytest.fixture
def consultas():
    return Consultas("cultura_turismo")


class TestConsultasBasicas:
    """Testa que as consultas retornam dados."""

    def test_municipio(self, consultas):
        df = consultas.municipio()
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        assert df.iloc[0]["nome"] == "Tiradentes"

    def test_despesas_por_funcao(self, consultas):
        df = consultas.despesas_por_funcao()
        assert isinstance(df, pd.DataFrame)
        # Tiradentes tem dados RREO
        assert not df.empty
        assert "funcao_subfuncao" in df.columns
        assert "dotacao_atualizada" in df.columns
        assert "empenhado" in df.columns

    def test_execucao_por_funcao(self, consultas):
        df = consultas.execucao_por_funcao()
        assert isinstance(df, pd.DataFrame)
        assert "situacao_execucao" in df.columns

    def test_alertas_vazio_tiradentes(self, consultas):
        """Tiradentes nao tem alertas (dados de consorcio)."""
        df = consultas.alertas()
        assert isinstance(df, pd.DataFrame)
        # Pode ser vazio — nao tem pessoal/RCL nem dotacao > 1M

    def test_exercicios_disponiveis(self, consultas):
        exercicios = consultas.exercicios_disponiveis()
        assert isinstance(exercicios, list)
        assert 2024 in exercicios

    def test_bimestres_disponiveis(self, consultas):
        bimestres = consultas.bimestres_disponiveis(2024)
        assert isinstance(bimestres, list)
        assert len(bimestres) > 0
        assert all(1 <= b <= 6 for b in bimestres)


class TestConsultasFiltros:
    """Testa filtros de exercicio e bimestre."""

    def test_filtrar_por_exercicio(self, consultas):
        df = consultas.despesas_por_funcao(exercicio=2024)
        assert not df.empty
        assert (df["exercicio"] == 2024).all()

    def test_filtrar_por_bimestre(self, consultas):
        df = consultas.despesas_por_funcao(exercicio=2024, bimestre=1)
        assert not df.empty
        assert (df["bimestre"] == 1).all()

    def test_exercicio_sem_dados(self, consultas):
        df = consultas.despesas_por_funcao(exercicio=1999)
        assert df.empty


class TestConsultasIsolamento:
    """Testa que consultas so retornam dados de Tiradentes."""

    def test_despesas_so_tiradentes(self, consultas):
        df = consultas.despesas_por_funcao()
        if not df.empty and "cod_ibge" in df.columns:
            assert (df["cod_ibge"] == "3168804").all()


class TestConsultasTimeout:
    """Testa configuracao de timeout."""

    def test_timeout_configurado(self):
        assert TIMEOUT_MS == 3000


class TestConsultasSecretaria:
    """Testa views da secretaria apos upload e dbt build."""

    def test_orcamento_secretaria(self, consultas):
        df = consultas.orcamento_secretaria()
        assert not df.empty
        assert {"exercicio", "subfuncao", "dotacao_atualizada", "empenhado"}.issubset(df.columns)

    def test_visitacao(self, consultas):
        df = consultas.visitacao()
        assert not df.empty
        assert {"nome", "tipo", "mes", "ano", "visitantes"}.issubset(df.columns)

    def test_contratos_secretaria(self, consultas):
        df = consultas.contratos_secretaria()
        assert not df.empty
        assert {"fornecedor", "tipo", "valor", "situacao"}.issubset(df.columns)

    def test_pessoal(self, consultas):
        df = consultas.pessoal()
        assert not df.empty
        assert {"matricula", "cargo", "vinculo", "lotacao", "salario_bruto"}.issubset(df.columns)

    def test_alertas_secretaria(self, consultas):
        df = consultas.alertas_secretaria()
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
