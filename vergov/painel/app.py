"""
Painel VerGov — Secretaria de Cultura e Turismo.

Tela de login com email/senha, apos autenticacao mostra o painel
da secretaria com dashboard, alertas, certificacao ISO e upload.

Leitura de dados via vergov/consultas/ (Regra 4).

Uso:
    streamlit run vergov/painel/app.py
"""

# Forca reload dos modulos para evitar cache velho do Streamlit
import importlib
import sys

import streamlit as st


def _recarregar_modulos() -> None:
    """Recarrega modulos internos em ordem de dependencia durante dev no Streamlit."""
    ordem = [
        "vergov.banco.conexao",
        "vergov.contratos._helpers",
        "vergov.contratos.atendimento_cat",
        "vergov.contratos.contrato_secretaria",
        "vergov.contratos.despesa_funcao",
        "vergov.contratos.despesa_funcao_anual",
        "vergov.contratos.despesa_pessoal",
        "vergov.contratos.edital_fomento",
        "vergov.contratos.evento",
        "vergov.contratos.ocupacao_hoteleira",
        "vergov.contratos.orcamento_secretaria",
        "vergov.contratos.patrimonio",
        "vergov.contratos.pessoal",
        "vergov.contratos.repasse_icms",
        "vergov.contratos.visitacao",
        "vergov.ingestao.ingestao",
        "vergov.leitor.leitor",
        "vergov.validador.validador",
        "vergov.processador.conciliacao",
        "vergov.banco.views",
        "vergov.processador.processador",
        "vergov.consultas.alertas_texto",
        "vergov.consultas.consultas",
        "vergov.consultas.indicadores_turismo",
        "vergov.acesso.autenticacao",
        "vergov.painel.estilo",
        "vergov.painel.componentes",
        "vergov.painel.graficos",
        "vergov.painel.boletim",
        "vergov.painel.paginas.alertas",
        "vergov.painel.paginas.certificacao_iso",
        "vergov.painel.paginas.dashboard",
        "vergov.painel.paginas.indicador",
        "vergov.painel.paginas.turismo",
        "vergov.painel.paginas.upload",
    ]
    for nome in ordem:
        if nome in sys.modules:
            importlib.reload(sys.modules[nome])


_recarregar_modulos()

import pandas as pd  # noqa: E402

from vergov.acesso.autenticacao import autenticar  # noqa: E402
from vergov.consultas.consultas import Consultas  # noqa: E402
from vergov.painel.estilo import aplicar_estilo, logo_login, logo_sidebar  # noqa: E402


@st.cache_data(ttl=300, show_spinner=False)
def _cached_municipio(secretaria: str) -> pd.DataFrame:
    return Consultas(secretaria).municipio()


from vergov.painel.paginas import (  # noqa: E402
    alertas,
    certificacao_iso,
    dashboard,
    indicador,
    turismo,
    upload,
)

# === CONFIGURACAO DA PAGINA ===

st.set_page_config(
    page_title="VerGov — Cultura e Turismo",
    page_icon="🏛️",
    layout="wide",
)

aplicar_estilo()


# === FUNCOES DE SESSAO ===


def _iniciar_sessao():
    """Inicializa variaveis de sessao se nao existem."""
    if "usuario" not in st.session_state:
        st.session_state.usuario = None


def _fazer_logout():
    """Limpa sessao do usuario."""
    st.session_state.usuario = None


# === TELA DE LOGIN ===


def _tela_login():
    """Renderiza a tela de login."""
    # Espaco vertical
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.5, 1])

    with col2:
        logo_login()

        st.markdown(
            '<p class="login-subtitulo">Plataforma de dados para secretarias municipais</p>',
            unsafe_allow_html=True,
        )

        # Card de login
        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        st.markdown(
            '<p class="login-titulo">Acesse sua conta</p>',
            unsafe_allow_html=True,
        )

        with st.form("login_form"):
            email = st.text_input(
                "Email institucional",
                placeholder="usuario@prefeitura.gov.br",
            )
            senha = st.text_input("Senha", type="password")
            st.markdown("<br>", unsafe_allow_html=True)
            enviado = st.form_submit_button("Entrar", use_container_width=True)

        if enviado:
            if not email or not senha:
                st.error("Preencha email e senha.")
            else:
                try:
                    usuario = autenticar(email, senha)
                except Exception:
                    st.error(
                        "Nao foi possivel conectar ao servidor. "
                        "Tente novamente em alguns instantes."
                    )
                    usuario = None
                if usuario:
                    st.session_state.usuario = usuario
                    st.rerun()
                elif enviado and email and senha:
                    st.error("Email ou senha incorretos.")

        st.markdown("</div>", unsafe_allow_html=True)


# === PAINEL DA SECRETARIA ===

# Icones para cada pagina
_ICONES_NAV = {
    "Turismo": "🧭",
    "Indicadores": "📈",
    "Alertas": "🔔",
    "Gestao interna": "📊",
    "Certificacao ISO": "🏅",
    "Upload": "📎",
}

_PAGINAS = {
    "Turismo": turismo,
    "Indicadores": indicador,
    "Alertas": alertas,
    "Gestao interna": dashboard,
    "Certificacao ISO": certificacao_iso,
    "Upload": upload,
}


def _painel_secretaria():
    """Renderiza o painel apos login."""
    usuario = st.session_state.usuario
    consultas = Consultas(usuario["secretaria"], usuario=usuario.get("email"))

    mun = _cached_municipio(usuario["secretaria"])
    nome_municipio = mun.iloc[0]["nome"] if not mun.empty else usuario["cod_ibge"]

    # === SIDEBAR ===
    with st.sidebar:
        logo_sidebar()

        # Info do usuario — avatar + nome + cargo + municipio
        inicial = usuario["nome"][0].upper() if usuario["nome"] else "U"
        secretaria_label = usuario["secretaria"].replace("_", " ").title()
        st.markdown(
            f'<div class="vg-sidebar-user">'
            f'<div class="vg-sidebar-avatar">{inicial}</div>'
            f'<div class="vg-sidebar-name">{usuario["nome"]}</div>'
            f'<div class="vg-sidebar-role">{secretaria_label}</div>'
            f'<div class="vg-sidebar-muni">{nome_municipio}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

        st.markdown("---")

        # Navegacao com icones
        opcoes = list(_ICONES_NAV.keys())
        opcoes_formatadas = [f"{_ICONES_NAV[op]}  {op}" for op in opcoes]

        pagina_idx = st.radio(
            "Navegacao",
            range(len(opcoes)),
            format_func=lambda i: opcoes_formatadas[i],
            label_visibility="collapsed",
        )
        pagina = opcoes[pagina_idx]

        st.markdown("---")

        if st.button("Sair", use_container_width=True):
            _fazer_logout()
            st.rerun()

        # Rodape sidebar
        st.markdown(
            '<div style="text-align: center; padding: 16px 0 0 0;">'
            '<span style="color: #9AA4B2; font-size: 11px;">'
            "VerGov · Dados organizados,<br>municipio certificado."
            "</span></div>",
            unsafe_allow_html=True,
        )

    # === HEADER BAR ===
    st.markdown(
        f'<div class="vg-header-bar">'
        f'<span class="vg-header-municipio">{nome_municipio}</span>'
        f'<span class="vg-header-sep">·</span>'
        f'<span class="vg-header-secretaria">{secretaria_label}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )

    # === CONTEUDO ===
    _PAGINAS[pagina].mostrar(consultas, usuario)


# === MAIN ===

_iniciar_sessao()

if st.session_state.usuario:
    _painel_secretaria()
else:
    _tela_login()
