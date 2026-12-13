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
        "vergov.contratos._helpers",
        "vergov.contratos.contrato_secretaria",
        "vergov.contratos.despesa_funcao",
        "vergov.contratos.despesa_pessoal",
        "vergov.contratos.edital_fomento",
        "vergov.contratos.evento",
        "vergov.contratos.orcamento_secretaria",
        "vergov.contratos.patrimonio",
        "vergov.contratos.pessoal",
        "vergov.contratos.visitacao",
        "vergov.validador.validador",
        "vergov.leitor.leitor",
        "vergov.consultas.consultas",
        "vergov.acesso.autenticacao",
        "vergov.painel.estilo",
        "vergov.painel.paginas.alertas",
        "vergov.painel.paginas.certificacao_iso",
        "vergov.painel.paginas.dashboard",
        "vergov.painel.paginas.upload",
        "vergov.assistente.assistente",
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


from vergov.painel.paginas import alertas, certificacao_iso, dashboard, upload  # noqa: E402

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
            '<p class="login-subtitulo">' "Plataforma de dados para secretarias municipais" "</p>",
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
                except Exception as e:
                    from vergov.banco.conexao import _ler_config, _secrets_erro

                    cfg = _ler_config()
                    st.error(
                        f"Erro de conexao com o banco: {type(e).__name__}: {e}\n\n"
                        f"Host: {cfg['host']}, DB: {cfg['dbname']}, User: {cfg['user']}\n\n"
                        f"Secrets debug: {_secrets_erro}"
                    )
                    usuario = None
                if usuario:
                    st.session_state.usuario = usuario
                    st.rerun()
                elif enviado and email and senha:
                    st.error("Email ou senha incorretos.")

        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.caption("Teste: cultura@tiradentes.gov.br / teste123")


# === PAINEL DA SECRETARIA ===

# Icones para cada pagina
_ICONES_NAV = {
    "Dashboard": "📊",
    "Alertas": "🔔",
    "Certificacao ISO": "🏅",
    "Upload": "📎",
}


def _painel_secretaria():
    """Renderiza o painel apos login."""
    usuario = st.session_state.usuario
    consultas = Consultas(usuario["secretaria"])

    mun = _cached_municipio(usuario["secretaria"])
    nome_municipio = mun.iloc[0]["nome"] if not mun.empty else usuario["cod_ibge"]

    # === SIDEBAR ===
    with st.sidebar:
        logo_sidebar()

        # Info do usuario
        st.markdown(
            f'<div style="text-align: center; padding: 4px 0 0 0;">'
            f'<span style="color: #F2F5F9; font-weight: 600; font-size: 14px;">'
            f'{usuario["nome"]}</span><br>'
            f'<span style="color: #9AA4B2; font-size: 12px;">'
            f'{usuario["secretaria"].replace("_", " ").title()}</span><br>'
            f'<span style="color: #9AA4B2; font-size: 12px;">'
            f'{nome_municipio}</span>'
            f'</div>',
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

        # === ASSISTENTE IA ===
        st.markdown(
            '<div style="color: #9AA4B2; font-size: 11px; '
            "text-transform: uppercase; letter-spacing: 0.08em; "
            'margin-bottom: 8px;">🤖 Assistente IA</div>',
            unsafe_allow_html=True,
        )

        pergunta_ia = st.text_input(
            "Pergunte sobre os dados",
            placeholder="Ex: Quais eventos tiveram mais publico?",
            label_visibility="collapsed",
            key="sidebar_pergunta_ia",
        )

        if st.button("Perguntar", key="sidebar_enviar_ia", use_container_width=True):
            if not pergunta_ia.strip():
                st.warning("Digite uma pergunta.")
            else:
                from vergov.assistente.assistente import ia_disponivel

                if not ia_disponivel():
                    st.info("🔧 IA nao configurada.\n\n" "Instale com:\n`uv sync --extra ia`")
                else:
                    st.info(
                        "🚧 Em breve: resposta gerada pela IA.\n\n"
                        "O modulo do assistente esta preparado "
                        "e sera ativado na proxima fatia."
                    )

        # Ultima resposta guardada na sessao
        if "ultima_resposta_ia" in st.session_state:
            with st.expander("Ultima resposta", expanded=True):
                st.markdown(st.session_state["ultima_resposta_ia"])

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

    # === CONTEUDO ===
    if pagina == "Dashboard":
        dashboard.mostrar(consultas, usuario)
    elif pagina == "Alertas":
        alertas.mostrar(consultas, usuario)
    elif pagina == "Certificacao ISO":
        certificacao_iso.mostrar(consultas, usuario)
    elif pagina == "Upload":
        upload.mostrar(consultas, usuario)


# === MAIN ===

_iniciar_sessao()

if st.session_state.usuario:
    _painel_secretaria()
else:
    _tela_login()
