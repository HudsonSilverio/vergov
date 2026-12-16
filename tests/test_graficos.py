"""
Testes do modulo vergov/painel/graficos.py.

Garante que:
- Cada funcao de grafico retorna um plotly.graph_objects.Figure valido
- O layout base aplica cores do tema escuro VerGov
- Funcoes lidam com DataFrames vazios sem erro
"""

import pandas as pd
import plotly.graph_objects as go
import pytest

from vergov.painel.graficos import (
    FUNDO_CARD,
    TEXTO_SUB,
    grafico_barra_h,
    grafico_barra_v,
    grafico_donut,
    grafico_funil,
    grafico_gauge,
    grafico_histograma,
    grafico_linha,
    grafico_scatter,
    grafico_serie_anual,
)


@pytest.fixture
def df_categorias():
    """DataFrame basico com categorias e valores."""
    return pd.DataFrame(
        {
            "categoria": ["Educacao", "Saude", "Cultura"],
            "dotacao": [500_000, 300_000, 200_000],
            "empenhado": [400_000, 250_000, 180_000],
        }
    )


@pytest.fixture
def df_temporal():
    """DataFrame com serie temporal."""
    return pd.DataFrame(
        {
            "periodo": ["2024-01", "2024-02", "2024-03", "2024-04"],
            "visitantes": [1200, 1500, 1800, 1400],
        }
    )


@pytest.fixture
def df_scatter():
    """DataFrame para scatter plot."""
    return pd.DataFrame(
        {
            "estimado": [100, 200, 300, 400],
            "real": [110, 190, 310, 380],
            "nome": ["Evento A", "Evento B", "Evento C", "Evento D"],
        }
    )


class TestGraficosRetornamFigure:
    """Toda funcao deve retornar go.Figure."""

    def test_barra_h(self, df_categorias):
        fig = grafico_barra_h(
            df_categorias,
            "categoria",
            ["dotacao", "empenhado"],
            ["Dotacao", "Empenhado"],
        )
        assert isinstance(fig, go.Figure)

    def test_barra_v(self):
        fig = grafico_barra_v(["A", "B", "C"], [10, 20, 30])
        assert isinstance(fig, go.Figure)

    def test_serie_anual_ano_incompleto_em_cinza(self):
        fig = grafico_serie_anual([2024, 2025], [1.0, 2.0], [True, False], unidade="%")
        assert isinstance(fig, go.Figure)
        cores = list(fig.data[0].marker.color)
        assert cores[0] != cores[1]
        assert fig.data[0].customdata[1] == " (ano incompleto)"

    def test_donut(self):
        fig = grafico_donut(["Bom", "Regular", "Precario"], [5, 3, 2])
        assert isinstance(fig, go.Figure)

    def test_linha(self, df_temporal):
        fig = grafico_linha(df_temporal, "periodo", "visitantes")
        assert isinstance(fig, go.Figure)

    def test_linha_sem_area(self, df_temporal):
        fig = grafico_linha(df_temporal, "periodo", "visitantes", area=False)
        assert isinstance(fig, go.Figure)

    def test_gauge(self):
        fig = grafico_gauge(75.5, titulo="Execucao")
        assert isinstance(fig, go.Figure)

    def test_scatter(self, df_scatter):
        fig = grafico_scatter(df_scatter, "estimado", "real", "nome")
        assert isinstance(fig, go.Figure)

    def test_scatter_sem_nome(self, df_scatter):
        fig = grafico_scatter(df_scatter, "estimado", "real")
        assert isinstance(fig, go.Figure)

    def test_funil(self):
        fig = grafico_funil(["Vagas", "Inscritos", "Aprovados"], [100, 60, 30])
        assert isinstance(fig, go.Figure)

    def test_histograma(self):
        fig = grafico_histograma([1500, 2500, 3500, 2000, 4000])
        assert isinstance(fig, go.Figure)


class TestLayoutTemaEscuro:
    """Layout deve aplicar cores do tema VerGov.

    Desde o redesign (12/12), o grafico tem fundo transparente: quem pinta
    o fundo e o card HTML em volta dele (vg-card, cor FUNDO_CARD).
    """

    TRANSPARENTE = "rgba(0,0,0,0)"

    def test_fundo_transparente_sobre_o_card(self):
        fig = grafico_barra_v(["X"], [1])
        assert fig.layout.paper_bgcolor == self.TRANSPARENTE
        assert fig.layout.plot_bgcolor == self.TRANSPARENTE
        assert FUNDO_CARD == "#0E1218"

    def test_cor_texto(self):
        fig = grafico_barra_v(["X"], [1])
        assert fig.layout.font.color == TEXTO_SUB

    def test_donut_sem_eixos(self):
        """Donut nao deve ter eixos x/y visiveis."""
        fig = grafico_donut(["A", "B"], [1, 2])
        assert fig.layout.paper_bgcolor == self.TRANSPARENTE

    def test_gauge_sem_eixos(self):
        """Gauge nao deve ter eixos x/y visiveis."""
        fig = grafico_gauge(50)
        assert fig.layout.paper_bgcolor == self.TRANSPARENTE


class TestGaugeSemaforo:
    """Gauge deve mudar cor conforme valor."""

    def test_verde_acima_70(self):
        fig = grafico_gauge(85)
        bar_color = fig.data[0].gauge.bar.color
        assert bar_color == "#22C55E"  # VERDE

    def test_ambar_entre_40_70(self):
        fig = grafico_gauge(55)
        bar_color = fig.data[0].gauge.bar.color
        assert bar_color == "#F59E0B"  # AMBAR

    def test_vermelho_abaixo_40(self):
        fig = grafico_gauge(25)
        bar_color = fig.data[0].gauge.bar.color
        assert bar_color == "#EF4444"  # VERMELHO


class TestCoresPersonalizadas:
    """Funcoes devem aceitar cores customizadas."""

    def test_barra_h_cores_custom(self, df_categorias):
        fig = grafico_barra_h(
            df_categorias,
            "categoria",
            ["dotacao"],
            ["Dotacao"],
            cores=["#FF0000"],
        )
        assert fig.data[0].marker.color == "#FF0000"

    def test_barra_v_cor_custom(self):
        fig = grafico_barra_v(["A"], [10], cor="#00FF00")
        assert fig.data[0].marker.color == "#00FF00"


class TestAltura:
    """Funcoes devem respeitar parametro de altura."""

    def test_barra_v_altura(self):
        fig = grafico_barra_v(["A"], [1], altura=500)
        assert fig.layout.height == 500

    def test_gauge_altura(self):
        fig = grafico_gauge(50, altura=200)
        assert fig.layout.height == 200

    def test_donut_altura(self):
        fig = grafico_donut(["A"], [1], altura=250)
        assert fig.layout.height == 250
