"""
Funcoes de grafico Plotly com tema escuro VerGov.

Todas as funcoes retornam um plotly.graph_objects.Figure
pronto para st.plotly_chart(fig, use_container_width=True).

Paleta oficial:
    azul       = #0B74E5
    azul_claro = #4C9BF5
    ambar      = #F59E0B
    vermelho   = #EF4444
    verde      = #22C55E
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

# === PALETA ===
AZUL = "#0B74E5"
AZUL_CLARO = "#4C9BF5"
AMBAR = "#F59E0B"
VERMELHO = "#EF4444"
VERDE = "#22C55E"
CINZA = "#9AA4B2"
ROXO = "#8B5CF6"
ROSA = "#EC4899"

FUNDO = "#07090C"
FUNDO_CARD = "#0E1218"
BORDA = "#1A212B"
TEXTO = "#F2F5F9"
TEXTO_SUB = "#C3CBD6"

PALETA_SEQUENCIAL = [AZUL, AZUL_CLARO, AMBAR, VERDE, VERMELHO, ROXO, ROSA]


def config_plotly() -> dict:
    """Config para st.plotly_chart: esconde toolbar e botoes."""
    return {"displayModeBar": False}


def _layout_base(altura: int = 360, showlegend: bool = True) -> dict:
    """Retorna kwargs de layout comuns a todos os graficos."""
    return dict(
        height=altura,
        paper_bgcolor=FUNDO_CARD,
        plot_bgcolor=FUNDO_CARD,
        font=dict(family="Inter, sans-serif", color=TEXTO_SUB, size=12),
        margin=dict(l=16, r=16, t=32, b=16),
        showlegend=showlegend,
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEXTO_SUB, size=11),
        ),
        xaxis=dict(
            gridcolor=BORDA,
            linecolor=BORDA,
            tickfont=dict(color=TEXTO_SUB),
            title_font=dict(color=TEXTO_SUB),
            separatethousands=True,
        ),
        yaxis=dict(
            gridcolor=BORDA,
            linecolor=BORDA,
            tickfont=dict(color=TEXTO_SUB),
            title_font=dict(color=TEXTO_SUB),
            separatethousands=True,
        ),
        hoverlabel=dict(
            bgcolor="#1A212B",
            bordercolor="#4C9BF5",
            font=dict(color=TEXTO, family="Inter, sans-serif", size=13),
        ),
    )


def grafico_barra_h(
    df: pd.DataFrame,
    col_categoria: str,
    colunas_valor: list[str],
    nomes: list[str],
    cores: list[str] | None = None,
    altura: int = 360,
) -> go.Figure:
    """Barras horizontais agrupadas (ex: Dotacao vs Empenhado por subfuncao)."""
    cores = cores or PALETA_SEQUENCIAL
    fig = go.Figure()
    for i, (col, nome) in enumerate(zip(colunas_valor, nomes)):
        fig.add_trace(
            go.Bar(
                y=df[col_categoria],
                x=df[col],
                name=nome,
                orientation="h",
                marker_color=cores[i % len(cores)],
                marker_line_width=0,
                hovertemplate="%{y}<br>" + nome + ": R$ %{x:,.0f}<extra></extra>",
            )
        )
    fig.update_layout(barmode="group", **_layout_base(altura))
    return fig


def grafico_donut(
    labels: list,
    values: list,
    cores: list[str] | None = None,
    titulo: str = "",
    altura: int = 300,
) -> go.Figure:
    """Donut para distribuicao por categoria."""
    cores = cores or PALETA_SEQUENCIAL
    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.52,
            marker=dict(colors=cores[: len(labels)], line=dict(color=FUNDO_CARD, width=2)),
            textfont=dict(color=TEXTO, size=11),
            texttemplate="%{percent:.0%}",
            hovertemplate="%{label}<br>%{value:,.0f} (%{percent})<extra></extra>",
        )
    )
    layout = _layout_base(altura)
    layout.pop("xaxis", None)
    layout.pop("yaxis", None)
    if titulo:
        layout["title"] = dict(text=titulo, font=dict(color=TEXTO, size=13), x=0.5)
    fig.update_layout(**layout)
    return fig


def grafico_linha(
    df: pd.DataFrame,
    col_x: str,
    col_y: str,
    cor: str = AZUL_CLARO,
    area: bool = True,
    altura: int = 300,
) -> go.Figure:
    """Linha temporal com area preenchida (ex: visitantes por mes)."""
    fig = go.Figure()
    kwargs_trace = dict(
        x=df[col_x],
        y=df[col_y],
        line=dict(color=cor, width=2.5),
        mode="lines+markers",
        marker=dict(size=6, color=cor),
        hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>",
    )
    if area:
        kwargs_trace["fill"] = "tozeroy"
        kwargs_trace["fillcolor"] = "rgba(76,155,245,0.12)"
    fig.add_trace(go.Scatter(**kwargs_trace))
    fig.update_layout(**_layout_base(altura, showlegend=False))
    return fig


def grafico_gauge(
    valor: float,
    titulo: str = "Execucao",
    unidade: str = "%",
    min_val: float = 0,
    max_val: float = 100,
    altura: int = 240,
) -> go.Figure:
    """Gauge (velocimetro) para % execucao com semaforo de cor."""
    if valor >= 70:
        cor = VERDE
    elif valor >= 40:
        cor = AMBAR
    else:
        cor = VERMELHO

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=valor,
            number=dict(
                suffix=unidade,
                font=dict(color=TEXTO, size=28, family="Space Grotesk"),
                valueformat=",.1f",
            ),
            title=dict(text=titulo, font=dict(color=TEXTO_SUB, size=13)),
            gauge=dict(
                axis=dict(
                    range=[min_val, max_val],
                    tickcolor=BORDA,
                    tickfont=dict(color=TEXTO_SUB),
                ),
                bar=dict(color=cor, thickness=0.6),
                bgcolor=BORDA,
                borderwidth=0,
                steps=[
                    dict(range=[0, 40], color="rgba(239,68,68,0.08)"),
                    dict(range=[40, 70], color="rgba(245,158,11,0.08)"),
                    dict(range=[70, 100], color="rgba(34,197,94,0.08)"),
                ],
            ),
        )
    )
    layout = _layout_base(altura)
    layout.pop("xaxis", None)
    layout.pop("yaxis", None)
    layout["margin"] = dict(l=24, r=24, t=48, b=16)
    fig.update_layout(**layout)
    return fig


def grafico_barra_v(
    categorias: list,
    valores: list,
    cor: str = AZUL,
    altura: int = 300,
) -> go.Figure:
    """Barras verticais simples (ex: recursos por lei base)."""
    fig = go.Figure(
        go.Bar(
            x=categorias,
            y=valores,
            marker_color=cor,
            marker_line_width=0,
            hovertemplate="%{x}<br>R$ %{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(**_layout_base(altura, showlegend=False))
    return fig


def grafico_scatter(
    df: pd.DataFrame,
    col_x: str,
    col_y: str,
    col_nome: str | None = None,
    cor: str = AZUL_CLARO,
    altura: int = 340,
) -> go.Figure:
    """Scatter plot com linha diagonal de referencia (predicao perfeita)."""
    fig = go.Figure(
        go.Scatter(
            x=df[col_x],
            y=df[col_y],
            mode="markers",
            marker=dict(color=cor, size=10, opacity=0.8),
            text=df[col_nome] if col_nome else None,
            hovertemplate=(
                f"{col_x}: %{{x:,.0f}}<br>{col_y}: %{{y:,.0f}}"
                + ("<br>%{text}" if col_nome else "")
                + "<extra></extra>"
            ),
            showlegend=False,
        )
    )
    max_val = max(df[col_x].max(), df[col_y].max()) if not df.empty else 100
    fig.add_trace(
        go.Scatter(
            x=[0, max_val],
            y=[0, max_val],
            mode="lines",
            line=dict(color=CINZA, dash="dash", width=1),
            showlegend=False,
        )
    )
    fig.update_layout(**_layout_base(altura, showlegend=False))
    return fig


def grafico_funil(
    etapas: list[str],
    valores: list[int],
    cores: list[str] | None = None,
    altura: int = 300,
) -> go.Figure:
    """Funil (ex: vagas -> inscritos -> aprovados)."""
    cores = cores or [AZUL, AZUL_CLARO, VERDE]
    fig = go.Figure(
        go.Funnel(
            y=etapas,
            x=valores,
            marker=dict(color=cores[: len(etapas)]),
            textfont=dict(color=TEXTO),
            connector=dict(line=dict(color=BORDA)),
        )
    )
    layout = _layout_base(altura)
    layout.pop("xaxis", None)
    layout.pop("yaxis", None)
    layout["showlegend"] = False
    fig.update_layout(**layout)
    return fig


def grafico_histograma(
    valores: list,
    cor: str = AZUL,
    nbins: int = 15,
    altura: int = 300,
) -> go.Figure:
    """Histograma de distribuicao (ex: salarios)."""
    fig = go.Figure(
        go.Histogram(
            x=valores,
            nbinsx=nbins,
            marker_color=cor,
            marker_line_color=FUNDO_CARD,
            marker_line_width=1,
        )
    )
    fig.update_layout(**_layout_base(altura, showlegend=False))
    return fig
