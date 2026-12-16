"""
Pagina: Certificacao ISO 37120 da secretaria (decisao 023).

Mostra so os indicadores da norma que dependem desta secretaria: o valor de
cada ano em grafico (dbt, pronta.indicador_iso_cultura_turismo), o que a
secretaria ja faz e como completar o que falta (config/iso_cultura_turismo.yaml).
Leitura so por vergov/consultas (regra 4); cache com a secretaria na chave
(regra 5), conexao nunca em cache.
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from vergov.consultas.consultas import Consultas
from vergov.contratos.recomendacao_iso import RecomendacaoIso, carregar_textos_iso
from vergov.painel.componentes import (
    chart_footer,
    kpi_card,
    selo_real,
    selo_simulado,
    status_pill,
)
from vergov.painel.graficos import config_plotly, grafico_serie_anual

_TTL = 300
_CFG = config_plotly()

# Situacao -> (pilula, rotulo, ordem na pagina)
SITUACOES = {
    "completo": ("ok", "Com dado", 0),
    "parcial": ("warn", "Parcial", 1),
    "a_completar": ("bad", "A completar", 2),
}
_TIPO_ISO = {"essencial": "indicador principal", "apoio": "indicador de apoio"}


@st.cache_data(ttl=_TTL, show_spinner=False)
def _dados(secretaria: str, funcao: str) -> pd.DataFrame:
    """Cache por secretaria + funcao (regra 5). Conexao nunca em cache."""
    return getattr(Consultas(secretaria), funcao)()


def _ler(consultas: Consultas, funcao: str) -> pd.DataFrame:
    try:
        return _dados(consultas.secretaria, funcao)
    except Exception as erro:  # view vazia ou dbt ainda nao rodou
        st.caption(f"Dado indisponivel ({funcao}): {str(erro)[:120]}")
        return pd.DataFrame()


def _chave_numero(numero_iso: str) -> tuple[int, ...]:
    """Ordena '5.7' antes de '14.1' (ordem numerica, nao de texto)."""
    return tuple(int(parte) for parte in str(numero_iso).split("."))


def montar_indicadores(catalogo: pd.DataFrame, valores: pd.DataFrame) -> list[dict]:
    """Junta catalogo e valores: um dict por indicador, com a situacao e a serie anual.

    Indicador sem valor no dbt fica 'a_completar'. Ordem: com dado, parcial,
    a completar; dentro de cada grupo, pelo numero da norma.
    """
    resultado = []
    for _, ind in catalogo.iterrows():
        serie = (
            valores[valores["indicador_id"] == ind["indicador_id"]].sort_values("ano")
            if not valores.empty
            else pd.DataFrame()
        )
        situacao = serie["situacao"].iloc[-1] if not serie.empty else "a_completar"
        resultado.append({**ind.to_dict(), "situacao": situacao, "serie": serie})
    return sorted(
        resultado,
        key=lambda i: (SITUACOES[i["situacao"]][2], _chave_numero(i["numero_iso"])),
    )


def formatar_valor(valor: float, unidade: str) -> str:
    """Numero no padrao brasileiro, com a unidade do indicador."""
    casas = 2 if unidade == "%" else (0 if abs(valor) >= 1000 else 1)
    texto = f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{texto}%" if unidade == "%" else f"{texto} {unidade}"


def _ultimo_valor(serie: pd.DataFrame) -> tuple[pd.Series, str]:
    """Ultimo ano completo; se nao houver, o ultimo ano com aviso."""
    completos = serie[serie["ano_completo"]]
    if not completos.empty:
        return completos.iloc[-1], ""
    return serie.iloc[-1], " (ano incompleto)"


def _selo(linha: pd.Series) -> str:
    if linha["simulado"]:
        return selo_simulado()
    return selo_real(str(linha["fonte"]))


def _cartao_indicador(ind: dict, textos: RecomendacaoIso | None) -> None:
    pilula, rotulo, _ = SITUACOES[ind["situacao"]]
    tipo = _TIPO_ISO.get(ind["tipo"], ind["tipo"])
    cabecalho = (
        f'<div class="vg-kpi-label">ISO {html.escape(ind["numero_iso"])} · '
        f"{html.escape(ind['tema'])} · {html.escape(tipo)} "
        f"{status_pill(pilula, rotulo)}</div>"
        f'<div style="font-size:16px;font-weight:600;margin-top:6px;">'
        f"{html.escape(ind['nome'])}</div>"
    )
    serie = ind["serie"]

    if serie.empty:
        falta = textos.falta if textos else "Ainda nao ha dado para este indicador."
        st.markdown(
            f'<div class="vg-card">{cabecalho}'
            f'<div class="vg-muted" style="margin-top:8px;">{html.escape(falta)} '
            f"Veja abaixo como completar.</div></div>",
            unsafe_allow_html=True,
        )
        return

    ultimo, aviso = _ultimo_valor(serie)
    col_texto, col_grafico = st.columns([2, 3])
    with col_texto:
        parcial = ""
        if ind["situacao"] == "parcial" and textos and textos.falta:
            parcial = (
                f'<div class="vg-muted" style="margin-top:6px;">Parcial: '
                f"{html.escape(textos.falta)}</div>"
            )
        st.markdown(
            f'<div class="vg-card">{cabecalho}'
            f'<div class="vg-kpi-value" style="margin-top:10px;">'
            f"{formatar_valor(float(ultimo['valor']), ultimo['unidade'])}</div>"
            f'<div class="vg-kpi-sub">em {int(ultimo["ano"])}{aviso} {_selo(ultimo)}</div>'
            f'<div class="vg-muted" style="margin-top:8px;">Formula: '
            f"{html.escape(str(ultimo['formula']))}"
            f"{' (calculado)' if ultimo['tipo_dado'] == 'calculado' else ''}</div>"
            f"{parcial}</div>",
            unsafe_allow_html=True,
        )
    with col_grafico:
        fig = grafico_serie_anual(
            serie["ano"].astype(int).tolist(),
            serie["valor"].astype(float).tolist(),
            serie["ano_completo"].astype(bool).tolist(),
            unidade=str(ultimo["unidade"]),
        )
        st.plotly_chart(fig, width="stretch", config=_CFG, key=f"iso_{ind['indicador_id']}")
        periodo = f"{int(serie['ano'].min())} a {int(serie['ano'].max())}"
        st.markdown(
            chart_footer(str(ultimo["fonte"]), f"{periodo} · barra cinza = ano incompleto"),
            unsafe_allow_html=True,
        )


def _lista(itens: list[str]) -> str:
    return "".join(f"<li>{html.escape(item)}</li>" for item in itens)


def _bloco_recomendacao(ind: dict, textos: RecomendacaoIso) -> str:
    pilula, rotulo, _ = SITUACOES[ind["situacao"]]
    falta = (
        f'<div style="margin-top:6px;"><b>O que falta:</b> {html.escape(textos.falta)}</div>'
        if textos.falta
        else ""
    )
    return (
        f'<div class="vg-card">'
        f'<div class="vg-kpi-label">ISO {html.escape(ind["numero_iso"])} '
        f"{status_pill(pilula, rotulo)}</div>"
        f'<div style="font-weight:600;margin-top:4px;">{html.escape(ind["nome"])}</div>'
        f'<div style="margin-top:8px;"><b>Ja feito:</b> {html.escape(textos.ja_feito)}</div>'
        f"{falta}"
        f'<div style="margin-top:6px;"><b>Quem cuida:</b> {html.escape(textos.responsavel)}</div>'
        f'<div style="margin-top:6px;"><b>Passos:</b><ol style="margin:4px 0 0 18px;">'
        f"{_lista(textos.passos)}</ol></div>"
        f'<div class="vg-muted" style="margin-top:6px;"><b>Onde buscar o dado:</b>'
        f'<ul style="margin:4px 0 0 18px;">{_lista(textos.fontes)}</ul></div>'
        f"</div>"
    )


def mostrar(consultas: Consultas, usuario: dict) -> None:
    """Renderiza a pagina de certificacao ISO 37120 da secretaria."""
    textos = carregar_textos_iso()
    st.markdown(
        '<h1 style="margin-bottom: 4px;">Certificacao ISO 37120</h1>'
        f'<p style="color: #9AA4B2; font-size: 14px; margin-bottom: 18px;">'
        f"{html.escape(textos.norma)}. {html.escape(textos.introducao)}</p>",
        unsafe_allow_html=True,
    )

    catalogo = _ler(consultas, "indicadores_iso")
    if catalogo.empty:
        st.info("Nenhum indicador ISO ligado a esta secretaria no catalogo.")
        return
    indicadores = montar_indicadores(catalogo, _ler(consultas, "iso_valores"))

    # === Resumo: a parte da secretaria ===
    contagem = {s: sum(1 for i in indicadores if i["situacao"] == s) for s in SITUACOES}
    total = len(indicadores)
    subtitulos = {
        "completo": "o numero ja sai dos dados da secretaria",
        "parcial": "ja tem numero, mas falta parte do dado",
        "a_completar": "o dado ainda precisa ser levantado",
    }
    colunas = st.columns(3)
    for coluna, (situacao, (pilula, rotulo, _)) in zip(colunas, SITUACOES.items(), strict=True):
        coluna.markdown(
            kpi_card(
                rotulo,
                f"{contagem[situacao]} de {total}",
                sub=subtitulos[situacao],
                pill_html=status_pill(pilula, rotulo.lower()),
            ),
            unsafe_allow_html=True,
        )

    # === Indicadores com grafico ===
    st.markdown(
        '<div class="section-header">Indicadores da secretaria</div>', unsafe_allow_html=True
    )
    for ind in indicadores:
        _cartao_indicador(ind, textos.indicadores.get(ind["indicador_id"]))

    # === Como completar ===
    st.markdown(
        '<div class="section-header">Como completar a sua parte</div>', unsafe_allow_html=True
    )
    pendentes = [i for i in indicadores if i["situacao"] != "completo"]
    em_dia = [i for i in indicadores if i["situacao"] == "completo"]
    for ind in pendentes:
        bloco = textos.indicadores.get(ind["indicador_id"])
        if bloco:
            st.markdown(_bloco_recomendacao(ind, bloco), unsafe_allow_html=True)

    if em_dia:
        with st.expander(f"Como manter os {len(em_dia)} indicadores que ja tem dado"):
            for ind in em_dia:
                bloco = textos.indicadores.get(ind["indicador_id"])
                if bloco:
                    st.markdown(_bloco_recomendacao(ind, bloco), unsafe_allow_html=True)
