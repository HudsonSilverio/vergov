"""
Pagina da Secretaria de Turismo, Cultura, Esporte e Lazer (demo, secao 9).

Sete abas: Visao geral, Dinheiro, Visitantes, Eventos, Oferta e empregos,
Prazos e ISO 37120. Tres tipos de dado, sempre rotulados (demo, secao 0):
real (fonte publica), simulado (selo "Dado simulado") e calculado (formula
visivel). Leitura so por vergov/consultas (regra 4); cache com a secretaria
na chave (regra 5), conexao nunca em cache.
"""

from __future__ import annotations

from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from vergov.consultas.consultas import Consultas
from vergov.painel.componentes import (
    alerta_5_partes,
    chart_footer,
    chart_header,
    fmt_numero,
    fmt_reais,
    kpi_card,
    selo_real,
    selo_simulado,
    status_pill,
)
from vergov.painel.graficos import (
    AMBAR,
    AZUL,
    AZUL_CLARO,
    CINZA,
    ROXO,
    VERDE,
    VERMELHO,
    _layout_base,
    config_plotly,
)

_TTL = 300
_CFG = config_plotly()
CORES_CRITERIO = {"Turismo": AZUL_CLARO, "Patrimônio Cultural": VERDE, "Esportes": AMBAR}
MESES_ABREV = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


@st.cache_data(ttl=_TTL, show_spinner=False)
def _dados(secretaria: str, funcao: str, *args):
    """Cache por secretaria + funcao + argumentos (regra 5). Conexao nunca em cache."""
    return getattr(Consultas(secretaria), funcao)(*args)


def _d(consultas: Consultas, funcao: str, *args):
    try:
        return _dados(consultas.secretaria, funcao, *args)
    except Exception as erro:  # view ainda vazia ou fonte nao carregada
        st.caption(f"Dado indisponivel ({funcao}): {str(erro)[:120]}")
        return pd.DataFrame()


def _kpi(col, rotulo: str, valor: str, sub: str = "", selo: str = "") -> None:
    """Card KPI com selo opcional ao lado do rotulo (o 1o </div> fecha o rotulo)."""
    cartao = kpi_card(rotulo, valor, sub=sub)
    if selo:
        cartao = cartao.replace("</div>", f" {selo}</div>", 1)
    col.markdown(cartao, unsafe_allow_html=True)


def _titulo(texto: str, conclusao: str = "", selo: str = "") -> None:
    st.markdown(
        chart_header(texto, conclusao).replace("</div>", f" {selo}</div>", 1)
        if selo
        else chart_header(texto, conclusao),
        unsafe_allow_html=True,
    )


def _rodape(fonte: str, periodo: str = "") -> None:
    st.markdown(chart_footer(fonte, periodo), unsafe_allow_html=True)


def _vazio(texto: str) -> None:
    st.markdown(
        f'<div class="vg-card"><div class="vg-muted">{texto}</div></div>',
        unsafe_allow_html=True,
    )


def _mes_br(valor) -> str:
    d = pd.Timestamp(valor)
    return f"{MESES_ABREV[d.month - 1]}/{d.year}"


# ---------------------------------------------------------------------------
# 1. Visao geral
# ---------------------------------------------------------------------------


def _visao_geral(c: Consultas) -> None:
    icms = _d(c, "icms_total_mensal")
    ocup = _d(c, "ocupacao_mensal")
    cat = _d(c, "atendimentos_cat")
    emp = _d(c, "comparativo_emprego")
    mun = _d(c, "municipio")
    cod = mun.iloc[0]["cod_ibge"] if not mun.empty else None

    col1, col2, col3, col4 = st.columns(4)
    if not icms.empty:
        ano = int(icms["ano"].max())
        meses = icms[icms["ano"] == ano]
        _kpi(
            col1,
            f"ICMS da area em {ano}",
            fmt_reais(meses["icms_area_rs"].sum()),
            sub=f"jan a {MESES_ABREV[int(meses['mes'].max()) - 1]} · TUR01",
            selo=selo_real("FJP"),
        )
    else:
        _kpi(col1, "ICMS da area", "—")
    if not ocup.empty:
        ultimo = ocup.iloc[-1]
        _kpi(
            col2,
            f"Ocupacao em {_mes_br(ultimo['ano_mes'])}",
            f"{ultimo['taxa_ocupacao']:.0f}%",
            sub=f"dias uteis {ultimo['taxa_ocupacao_uteis']:.0f}% · fim de semana "
            f"{(ultimo['taxa_ocupacao_fds'] or 0):.0f}%",
            selo=selo_simulado(),
        )
    else:
        _kpi(col2, "Ocupacao (ultimo mes)", "—")
    if not cat.empty:
        ultimo_mes = cat["ano_mes"].max()
        total = cat[cat["ano_mes"] == ultimo_mes]["quantidade"].sum()
        _kpi(
            col3,
            f"Atendimentos no CAT em {_mes_br(ultimo_mes)}",
            fmt_numero(total),
            sub="TUR10",
            selo=selo_simulado(),
        )
    else:
        _kpi(col3, "Atendimentos no CAT", "—")
    if not emp.empty and cod:
        local = emp[emp["cod_ibge"] == cod].copy()
        local["ano_mes"] = pd.to_datetime(local["ano_mes"])
        if not local.empty:
            fim = local["ano_mes"].max()
            janela = local[local["ano_mes"] > fim - pd.DateOffset(months=12)]
            saldo = int(janela["saldo"].sum())
            _kpi(
                col4,
                "Saldo de empregos no turismo (12 meses)",
                f"{saldo:+d}",
                sub=f"ate {_mes_br(fim)} · TUR13",
                selo=selo_real("CAGED"),
            )
        else:
            _kpi(col4, "Saldo de empregos no turismo", "—")
    else:
        _kpi(col4, "Saldo de empregos no turismo", "—")

    st.markdown("<br>", unsafe_allow_html=True)
    rep = _d(c, "repasse_icms")
    if not rep.empty:
        rep["ano_mes"] = pd.to_datetime(rep["ano_mes"])
        recente = rep[rep["ano_mes"] > rep["ano_mes"].max() - pd.DateOffset(months=24)]
        _titulo(
            "Repasse mensal de ICMS por criterio",
            "Turismo, Patrimonio Cultural e Esportes nos ultimos 24 meses",
        )
        fig = go.Figure()
        for criterio, grupo in recente.groupby("criterio"):
            fig.add_trace(
                go.Scatter(
                    x=grupo["ano_mes"],
                    y=grupo["valor_rs"],
                    name=criterio,
                    mode="lines+markers",
                    line=dict(color=CORES_CRITERIO.get(criterio, ROXO), width=2.5),
                    hovertemplate=f"{criterio}<br>%{{x|%m/%Y}}<br>R$ %{{y:,.2f}}<extra></extra>",
                )
            )
        fig.update_layout(**_layout_base(300))
        st.plotly_chart(fig, width="stretch", config=_CFG, key="vg_icms_mensal")
        _rodape("Fundacao Joao Pinheiro - Lei Robin Hood (dado real)")

    st.markdown('<div class="section-header">Alertas</div>', unsafe_allow_html=True)
    alertas = _alertas(c)
    if not alertas:
        st.info("Nenhum alerta ativo no momento.")
    for alerta in alertas[:5]:
        st.markdown(alerta_5_partes(alerta), unsafe_allow_html=True)
    if len(alertas) > 5:
        with st.expander(f"Ver todos os alertas ({len(alertas)})"):
            for alerta in alertas[5:]:
                st.markdown(alerta_5_partes(alerta), unsafe_allow_html=True)

    st.markdown(
        '<div class="vg-card" style="margin-top:12px;"><div class="vg-kpi-label">'
        'Pergunte a VerGov</div><div class="vg-muted">Em breve: perguntas em portugues '
        "com a fonte de cada numero (assistente de IA, proxima etapa).</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown("<br>", unsafe_allow_html=True)
    _botao_boletim(c)


def _alertas(c: Consultas) -> list[dict]:
    try:
        return _dados(c.secretaria, "alertas_turismo")
    except Exception:
        return []


def _botao_boletim(c: Consultas) -> None:
    from vergov.painel.boletim import gerar_boletim

    col, _ = st.columns([2, 3])
    with col:
        if st.button("Gerar boletim mensal (PDF)", key="btn_boletim", type="primary"):
            with st.spinner("Montando o boletim..."):
                st.session_state["boletim_pdf"] = gerar_boletim(c)
        if st.session_state.get("boletim_pdf"):
            st.download_button(
                "Baixar boletim",
                data=st.session_state["boletim_pdf"],
                file_name="panorama_turismo_tiradentes.pdf",
                mime="application/pdf",
            )


# ---------------------------------------------------------------------------
# 2. Dinheiro
# ---------------------------------------------------------------------------


def _dinheiro(c: Consultas) -> None:
    icms = _d(c, "icms_total_mensal")
    if icms.empty:
        _vazio("Sem dados de ICMS. Rode: uv run task demo")
        return
    anos = sorted(icms["ano"].unique(), reverse=True)
    ano = st.selectbox("Ano", anos, key="din_ano")
    rep = _d(c, "repasse_icms", None, int(ano))
    no_ano = icms[icms["ano"] == ano]
    meses = int(no_ano["mes"].max())
    area = no_ano["icms_area_rs"].sum()
    total = no_ano["icms_total_rs"].sum()
    anterior = icms[(icms["ano"] == ano - 1) & (icms["mes"] <= meses)]["icms_area_rs"].sum()

    col1, col2, col3 = st.columns(3)
    _kpi(
        col1,
        f"ICMS da area {ano} (TUR01)",
        fmt_reais(area),
        sub=f"jan a {MESES_ABREV[meses - 1]}",
        selo=selo_real("FJP"),
    )
    _kpi(
        col2,
        "Participacao no ICMS do municipio (TUR02)",
        f"{area / total * 100:.1f}%" if total else "—",
        sub=f"de {fmt_reais(total)} registrados na FJP",
        selo=selo_real("FJP"),
    )
    if anterior:
        variacao = (area - anterior) / anterior * 100
        _kpi(
            col3,
            "Variacao no mesmo periodo (TUR03)",
            f"{variacao:+.0f}%",
            sub=f"contra {fmt_reais(anterior)} em {ano - 1}",
            selo=selo_real("FJP"),
        )
    else:
        _kpi(col3, "Variacao no mesmo periodo (TUR03)", "—")

    st.markdown("<br>", unsafe_allow_html=True)
    if not rep.empty:
        _titulo("Repasse por criterio", f"Acumulado de {ano}")
        por_criterio = rep.groupby("criterio", as_index=False)["valor_rs"].sum()
        fig = go.Figure(
            go.Bar(
                x=por_criterio["valor_rs"],
                y=por_criterio["criterio"],
                orientation="h",
                marker_color=[CORES_CRITERIO.get(k, ROXO) for k in por_criterio["criterio"]],
                hovertemplate="%{y}: R$ %{x:,.2f}<extra></extra>",
            )
        )
        fig.update_layout(**_layout_base(220, showlegend=False))
        st.plotly_chart(fig, width="stretch", config=_CFG, key="din_criterio")
        _rodape("Fundacao Joao Pinheiro - Lei Robin Hood", str(ano))

    indices = _d(c, "indices_icms")
    if not indices.empty:
        _titulo(
            "Indice de cada criterio, mes a mes",
            "O indice define a fatia do municipio em cada criterio",
        )
        fig = go.Figure()
        for criterio, grupo in indices.groupby("criterio"):
            fig.add_trace(
                go.Scatter(
                    x=pd.to_datetime(grupo["ano_mes"]),
                    y=grupo["indice"],
                    name=criterio,
                    mode="lines",
                    line=dict(color=CORES_CRITERIO.get(criterio, ROXO)),
                )
            )
        fig.update_layout(**_layout_base(260))
        st.plotly_chart(fig, width="stretch", config=_CFG, key="din_indices")
        _rodape("Fundacao Joao Pinheiro - Lei Robin Hood")

    _gasto_e_retorno(c, icms)
    _comparacao_regional(c, int(ano))


def _gasto_e_retorno(c: Consultas, icms: pd.DataFrame) -> None:
    gasto = _d(c, "comparativo_gasto_area")
    mun = _d(c, "municipio")
    if gasto.empty or mun.empty:
        return
    local = gasto[gasto["cod_ibge"] == mun.iloc[0]["cod_ibge"]].sort_values("exercicio")
    if local.empty:
        return
    _titulo(
        "Gasto municipal da area (TUR05)",
        "Cultura (13), Desporto e Lazer (27) e Turismo (23.695), valor empenhado",
        selo_real("SICONFI"),
    )
    fig = go.Figure()
    for coluna, nome, cor in (
        ("cultura_empenhado", "Cultura", VERDE),
        ("desporto_lazer_empenhado", "Desporto e Lazer", AMBAR),
        ("turismo_empenhado", "Turismo", AZUL_CLARO),
    ):
        fig.add_trace(
            go.Bar(x=local["exercicio"].astype(str), y=local[coluna], name=nome, marker_color=cor)
        )
    layout = _layout_base(260)
    layout["barmode"] = "stack"
    fig.update_layout(**layout)
    st.plotly_chart(fig, width="stretch", config=_CFG, key="din_gasto")
    _rodape("SICONFI - DCA Anexo I-E (Tesouro Nacional)")

    icms_ano = icms.groupby("ano")["icms_area_rs"].sum()
    linhas = []
    for _, linha in local.iterrows():
        ano = int(linha["exercicio"])
        if ano in icms_ano.index and linha["total_empenhado"]:
            linhas.append(
                {
                    "Ano": ano,
                    "ICMS da area (TUR01)": fmt_reais(icms_ano[ano]),
                    "Gasto da area (TUR05)": fmt_reais(linha["total_empenhado"]),
                    "R$ de ICMS por R$ gasto (TUR06)": (
                        f"{icms_ano[ano] / linha['total_empenhado']:.2f}"
                    ),
                }
            )
    if linhas:
        _titulo("Repasse de ICMS por real gasto na area (TUR06)")
        st.dataframe(pd.DataFrame(linhas), width="stretch", hide_index=True)
        st.caption(
            "Comparacao, nao causa: o gasto da prefeitura nao gera o repasse sozinho. "
            "Formula: TUR01 / TUR05 (indicador calculado)."
        )


def _comparacao_regional(c: Consultas, ano: int) -> None:
    comp = _d(c, "comparativo_icms", ano)
    if comp.empty:
        return
    st.markdown(
        '<div class="section-header">Comparacao com municipios vizinhos</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Dado publico de cada municipio. A comparacao mostra numeros, sem ranking "
        "de melhor ou pior gestao."
    )
    pivot = comp.pivot_table(
        index="municipio", columns="criterio", values="total_rs", aggfunc="sum"
    ).fillna(0)
    fig = go.Figure()
    for criterio in pivot.columns:
        fig.add_trace(
            go.Bar(
                y=pivot.index,
                x=pivot[criterio],
                name=criterio,
                orientation="h",
                marker_color=CORES_CRITERIO.get(criterio, ROXO),
            )
        )
    layout = _layout_base(320)
    layout["barmode"] = "stack"
    fig.update_layout(**layout)
    _titulo(f"ICMS da area por municipio em {ano}", selo=selo_real("FJP"))
    st.plotly_chart(fig, width="stretch", config=_CFG, key="din_regional")
    _rodape("Fundacao Joao Pinheiro - Lei Robin Hood", str(ano))

    patrimonio = _d(c, "comparativo_patrimonio")
    if not patrimonio.empty:
        cods = set(comp["cod_ibge"])
        viz = patrimonio[patrimonio["cod_ibge"].isin(cods)]
        if not viz.empty:
            exercicio = int(viz["exercicio"].max())
            viz = viz[viz["exercicio"] == exercicio].sort_values("pontuacao_total")
            _titulo(
                f"Pontuacao no ICMS Patrimonio Cultural - exercicio {exercicio} (TUR04)",
                selo=selo_real("IEPHA-MG"),
            )
            fig = go.Figure(
                go.Bar(
                    x=viz["pontuacao_total"],
                    y=viz["municipio"],
                    orientation="h",
                    marker_color=VERDE,
                    text=[f"{v:.2f}".replace(".", ",") for v in viz["pontuacao_total"]],
                    textposition="outside",
                )
            )
            fig.update_layout(**_layout_base(260, showlegend=False))
            st.plotly_chart(fig, width="stretch", config=_CFG, key="din_iepha")
            _rodape("IEPHA-MG - pontuacao definitiva", f"exercicio {exercicio}")


# ---------------------------------------------------------------------------
# 3. Visitantes
# ---------------------------------------------------------------------------


def _visitantes(c: Consultas) -> None:
    ocup = _d(c, "ocupacao_mensal")
    if ocup.empty:
        _vazio("Sem Boletim de Ocupacao Hoteleira. Envie o BOH na pagina Upload.")
    else:
        ocup["ano_mes"] = pd.to_datetime(ocup["ano_mes"])
        _titulo(
            "Ocupacao das pousadas: dias uteis x fim de semana (TUR07)",
            "Tiradentes e destino de fim de semana",
            selo_simulado(),
        )
        fig = go.Figure()
        for coluna, nome, cor in (
            ("taxa_ocupacao_fds", "Fim de semana", AZUL_CLARO),
            ("taxa_ocupacao_uteis", "Dias uteis", CINZA),
            ("taxa_ocupacao", "Mes inteiro", AMBAR),
        ):
            fig.add_trace(
                go.Scatter(
                    x=ocup["ano_mes"],
                    y=ocup[coluna],
                    name=nome,
                    mode="lines+markers",
                    line=dict(color=cor),
                )
            )
        layout = _layout_base(300)
        layout["yaxis"]["ticksuffix"] = "%"
        fig.update_layout(**layout)
        st.plotly_chart(fig, width="stretch", config=_CFG, key="vis_ocup")
        _rodape("Boletim de Ocupacao Hoteleira - kit simulado (SIM_)")

        ultimo = ocup.iloc[-1]
        col1, col2, col3 = st.columns(3)
        _kpi(
            col1,
            "Diaria media (TUR08)",
            fmt_reais(ultimo["diaria_media"]),
            sub=_mes_br(ultimo["ano_mes"]),
            selo=selo_simulado(),
        )
        _kpi(
            col2,
            "Receita por UH disponivel (TUR08)",
            fmt_reais(ultimo["revpar"]),
            sub="RevPAR",
            selo=selo_simulado(),
        )
        estimados = ultimo["hospedes_estimados"]
        _kpi(
            col3,
            "Hospedes estimados no municipio (TUR09)",
            fmt_numero(estimados) if pd.notna(estimados) else "—",
            sub=_mes_br(ultimo["ano_mes"]),
            selo=selo_simulado(),
        )
        uhs = ultimo["uhs_cadastur"]
        uhs_texto = fmt_numero(uhs) if pd.notna(uhs) else "sem dado"
        with st.expander("Como o TUR09 e calculado (formula e premissas)"):
            st.markdown(
                f"**Formula:** {ultimo['formula_hospedes_estimados']}.\n\n"
                f"- Hospedes da amostra no mes: {fmt_numero(ultimo['hospedes_amostra'])}\n"
                f"- UHs das {int(ultimo['pousadas_amostra'])} pousadas da amostra: "
                f"{fmt_numero(ultimo['uhs_amostra'])}\n"
                f"- UHs de meios de hospedagem no Cadastur: "
                f"{uhs_texto}\n\n"
                "**Premissa:** as pousadas fora da amostra recebem hospedes na mesma "
                "proporcao das que enviaram o BOH. E estimativa, nao contagem."
            )

    cat = _d(c, "atendimentos_cat")
    if not cat.empty:
        cat["ano_mes"] = pd.to_datetime(cat["ano_mes"])
        _titulo("Atendimentos no CAT por tipo de publico (TUR10)", selo=selo_simulado())
        por_tipo = cat.groupby(["ano_mes", "tipo_publico"], as_index=False)["quantidade"].sum()
        fig = go.Figure()
        cores = {"morador": CINZA, "turista_nacional": AZUL_CLARO, "turista_internacional": VERDE}
        for tipo, grupo in por_tipo.groupby("tipo_publico"):
            fig.add_trace(
                go.Bar(
                    x=grupo["ano_mes"],
                    y=grupo["quantidade"],
                    name=tipo.replace("_", " "),
                    marker_color=cores.get(tipo, ROXO),
                )
            )
        layout = _layout_base(280)
        layout["barmode"] = "stack"
        fig.update_layout(**layout)
        st.plotly_chart(fig, width="stretch", config=_CFG, key="vis_cat")
        _rodape("Registro do CAT - kit simulado (SIM_)")

        origem = (
            cat[cat["ano_mes"] > cat["ano_mes"].max() - pd.DateOffset(months=12)]
            .groupby("uf_pais_origem", as_index=False)["quantidade"]
            .sum()
            .sort_values("quantidade", ascending=False)
            .head(8)
        )
        _titulo("De onde vem quem passa no CAT (ultimos 12 meses)", selo=selo_simulado())
        st.dataframe(
            origem.rename(columns={"uf_pais_origem": "UF ou pais", "quantidade": "Atendimentos"}),
            width="stretch",
            hide_index=True,
        )

    vis = _d(c, "visitacao")
    if not vis.empty:
        vis["ano_mes"] = pd.to_datetime(vis["ano_mes"])
        recente = vis[vis["ano_mes"] > vis["ano_mes"].max() - pd.DateOffset(months=12)]
        por_atrativo = (
            recente.groupby("nome", as_index=False)["visitantes"].sum().sort_values("visitantes")
        )
        _titulo("Visitacao aos atrativos nos ultimos 12 meses (TUR11)", selo=selo_simulado())
        fig = go.Figure(
            go.Bar(
                x=por_atrativo["visitantes"],
                y=por_atrativo["nome"],
                orientation="h",
                marker_color=AZUL,
            )
        )
        fig.update_layout(**_layout_base(300, showlegend=False))
        st.plotly_chart(fig, width="stretch", config=_CFG, key="vis_atrativos")
        _rodape("Planilha de visitacao - kit simulado (SIM_)")


# ---------------------------------------------------------------------------
# 4. Eventos
# ---------------------------------------------------------------------------


def _eventos(c: Consultas) -> None:
    evt = _d(c, "eventos")
    if evt.empty:
        _vazio("Sem calendario de eventos. Envie a planilha na pagina Upload.")
        return
    evt = evt.dropna(subset=["data_inicio"]).sort_values("data_inicio", ascending=False)
    _titulo(
        "Calendario de eventos",
        "Nomes de eventos publicos; numeros do kit simulado",
        selo_simulado(),
    )
    tabela = evt[
        [
            "nome",
            "data_inicio",
            "data_fim",
            "publico_real",
            "despesa_realizada",
            "patrocinio_captado",
            "origem_recurso",
            "custo_por_participante",
        ]
    ].copy()
    tabela.columns = [
        "Evento",
        "Inicio",
        "Fim",
        "Publico",
        "Custo prefeitura (R$)",
        "Patrocinio (R$)",
        "Origem do recurso",
        "R$ por participante (TUR12)",
    ]
    st.dataframe(tabela, width="stretch", hide_index=True)

    nomes = evt["nome"].tolist()
    escolhido = st.selectbox("Antes, durante e depois do evento", nomes, key="evt_sel")
    linha = evt[evt["nome"] == escolhido].iloc[0]
    inicio, fim = pd.Timestamp(linha["data_inicio"]).date(), pd.Timestamp(linha["data_fim"]).date()
    janela = _d(c, "atendimentos_cat_diarios", inicio - timedelta(days=7), fim + timedelta(days=7))
    if not janela.empty:
        janela["data"] = pd.to_datetime(janela["data"])

        def fase(d):
            if d.date() < inicio:
                return "Antes (7 dias)"
            return "Durante" if d.date() <= fim else "Depois (7 dias)"

        janela["fase"] = janela["data"].apply(fase)
        media = janela.groupby("fase", as_index=False)["quantidade"].mean()
        col1, col2, col3 = st.columns(3)
        for col, fase_nome in zip(
            (col1, col2, col3), ("Antes (7 dias)", "Durante", "Depois (7 dias)"), strict=True
        ):
            valor = media[media["fase"] == fase_nome]["quantidade"]
            _kpi(
                col,
                f"Atendimentos/dia no CAT - {fase_nome}",
                f"{valor.iloc[0]:.0f}" if not valor.empty else "—",
                selo=selo_simulado(),
            )
    ocup = _d(c, "ocupacao_mensal")
    if not ocup.empty:
        ocup["ano_mes"] = pd.to_datetime(ocup["ano_mes"])
        mes_evt = ocup[ocup["ano_mes"] == pd.Timestamp(inicio.replace(day=1))]
        if not mes_evt.empty:
            m = mes_evt.iloc[0]
            media = m["media_mesmo_mes_anos_anteriores"]
            st.caption(
                f"Ocupacao das pousadas no mes do evento: {m['taxa_ocupacao']:.0f}%"
                + (f" (mesmo mes nos anos anteriores: {media:.0f}%)" if pd.notna(media) else "")
                + " - dado simulado."
            )

    col1, col2 = st.columns(2)
    with col1:
        _titulo("Custo por participante (TUR12)", selo=selo_simulado())
        dados = evt.dropna(subset=["custo_por_participante"]).sort_values("custo_por_participante")
        mediana = dados["custo_por_participante"].median()
        cores = [VERMELHO if v > 2 * mediana else AZUL for v in dados["custo_por_participante"]]
        fig = go.Figure(
            go.Bar(
                x=dados["custo_por_participante"],
                y=dados["nome"],
                orientation="h",
                marker_color=cores,
            )
        )
        fig.update_layout(**_layout_base(320, showlegend=False))
        st.plotly_chart(fig, width="stretch", config=_CFG, key="evt_custo")
        st.caption(
            f"Em vermelho: acima de 2 vezes a mediana (R$ {mediana:,.2f}).".replace(",", ".")
        )
    with col2:
        _titulo("Origem do recurso", selo=selo_simulado())
        origem = evt.groupby("origem_recurso", as_index=False)["despesa_realizada"].sum()
        fig = go.Figure(
            go.Pie(
                labels=origem["origem_recurso"],
                values=origem["despesa_realizada"],
                hole=0.55,
                marker=dict(colors=[AZUL, VERDE, AMBAR, ROXO]),
            )
        )
        fig.update_layout(**_layout_base(320))
        st.plotly_chart(fig, width="stretch", config=_CFG, key="evt_origem")


# ---------------------------------------------------------------------------
# 5. Oferta e empregos
# ---------------------------------------------------------------------------


def _oferta_empregos(c: Consultas) -> None:
    oferta = _d(c, "comparativo_oferta")
    mun = _d(c, "municipio")
    cod = mun.iloc[0]["cod_ibge"] if not mun.empty else None
    if oferta.empty:
        _vazio("Sem dados do Cadastur. Rode: uv run task demo")
    else:
        local = oferta[oferta["cod_ibge"] == cod]
        ref = pd.to_datetime(local["data_referencia"]).max() if not local.empty else None
        if ref is not None:
            local = local[pd.to_datetime(local["data_referencia"]) == ref].sort_values("quantidade")
            _titulo(
                f"Oferta cadastrada no Cadastur (TUR14) - {_mes_br(ref)}",
                f"{int(local['quantidade'].sum())} prestadores cadastrados em todas as atividades",
                selo_real("Cadastur/MTur"),
            )
            fig = go.Figure(
                go.Bar(
                    x=local["quantidade"],
                    y=local["atividade"],
                    orientation="h",
                    marker_color=AZUL_CLARO,
                )
            )
            fig.update_layout(**_layout_base(340, showlegend=False))
            st.plotly_chart(fig, width="stretch", config=_CFG, key="of_cadastur")
            hosp = local[local["atividade"].str.contains("Hospedagem", case=False)]
            if not hosp.empty:
                h = hosp.iloc[0]
                st.caption(
                    f"Meios de hospedagem: {int(h['quantidade'])} cadastrados, "
                    f"{fmt_numero(h['unidades_habitacionais'])} UHs e "
                    f"{fmt_numero(h['leitos'])} leitos."
                )
            _rodape("Cadastur - Ministerio do Turismo (so pessoa juridica; so contagens)")

        comp = (
            oferta[pd.to_datetime(oferta["data_referencia"]) == ref] if ref is not None else oferta
        )
        resumo = (
            comp.groupby("municipio", as_index=False)["quantidade"]
            .sum()
            .sort_values("quantidade", ascending=False)
        )
        st.dataframe(
            resumo.rename(
                columns={"municipio": "Municipio", "quantidade": "Prestadores cadastrados"}
            ),
            width="stretch",
            hide_index=True,
        )

    emp = _d(c, "comparativo_emprego")
    if emp.empty:
        _vazio("Sem dados do Novo CAGED. Rode: uv run task demo")
        return
    emp["ano_mes"] = pd.to_datetime(emp["ano_mes"])
    local = emp[emp["cod_ibge"] == cod]
    if local.empty:
        return
    fim = local["ano_mes"].max()
    janela = local[local["ano_mes"] > fim - pd.DateOffset(months=12)]
    por_grupo = janela.groupby("grupo", as_index=False)[
        ["admissoes", "desligamentos", "saldo"]
    ].sum()
    _titulo(
        f"Empregos formais no turismo - 12 meses ate {_mes_br(fim)} (TUR13)",
        f"Saldo de {int(por_grupo['saldo'].sum()):+d} vagas com carteira",
        selo_real("Novo CAGED"),
    )
    fig = go.Figure(
        go.Bar(
            x=por_grupo["grupo"],
            y=por_grupo["saldo"],
            marker_color=[VERDE if s >= 0 else VERMELHO for s in por_grupo["saldo"]],
        )
    )
    fig.update_layout(**_layout_base(280, showlegend=False))
    st.plotly_chart(fig, width="stretch", config=_CFG, key="of_caged")
    _rodape("Novo CAGED - MTE (atividades caracteristicas do turismo, CNAE)")
    mensal = local.groupby("ano_mes", as_index=False)["saldo"].sum()
    fig = go.Figure(go.Bar(x=mensal["ano_mes"], y=mensal["saldo"], marker_color=AZUL))
    fig.update_layout(**_layout_base(220, showlegend=False))
    st.plotly_chart(fig, width="stretch", config=_CFG, key="of_caged_mensal")


# ---------------------------------------------------------------------------
# 6. Prazos
# ---------------------------------------------------------------------------


def _prazos(c: Consultas) -> None:
    prazos = _d(c, "prazos_conformidade")
    if prazos.empty:
        _vazio("Sem prazos cadastrados. Rode: uv run task demo")
        return
    st.caption(
        "Cada data tem a sua fonte. Data nao conferida aparece como 'a confirmar': "
        "a VerGov nao inventa prazo."
    )
    for _, p in prazos.iterrows():
        dias = p["dias_restantes"]
        if p["situacao_fonte"] == "a_confirmar" or pd.isna(p["data_limite"]):
            pill = status_pill("info", "data a confirmar")
            quando = "Data ainda nao publicada"
        elif dias < 0:
            pill = status_pill("info", "encerrado")
            quando = f"Encerrou em {pd.Timestamp(p['data_limite']):%d/%m/%Y}"
        else:
            kind = "bad" if dias <= 7 else "warn" if dias <= 30 else "ok"
            pill = status_pill(kind, f"faltam {int(dias)} dias")
            quando = f"Data limite: {pd.Timestamp(p['data_limite']):%d/%m/%Y}"
        selo = selo_simulado() if p["simulado"] else selo_real()
        fonte = str(p["fonte"])
        fonte_html = (
            f'<a href="{fonte}" target="_blank" style="color:#4C9BF5;">{fonte[:70]}</a>'
            if fonte.startswith("http")
            else fonte
        )
        st.markdown(
            f'<div class="vg-card" style="margin-bottom:8px;">'
            f'<div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">'
            f'<div><div class="vg-kpi-label">{p["programa"]} {selo}</div>'
            f'<div style="color:#F2F5F9;font-size:14px;margin-top:4px;">{p["etapa"]}</div></div>'
            f"<div>{pill}</div></div>"
            f'<div class="vg-muted" style="margin-top:8px;">{quando} · Responsavel: '
            f"{p['responsavel'] or '-'} · Fonte: {fonte_html}</div></div>",
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# 7. ISO 37120
# ---------------------------------------------------------------------------


def _iso(c: Consultas) -> None:
    st.markdown(
        '<div class="vg-card"><div class="vg-kpi-label">ISO 37120 '
        f"{status_pill('iso', 'definicao a confirmar')}</div>"
        '<div class="vg-muted" style="margin-top:6px;">Secoes 14 (Recreacao) e 17 (Esporte e '
        "cultura) ficam no campo desta secretaria. Os indicadores entram como "
        '"definicao a confirmar" ate a conferencia na norma: nenhuma formula e inventada '
        "(demo, secao 7).</div></div>",
        unsafe_allow_html=True,
    )
    iso = _d(c, "indicadores_iso")
    if iso.empty:
        return
    secoes = iso[iso["numero_iso"].astype(str).str.match(r"^(14|17)\.")]
    tabela = secoes if not secoes.empty else iso
    st.dataframe(
        tabela[["numero_iso", "nome", "tipo", "fontes"]].rename(
            columns={
                "numero_iso": "Numero ISO",
                "nome": "Indicador",
                "tipo": "Tipo",
                "fontes": "Fontes",
            }
        ),
        width="stretch",
        hide_index=True,
    )


# ---------------------------------------------------------------------------


def mostrar(consultas: Consultas, usuario: dict) -> None:
    st.markdown(
        '<h1 style="margin-bottom: 4px;">Turismo, Cultura, Esporte e Lazer</h1>'
        '<p style="color: #9AA4B2; font-size: 14px; margin-bottom: 18px;">'
        "O que o Estado e a Uniao ja publicam sobre o municipio, junto com a rotina da "
        f"secretaria. {selo_real()} fonte publica {selo_simulado()} kit de demonstracao</p>",
        unsafe_allow_html=True,
    )
    abas = st.tabs(
        [
            "Visao geral",
            "Dinheiro",
            "Visitantes",
            "Eventos",
            "Oferta e empregos",
            "Prazos",
            "ISO 37120",
        ]
    )
    funcoes = [_visao_geral, _dinheiro, _visitantes, _eventos, _oferta_empregos, _prazos, _iso]
    for aba, funcao in zip(abas, funcoes, strict=True):
        with aba:
            funcao(consultas)
