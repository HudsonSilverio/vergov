"""
Testes do leitor para formatos CSV e Excel.

Verifica que _ler_arquivo() le corretamente CSV e Excel,
retornando lista de dicts com os campos esperados.
"""

from pathlib import Path

import pandas as pd
import pytest

from vergov.leitor.leitor import Leitor

PASTA_TIRADENTES = Path(__file__).parent.parent / "dados_teste" / "tiradentes"


@pytest.fixture
def leitor():
    return Leitor()


class TestLerCSV:
    """Testa leitura de arquivos CSV."""

    def test_ler_csv_retorna_lista(self, leitor):
        caminho = PASTA_TIRADENTES / "SIM_eventos.csv"
        dados = leitor._ler_arquivo(str(caminho))
        assert isinstance(dados, list)
        assert len(dados) == 3

    def test_ler_csv_campos_corretos(self, leitor):
        caminho = PASTA_TIRADENTES / "SIM_eventos.csv"
        dados = leitor._ler_arquivo(str(caminho))
        primeiro = dados[0]
        assert primeiro["evento_id"] == "EVT-001"
        assert primeiro["nome"] == "Carnaval de Tiradentes"
        assert primeiro["orcamento_previsto"] == 400000.00

    def test_ler_csv_valores_nulos(self, leitor):
        """Campos vazios no CSV devem vir como None."""
        caminho = PASTA_TIRADENTES / "SIM_eventos.csv"
        dados = leitor._ler_arquivo(str(caminho))
        planejado = dados[2]
        assert planejado["publico_real"] is None

    def test_ler_csv_orcamento(self, leitor):
        caminho = PASTA_TIRADENTES / "SIM_orcamento_secretaria.csv"
        dados = leitor._ler_arquivo(str(caminho))
        assert len(dados) == 3
        assert dados[0]["funcao"] == "Cultura"
        assert dados[0]["dotacao_inicial"] == 250000.00

    def test_ler_csv_separador_ponto_virgula(self, leitor, tmp_path):
        """CSVs brasileiros usam ponto-e-virgula como separador."""
        caminho = tmp_path / "teste_br.csv"
        caminho.write_text(
            "exercicio;funcao;subfuncao;dotacao_inicial\n"
            "2025;Cultura;Patrimonio;50000.00\n"
            "2025;Turismo;Fomento;30000.00\n",
            encoding="utf-8-sig",
        )
        dados = leitor._ler_arquivo(str(caminho))
        assert len(dados) == 2
        assert dados[0]["exercicio"] == 2025
        assert dados[0]["funcao"] == "Cultura"
        assert dados[1]["dotacao_inicial"] == 30000.00

    def test_ler_bytes_csv(self, leitor):
        """Testa ler_bytes com conteudo CSV em memoria."""
        conteudo = b"nome;tipo;valor\n" b"Item A;servico;100.00\n" b"Item B;material;200.00\n"
        dados = leitor.ler_bytes("teste.csv", conteudo)
        assert len(dados) == 2
        assert dados[0]["nome"] == "Item A"


class TestLerExcel:
    """Testa leitura de arquivos Excel."""

    def test_ler_xlsx(self, leitor, tmp_path):
        """Cria um xlsx temporario e verifica leitura."""
        df = pd.DataFrame(
            {
                "nome": ["Igreja Matriz", "Chafariz"],
                "tipo": ["edificacao", "bem_movel"],
                "estado_conservacao": ["bom", "regular"],
            }
        )
        caminho = tmp_path / "teste.xlsx"
        df.to_excel(caminho, index=False)

        dados = leitor._ler_arquivo(str(caminho))
        assert len(dados) == 2
        assert dados[0]["nome"] == "Igreja Matriz"


class TestFormatoInvalido:
    """Testa que formatos nao suportados geram erro."""

    def test_formato_desconhecido(self, leitor, tmp_path):
        caminho = tmp_path / "teste.txt"
        caminho.write_text("conteudo qualquer")
        with pytest.raises(ValueError, match="Formato nao suportado"):
            leitor._ler_arquivo(str(caminho))
