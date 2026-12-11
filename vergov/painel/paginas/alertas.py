"""
Pagina: Alertas.

Mostra alertas da secretaria (contratos, patrimonio, editais, manutencao)
e alertas fiscais do SICONFI.
Leitura via vergov/consultas/ (Regra 4).
"""

import pandas as pd
import streamlit as st

from vergov.consultas.consultas import Consultas

_TTL = 300


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_alertas_secretaria(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).alertas_secretaria()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_exercicios_disponiveis(secretaria: str) -> list[int]:
    return Consultas(secretaria).exercicios_disponiveis()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_alertas(secretaria: str, exercicio: int | None = None) -> pd.DataFrame:
    return Consultas(secretaria).alertas(exercicio=exercicio)


_TIPO_NOME = {
    "contrato_vencendo": ("📋", "Contrato"),
    "patrimonio_precario": ("🏛️", "Patrimonio"),
    "edital_pendente": ("📜", "Edital"),
    "manutencao_ponto": ("🔧", "Manutencao"),
}

_CSS_GRAV = {
    "critico": "alerta-critico",
    "alto": "alerta-alto",
    "medio": "alerta-medio",
}


def mostrar(consultas: Consultas, usuario: dict):
    """Renderiza a pagina de alertas."""
    st.markdown(
        '<h1 style="margin-bottom: 4px;">Alertas</h1>'
        '<p style="color: #9AA4B2; font-size: 14px; margin-bottom: 24px;">'
        "Prazos vencendo, bens em estado critico, editais pendentes "
        "e indicadores fiscais fora do limite.</p>",
        unsafe_allow_html=True,
    )

    # === ALERTAS DA SECRETARIA ===
    st.markdown(
        '<div class="section-header">Alertas da Secretaria</div>',
        unsafe_allow_html=True,
    )

    sec = consultas.secretaria
    alertas = _cached_alertas_secretaria(sec)

    if alertas.empty:
        st.markdown(
            '<div class="iso-card">'
            '<div style="text-align: center; padding: 12px;">'
            '<div style="font-size: 32px; margin-bottom: 8px;">✅</div>'
            '<div class="iso-nome">Tudo em ordem!</div>'
            '<div class="iso-meta">Nenhum alerta ativo para esta secretaria.</div>'
            "</div></div>",
            unsafe_allow_html=True,
        )
    else:
        # KPIs
        col1, col2, col3 = st.columns(3)
        criticos = len(alertas[alertas["gravidade"] == "critico"])
        altos = len(alertas[alertas["gravidade"] == "alto"])
        medios = len(alertas[alertas["gravidade"] == "medio"])
        col1.metric("Criticos", criticos)
        col2.metric("Altos", altos)
        col3.metric("Medios", medios)

        st.markdown("<br>", unsafe_allow_html=True)

        for _, alerta in alertas.iterrows():
            grav = alerta["gravidade"]
            icone, tipo = _TIPO_NOME.get(
                alerta["tipo_alerta"],
                ("⚪", alerta["tipo_alerta"]),
            )
            classe = _CSS_GRAV.get(grav, "alerta-medio")

            st.markdown(
                f'<div class="{classe}">'
                f"{icone} <strong>[{grav.upper()}] {tipo}:</strong> "
                f'{alerta["mensagem"]}'
                f"</div>",
                unsafe_allow_html=True,
            )

        st.caption(f"Total: {len(alertas)} alerta(s)")

    st.markdown("<br>", unsafe_allow_html=True)

    # === ALERTAS FISCAIS ===
    st.markdown(
        '<div class="section-header">Alertas Fiscais (SICONFI)</div>',
        unsafe_allow_html=True,
    )

    exercicios = _cached_exercicios_disponiveis(sec)
    if not exercicios:
        st.markdown(
            '<div class="iso-card">'
            '<div class="iso-meta">Sem dados fiscais do SICONFI disponiveis.</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        return

    exercicio = st.selectbox("Exercicio", exercicios, key="alertas_exercicio")
    alertas_fiscais = _cached_alertas(sec, exercicio=exercicio)

    if alertas_fiscais.empty:
        st.markdown(
            '<div class="iso-card">'
            '<div style="text-align: center; padding: 8px;">'
            '<div class="iso-nome">Sem alertas fiscais</div>'
            '<div class="iso-meta">Nenhum alerta fiscal para este periodo.</div>'
            "</div></div>",
            unsafe_allow_html=True,
        )
        return

    for _, af in alertas_fiscais.iterrows():
        grav = af["gravidade"]
        classe = _CSS_GRAV.get(grav, "alerta-medio")
        st.markdown(
            f'<div class="{classe}">'
            f'<strong>[{grav.upper()}]</strong> {af["mensagem"]} '
            f'<span style="color: #9AA4B2;">({af["tipo_periodo"]} {af["periodo"]})</span>'
            f"</div>",
            unsafe_allow_html=True,
        )
