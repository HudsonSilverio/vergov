"""
Funcoes de grafico Plotly com tema escuro VerGov.

Todas as funcoes retornam um plotly.graph_objects.Figure
pronto para st.plotly_chart(fig, width="stretch").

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


def _layout_base(altura: int = 260, showlegend: bool = True) -> dict:
    """Retorna kwargs de layout comuns a todos os graficos."""
    return dict(
        height=altura,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=TEXTO_SUB, size=12),
        margin=dict(l=12, r=12, t=24, b=12),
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
            bgcolor="#141A23",
            bordercolor="#263040",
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
            marker_line_color="#0E1218",
            marker_line_width=1,
        )
    )
    fig.update_layout(**_layout_base(altura, showlegend=False))
    return fig


# ---------------------------------------------------------------------------
# Novos graficos (spec layout profissional)
# ---------------------------------------------------------------------------

# Cores adicionais da spec
GREY_SERIES = "#5B6676"
PREV_LINE = "#6B7686"
OK = "#4ADE80"
WARN = "#FACC15"
BAD = "#F87171"


def grafico_linha_limite(
    df: pd.DataFrame,
    col_x: str,
    col_y: str,
    limite: float,
    nome_limite: str = "Limite",
    cor: str | None = None,
    cor_limite: str | None = None,
    altura: int = 260,
) -> go.Figure:
    """Linha temporal com threshold horizontal (ex: minimo legal 15%).

    Chart B da spec: serie em cor ok, limite tracejado em cor bad,
    faixa abaixo do limite em vermelho a 8% de opacidade.
    """
    cor = cor or OK
    cor_limite = cor_limite or BAD

    fig = go.Figure()

    # Faixa de risco (abaixo do limite)
    fig.add_hrect(
        y0=0,
        y1=limite,
        fillcolor="rgba(248,113,113,0.08)",
        line_width=0,
    )

    # Linha do limite
    fig.add_hline(
        y=limite,
        line=dict(color=cor_limite, width=1.5, dash="dash"),
        annotation_text=f"{nome_limite} {limite}%",
        annotation_position="top left",
        annotation_font=dict(color=cor_limite, size=11),
    )

    # Serie principal
    fig.add_trace(
        go.Scatter(
            x=df[col_x],
            y=df[col_y],
            mode="lines+markers",
            line=dict(color=cor, width=2.5),
            marker=dict(size=7, color=cor),
            fill="tozeroy",
            fillcolor="rgba(74,222,128,0.08)",
            hovertemplate="%{x}<br>%{y:.1f}%<extra></extra>",
        )
    )

    layout = _layout_base(altura, showlegend=False)
    layout["yaxis"]["rangemode"] = "tozero"
    fig.update_layout(**layout)
    return fig


def grafico_barra_media(
    df: pd.DataFrame,
    col_x: str,
    col_y: str,
    cor: str | None = None,
    cor_destaque: str | None = None,
    altura: int = 260,
) -> go.Figure:
    """Barras com linha de media — destaca barras anomalas (>25% acima da media).

    Chart C da spec: barras normais em cinza, anomalas em ambar,
    linha de media tracejada.
    """
    cor = cor or GREY_SERIES
    cor_destaque = cor_destaque or WARN

    valores = df[col_y].tolist()
    media = sum(valores) / len(valores) if valores else 0

    cores_barra = [cor_destaque if v > media * 1.25 else cor for v in valores]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df[col_x],
            y=df[col_y],
            marker_color=cores_barra,
            marker_line_width=0,
            hovertemplate="%{x}<br>R$ %{y:,.0f}<extra></extra>",
        )
    )

    # Linha de media
    fig.add_hline(
        y=media,
        line=dict(color=TEXTO, width=1.5, dash="dash"),
        annotation_text=f"Media R$ {media:,.0f}",
        annotation_position="top right",
        annotation_font=dict(color=TEXTO_SUB, size=11),
    )

    layout = _layout_base(altura, showlegend=False)
    layout["yaxis"]["rangemode"] = "tozero"
    fig.update_layout(**layout)
    return fig


def grafico_serie_anual(
    anos: list[int],
    valores: list[float],
    completos: list[bool],
    unidade: str = "",
    cor: str = AZUL,
    altura: int = 240,
) -> go.Figure:
    """Barras por ano para indicador ISO; ano incompleto em cor clara, com aviso no hover."""
    cores = [cor if completo else GREY_SERIES for completo in completos]
    textos = ["" if completo else " (ano incompleto)" for completo in completos]
    fig = go.Figure(
        go.Bar(
            x=[str(a) for a in anos],
            y=valores,
            marker_color=cores,
            marker_line_width=0,
            customdata=textos,
            hovertemplate=f"%{{x}}%{{customdata}}<br>%{{y:,.2f}} {unidade}<extra></extra>",
        )
    )
    layout = _layout_base(altura, showlegend=False)
    layout["yaxis"]["rangemode"] = "tozero"
    layout["xaxis"]["type"] = "category"
    fig.update_layout(**layout)
    return fig


def sparkline_svg(
    values: list[float],
    width: int = 60,
    height: int = 20,
    cor: str | None = None,
) -> str:
    """Retorna SVG inline de um minisgrafico (sparkline) para usar em HTML.

    Sem eixos, sem labels — apenas a linha com ponto no ultimo valor.
    """
    cor = cor or AZUL_CLARO
    if not values or len(values) < 2:
        return ""

    v_min = min(values)
    v_max = max(values)
    v_range = v_max - v_min if v_max != v_min else 1
    padding = 2

    points = []
    for i, v in enumerate(values):
        x = padding + (i / (len(values) - 1)) * (width - 2 * padding)
        y = height - padding - ((v - v_min) / v_range) * (height - 2 * padding)
        points.append(f"{x:.1f},{y:.1f}")

    polyline = " ".join(points)
    last_x, last_y = points[-1].split(",")

    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'xmlns="http://www.w3.org/2000/svg" style="display:inline-block;vertical-align:middle;">'
        f'<polyline points="{polyline}" fill="none" stroke="{cor}" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="{last_x}" cy="{last_y}" r="2.5" fill="{cor}"/>'
        f"</svg>"
    )
