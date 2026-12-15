"""
Pagina: Alertas.

Mostra alertas da secretaria (contratos, patrimonio, editais, manutencao)
e alertas fiscais do SICONFI.
Leitura via vergov/consultas/ (Regra 4).
"""

import pandas as pd
import streamlit as st

from vergov.consultas.consultas import Consultas
from vergov.painel.componentes import (
    alert_card,
    alerta_5_partes,
    fmt_numero,
    kpi_card,
    status_pill,
)

_TTL = 300
_MAX_ALERTAS_VISIVEIS = 5


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_alertas_turismo(secretaria: str) -> list[dict]:
    return Consultas(secretaria).alertas_turismo()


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

_GRAV_MAP = {
    "critico": "critico",
    "alto": "alto",
    "medio": "medio",
}


def _render_alerta_secretaria(alerta: pd.Series) -> str:
    """Converte uma linha de alerta em HTML usando alert_card."""
    grav = alerta["gravidade"]
    icone, tipo = _TIPO_NOME.get(
        alerta["tipo_alerta"],
        ("⚪", alerta["tipo_alerta"]),
    )
    level = _GRAV_MAP.get(grav, "medio")

    # Monta o detalhe a partir dos campos disponiveis
    detail = ""
    if "valor_referencia" in alerta.index and alerta["valor_referencia"]:
        ref = alerta["valor_referencia"]
        detail = f"Referencia: {ref}"
    if "data_referencia" in alerta.index and alerta["data_referencia"]:
        detail += (
            f" — Data: {alerta['data_referencia']}"
            if detail
            else f"Data: {alerta['data_referencia']}"
        )

    return alert_card(
        level=level,
        title=f"{icone} {tipo}: {alerta['mensagem']}",
        detail=detail,
    )


def mostrar(consultas: Consultas, usuario: dict):
    """Renderiza a pagina de alertas."""
    st.markdown(
        '<h1 style="margin-bottom: 4px;">Alertas</h1>'
        '<p style="color: #9AA4B2; font-size: 14px; margin-bottom: 24px;">'
        "Prazos vencendo, bens em estado critico, editais pendentes "
        "e indicadores fiscais fora do limite.</p>",
        unsafe_allow_html=True,
    )

    # === ALERTAS DA AREA DE TURISMO (5 partes, demo secao 8) ===
    st.markdown(
        '<div class="vg-chart-title">Turismo, cultura e esporte</div>',
        unsafe_allow_html=True,
    )
    sec = consultas.secretaria
    try:
        alertas_turismo = _cached_alertas_turismo(sec)
    except Exception:
        alertas_turismo = []
    if not alertas_turismo:
        st.markdown(
            '<div class="vg-card"><div class="vg-muted">Nenhum alerta da area.</div></div>',
            unsafe_allow_html=True,
        )
    for alerta in alertas_turismo:
        st.markdown(alerta_5_partes(alerta), unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # === ALERTAS DA SECRETARIA ===
    st.markdown(
        '<div class="vg-chart-title">Alertas da Secretaria</div>',
        unsafe_allow_html=True,
    )
    alertas = _cached_alertas_secretaria(sec)

    if alertas.empty:
        st.markdown(
            '<div class="vg-card" style="text-align: center; padding: 24px;">'
            '<div style="font-size: 32px; margin-bottom: 8px;">✅</div>'
            '<div class="vg-kpi-value" style="font-size: 18px;">Tudo em ordem!</div>'
            '<div class="vg-muted">Nenhum alerta ativo para esta secretaria.</div>'
            "</div>",
            unsafe_allow_html=True,
        )
    else:
        # KPIs
        criticos = len(alertas[alertas["gravidade"] == "critico"])
        altos = len(alertas[alertas["gravidade"] == "alto"])
        medios = len(alertas[alertas["gravidade"] == "medio"])

        col1, col2, col3 = st.columns(3)
        with col1:
            pill = status_pill("bad", "Urgente") if criticos > 0 else ""
            st.markdown(
                kpi_card("Criticos", fmt_numero(criticos), pill_html=pill),
                unsafe_allow_html=True,
            )
        with col2:
            pill = status_pill("warn", "Atencao") if altos > 0 else ""
            st.markdown(
                kpi_card("Altos", fmt_numero(altos), pill_html=pill),
                unsafe_allow_html=True,
            )
        with col3:
            pill = status_pill("info", "Info") if medios > 0 else ""
            st.markdown(
                kpi_card("Medios", fmt_numero(medios), pill_html=pill),
                unsafe_allow_html=True,
            )

        st.markdown("<br>", unsafe_allow_html=True)

        # Mostrar top 5 alertas, resto em expander
        for i, (_, alerta) in enumerate(alertas.iterrows()):
            if i >= _MAX_ALERTAS_VISIVEIS:
                break
            st.markdown(
                _render_alerta_secretaria(alerta),
                unsafe_allow_html=True,
            )

        restante = len(alertas) - _MAX_ALERTAS_VISIVEIS
        if restante > 0:
            with st.expander(f"Ver mais {restante} alerta(s)"):
                for i, (_, alerta) in enumerate(alertas.iterrows()):
                    if i < _MAX_ALERTAS_VISIVEIS:
                        continue
                    st.markdown(
                        _render_alerta_secretaria(alerta),
                        unsafe_allow_html=True,
                    )

        st.markdown(
            f'<div class="vg-muted" style="margin-top: 8px;">Total: {len(alertas)} alerta(s)</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # === ALERTAS FISCAIS ===
    st.markdown(
        '<div class="vg-chart-title">Alertas Fiscais (SICONFI)</div>',
        unsafe_allow_html=True,
    )

    exercicios = _cached_exercicios_disponiveis(sec)
    if not exercicios:
        st.markdown(
            '<div class="vg-card">'
            '<div class="vg-muted">Sem dados fiscais do SICONFI disponiveis.</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        return

    exercicio = st.selectbox("Exercicio", exercicios, key="alertas_exercicio")
    alertas_fiscais = _cached_alertas(sec, exercicio=exercicio)

    if alertas_fiscais.empty:
        st.markdown(
            '<div class="vg-card" style="text-align: center; padding: 16px;">'
            '<div class="vg-kpi-value" style="font-size: 16px;">Sem alertas fiscais</div>'
            '<div class="vg-muted">Nenhum alerta fiscal para este periodo.</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        return

    for _, af in alertas_fiscais.iterrows():
        grav = af["gravidade"]
        level = _GRAV_MAP.get(grav, "medio")
        st.markdown(
            alert_card(
                level=level,
                title=af["mensagem"],
                detail=f"{af['tipo_periodo']} {af['periodo']}",
            ),
            unsafe_allow_html=True,
        )
