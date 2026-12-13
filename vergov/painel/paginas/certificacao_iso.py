"""
Pagina: Certificacao ISO 37120.

Mostra quais indicadores ISO sao pertinentes a secretaria,
quais ja tem dados coletados (publicos ou manuais) e quais faltam.
Leitura via vergov/consultas/ (Regra 4).
"""

import pandas as pd
import streamlit as st

from vergov.consultas.consultas import Consultas
from vergov.painel.graficos import config_plotly, grafico_barra_v

_PLOTLY_CFG = config_plotly()

_TTL = 300


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_indicadores_iso(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).indicadores_iso()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_indicadores_iso_todos(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).indicadores_iso_todos()


def mostrar(consultas: Consultas, usuario: dict):
    """Renderiza a pagina de certificacao ISO 37120."""
    st.markdown(
        '<h1 style="margin-bottom: 4px;">Certificacao ISO 37120</h1>'
        '<p style="color: #9AA4B2; font-size: 14px; margin-bottom: 24px;">'
        "Indicadores para cidades sustentaveis — acompanhe quais dados "
        "ja estao sendo coletados e o que falta.</p>",
        unsafe_allow_html=True,
    )

    # === INDICADORES DESTA SECRETARIA ===
    st.markdown(
        '<div class="section-header">Indicadores da sua secretaria</div>',
        unsafe_allow_html=True,
    )

    sec = consultas.secretaria
    iso = _cached_indicadores_iso(sec)

    if iso.empty:
        st.markdown(
            '<div class="iso-card">'
            '<div class="iso-nome">Nenhum indicador mapeado</div>'
            '<div class="iso-meta">'
            "O catalogo ISO 37120 ainda nao tem indicadores mapeados "
            "para esta secretaria. Sera expandido conforme a integracao avanca."
            "</div></div>",
            unsafe_allow_html=True,
        )
    else:
        # KPIs
        total = len(iso)
        com_fonte_publica = len(iso[iso["fontes"].str.contains("siconfi|tce", na=False)])
        precisa_manual = len(iso[iso["fontes"].str.contains("arquivo_secretaria|manual", na=False)])
        sem_fonte = len(iso[iso["fontes"] == "nao_mapeado"])

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total", total)
        col2.metric("Dado Publico", com_fonte_publica)
        col3.metric("Upload Necessario", precisa_manual)
        col4.metric("Sem Fonte", sem_fonte)

        st.markdown("<br>", unsafe_allow_html=True)

        # Cards de indicadores
        for _, ind in iso.iterrows():
            fontes = ind["fontes"]
            if "siconfi" in fontes or "tce" in fontes:
                badge = '<span class="iso-completo">Dado publico</span>'
            elif "arquivo_secretaria" in fontes or "manual" in fontes:
                badge = '<span class="iso-parcial">Upload necessario</span>'
            else:
                badge = '<span class="iso-sem-dado">Sem fonte</span>'

            formula_html = ""
            if ind["formula"]:
                formula_html = (
                    f'<div class="iso-meta" style="margin-top: 4px;">'
                    f'Formula: <code style="color: #4C9BF5;">{ind["formula"]}</code>'
                    f'</div>'
                )

            fontes_texto = ind["fontes_detalhe"] or "nenhuma"

            st.markdown(
                f'<div class="iso-card">'
                f'<div style="display: flex; justify-content: space-between; align-items: start;">'
                f'<div>'
                f'<div class="iso-numero">ISO {ind["numero_iso"]}</div>'
                f'<div class="iso-nome">{ind["nome"]}</div>'
                f'</div>'
                f'<div>{badge}</div>'
                f'</div>'
                f'<div class="iso-meta">'
                f'Tema: {ind["tema"]} · Tipo: '
                f'<span class="badge badge-azul">{ind["tipo"]}</span> · '
                f'Unidade: {ind["unidade"]}'
                f'</div>'
                f'<div class="iso-meta">Fontes: {fontes_texto}</div>'
                f'{formula_html}'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # === VISAO GERAL ===
    st.markdown(
        '<div class="section-header">Visao geral — todos os indicadores</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Todos os indicadores do catalogo ISO 37120, " "independente da secretaria responsavel."
    )

    todos = _cached_indicadores_iso_todos(sec)

    if not todos.empty:
        # Resumo por tema
        temas = todos.groupby("tema").size().reset_index(name="qtd")
        temas.columns = ["Tema", "Indicadores"]

        col1, col2 = st.columns([1, 2])
        with col1:
            st.dataframe(temas, use_container_width=True, hide_index=True)

        with col2:
            fig_temas = grafico_barra_v(
                temas["Tema"].tolist(),
                temas["Indicadores"].tolist(),
                altura=320,
            )
            st.plotly_chart(fig_temas, use_container_width=True, config=_PLOTLY_CFG)

        # Tabela completa
        with st.expander("Ver todos os indicadores"):
            exibir = todos[["numero_iso", "nome", "tema", "tipo", "secretarias", "fontes"]].copy()
            exibir.columns = [
                "ISO",
                "Indicador",
                "Tema",
                "Tipo",
                "Secretarias",
                "Fontes",
            ]
            st.dataframe(exibir, use_container_width=True, hide_index=True)
    else:
        st.info("Catalogo ISO vazio. As migracoes precisam ser aplicadas.")
