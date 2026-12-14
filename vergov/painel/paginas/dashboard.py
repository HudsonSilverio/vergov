"""
Pagina: Dashboard da Secretaria de Cultura e Turismo.

Integra todas as visoes num unico painel: orcamento, eventos,
patrimonio, visitacao, contratos, editais, pessoal e dados fiscais.
Graficos Plotly com tema escuro VerGov.
Leitura via vergov/consultas/ (Regra 4).
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from vergov.consultas.consultas import Consultas
from vergov.painel.componentes import (
    alert_card,
    chart_footer,
    chart_header,
    fmt_numero,
    fmt_reais,
    kpi_card,
    status_pill,
)
from vergov.painel.graficos import (
    AMBAR,
    AZUL,
    AZUL_CLARO,
    ROXO,
    VERDE,
    VERMELHO,
    _layout_base,
    config_plotly,
    grafico_barra_h,
    grafico_barra_v,
    grafico_donut,
    grafico_funil,
    grafico_gauge,
    grafico_histograma,
    grafico_linha,
    grafico_scatter,
)

_PLOTLY_CFG = config_plotly()

# ---------------------------------------------------------------------------
# CACHE — resultado em cache por 5 min, conexao nunca em cache (CLAUDE.md)
# ---------------------------------------------------------------------------
_TTL = 300  # segundos


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_exercicios_secretaria(secretaria: str) -> list[int]:
    return Consultas(secretaria).exercicios_secretaria()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_orcamento(secretaria: str, exercicio: int | None = None) -> pd.DataFrame:
    return Consultas(secretaria).orcamento_secretaria(exercicio)


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_eventos(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).eventos()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_patrimonio(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).patrimonio()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_visitacao(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).visitacao()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_contratos(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).contratos_secretaria()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_editais(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).editais()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_pessoal(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).pessoal()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_exercicios_disponiveis(secretaria: str) -> list[int]:
    return Consultas(secretaria).exercicios_disponiveis()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_despesas_funcao(
    secretaria: str,
    exercicio: int | None = None,
) -> pd.DataFrame:
    return Consultas(secretaria).despesas_por_funcao(exercicio=exercicio)


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_pessoal_rcl(
    secretaria: str,
    exercicio: int | None = None,
) -> pd.DataFrame:
    return Consultas(secretaria).indicador_pessoal_rcl(exercicio=exercicio)


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_anos_repasse(secretaria: str) -> list[int]:
    return Consultas(secretaria).anos_repasse_disponiveis()


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_repasse_acumulado(secretaria: str, ano: int) -> pd.DataFrame:
    return Consultas(secretaria).repasse_icms_acumulado_ano(ano)


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_repasse_total(secretaria: str, ano: int) -> float:
    return Consultas(secretaria).repasse_icms_total_ano(ano)


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_repasse_mensal(secretaria: str, ano: int) -> pd.DataFrame:
    return Consultas(secretaria).repasse_icms_mensal(ano)


@st.cache_data(ttl=_TTL, show_spinner=False)
def _cached_alertas_turismo(secretaria: str) -> list[dict]:
    return Consultas(secretaria).alertas_turismo()


def _card_vazio(titulo: str, instrucao: str) -> None:
    """Card padrao quando nao ha dados carregados."""
    st.markdown(
        f'<div class="vg-card">'
        f'<div class="vg-kpi-label">{titulo}</div>'
        f'<div class="vg-muted">{instrucao}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def _kpi(col, label: str, value: str, pill: str = "", sub: str = "", sub_color: str = ""):
    """Renderiza um kpi_card dentro de uma coluna st."""
    with col:
        st.markdown(
            kpi_card(label=label, value=value, pill_html=pill, sub=sub, sub_color=sub_color),
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# ORCAMENTO
# ---------------------------------------------------------------------------
def _secao_orcamento(consultas: Consultas):
    sec = consultas.secretaria
    exercicios = _cached_exercicios_secretaria(sec)
    if not exercicios:
        _card_vazio("Sem dados de orcamento", "Envie o CSV de orcamento na aba Upload.")
        return

    exercicio = st.selectbox("Exercicio", exercicios, key="dash_exercicio")
    orc = _cached_orcamento(sec, exercicio=exercicio)
    if orc.empty:
        st.info("Sem dados de orcamento para este exercicio.")
        return

    dotacao = orc["dotacao_atualizada"].sum()
    empenhado = orc["empenhado"].sum()
    pago = orc["pago"].sum()
    pct = empenhado / dotacao * 100 if dotacao > 0 else 0

    # KPIs
    pill_exec = status_pill(
        "ok" if pct >= 70 else "warn" if pct >= 40 else "bad",
        "No ritmo" if pct >= 70 else "Atencao" if pct >= 40 else "Baixa",
    )
    col1, col2, col3, col4 = st.columns(4)
    _kpi(col1, "Dotacao Atualizada", fmt_reais(dotacao))
    _kpi(col2, "Empenhado", fmt_reais(empenhado))
    _kpi(col3, "Pago", fmt_reais(pago))
    _kpi(col4, "Execucao", f"{pct:.1f}%", pill=pill_exec)

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: barra horizontal + gauge
    col_g1, col_g2 = st.columns([2, 1])
    with col_g1:
        agrup = (
            orc.groupby("subfuncao")[["dotacao_atualizada", "empenhado", "pago"]]
            .sum()
            .reset_index()
            .sort_values("dotacao_atualizada", ascending=True)
        )
        # Titulo-conclusao
        if not agrup.empty:
            top_sub = agrup.iloc[-1]
            pct_top = top_sub["dotacao_atualizada"] / dotacao * 100 if dotacao > 0 else 0
            conclusao = f"{top_sub['subfuncao']} concentra {pct_top:.0f}% da dotacao"
        else:
            conclusao = ""
        st.markdown(
            chart_header("Orcamento por subfuncao", conclusao),
            unsafe_allow_html=True,
        )
        fig = grafico_barra_h(
            agrup,
            "subfuncao",
            ["dotacao_atualizada", "empenhado", "pago"],
            ["Dotacao", "Empenhado", "Pago"],
            cores=[AZUL, AZUL_CLARO, VERDE],
            altura=max(280, len(agrup) * 50),
        )
        st.plotly_chart(fig, width="stretch", config=_PLOTLY_CFG)
        st.markdown(
            chart_footer("Upload secretaria", f"Exercicio {exercicio}"),
            unsafe_allow_html=True,
        )

    with col_g2:
        st.markdown(
            chart_header("Execucao Orcamentaria"),
            unsafe_allow_html=True,
        )
        fig_gauge = grafico_gauge(pct, titulo="% Executado", altura=260)
        st.plotly_chart(fig_gauge, width="stretch", config=_PLOTLY_CFG)

    with st.expander("Ver tabela detalhada"):
        st.dataframe(
            orc.rename(
                columns={
                    "funcao": "Funcao",
                    "subfuncao": "Subfuncao",
                    "programa": "Programa",
                    "acao": "Acao",
                    "dotacao_atualizada": "Dotacao",
                    "empenhado": "Empenhado",
                    "pago": "Pago",
                    "pct_execucao": "% Exec.",
                }
            ),
            width="stretch",
            hide_index=True,
        )


# ---------------------------------------------------------------------------
# EVENTOS
# ---------------------------------------------------------------------------
def _secao_eventos(consultas: Consultas):
    evt = _cached_eventos(consultas.secretaria)
    if evt.empty:
        _card_vazio("Sem dados de eventos", "Envie o CSV de eventos culturais na aba Upload.")
        return

    # Filtros
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        tipos = ["Todos"] + sorted(evt["tipo"].unique().tolist())
        tipo_sel = st.selectbox("Tipo", tipos, key="dash_evt_tipo")
    with col_f2:
        status_list = ["Todos"] + sorted(evt["status"].unique().tolist())
        status_sel = st.selectbox("Status", status_list, key="dash_evt_status")

    filtrado = evt.copy()
    if tipo_sel != "Todos":
        filtrado = filtrado[filtrado["tipo"] == tipo_sel]
    if status_sel != "Todos":
        filtrado = filtrado[filtrado["status"] == status_sel]

    realizados = filtrado[filtrado["status"] == "realizado"]

    # KPIs
    n_realizados = len(realizados)
    publico = realizados["publico_real"].sum() if not realizados.empty else 0
    col1, col2, col3, col4 = st.columns(4)
    _kpi(col1, "Total de Eventos", fmt_numero(len(filtrado)))
    _kpi(
        col2,
        "Publico Total",
        fmt_numero(publico),
        sub=f"{n_realizados} eventos realizados" if n_realizados else "",
    )
    _kpi(col3, "Orcamento Total", fmt_reais(filtrado["orcamento_previsto"].sum()))
    _kpi(col4, "Patrocinio", fmt_reais(filtrado["patrocinio_captado"].sum()))

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: barra previsto vs realizado + donut status
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        if not realizados.empty:
            chart_df = realizados[["nome", "orcamento_previsto", "despesa_realizada"]].copy()
            st.markdown(
                chart_header(
                    "Previsto vs Realizado (R$)",
                    f"{n_realizados} eventos com dados de execucao",
                ),
                unsafe_allow_html=True,
            )
            fig = grafico_barra_h(
                chart_df,
                "nome",
                ["orcamento_previsto", "despesa_realizada"],
                ["Previsto", "Realizado"],
                cores=[AZUL, VERDE],
                altura=max(280, len(chart_df) * 45),
            )
            st.plotly_chart(fig, width="stretch", config=_PLOTLY_CFG)
            st.markdown(chart_footer("Upload secretaria"), unsafe_allow_html=True)

    with col_g2:
        por_status = evt.groupby("status").size().reset_index(name="qtd")
        st.markdown(
            chart_header("Eventos por Status"),
            unsafe_allow_html=True,
        )
        cores_status = {
            "realizado": VERDE,
            "planejado": AZUL_CLARO,
            "cancelado": VERMELHO,
            "em_andamento": AMBAR,
        }
        cores_lista = [cores_status.get(s, AZUL) for s in por_status["status"]]
        fig_d = grafico_donut(
            por_status["status"].tolist(),
            por_status["qtd"].tolist(),
            cores=cores_lista,
            altura=300,
        )
        st.plotly_chart(fig_d, width="stretch", config=_PLOTLY_CFG)

    # Scatter publico estimado vs real
    if not realizados.empty:
        scatter_df = realizados[
            realizados["publico_estimado"].notna() & realizados["publico_real"].notna()
        ]
        if not scatter_df.empty and len(scatter_df) > 1:
            st.markdown(
                chart_header(
                    "Publico: Estimado vs Real",
                    "Pontos acima da diagonal = publico superou expectativa",
                ),
                unsafe_allow_html=True,
            )
            fig_sc = grafico_scatter(
                scatter_df, "publico_estimado", "publico_real", "nome", altura=320
            )
            st.plotly_chart(fig_sc, width="stretch", config=_PLOTLY_CFG)
            st.markdown(chart_footer("Upload secretaria"), unsafe_allow_html=True)

    # Tabela
    colunas = ["nome", "tipo", "data_inicio", "status", "orcamento_previsto", "publico_real"]
    nomes = {
        "nome": "Evento",
        "tipo": "Tipo",
        "data_inicio": "Data",
        "status": "Status",
        "orcamento_previsto": "Orcamento",
        "publico_real": "Publico",
    }
    with st.expander("Ver tabela detalhada"):
        st.dataframe(
            filtrado[colunas].rename(columns=nomes),
            width="stretch",
            hide_index=True,
        )


# ---------------------------------------------------------------------------
# PATRIMONIO
# ---------------------------------------------------------------------------
def _secao_patrimonio(consultas: Consultas):
    pat = _cached_patrimonio(consultas.secretaria)
    if pat.empty:
        _card_vazio("Sem dados de patrimonio", "Envie o CSV de patrimonio historico na aba Upload.")
        return

    # KPIs
    custo = pat["custo_estimado_restauro"].sum()
    precarios = len(pat[pat["estado_conservacao"].isin(["precario", "ruinas"])])
    total = len(pat)
    pill_prec = status_pill("bad", f"{precarios} em risco") if precarios > 0 else ""

    col1, col2, col3, col4, col5 = st.columns(5)
    _kpi(col1, "Total de Bens", fmt_numero(total))
    _kpi(
        col2,
        "Bom",
        fmt_numero(len(pat[pat["estado_conservacao"] == "bom"])),
        pill=status_pill("ok", "Conservado"),
    )
    _kpi(
        col3,
        "Regular",
        fmt_numero(len(pat[pat["estado_conservacao"] == "regular"])),
        pill=status_pill("warn", "Atencao"),
    )
    _kpi(col4, "Precario / Ruinas", fmt_numero(precarios), pill=pill_prec)
    _kpi(col5, "Custo Restauro", fmt_reais(custo) if custo > 0 else "—")

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: donut por estado + barra top custos
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        por_estado = pat.groupby("estado_conservacao").size().reset_index(name="qtd")
        cores_estado = {"bom": VERDE, "regular": AMBAR, "precario": "#F97316", "ruinas": VERMELHO}
        cores_lista = [cores_estado.get(e, AZUL) for e in por_estado["estado_conservacao"]]
        st.markdown(
            chart_header("Bens por Estado de Conservacao"),
            unsafe_allow_html=True,
        )
        fig_donut = grafico_donut(
            por_estado["estado_conservacao"].tolist(),
            por_estado["qtd"].tolist(),
            cores=cores_lista,
            altura=320,
        )
        st.plotly_chart(fig_donut, width="stretch", config=_PLOTLY_CFG)

    with col_g2:
        top_custo = pat[pat["custo_estimado_restauro"] > 0].nlargest(8, "custo_estimado_restauro")[
            ["nome", "custo_estimado_restauro"]
        ]
        if not top_custo.empty:
            st.markdown(
                chart_header(
                    "Maiores Custos de Restauro",
                    f"Top {len(top_custo)} bens com maior investimento necessario",
                ),
                unsafe_allow_html=True,
            )
            fig_custo = grafico_barra_h(
                top_custo,
                "nome",
                ["custo_estimado_restauro"],
                ["Custo (R$)"],
                cores=[VERMELHO],
                altura=320,
            )
            st.plotly_chart(fig_custo, width="stretch", config=_PLOTLY_CFG)
            st.markdown(chart_footer("Upload secretaria"), unsafe_allow_html=True)
        else:
            st.info("Nenhum bem com custo de restauro informado.")

    # Tabela
    icone = {"bom": "🟢", "regular": "🟡", "precario": "🟠", "ruinas": "🔴"}
    colunas = [
        "nome",
        "tipo",
        "tombamento",
        "estado_conservacao",
        "prioridade_restauro",
        "custo_estimado_restauro",
    ]
    nomes = {
        "nome": "Bem",
        "tipo": "Tipo",
        "tombamento": "Tombamento",
        "estado_conservacao": "Estado",
        "prioridade_restauro": "Prioridade",
        "custo_estimado_restauro": "Custo Restauro",
    }
    with st.expander("Ver tabela detalhada"):
        exibir = pat[colunas].copy()
        exibir["estado_conservacao"] = exibir["estado_conservacao"].map(
            lambda x: f"{icone.get(x, '')} {x}"
        )
        st.dataframe(exibir.rename(columns=nomes), width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# VISITACAO
# ---------------------------------------------------------------------------
def _secao_visitacao(consultas: Consultas):
    vis = _cached_visitacao(consultas.secretaria)
    if vis.empty:
        _card_vazio("Sem dados de visitacao", "Envie o CSV de visitacao turistica na aba Upload.")
        return

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        anos = ["Todos"] + sorted(vis["ano"].unique().tolist(), reverse=True)
        ano_sel = st.selectbox("Ano", anos, key="dash_vis_ano")
    with col_f2:
        tipos = ["Todos"] + sorted(vis["tipo"].unique().tolist())
        tipo_sel = st.selectbox("Tipo de Ponto", tipos, key="dash_vis_tipo")

    filtrado = vis.copy()
    if ano_sel != "Todos":
        filtrado = filtrado[filtrado["ano"] == ano_sel]
    if tipo_sel != "Todos":
        filtrado = filtrado[filtrado["tipo"] == tipo_sel]

    pontos_manut = filtrado[filtrado["necessita_manutencao"] == True]["nome"].nunique()  # noqa: E712
    total_visitantes = filtrado["visitantes"].sum()
    n_pontos = filtrado["nome"].nunique()

    # KPIs
    pill_manut = status_pill("warn", f"{pontos_manut} pontos") if pontos_manut > 0 else ""
    col1, col2, col3, col4 = st.columns(4)
    _kpi(col1, "Total de Visitantes", fmt_numero(total_visitantes))
    _kpi(col2, "Receita Ingressos", fmt_reais(filtrado["receita_ingresso"].sum()))
    _kpi(col3, "Pontos Turisticos", fmt_numero(n_pontos))
    _kpi(col4, "Precisam Manutencao", fmt_numero(pontos_manut), pill=pill_manut)

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: linha temporal + top pontos
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        mensal = (
            filtrado.assign(
                periodo=filtrado["ano"].astype(str) + "-" + filtrado["mes"].astype(str).str.zfill(2)
            )
            .groupby("periodo", as_index=False)["visitantes"]
            .sum()
            .sort_values("periodo")
        )
        st.markdown(
            chart_header("Visitantes por mes"),
            unsafe_allow_html=True,
        )
        fig_linha = grafico_linha(mensal, "periodo", "visitantes", area=True, altura=320)
        st.plotly_chart(fig_linha, width="stretch", config=_PLOTLY_CFG)
        st.markdown(chart_footer("Upload secretaria"), unsafe_allow_html=True)

    with col_g2:
        por_ponto = (
            filtrado.groupby("nome", as_index=False)["visitantes"]
            .sum()
            .sort_values("visitantes", ascending=True)
            .tail(10)
        )
        st.markdown(
            chart_header(
                "Top pontos por visitacao",
                f"{n_pontos} pontos registrados",
            ),
            unsafe_allow_html=True,
        )
        fig_top = grafico_barra_h(
            por_ponto, "nome", ["visitantes"], ["Visitantes"], cores=[AZUL_CLARO], altura=320
        )
        st.plotly_chart(fig_top, width="stretch", config=_PLOTLY_CFG)

    with st.expander("Ver tabela detalhada"):
        st.dataframe(
            filtrado[
                [
                    "nome",
                    "tipo",
                    "ano",
                    "mes",
                    "visitantes",
                    "receita_ingresso",
                    "necessita_manutencao",
                ]
            ].rename(
                columns={
                    "nome": "Ponto",
                    "tipo": "Tipo",
                    "ano": "Ano",
                    "mes": "Mes",
                    "visitantes": "Visitantes",
                    "receita_ingresso": "Receita",
                    "necessita_manutencao": "Manutencao?",
                }
            ),
            width="stretch",
            hide_index=True,
        )


# ---------------------------------------------------------------------------
# CONTRATOS
# ---------------------------------------------------------------------------
def _secao_contratos(consultas: Consultas):
    ctr = _cached_contratos(consultas.secretaria)
    if ctr.empty:
        _card_vazio("Sem dados de contratos", "Envie o CSV de contratos na aba Upload.")
        return

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        situacoes = ["Todos"] + sorted(ctr["situacao"].unique().tolist())
        sit_sel = st.selectbox("Situacao", situacoes, key="dash_ctr_sit")
    with col_f2:
        tipos = ["Todos"] + sorted(ctr["tipo"].unique().tolist())
        tipo_sel = st.selectbox("Tipo", tipos, key="dash_ctr_tipo")

    filtrado = ctr.copy()
    if sit_sel != "Todos":
        filtrado = filtrado[filtrado["situacao"] == sit_sel]
    if tipo_sel != "Todos":
        filtrado = filtrado[filtrado["tipo"] == tipo_sel]

    vigentes = filtrado[filtrado["situacao"] == "vigente"]
    vencendo = vigentes[
        vigentes["dias_restantes"].notna()
        & (vigentes["dias_restantes"] >= 0)
        & (vigentes["dias_restantes"] <= 90)
    ]

    # KPIs
    pill_venc = status_pill("warn", f"{len(vencendo)} em 90 dias") if len(vencendo) > 0 else ""
    col1, col2, col3, col4 = st.columns(4)
    _kpi(col1, "Contratos", fmt_numero(len(filtrado)))
    _kpi(col2, "Valor Total", fmt_reais(filtrado["valor"].sum()))
    _kpi(col3, "Vigentes", fmt_numero(len(vigentes)), pill=status_pill("ok", "Ativos"))
    _kpi(col4, "Vencendo em 90d", fmt_numero(len(vencendo)), pill=pill_venc)

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: donut por tipo + barra fornecedores
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        por_tipo_df = filtrado.groupby("tipo", as_index=False)["valor"].sum()
        st.markdown(
            chart_header("Valor por tipo de contrato"),
            unsafe_allow_html=True,
        )
        fig_donut = grafico_donut(
            por_tipo_df["tipo"].tolist(),
            por_tipo_df["valor"].tolist(),
            altura=300,
        )
        st.plotly_chart(fig_donut, width="stretch", config=_PLOTLY_CFG)

    with col_g2:
        por_forn = (
            filtrado.groupby("fornecedor", as_index=False)["valor"]
            .sum()
            .sort_values("valor", ascending=True)
            .tail(8)
        )
        st.markdown(
            chart_header("Maiores fornecedores"),
            unsafe_allow_html=True,
        )
        fig_forn = grafico_barra_h(
            por_forn, "fornecedor", ["valor"], ["Valor (R$)"], cores=[AZUL], altura=300
        )
        st.plotly_chart(fig_forn, width="stretch", config=_PLOTLY_CFG)
        st.markdown(chart_footer("Upload secretaria"), unsafe_allow_html=True)

    with st.expander("Ver tabela detalhada"):
        st.dataframe(
            filtrado[
                [
                    "fornecedor",
                    "objeto",
                    "tipo",
                    "valor",
                    "data_inicio",
                    "data_fim",
                    "situacao",
                    "dias_restantes",
                ]
            ].rename(
                columns={
                    "fornecedor": "Fornecedor",
                    "objeto": "Objeto",
                    "tipo": "Tipo",
                    "valor": "Valor",
                    "data_inicio": "Inicio",
                    "data_fim": "Fim",
                    "situacao": "Situacao",
                    "dias_restantes": "Dias Restantes",
                }
            ),
            width="stretch",
            hide_index=True,
        )


# ---------------------------------------------------------------------------
# EDITAIS
# ---------------------------------------------------------------------------
def _secao_editais(consultas: Consultas):
    edt = _cached_editais(consultas.secretaria)
    if edt.empty:
        _card_vazio("Sem dados de editais", "Envie o CSV de editais de fomento na aba Upload.")
        return

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        leis = ["Todos"] + sorted(edt["lei_base"].unique().tolist())
        lei_sel = st.selectbox("Lei Base", leis, key="dash_edt_lei")
    with col_f2:
        status_list = ["Todos"] + sorted(edt["status"].unique().tolist())
        status_sel = st.selectbox("Status", status_list, key="dash_edt_status")

    filtrado = edt.copy()
    if lei_sel != "Todos":
        filtrado = filtrado[filtrado["lei_base"] == lei_sel]
    if status_sel != "Todos":
        filtrado = filtrado[filtrado["status"] == status_sel]

    total_inscritos = int(filtrado["inscritos"].sum())
    total_aprovados = int(filtrado["aprovados"].sum())
    taxa = total_aprovados / total_inscritos * 100 if total_inscritos > 0 else 0

    # KPIs
    col1, col2, col3, col4 = st.columns(4)
    _kpi(col1, "Editais", fmt_numero(len(filtrado)))
    _kpi(col2, "Valor Total", fmt_reais(filtrado["valor_total"].sum()))
    _kpi(col3, "Inscritos", fmt_numero(total_inscritos))
    _kpi(
        col4,
        "Aprovados",
        fmt_numero(total_aprovados),
        sub=f"Taxa de aprovacao: {taxa:.0f}%",
        sub_color="#4ADE80" if taxa > 50 else "#FACC15",
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: barra por lei + funil
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        por_lei = filtrado.groupby("lei_base", as_index=False)["valor_total"].sum()
        st.markdown(
            chart_header("Recursos por lei base"),
            unsafe_allow_html=True,
        )
        fig_lei = grafico_barra_v(
            por_lei["lei_base"].tolist(),
            por_lei["valor_total"].tolist(),
            cor=AZUL,
            altura=300,
        )
        st.plotly_chart(fig_lei, width="stretch", config=_PLOTLY_CFG)
        st.markdown(chart_footer("Upload secretaria"), unsafe_allow_html=True)

    with col_g2:
        total_vagas = int(filtrado["vagas"].sum())
        st.markdown(
            chart_header("Funil de selecao"),
            unsafe_allow_html=True,
        )
        fig_funil = grafico_funil(
            ["Vagas", "Inscritos", "Aprovados"],
            [total_vagas, total_inscritos, total_aprovados],
            cores=[AZUL, AZUL_CLARO, VERDE],
            altura=300,
        )
        st.plotly_chart(fig_funil, width="stretch", config=_PLOTLY_CFG)

    with st.expander("Ver tabela detalhada"):
        st.dataframe(
            filtrado[
                [
                    "nome_edital",
                    "lei_base",
                    "valor_total",
                    "vagas",
                    "inscritos",
                    "aprovados",
                    "taxa_aprovacao",
                    "status",
                ]
            ].rename(
                columns={
                    "nome_edital": "Edital",
                    "lei_base": "Lei Base",
                    "valor_total": "Valor Total",
                    "vagas": "Vagas",
                    "inscritos": "Inscritos",
                    "aprovados": "Aprovados",
                    "taxa_aprovacao": "% Aprov.",
                    "status": "Status",
                }
            ),
            width="stretch",
            hide_index=True,
        )


# ---------------------------------------------------------------------------
# PESSOAL
# ---------------------------------------------------------------------------
def _secao_pessoal(consultas: Consultas):
    pes = _cached_pessoal(consultas.secretaria)
    if pes.empty:
        _card_vazio("Sem dados de pessoal", "Envie o CSV de pessoal na aba Upload.")
        return

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        lotacoes = ["Todos"] + sorted(pes["lotacao"].unique().tolist())
        lot_sel = st.selectbox("Lotacao", lotacoes, key="dash_pes_lotacao")
    with col_f2:
        vinculos = ["Todos"] + sorted(pes["vinculo"].unique().tolist())
        vinc_sel = st.selectbox("Vinculo", vinculos, key="dash_pes_vinculo")

    filtrado = pes.copy()
    if lot_sel != "Todos":
        filtrado = filtrado[filtrado["lotacao"] == lot_sel]
    if vinc_sel != "Todos":
        filtrado = filtrado[filtrado["vinculo"] == vinc_sel]

    ativos = filtrado[filtrado["ativo"] == True]  # noqa: E712

    # KPIs
    n_efetivos = len(ativos[ativos["vinculo"] == "efetivo"])
    media_anos = ativos["anos_servico"].dropna().mean() if not ativos.empty else 0
    col1, col2, col3, col4 = st.columns(4)
    _kpi(col1, "Servidores Ativos", fmt_numero(len(ativos)))
    _kpi(col2, "Folha Mensal", fmt_reais(ativos["salario_bruto"].sum()))
    _kpi(col3, "Efetivos", fmt_numero(n_efetivos))
    _kpi(col4, "Media Anos Servico", f"{media_anos:.1f}" if media_anos else "0")

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: donut vinculo + barra lotacao
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        if not ativos.empty:
            por_vinc = ativos.groupby("vinculo").size().reset_index(name="qtd")
            st.markdown(
                chart_header("Servidores ativos por vinculo"),
                unsafe_allow_html=True,
            )
            fig_vinc = grafico_donut(
                por_vinc["vinculo"].tolist(),
                por_vinc["qtd"].tolist(),
                altura=300,
            )
            st.plotly_chart(fig_vinc, width="stretch", config=_PLOTLY_CFG)

    with col_g2:
        if not ativos.empty:
            por_lot = (
                ativos.groupby("lotacao", as_index=False)["salario_bruto"]
                .sum()
                .sort_values("salario_bruto", ascending=True)
            )
            st.markdown(
                chart_header("Folha ativa por lotacao"),
                unsafe_allow_html=True,
            )
            fig_lot = grafico_barra_h(
                por_lot, "lotacao", ["salario_bruto"], ["Folha (R$)"], cores=[AZUL], altura=300
            )
            st.plotly_chart(fig_lot, width="stretch", config=_PLOTLY_CFG)
            st.markdown(chart_footer("Upload secretaria"), unsafe_allow_html=True)

    # Histograma salarios
    if not ativos.empty:
        st.markdown(
            chart_header("Distribuicao de Salarios (Ativos)"),
            unsafe_allow_html=True,
        )
        fig_hist = grafico_histograma(ativos["salario_bruto"].dropna().tolist(), altura=260)
        st.plotly_chart(fig_hist, width="stretch", config=_PLOTLY_CFG)

    with st.expander("Ver tabela detalhada"):
        st.dataframe(
            filtrado[
                [
                    "matricula",
                    "cargo",
                    "vinculo",
                    "lotacao",
                    "salario_bruto",
                    "data_admissao",
                    "ativo",
                    "anos_servico",
                ]
            ].rename(
                columns={
                    "matricula": "Matricula",
                    "cargo": "Cargo",
                    "vinculo": "Vinculo",
                    "lotacao": "Lotacao",
                    "salario_bruto": "Salario Bruto",
                    "data_admissao": "Admissao",
                    "ativo": "Ativo",
                    "anos_servico": "Anos Servico",
                }
            ),
            width="stretch",
            hide_index=True,
        )


# ---------------------------------------------------------------------------
# FISCAL (SICONFI)
# ---------------------------------------------------------------------------
def _secao_fiscal(consultas: Consultas):
    st.caption("Dados publicos coletados automaticamente do portal SICONFI.")

    sec = consultas.secretaria
    exercicios = _cached_exercicios_disponiveis(sec)
    if not exercicios:
        _card_vazio(
            "Sem dados fiscais",
            "O coletor SICONFI ainda nao coletou dados para este municipio. "
            "Rode o coletor ou importe dados fiscais.",
        )
        return

    exercicio = st.selectbox("Exercicio Fiscal", exercicios, key="dash_fiscal_exercicio")

    despesas = _cached_despesas_funcao(sec, exercicio=exercicio)
    if not despesas.empty:
        col1, col2 = st.columns(2)
        with col1:
            resumo = (
                despesas[["funcao_subfuncao", "dotacao_atualizada", "empenhado"]]
                .copy()
                .sort_values("dotacao_atualizada", ascending=True)
                .tail(10)
            )
            st.markdown(
                chart_header("Despesa por Funcao", f"Top 10 funcoes — Exercicio {exercicio}"),
                unsafe_allow_html=True,
            )
            fig_desp = grafico_barra_h(
                resumo,
                "funcao_subfuncao",
                ["dotacao_atualizada", "empenhado"],
                ["Dotacao", "Empenhado"],
                cores=[AZUL, AZUL_CLARO],
                altura=360,
            )
            st.plotly_chart(fig_desp, width="stretch", config=_PLOTLY_CFG)
            st.markdown(chart_footer("SICONFI", f"Exercicio {exercicio}"), unsafe_allow_html=True)

        with col2:
            pessoal_rcl = _cached_pessoal_rcl(sec, exercicio=exercicio)
            if not pessoal_rcl.empty:
                st.markdown(
                    chart_header("Pessoal sobre RCL"),
                    unsafe_allow_html=True,
                )
                # Cards com info usando novos componentes
                for _, row in pessoal_rcl.iterrows():
                    pct = row["percentual_rcl"]
                    limite = row["limite_maximo"]
                    situacao = row["situacao"]
                    if situacao in ("DENTRO_LIMITE", "normal"):
                        pill = status_pill("ok", "Dentro do limite")
                    elif situacao in ("ALERTA", "atencao"):
                        pill = status_pill("warn", "Alerta")
                    elif situacao == "PRUDENCIAL":
                        pill = status_pill("warn", "Prudencial")
                    else:
                        pill = status_pill("bad", "Acima do limite")

                    st.markdown(
                        kpi_card(
                            label=f"{row['indicador']} (Q{row['quadrimestre']})",
                            value=f"{pct:.1f}%",
                            pill_html=pill,
                            sub=f"Limite: {limite:.1f}%",
                            sub_color="#9AA4B2",
                        ),
                        unsafe_allow_html=True,
                    )

                # Gauges lado a lado
                n_indicadores = len(pessoal_rcl)
                if n_indicadores > 0:
                    gauge_cols = st.columns(min(n_indicadores, 3))
                    for idx, (_, row) in enumerate(pessoal_rcl.iterrows()):
                        with gauge_cols[idx % len(gauge_cols)]:
                            fig_g = grafico_gauge(
                                row["percentual_rcl"],
                                titulo=f"Q{row['quadrimestre']}",
                                max_val=row["limite_maximo"] * 1.2,
                                altura=200,
                            )
                            st.plotly_chart(fig_g, width="stretch", config=_PLOTLY_CFG)

                st.markdown(
                    chart_footer("SICONFI", f"Exercicio {exercicio}"),
                    unsafe_allow_html=True,
                )
    else:
        st.info("Sem dados de despesa para este exercicio.")


# ---------------------------------------------------------------------------
# ENTRADA PRINCIPAL
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# DINHEIRO (ICMS — Lei Robin Hood)
# ---------------------------------------------------------------------------
def _secao_dinheiro(consultas: Consultas):
    sec = consultas.secretaria
    try:
        anos = _cached_anos_repasse(sec)
    except Exception:
        # Migracao 010 ainda nao aplicada — view nao existe
        anos = []
    if not anos:
        _card_vazio(
            "Sem dados de ICMS",
            "Execute o coletor Robin Hood para carregar os repasses.",
        )
        return

    ano_sel = st.selectbox("Ano", anos, key="dash_icms_ano")

    # Dados
    acumulado = _cached_repasse_acumulado(sec, ano_sel)
    total_area = _cached_repasse_total(sec, ano_sel)
    mensal = _cached_repasse_mensal(sec, ano_sel)

    # Variacao YoY
    ano_ant = ano_sel - 1
    total_ant = _cached_repasse_total(sec, ano_ant) if ano_ant in anos else 0.0
    variacao = ((total_area - total_ant) / total_ant * 100) if total_ant > 0 else 0.0

    # KPIs
    pill_var = ""
    if total_ant > 0:
        if variacao >= 0:
            pill_var = status_pill("ok", f"+{variacao:.0f}%")
        elif variacao > -25:
            pill_var = status_pill("warn", f"{variacao:.0f}%")
        else:
            pill_var = status_pill("bad", f"{variacao:.0f}%")

    col1, col2, col3, col4 = st.columns(4)
    _kpi(
        col1,
        f"ICMS da Area {ano_sel} (TUR01)",
        fmt_reais(total_area),
        pill=status_pill("info", "dado real"),
    )

    # Por criterio
    for _, row in acumulado.iterrows():
        criterio = row["criterio"]
        if criterio == "Turismo":
            _kpi(col2, "Turismo", fmt_reais(row["total_rs"]))
        elif "Patrim" in criterio:
            _kpi(col3, "Patrimonio Cultural", fmt_reais(row["total_rs"]))
        elif criterio == "Esportes":
            _kpi(
                col4,
                "Esportes",
                fmt_reais(row["total_rs"]),
                pill=pill_var,
                sub=f"vs {ano_ant}" if total_ant > 0 else "",
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # Grafico: repasse mensal por criterio (linhas empilhadas)
    if not mensal.empty:
        st.markdown(
            chart_header(
                "Repasse mensal por criterio",
                f"Tres criterios somaram {fmt_reais(total_area)} em {ano_sel}",
            ),
            unsafe_allow_html=True,
        )

        cores_criterio = {
            "Turismo": AZUL_CLARO,
            "Patrimônio Cultural": VERDE,
            "Esportes": AMBAR,
        }

        fig = go.Figure()
        for criterio in mensal["criterio"].unique():
            df_c = mensal[mensal["criterio"] == criterio].sort_values("mes")
            cor = cores_criterio.get(criterio, ROXO)
            fig.add_trace(
                go.Scatter(
                    x=df_c["mes"],
                    y=df_c["valor_rs"],
                    name=criterio,
                    mode="lines+markers",
                    line=dict(color=cor, width=2.5),
                    marker=dict(size=6, color=cor),
                    hovertemplate=(f"{criterio}<br>Mes %{{x}}<br>R$ %{{y:,.2f}}<extra></extra>"),
                )
            )

        layout = _layout_base(300)
        layout["xaxis"]["title"] = dict(text="Mes")
        layout["yaxis"]["title"] = dict(text="R$")
        layout["xaxis"]["dtick"] = 1
        fig.update_layout(**layout)
        st.plotly_chart(fig, width="stretch", config=_PLOTLY_CFG, key="chart_dinheiro_mensal")
        st.markdown(
            chart_footer(
                "Fundacao Joao Pinheiro — Lei Robin Hood",
                f"Jan-Dez/{ano_sel}",
            ),
            unsafe_allow_html=True,
        )

    # Tabela de acumulado
    if not acumulado.empty:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(
            chart_header("Acumulado por criterio"),
            unsafe_allow_html=True,
        )
        exibir = acumulado.copy()
        exibir.columns = ["Criterio", "Total (R$)", "Indice Medio", "Meses"]
        exibir["Total (R$)"] = exibir["Total (R$)"].apply(
            lambda v: f"R$ {v:,.2f}" if pd.notna(v) else ""
        )
        exibir["Indice Medio"] = exibir["Indice Medio"].apply(
            lambda v: f"{v:.6f}" if pd.notna(v) else ""
        )
        st.dataframe(exibir, width="stretch", hide_index=True)
        st.markdown(
            chart_footer(
                "Fundacao Joao Pinheiro — Lei Robin Hood",
                f"Acumulado {ano_sel}",
            ),
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# VISAO GERAL (aba 1 da demo)
# ---------------------------------------------------------------------------
def _secao_visao_geral(consultas: Consultas):
    sec = consultas.secretaria

    # --- KPIs ---
    try:
        anos = _cached_anos_repasse(sec)
    except Exception:
        anos = []

    ano_atual = anos[0] if anos else 2026

    total_icms = 0.0
    if anos:
        try:
            total_icms = _cached_repasse_total(sec, ano_atual)
        except Exception:
            pass

    col1, col2, col3, col4 = st.columns(4)
    _kpi(
        col1,
        f"ICMS da Area {ano_atual}",
        fmt_reais(total_icms) if total_icms > 0 else "—",
        pill=status_pill("info", "dado real") if total_icms > 0 else "",
    )

    # Visitantes e CAT mostram placeholder ate D3
    _kpi(col2, "Ocupacao (ultimo mes)", "—", pill=status_pill("iso", "aguardando dados"))
    _kpi(col3, "Atendimentos CAT (mes)", "—", pill=status_pill("iso", "aguardando dados"))

    # Empregos placeholder
    _kpi(col4, "Empregos Turismo (12m)", "—", pill=status_pill("iso", "aguardando dados"))

    st.markdown("<br>", unsafe_allow_html=True)

    # --- Grafico de repasse mensal ---
    if anos:
        try:
            mensal = _cached_repasse_mensal(sec, ano_atual)
        except Exception:
            mensal = pd.DataFrame()

        if not mensal.empty:
            st.markdown(
                chart_header(
                    "Repasse mensal de ICMS por criterio",
                    f"Turismo + Patrimonio Cultural + Esportes em {ano_atual}",
                ),
                unsafe_allow_html=True,
            )

            cores_criterio = {
                "Turismo": AZUL_CLARO,
                "Patrimônio Cultural": VERDE,
                "Esportes": AMBAR,
            }

            fig = go.Figure()
            for criterio in mensal["criterio"].unique():
                df_c = mensal[mensal["criterio"] == criterio].sort_values("mes")
                cor = cores_criterio.get(criterio, ROXO)
                fig.add_trace(
                    go.Scatter(
                        x=df_c["mes"],
                        y=df_c["valor_rs"],
                        name=criterio,
                        mode="lines+markers",
                        line=dict(color=cor, width=2.5),
                        marker=dict(size=6, color=cor),
                        hovertemplate=(
                            f"{criterio}<br>Mes %{{x}}<br>R$ %{{y:,.2f}}<extra></extra>"
                        ),
                    )
                )

            layout = _layout_base(300)
            layout["xaxis"]["title"] = dict(text="Mes")
            layout["yaxis"]["title"] = dict(text="R$")
            layout["xaxis"]["dtick"] = 1
            fig.update_layout(**layout)
            st.plotly_chart(fig, width="stretch", config=_PLOTLY_CFG, key="chart_visao_mensal")
            st.markdown(
                chart_footer("Fundacao Joao Pinheiro — Lei Robin Hood", str(ano_atual)),
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # --- Alertas ---
    try:
        alertas = _cached_alertas_turismo(sec)
    except Exception:
        alertas = []

    if alertas:
        st.markdown(
            '<div class="section-header">Alertas</div>',
            unsafe_allow_html=True,
        )
        for a in alertas[:5]:
            st.markdown(
                alert_card(
                    level=a["nivel"],
                    title=a["titulo"],
                    detail=a["detalhe"],
                    owner=a["responsavel"],
                    action_label=a["proximo_passo"],
                ),
                unsafe_allow_html=True,
            )
        if len(alertas) > 5:
            with st.expander(f"Ver todos ({len(alertas)} alertas)"):
                for a in alertas[5:]:
                    st.markdown(
                        alert_card(
                            level=a["nivel"],
                            title=a["titulo"],
                            detail=a["detalhe"],
                            owner=a["responsavel"],
                            action_label=a["proximo_passo"],
                        ),
                        unsafe_allow_html=True,
                    )
    else:
        st.info("Nenhum alerta ativo no momento.")


# ---------------------------------------------------------------------------
# OFERTA E EMPREGOS (aba 5 da demo)
# ---------------------------------------------------------------------------
def _secao_oferta_empregos(consultas: Consultas):
    _card_vazio(
        "Oferta turistica e empregos",
        "Dados do Cadastur e CAGED serao carregados nas proximas etapas (D2).",
    )


# ---------------------------------------------------------------------------
# PRAZOS (aba 6 da demo)
# ---------------------------------------------------------------------------
def _secao_prazos(consultas: Consultas):
    st.markdown(
        '<div class="section-header">Prazos de conformidade</div>',
        unsafe_allow_html=True,
    )

    # Prazos conhecidos (fontes publicas, conferidas)
    prazos = [
        {
            "programa": "ICMS Turismo",
            "etapa": "Envio do relatorio anual a Secult-MG",
            "responsavel": "Secretaria de Turismo",
            "fonte": "icmsturismo.mg.gov.br",
        },
        {
            "programa": "ICMS Patrimonio Cultural",
            "etapa": "Entrega de documentacao ao IEPHA",
            "responsavel": "Secretaria de Turismo / Patrimonio",
            "fonte": "IEPHA-MG (mg.gov.br/iepha)",
        },
    ]

    for p in prazos:
        st.markdown(
            f'<div class="vg-card">'
            f'<div style="display:flex;justify-content:space-between;align-items:start;">'
            f"<div>"
            f'<div class="vg-kpi-label">{p["programa"]}</div>'
            f'<div style="color:#F2F5F9;font-size:14px;margin-top:4px;">{p["etapa"]}</div>'
            f"</div>"
            f"<div>{status_pill('info', 'a confirmar')}</div>"
            f"</div>"
            f'<div class="vg-muted" style="margin-top:8px;">'
            f"Responsavel: {p['responsavel']} · Fonte: {p['fonte']}"
            f"</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.caption(
        "Datas exatas serao adicionadas apos conferencia com a secretaria. "
        "Os prazos de prestacao de contas de editais aparecerao quando "
        "os dados simulados forem carregados."
    )


def mostrar(consultas: Consultas, usuario: dict):
    """Renderiza o dashboard completo da secretaria."""
    st.markdown(
        '<h1 style="margin-bottom: 4px;">Dashboard</h1>'
        '<p style="color: #9AA4B2; font-size: 14px; margin-bottom: 24px;">'
        "Secretaria de Turismo, Cultura, Esporte e Lazer — Tiradentes</p>",
        unsafe_allow_html=True,
    )

    # Abas da demo (spec secao 9) + abas internas da secretaria
    (
        tab_geral,
        tab_din,
        tab_vis,
        tab_evt,
        tab_oferta,
        tab_prazos,
        tab_orc,
        tab_pat,
        tab_ctr,
        tab_edt,
        tab_pes,
        tab_fiscal,
    ) = st.tabs(
        [
            "Visao Geral",
            "Dinheiro",
            "Visitantes",
            "Eventos",
            "Oferta e Empregos",
            "Prazos",
            "Orcamento",
            "Patrimonio",
            "Contratos",
            "Editais",
            "Pessoal",
            "Dados Fiscais",
        ]
    )

    with tab_geral:
        _secao_visao_geral(consultas)
    with tab_din:
        _secao_dinheiro(consultas)
    with tab_vis:
        _secao_visitacao(consultas)
    with tab_evt:
        _secao_eventos(consultas)
    with tab_oferta:
        _secao_oferta_empregos(consultas)
    with tab_prazos:
        _secao_prazos(consultas)
    with tab_orc:
        _secao_orcamento(consultas)
    with tab_pat:
        _secao_patrimonio(consultas)
    with tab_ctr:
        _secao_contratos(consultas)
    with tab_edt:
        _secao_editais(consultas)
    with tab_pes:
        _secao_pessoal(consultas)
    with tab_fiscal:
        _secao_fiscal(consultas)
