"""
Painel VerGov — Raio-X Fiscal do Municipio.

Le dados da camada Gold (pronta) e mostra:
- Resumo fiscal (pessoal/RCL, execucao)
- Despesa por funcao (grafico de barras)
- Indicadores legais com semaforo
- Alertas automaticos

Padrao: lvgalvao/data-engineering-roadmap (dashboard com Streamlit)

Uso:
    streamlit run vergov/painel/app.py
"""

import os

import pandas as pd
import psycopg2
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def _conectar():
    """Cria conexao com o Postgres."""
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )


@st.cache_data(ttl=300)
def consultar(sql: str) -> pd.DataFrame:
    """Executa SQL e retorna DataFrame."""
    conn = _conectar()
    try:
        return pd.read_sql(sql, conn)
    finally:
        conn.close()


# === CONFIGURACAO DA PAGINA ===

st.set_page_config(
    page_title="VerGov — Raio-X Fiscal",
    page_icon="🏛️",
    layout="wide",
)

st.title("VerGov — Raio-X Fiscal")
st.caption("Regiao Campo das Vertentes (MG) | Dados reais do SICONFI / Tesouro Nacional")

# === SIDEBAR: FILTROS ===

st.sidebar.header("Filtros")

municipios = consultar("SELECT cod_ibge, nome FROM pronta.dim_municipio ORDER BY nome;")
municipio_sel = st.sidebar.selectbox(
    "Municipio",
    municipios["nome"].tolist(),
    index=municipios["nome"].tolist().index("Sao Joao del-Rei")
    if "Sao Joao del-Rei" in municipios["nome"].tolist()
    else 0,
)
cod_ibge = municipios[municipios["nome"] == municipio_sel]["cod_ibge"].values[0]

exercicios = consultar(
    f"SELECT DISTINCT exercicio FROM pronta.fato_despesa_funcao "
    f"WHERE cod_ibge = '{cod_ibge}' ORDER BY exercicio DESC;"
)

if exercicios.empty:
    st.sidebar.warning("Sem dados fiscais para este municipio.")
    st.info(
        f"O municipio **{municipio_sel}** ainda nao tem dados no sistema. "
        f"Por enquanto, apenas Sao Joao del-Rei tem dados coletados do SICONFI. "
        f"Selecione Sao Joao del-Rei na sidebar para ver o Raio-X."
    )
    st.stop()

exercicio_sel = st.sidebar.selectbox("Exercicio", exercicios["exercicio"].tolist())

bimestres = consultar(
    f"SELECT DISTINCT bimestre FROM pronta.fato_despesa_funcao "
    f"WHERE cod_ibge = '{cod_ibge}' AND exercicio = {exercicio_sel} ORDER BY bimestre DESC;"
)
bimestre_sel = st.sidebar.selectbox("Bimestre", bimestres["bimestre"].tolist())


# === SECAO 1: INDICADOR PESSOAL/RCL ===

st.header("Indicador Legal: Pessoal / RCL")

pessoal = consultar(
    f"SELECT * FROM pronta.indicador_pessoal_rcl "
    f"WHERE cod_ibge = '{cod_ibge}' AND exercicio = {exercicio_sel} "
    f"ORDER BY quadrimestre;"
)

if not pessoal.empty:
    ultimo = pessoal.iloc[-1]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Despesa Pessoal (12m)",
        f"R$ {ultimo['despesa_pessoal_12m']:,.0f}".replace(",", "."),
    )
    col2.metric("% da RCL", f"{ultimo['percentual_rcl']}%")
    col3.metric("Limite Maximo", f"{ultimo['limite_maximo']}%")

    situacao = ultimo["situacao"]
    cor = {
        "DENTRO_LIMITE": "🟢",
        "ALERTA": "🟡",
        "PRUDENCIAL": "🟠",
        "ACIMA_LIMITE": "🔴",
    }
    col4.metric("Situacao", f"{cor.get(situacao, '')} {situacao}")

    # Grafico evolucao por quadrimestre
    if len(pessoal) > 1:
        st.subheader("Evolucao Pessoal/RCL por Quadrimestre")
        chart_data = pessoal[["quadrimestre", "percentual_rcl", "limite_maximo"]].copy()
        chart_data = chart_data.rename(columns={
            "percentual_rcl": "% Pessoal/RCL",
            "limite_maximo": "Limite 54%",
        })
        chart_data = chart_data.set_index("quadrimestre")
        st.line_chart(chart_data)
else:
    st.info("Sem dados de pessoal/RCL para este municipio e exercicio.")


# === SECAO 2: DESPESA POR FUNCAO ===

st.header("Despesa por Funcao")

despesas = consultar(
    f"SELECT funcao_subfuncao, dotacao_atualizada, empenhado, liquidado, pct_execucao "
    f"FROM pronta.fato_despesa_funcao "
    f"WHERE cod_ibge = '{cod_ibge}' AND exercicio = {exercicio_sel} "
    f"AND bimestre = {bimestre_sel} AND dotacao_atualizada > 0 "
    f"ORDER BY dotacao_atualizada DESC;"
)

if not despesas.empty:
    # Metricas resumo
    col1, col2, col3 = st.columns(3)
    col1.metric(
        "Dotacao Total",
        f"R$ {despesas['dotacao_atualizada'].sum():,.0f}".replace(",", "."),
    )
    col2.metric(
        "Total Empenhado",
        f"R$ {despesas['empenhado'].sum():,.0f}".replace(",", "."),
    )
    pct_geral = (
        despesas["empenhado"].sum() / despesas["dotacao_atualizada"].sum() * 100
        if despesas["dotacao_atualizada"].sum() > 0
        else 0
    )
    col3.metric("Execucao Geral", f"{pct_geral:.1f}%")

    # Top 10 funcoes por dotacao
    st.subheader(f"Top 10 Funcoes — Bimestre {bimestre_sel}")
    top10 = despesas.head(10).copy()
    top10["funcao_subfuncao"] = top10["funcao_subfuncao"].str[:30]

    chart = top10[["funcao_subfuncao", "dotacao_atualizada", "empenhado"]].copy()
    chart = chart.rename(columns={
        "funcao_subfuncao": "Funcao",
        "dotacao_atualizada": "Dotacao",
        "empenhado": "Empenhado",
    })
    chart = chart.set_index("Funcao")
    st.bar_chart(chart)

    # Tabela completa
    with st.expander("Ver tabela completa"):
        st.dataframe(
            despesas.rename(columns={
                "funcao_subfuncao": "Funcao/Subfuncao",
                "dotacao_atualizada": "Dotacao Atualizada",
                "empenhado": "Empenhado",
                "liquidado": "Liquidado",
                "pct_execucao": "% Execucao",
            }),
            use_container_width=True,
            hide_index=True,
        )
else:
    st.info("Sem dados de despesa para este filtro.")


# === SECAO 3: EXECUCAO POR FUNCAO (SEMAFORO) ===

st.header("Situacao da Execucao Orcamentaria")

execucao = consultar(
    f"SELECT funcao_subfuncao, pct_execucao, situacao_execucao, "
    f"dotacao_atualizada, empenhado "
    f"FROM pronta.indicador_execucao_funcao "
    f"WHERE cod_ibge = '{cod_ibge}' AND exercicio = {exercicio_sel} "
    f"AND bimestre = {bimestre_sel} AND dotacao_atualizada > 1000000 "
    f"ORDER BY pct_execucao ASC;"
)

if not execucao.empty:
    semaforo = {
        "ACIMA_DOTACAO": "🔴 Acima da dotacao",
        "BOA_EXECUCAO": "🟢 Boa execucao",
        "EXECUCAO_MEDIA": "🟡 Execucao media",
        "BAIXA_EXECUCAO": "🟠 Baixa execucao",
        "SEM_EXECUCAO": "⚫ Sem execucao",
    }
    execucao["Situacao"] = execucao["situacao_execucao"].map(semaforo)

    st.dataframe(
        execucao[["funcao_subfuncao", "pct_execucao", "Situacao",
                   "dotacao_atualizada", "empenhado"]].rename(columns={
            "funcao_subfuncao": "Funcao",
            "pct_execucao": "% Execucao",
            "dotacao_atualizada": "Dotacao",
            "empenhado": "Empenhado",
        }),
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("Sem dados de execucao para este filtro.")


# === SECAO 4: ALERTAS ===

st.header("Alertas Fiscais")

alertas = consultar(
    f"SELECT gravidade, indicador, mensagem, periodo, tipo_periodo "
    f"FROM pronta.alertas_fiscais "
    f"WHERE cod_ibge = '{cod_ibge}' AND exercicio = {exercicio_sel} "
    f"ORDER BY gravidade, periodo;"
)

if not alertas.empty:
    icone = {"critico": "🔴", "alto": "🟠", "medio": "🟡"}

    for _, alerta in alertas.iterrows():
        grav = alerta["gravidade"]
        st.markdown(
            f"{icone.get(grav, '⚪')} **[{grav.upper()}]** "
            f"{alerta['mensagem']} "
            f"*({alerta['tipo_periodo']} {alerta['periodo']})*"
        )

    st.caption(f"Total: {len(alertas)} alerta(s)")
else:
    st.success("Nenhum alerta fiscal para este periodo.")


# === RODAPE ===

st.divider()
st.caption(
    "VerGov v0.1 | Dados publicos do SICONFI (Tesouro Nacional) | "
    "Pipeline: Coletor → Leitor → Validador → dbt → Painel"
)
