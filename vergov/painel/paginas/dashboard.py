"""
Pagina: Dashboard da Secretaria de Cultura e Turismo.

Integra todas as visoes num unico painel: orcamento, eventos,
patrimonio, visitacao, contratos, editais, pessoal e dados fiscais.
Graficos Plotly com tema escuro VerGov.
Leitura via vergov/consultas/ (Regra 4).
"""

import pandas as pd
import streamlit as st

from vergov.consultas.consultas import Consultas
from vergov.painel.graficos import (
    AMBAR,
    AZUL,
    AZUL_CLARO,
    VERDE,
    VERMELHO,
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


def _fmt_reais(valor: float) -> str:
    """Formata valor em reais brasileiro."""
    if abs(valor) >= 1_000_000:
        return f"R$ {valor/1_000_000:,.1f}M".replace(",", "X").replace(".", ",").replace("X", ".")
    if abs(valor) >= 1_000:
        return f"R$ {valor/1_000:,.1f}mil".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {valor:,.0f}".replace(",", ".")


def _fmt_numero(valor: float) -> str:
    """Formata numero com separador de milhar."""
    return f"{valor:,.0f}".replace(",", ".")


def _card_vazio(titulo: str, instrucao: str) -> None:
    """Card padrao quando nao ha dados carregados."""
    st.markdown(
        f'<div class="iso-card">'
        f'<div class="iso-nome">{titulo}</div>'
        f'<div class="iso-meta">{instrucao}</div>'
        f"</div>",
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
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Dotacao Atualizada", _fmt_reais(dotacao))
    col2.metric("Empenhado", _fmt_reais(empenhado))
    col3.metric("Pago", _fmt_reais(pago))
    col4.metric("Execucao", f"{pct:.1f}%")

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: barra horizontal + gauge
    col_g1, col_g2 = st.columns([2, 1])
    with col_g1:
        st.markdown(
            '<div class="section-header">Orcamento por subfuncao</div>',
            unsafe_allow_html=True,
        )
        agrup = (
            orc.groupby("subfuncao")[["dotacao_atualizada", "empenhado", "pago"]]
            .sum()
            .reset_index()
            .sort_values("dotacao_atualizada", ascending=True)
        )
        fig = grafico_barra_h(
            agrup,
            "subfuncao",
            ["dotacao_atualizada", "empenhado", "pago"],
            ["Dotacao", "Empenhado", "Pago"],
            cores=[AZUL, AZUL_CLARO, VERDE],
            altura=max(280, len(agrup) * 50),
        )
        st.plotly_chart(fig, use_container_width=True, config=_PLOTLY_CFG)

    with col_g2:
        st.markdown(
            '<div class="section-header">Execucao Orcamentaria</div>',
            unsafe_allow_html=True,
        )
        fig_gauge = grafico_gauge(pct, titulo="% Executado", altura=260)
        st.plotly_chart(fig_gauge, use_container_width=True, config=_PLOTLY_CFG)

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
            use_container_width=True,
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
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de Eventos", len(filtrado))
    col2.metric(
        "Publico Total",
        _fmt_numero(realizados["publico_real"].sum()) if not realizados.empty else "0",
    )
    col3.metric("Orcamento Total", _fmt_reais(filtrado["orcamento_previsto"].sum()))
    col4.metric("Patrocinio", _fmt_reais(filtrado["patrocinio_captado"].sum()))

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: barra previsto vs realizado + donut status
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        if not realizados.empty:
            st.markdown(
                '<div class="section-header">Previsto vs Realizado (R$)</div>',
                unsafe_allow_html=True,
            )
            chart_df = realizados[["nome", "orcamento_previsto", "despesa_realizada"]].copy()
            fig = grafico_barra_h(
                chart_df,
                "nome",
                ["orcamento_previsto", "despesa_realizada"],
                ["Previsto", "Realizado"],
                cores=[AZUL, VERDE],
                altura=max(280, len(chart_df) * 45),
            )
            st.plotly_chart(fig, use_container_width=True, config=_PLOTLY_CFG)

    with col_g2:
        st.markdown(
            '<div class="section-header">Eventos por Status</div>',
            unsafe_allow_html=True,
        )
        por_status = evt.groupby("status").size().reset_index(name="qtd")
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
        st.plotly_chart(fig_d, use_container_width=True, config=_PLOTLY_CFG)

    # Scatter publico estimado vs real
    if not realizados.empty:
        scatter_df = realizados[
            realizados["publico_estimado"].notna() & realizados["publico_real"].notna()
        ]
        if not scatter_df.empty and len(scatter_df) > 1:
            st.markdown(
                '<div class="section-header">Publico: Estimado vs Real</div>',
                unsafe_allow_html=True,
            )
            fig_sc = grafico_scatter(
                scatter_df, "publico_estimado", "publico_real", "nome", altura=320
            )
            st.plotly_chart(fig_sc, use_container_width=True, config=_PLOTLY_CFG)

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
            use_container_width=True,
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

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total de Bens", len(pat))
    col2.metric("Bom", len(pat[pat["estado_conservacao"] == "bom"]))
    col3.metric("Regular", len(pat[pat["estado_conservacao"] == "regular"]))
    col4.metric("Precario/Ruinas", precarios)
    col5.metric("Custo Restauro", _fmt_reais(custo) if custo > 0 else "—")

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: donut por estado + barra top custos
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown(
            '<div class="section-header">Bens por Estado de Conservacao</div>',
            unsafe_allow_html=True,
        )
        por_estado = pat.groupby("estado_conservacao").size().reset_index(name="qtd")
        cores_estado = {"bom": VERDE, "regular": AMBAR, "precario": "#F97316", "ruinas": VERMELHO}
        cores_lista = [cores_estado.get(e, AZUL) for e in por_estado["estado_conservacao"]]
        fig_donut = grafico_donut(
            por_estado["estado_conservacao"].tolist(),
            por_estado["qtd"].tolist(),
            cores=cores_lista,
            altura=320,
        )
        st.plotly_chart(fig_donut, use_container_width=True, config=_PLOTLY_CFG)

    with col_g2:
        st.markdown(
            '<div class="section-header">Maiores Custos de Restauro</div>',
            unsafe_allow_html=True,
        )
        top_custo = pat[pat["custo_estimado_restauro"] > 0].nlargest(8, "custo_estimado_restauro")[
            ["nome", "custo_estimado_restauro"]
        ]
        if not top_custo.empty:
            fig_custo = grafico_barra_h(
                top_custo,
                "nome",
                ["custo_estimado_restauro"],
                ["Custo (R$)"],
                cores=[VERMELHO],
                altura=320,
            )
            st.plotly_chart(fig_custo, use_container_width=True, config=_PLOTLY_CFG)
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
        st.dataframe(exibir.rename(columns=nomes), use_container_width=True, hide_index=True)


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

    # KPIs
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de Visitantes", _fmt_numero(filtrado["visitantes"].sum()))
    col2.metric("Receita Ingressos", _fmt_reais(filtrado["receita_ingresso"].sum()))
    col3.metric("Pontos Turisticos", filtrado["nome"].nunique())
    col4.metric("Precisam Manutencao", pontos_manut)

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: linha temporal + top pontos
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown(
            '<div class="section-header">Visitantes por mes</div>',
            unsafe_allow_html=True,
        )
        mensal = (
            filtrado.assign(
                periodo=filtrado["ano"].astype(str) + "-" + filtrado["mes"].astype(str).str.zfill(2)
            )
            .groupby("periodo", as_index=False)["visitantes"]
            .sum()
            .sort_values("periodo")
        )
        fig_linha = grafico_linha(mensal, "periodo", "visitantes", area=True, altura=320)
        st.plotly_chart(fig_linha, use_container_width=True, config=_PLOTLY_CFG)

    with col_g2:
        st.markdown(
            '<div class="section-header">Top pontos por visitacao</div>',
            unsafe_allow_html=True,
        )
        por_ponto = (
            filtrado.groupby("nome", as_index=False)["visitantes"]
            .sum()
            .sort_values("visitantes", ascending=True)
            .tail(10)
        )
        fig_top = grafico_barra_h(
            por_ponto, "nome", ["visitantes"], ["Visitantes"], cores=[AZUL_CLARO], altura=320
        )
        st.plotly_chart(fig_top, use_container_width=True, config=_PLOTLY_CFG)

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
            use_container_width=True,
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
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Contratos", len(filtrado))
    col2.metric("Valor Total", _fmt_reais(filtrado["valor"].sum()))
    col3.metric("Vigentes", len(vigentes))
    col4.metric("Vencendo em 90d", len(vencendo))

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: donut por tipo + barra fornecedores
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown(
            '<div class="section-header">Valor por tipo de contrato</div>',
            unsafe_allow_html=True,
        )
        por_tipo_df = filtrado.groupby("tipo", as_index=False)["valor"].sum()
        fig_donut = grafico_donut(
            por_tipo_df["tipo"].tolist(),
            por_tipo_df["valor"].tolist(),
            altura=300,
        )
        st.plotly_chart(fig_donut, use_container_width=True, config=_PLOTLY_CFG)

    with col_g2:
        st.markdown(
            '<div class="section-header">Maiores fornecedores</div>',
            unsafe_allow_html=True,
        )
        por_forn = (
            filtrado.groupby("fornecedor", as_index=False)["valor"]
            .sum()
            .sort_values("valor", ascending=True)
            .tail(8)
        )
        fig_forn = grafico_barra_h(
            por_forn, "fornecedor", ["valor"], ["Valor (R$)"], cores=[AZUL], altura=300
        )
        st.plotly_chart(fig_forn, use_container_width=True, config=_PLOTLY_CFG)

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
            use_container_width=True,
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

    # KPIs
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Editais", len(filtrado))
    col2.metric("Valor Total", _fmt_reais(filtrado["valor_total"].sum()))
    col3.metric("Inscritos", _fmt_numero(filtrado["inscritos"].sum()))
    col4.metric("Aprovados", _fmt_numero(filtrado["aprovados"].sum()))

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: barra por lei + funil
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown(
            '<div class="section-header">Recursos por lei base</div>',
            unsafe_allow_html=True,
        )
        por_lei = filtrado.groupby("lei_base", as_index=False)["valor_total"].sum()
        fig_lei = grafico_barra_v(
            por_lei["lei_base"].tolist(),
            por_lei["valor_total"].tolist(),
            cor=AZUL,
            altura=300,
        )
        st.plotly_chart(fig_lei, use_container_width=True, config=_PLOTLY_CFG)

    with col_g2:
        st.markdown(
            '<div class="section-header">Funil de selecao</div>',
            unsafe_allow_html=True,
        )
        total_vagas = int(filtrado["vagas"].sum())
        total_inscritos = int(filtrado["inscritos"].sum())
        total_aprovados = int(filtrado["aprovados"].sum())
        fig_funil = grafico_funil(
            ["Vagas", "Inscritos", "Aprovados"],
            [total_vagas, total_inscritos, total_aprovados],
            cores=[AZUL, AZUL_CLARO, VERDE],
            altura=300,
        )
        st.plotly_chart(fig_funil, use_container_width=True, config=_PLOTLY_CFG)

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
            use_container_width=True,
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
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Servidores Ativos", len(ativos))
    col2.metric("Folha Mensal (Ativos)", _fmt_reais(ativos["salario_bruto"].sum()))
    col3.metric("Efetivos (Ativos)", len(ativos[ativos["vinculo"] == "efetivo"]))
    media_anos = ativos["anos_servico"].dropna().mean() if not ativos.empty else 0
    col4.metric("Media Anos Servico", f"{media_anos:.1f}" if media_anos else "0")

    st.markdown("<br>", unsafe_allow_html=True)

    # Graficos: donut vinculo + barra lotacao
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown(
            '<div class="section-header">Servidores ativos por vinculo</div>',
            unsafe_allow_html=True,
        )
        if not ativos.empty:
            por_vinc = ativos.groupby("vinculo").size().reset_index(name="qtd")
            fig_vinc = grafico_donut(
                por_vinc["vinculo"].tolist(),
                por_vinc["qtd"].tolist(),
                altura=300,
            )
            st.plotly_chart(fig_vinc, use_container_width=True, config=_PLOTLY_CFG)

    with col_g2:
        st.markdown(
            '<div class="section-header">Folha ativa por lotacao</div>',
            unsafe_allow_html=True,
        )
        if not ativos.empty:
            por_lot = (
                ativos.groupby("lotacao", as_index=False)["salario_bruto"]
                .sum()
                .sort_values("salario_bruto", ascending=True)
            )
            fig_lot = grafico_barra_h(
                por_lot, "lotacao", ["salario_bruto"], ["Folha (R$)"], cores=[AZUL], altura=300
            )
            st.plotly_chart(fig_lot, use_container_width=True, config=_PLOTLY_CFG)

    # Histograma salarios
    if not ativos.empty:
        st.markdown(
            '<div class="section-header">Distribuicao de Salarios (Ativos)</div>',
            unsafe_allow_html=True,
        )
        fig_hist = grafico_histograma(ativos["salario_bruto"].dropna().tolist(), altura=260)
        st.plotly_chart(fig_hist, use_container_width=True, config=_PLOTLY_CFG)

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
            use_container_width=True,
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
            st.markdown(
                '<div class="section-header">Despesa por Funcao</div>',
                unsafe_allow_html=True,
            )
            resumo = (
                despesas[["funcao_subfuncao", "dotacao_atualizada", "empenhado"]]
                .copy()
                .sort_values("dotacao_atualizada", ascending=True)
                .tail(10)
            )
            fig_desp = grafico_barra_h(
                resumo,
                "funcao_subfuncao",
                ["dotacao_atualizada", "empenhado"],
                ["Dotacao", "Empenhado"],
                cores=[AZUL, AZUL_CLARO],
                altura=360,
            )
            st.plotly_chart(fig_desp, use_container_width=True, config=_PLOTLY_CFG)

        with col2:
            pessoal_rcl = _cached_pessoal_rcl(sec, exercicio=exercicio)
            if not pessoal_rcl.empty:
                st.markdown(
                    '<div class="section-header">Pessoal sobre RCL</div>',
                    unsafe_allow_html=True,
                )
                # Cards com info
                for _, row in pessoal_rcl.iterrows():
                    pct = row["percentual_rcl"]
                    limite = row["limite_maximo"]
                    situacao = row["situacao"]
                    if situacao in ("DENTRO_LIMITE", "normal"):
                        badge = '<span class="badge badge-verde">Dentro do limite</span>'
                    elif situacao in ("ALERTA", "atencao"):
                        badge = '<span class="badge badge-ambar">Alerta</span>'
                    elif situacao == "PRUDENCIAL":
                        badge = '<span class="badge badge-ambar">Prudencial</span>'
                    else:
                        badge = '<span class="badge badge-vermelho">Acima do limite</span>'

                    st.markdown(
                        f'<div class="iso-card">'
                        f'<div class="iso-nome">{row["indicador"]} '
                        f'(Q{row["quadrimestre"]})</div>'
                        f'<div style="font-size: 24px; font-weight: 700; '
                        f'color: #F2F5F9; font-family: Space Grotesk, sans-serif;">'
                        f"{pct:.1f}%</div>"
                        f'<div class="iso-meta">Limite: {limite:.1f}% {badge}</div>'
                        f"</div>",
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
                                titulo=f'Q{row["quadrimestre"]}',
                                max_val=row["limite_maximo"] * 1.2,
                                altura=200,
                            )
                            st.plotly_chart(fig_g, use_container_width=True, config=_PLOTLY_CFG)
    else:
        st.info("Sem dados de despesa para este exercicio.")


# ---------------------------------------------------------------------------
# ENTRADA PRINCIPAL
# ---------------------------------------------------------------------------
def mostrar(consultas: Consultas, usuario: dict):
    """Renderiza o dashboard completo da secretaria."""
    st.markdown(
        '<h1 style="margin-bottom: 4px;">Dashboard</h1>'
        '<p style="color: #9AA4B2; font-size: 14px; margin-bottom: 24px;">'
        "Visao geral da Secretaria de Cultura e Turismo</p>",
        unsafe_allow_html=True,
    )

    (
        tab_orc,
        tab_evt,
        tab_pat,
        tab_vis,
        tab_ctr,
        tab_edt,
        tab_pes,
        tab_fiscal,
    ) = st.tabs(
        [
            "Orcamento",
            "Eventos",
            "Patrimonio",
            "Visitacao",
            "Contratos",
            "Editais",
            "Pessoal",
            "Dados Fiscais",
        ]
    )

    with tab_orc:
        _secao_orcamento(consultas)
    with tab_evt:
        _secao_eventos(consultas)
    with tab_pat:
        _secao_patrimonio(consultas)
    with tab_vis:
        _secao_visitacao(consultas)
    with tab_ctr:
        _secao_contratos(consultas)
    with tab_edt:
        _secao_editais(consultas)
    with tab_pes:
        _secao_pessoal(consultas)
    with tab_fiscal:
        _secao_fiscal(consultas)
