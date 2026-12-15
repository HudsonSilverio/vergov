"""
Pagina padrao de indicador (demo, secao 9; modelo do observatorio de SP).

Selecao de anos, total, media mensal, variacao, comparativo anual em barras,
desempenho mes a mes em linhas, fonte e periodo, e os botoes "Exportar
planilha" e "Imprimir/PDF". O catalogo vem de vergov.consultas.indicadores_turismo.
"""

from __future__ import annotations

import io

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from vergov.consultas.consultas import Consultas
from vergov.consultas.indicadores_turismo import INDICADORES
from vergov.painel.componentes import chart_footer, chart_header, kpi_card, selo_real, selo_simulado
from vergov.painel.graficos import PALETA_SEQUENCIAL, _layout_base, config_plotly

_TTL = 300
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


@st.cache_data(ttl=_TTL, show_spinner=False)
def _serie(secretaria: str, codigo: str) -> pd.DataFrame:
    """Cache por secretaria + indicador (regra 5)."""
    return INDICADORES[codigo].serie(Consultas(secretaria))


def _formatar(valor: float, unidade: str) -> str:
    if pd.isna(valor):
        return "—"
    if unidade == "R$":
        texto = f"R$ {valor:,.2f}"
    elif unidade == "%":
        texto = f"{valor:,.1f}%"
    elif unidade == "R$/R$":
        texto = f"{valor:,.2f}"
    else:
        texto = f"{valor:,.0f}" if float(valor).is_integer() else f"{valor:,.2f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _resumo_anual(df: pd.DataFrame, agregacao: str) -> pd.Series:
    grupos = df.groupby("ano")["valor"]
    if agregacao == "soma":
        return grupos.sum()
    if agregacao == "media":
        return grupos.mean()
    return grupos.last()


def _selo(tipo: str, fonte: str) -> str:
    """Usa o kit -> 'Dado simulado' (herda o rotulo); real -> fonte; senao 'calculado'."""
    if "kit" in fonte.lower():
        return selo_simulado()
    if tipo == "real":
        return selo_real(fonte.split(",")[0])
    return '<span class="vg-selo-real">calculado</span>'


def _pdf(indicador, anual: pd.Series, df: pd.DataFrame) -> bytes:
    from fpdf import FPDF

    from vergov.painel.boletim import _txt

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(
        0, 8, _txt(f"{indicador.codigo} - {indicador.nome}"), new_x="LMARGIN", new_y="NEXT"
    )
    pdf.set_font("Helvetica", "", 10)
    tipo = "DADO SIMULADO" if "kit" in indicador.fonte.lower() else indicador.tipo
    for linha in (
        f"Tipo: {tipo}",
        f"Formula: {indicador.formula}",
        f"Fonte: {indicador.fonte}",
        indicador.aviso,
    ):
        if linha:
            pdf.multi_cell(0, 6, _txt(linha), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Resumo por ano", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for ano, valor in anual.items():
        pdf.cell(
            0,
            6,
            _txt(f"{ano}: {_formatar(valor, indicador.unidade)}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    if indicador.periodicidade == "mensal":
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, "Mes a mes", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        for _, linha in df.iterrows():
            pdf.cell(
                0,
                5,
                _txt(
                    f"{MESES[linha['mes'] - 1]}/{linha['ano']}: "
                    f"{_formatar(linha['valor'], indicador.unidade)}"
                ),
                new_x="LMARGIN",
                new_y="NEXT",
            )
    return bytes(pdf.output())


def mostrar(consultas: Consultas, usuario: dict) -> None:
    st.markdown('<h1 style="margin-bottom: 4px;">Indicadores</h1>', unsafe_allow_html=True)
    opcoes = list(INDICADORES)
    codigo = st.selectbox(
        "Indicador",
        opcoes,
        format_func=lambda k: f"{k} - {INDICADORES[k].nome}",
        key="ind_codigo",
    )
    ind = INDICADORES[codigo]
    try:
        df = _serie(consultas.secretaria, codigo).copy()
    except Exception as erro:
        st.warning(f"Dado indisponivel: {str(erro)[:200]}")
        return
    if df.empty:
        st.info("Sem dados para este indicador. Rode: uv run task demo")
        return

    st.markdown(
        f'<div class="vg-muted">Formula: {ind.formula} · Fonte: {ind.fonte} '
        f"{_selo(ind.tipo, ind.fonte)}</div>",
        unsafe_allow_html=True,
    )
    if ind.aviso:
        st.caption(ind.aviso)

    if ind.periodicidade == "mensal":
        df["periodo"] = pd.to_datetime(df["periodo"])
        df["ano"] = df["periodo"].dt.year
        df["mes"] = df["periodo"].dt.month
    else:
        df["ano"] = df["periodo"].astype(int)
        df["mes"] = 12
    anos = sorted(df["ano"].unique())
    escolhidos = st.multiselect("Anos", anos, default=anos[-3:], key=f"ind_anos_{codigo}")
    df = df[df["ano"].isin(escolhidos)].sort_values(["ano", "mes"])
    if df.empty:
        return
    anual = _resumo_anual(df, ind.agregacao)

    ultimo, penultimo = anual.iloc[-1], anual.iloc[-2] if len(anual) > 1 else None
    col1, col2, col3 = st.columns(3)
    col1.markdown(
        kpi_card(
            f"{'Total' if ind.agregacao == 'soma' else 'Valor'} {anual.index[-1]}",
            _formatar(ultimo, ind.unidade),
        ),
        unsafe_allow_html=True,
    )
    if ind.periodicidade == "mensal":
        ultimo_ano = df[df["ano"] == anual.index[-1]]
        col2.markdown(
            kpi_card("Media mensal", _formatar(ultimo_ano["valor"].mean(), ind.unidade)),
            unsafe_allow_html=True,
        )
    if penultimo:
        variacao = (ultimo - penultimo) / abs(penultimo) * 100
        col3.markdown(
            kpi_card(f"Variacao contra {anual.index[-2]}", f"{variacao:+.1f}%"),
            unsafe_allow_html=True,
        )

    st.markdown(chart_header("Comparativo anual"), unsafe_allow_html=True)
    fig = go.Figure(
        go.Bar(x=[str(a) for a in anual.index], y=anual.values, marker_color=PALETA_SEQUENCIAL[0])
    )
    fig.update_layout(**_layout_base(260, showlegend=False))
    st.plotly_chart(fig, width="stretch", config=config_plotly(), key=f"ind_anual_{codigo}")

    if ind.periodicidade == "mensal":
        st.markdown(chart_header("Desempenho mes a mes"), unsafe_allow_html=True)
        fig = go.Figure()
        for i, (ano, grupo) in enumerate(df.groupby("ano")):
            fig.add_trace(
                go.Scatter(
                    x=[MESES[m - 1] for m in grupo["mes"]],
                    y=grupo["valor"],
                    name=str(ano),
                    mode="lines+markers",
                    line=dict(color=PALETA_SEQUENCIAL[i % len(PALETA_SEQUENCIAL)]),
                )
            )
        fig.update_layout(**_layout_base(280))
        st.plotly_chart(fig, width="stretch", config=config_plotly(), key=f"ind_mensal_{codigo}")
    periodo = f"{df['ano'].min()} a {df['ano'].max()}"
    st.markdown(chart_footer(ind.fonte, periodo), unsafe_allow_html=True)

    exportar = df[["ano", "mes", "valor"]].rename(columns={"valor": f"{codigo} ({ind.unidade})"})
    planilha = io.BytesIO()
    exportar.to_excel(planilha, index=False, sheet_name=codigo)
    col_a, col_b, _ = st.columns([1, 1, 3])
    col_a.download_button(
        "Exportar planilha",
        planilha.getvalue(),
        file_name=f"{codigo}.xlsx",
        key=f"ind_xlsx_{codigo}",
    )
    col_b.download_button(
        "Imprimir/PDF",
        _pdf(ind, anual, df),
        file_name=f"{codigo}.pdf",
        mime="application/pdf",
        key=f"ind_pdf_{codigo}",
    )
