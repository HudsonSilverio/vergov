"""
Estilo visual do painel VerGov.

Injeta CSS customizado com as cores oficiais da marca:
- Fundo: #07090C / #0A0D12 / #0E1218
- Azul VerGov: #0B74E5 (botoes) / #4C9BF5 (destaques)
- Azul-noite: #0B1E3B (fundo logo)
- Ambar: #F59E0B (certificacao ISO)
- Texto: #F2F5F9 / #C3CBD6 / #9AA4B2

Referencia: branding/site-e-marca.md (v1.6)
"""

import base64
from pathlib import Path

import streamlit as st

_LOGO_PATH = (
    Path(__file__).resolve().parent.parent.parent / "branding" / "VerGov-logo-mono-branco.svg"
)

_CSS = """
<style>
/* === FONTES === */
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=Inter:wght@300;400;500;600&display=swap');

/* === RESET & BASE === */
.stApp {
    background-color: #07090C !important;
    font-family: 'Inter', sans-serif !important;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {
    font-family: 'Space Grotesk', sans-serif !important;
    color: #F2F5F9 !important;
    letter-spacing: -0.02em !important;
}
.stApp h1 { font-size: 28px !important; font-weight: 700 !important; }
.stApp h2 { font-size: 22px !important; font-weight: 600 !important; }
.stApp h3 { font-size: 18px !important; font-weight: 600 !important; }
.stApp p, .stApp span, .stApp label, .stApp li, .stApp td, .stApp th {
    font-family: 'Inter', sans-serif !important;
    color: #C3CBD6 !important;
}

/* === SIDEBAR === */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0B1E3B 0%, #0A0D12 100%) !important;
    border-right: 1px solid #1A212B !important;
    padding-top: 0 !important;
}
section[data-testid="stSidebar"] > div:first-child {
    padding-top: 0 !important;
}
section[data-testid="stSidebar"] .stMarkdown h1,
section[data-testid="stSidebar"] .stMarkdown h2,
section[data-testid="stSidebar"] .stMarkdown h3 {
    font-family: 'Space Grotesk', sans-serif !important;
    color: #F2F5F9 !important;
}
section[data-testid="stSidebar"] .stMarkdown p,
section[data-testid="stSidebar"] .stMarkdown span {
    color: #C3CBD6 !important;
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.08) !important;
    margin: 12px 0 !important;
}

/* === NAVEGACAO SIDEBAR (radio) === */
div[data-testid="stRadio"] > div {
    gap: 2px !important;
}
div[data-testid="stRadio"] > div > label {
    background-color: transparent !important;
    border-radius: 8px !important;
    padding: 10px 16px !important;
    transition: all 0.15s ease !important;
    cursor: pointer !important;
    border: 1px solid transparent !important;
}
div[data-testid="stRadio"] > div > label:hover {
    background-color: rgba(76, 155, 245, 0.08) !important;
}
div[data-testid="stRadio"] > div > label[data-checked="true"],
div[data-testid="stRadio"] > div > label:has(input:checked) {
    background-color: rgba(11, 116, 229, 0.15) !important;
    border: 1px solid rgba(11, 116, 229, 0.3) !important;
}
div[data-testid="stRadio"] label span {
    color: #C3CBD6 !important;
    font-weight: 500 !important;
    font-size: 14px !important;
}
div[data-testid="stRadio"] label p {
    color: #C3CBD6 !important;
    font-weight: 500 !important;
    font-size: 14px !important;
}

/* === METRICAS (KPI cards) === */
div[data-testid="stMetric"] {
    background: linear-gradient(135deg, #0E1218 0%, #111820 100%) !important;
    border: 1px solid #1A212B !important;
    border-radius: 12px !important;
    padding: 20px 16px !important;
    transition: border-color 0.2s ease !important;
}
div[data-testid="stMetric"]:hover {
    border-color: #4C9BF5 !important;
}
div[data-testid="stMetric"] label {
    color: #9AA4B2 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 12px !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
}
div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
    color: #F2F5F9 !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 24px !important;
    font-weight: 700 !important;
}

/* === BOTOES === */
.stButton > button {
    background: linear-gradient(135deg, #0B74E5 0%, #1A8CF5 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    padding: 10px 24px !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 2px 8px rgba(11, 116, 229, 0.25) !important;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #4C9BF5 0%, #6BAFF7 100%) !important;
    box-shadow: 0 4px 16px rgba(11, 116, 229, 0.35) !important;
    transform: translateY(-1px) !important;
}
/* Botao "Sair" na sidebar - menor e discreto */
section[data-testid="stSidebar"] .stButton > button {
    background: transparent !important;
    border: 1px solid #1A212B !important;
    box-shadow: none !important;
    color: #9AA4B2 !important;
    font-size: 13px !important;
    padding: 8px 16px !important;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    border-color: #EF4444 !important;
    color: #EF4444 !important;
    background: rgba(239, 68, 68, 0.08) !important;
    transform: none !important;
}

/* === TABS === */
div[data-baseweb="tab-list"] {
    background-color: #0A0D12 !important;
    border-radius: 10px !important;
    padding: 4px !important;
    gap: 4px !important;
    border: 1px solid #1A212B !important;
}
button[data-baseweb="tab"] {
    color: #9AA4B2 !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 500 !important;
    font-size: 13px !important;
    border-radius: 8px !important;
    padding: 8px 16px !important;
    border: none !important;
    transition: all 0.15s ease !important;
}
button[data-baseweb="tab"]:hover {
    color: #F2F5F9 !important;
    background-color: rgba(76, 155, 245, 0.08) !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #F2F5F9 !important;
    background-color: #0B74E5 !important;
    border-bottom: none !important;
}
/* Esconde a linha embaixo das tabs */
div[data-baseweb="tab-highlight"] {
    display: none !important;
}
div[data-baseweb="tab-border"] {
    display: none !important;
}

/* === TABELAS / DATAFRAMES === */
div[data-testid="stDataFrame"] {
    border: 1px solid #1A212B !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}

/* === EXPANDER === */
details {
    background-color: #0E1218 !important;
    border: 1px solid #1A212B !important;
    border-radius: 10px !important;
}
details summary {
    color: #C3CBD6 !important;
    font-weight: 500 !important;
}
details summary:hover {
    color: #4C9BF5 !important;
}

/* === SEPARADORES === */
hr {
    border-color: #1A212B !important;
    margin: 20px 0 !important;
}

/* === SELECTBOX / INPUT === */
div[data-baseweb="select"] > div {
    background-color: #0E1218 !important;
    border-color: #1A212B !important;
    border-radius: 8px !important;
}
div[data-baseweb="select"] > div:hover {
    border-color: #4C9BF5 !important;
}
.stTextInput input {
    background-color: #0E1218 !important;
    border: 1px solid #1A212B !important;
    border-radius: 8px !important;
    color: #F2F5F9 !important;
    font-family: 'Inter', sans-serif !important;
    padding: 10px 14px !important;
}
.stTextInput input:focus {
    border-color: #0B74E5 !important;
    box-shadow: 0 0 0 2px rgba(11, 116, 229, 0.2) !important;
}

/* === ALERTAS CUSTOMIZADOS === */
.alerta-critico {
    background: linear-gradient(135deg, rgba(239, 68, 68, 0.08) 0%, rgba(239, 68, 68, 0.03) 100%);
    border-left: 4px solid #EF4444;
    padding: 14px 18px;
    border-radius: 8px;
    margin-bottom: 10px;
    color: #F2F5F9;
}
.alerta-alto {
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.08) 0%, rgba(245, 158, 11, 0.03) 100%);
    border-left: 4px solid #F59E0B;
    padding: 14px 18px;
    border-radius: 8px;
    margin-bottom: 10px;
    color: #F2F5F9;
}
.alerta-medio {
    background: linear-gradient(135deg, rgba(76, 155, 245, 0.08) 0%, rgba(76, 155, 245, 0.03) 100%);
    border-left: 4px solid #4C9BF5;
    padding: 14px 18px;
    border-radius: 8px;
    margin-bottom: 10px;
    color: #F2F5F9;
}

/* === ISO CARDS === */
.iso-card {
    background: linear-gradient(135deg, #0E1218 0%, #111820 100%);
    border: 1px solid #1A212B;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 12px;
    transition: border-color 0.2s ease;
}
.iso-card:hover {
    border-color: #4C9BF5;
}
.iso-numero {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 16px;
    font-weight: 700;
    color: #4C9BF5;
    margin-bottom: 4px;
}
.iso-nome {
    font-family: 'Inter', sans-serif;
    font-size: 14px;
    font-weight: 600;
    color: #F2F5F9;
    margin-bottom: 8px;
}
.iso-meta {
    font-family: 'Inter', sans-serif;
    font-size: 12px;
    color: #9AA4B2;
    margin-bottom: 6px;
}
.iso-completo {
    display: inline-block;
    background-color: rgba(34, 197, 94, 0.12);
    color: #22C55E;
    font-weight: 600;
    font-size: 12px;
    padding: 3px 10px;
    border-radius: 20px;
}
.iso-parcial {
    display: inline-block;
    background-color: rgba(245, 158, 11, 0.12);
    color: #F59E0B;
    font-weight: 600;
    font-size: 12px;
    padding: 3px 10px;
    border-radius: 20px;
}
.iso-sem-dado {
    display: inline-block;
    background-color: rgba(239, 68, 68, 0.12);
    color: #EF4444;
    font-weight: 600;
    font-size: 12px;
    padding: 3px 10px;
    border-radius: 20px;
}

/* === CAPTION === */
.stCaption, span[data-testid="stCaptionContainer"] {
    color: #9AA4B2 !important;
    font-size: 12px !important;
}

/* === FILE UPLOADER === */
section[data-testid="stFileUploader"] {
    background-color: #0E1218 !important;
    border: 2px dashed #1A212B !important;
    border-radius: 12px !important;
    transition: border-color 0.2s ease !important;
}
section[data-testid="stFileUploader"]:hover {
    border-color: #4C9BF5 !important;
}

/* === LOGO NA SIDEBAR === */
.sidebar-logo {
    padding: 20px 0 4px 0;
    text-align: center;
}
.sidebar-logo img {
    max-width: 140px;
    height: auto;
    opacity: 0.95;
}

/* === TELA DE LOGIN === */
.login-container {
    background: linear-gradient(135deg, #0E1218 0%, #111820 100%);
    border: 1px solid #1A212B;
    border-radius: 16px;
    padding: 40px 32px;
    max-width: 420px;
    margin: 0 auto;
}
.login-titulo {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 22px;
    font-weight: 700;
    color: #F2F5F9;
    text-align: center;
    margin-bottom: 4px;
}
.login-subtitulo {
    font-family: 'Inter', sans-serif;
    font-size: 14px;
    color: #9AA4B2;
    text-align: center;
    margin-bottom: 28px;
}

/* === FORM BUTTON === */
.stFormSubmitButton > button {
    background: linear-gradient(135deg, #0B74E5 0%, #1A8CF5 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    padding: 12px 24px !important;
    box-shadow: 0 2px 8px rgba(11, 116, 229, 0.25) !important;
    transition: all 0.2s ease !important;
}
.stFormSubmitButton > button:hover {
    background: linear-gradient(135deg, #4C9BF5 0%, #6BAFF7 100%) !important;
    box-shadow: 0 4px 16px rgba(11, 116, 229, 0.35) !important;
}

/* === SECTION HEADER (custom) === */
.section-header {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 18px;
    font-weight: 600;
    color: #F2F5F9;
    margin-bottom: 16px;
    padding-bottom: 8px;
    border-bottom: 2px solid #0B74E5;
    display: inline-block;
}

/* === INFO CARDS (Streamlit alerts override) === */
div[data-testid="stAlert"] {
    border-radius: 10px !important;
    border: 1px solid #1A212B !important;
}

/* === BADGE === */
.badge {
    display: inline-block;
    font-family: 'Inter', sans-serif;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 20px;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}
.badge-azul {
    background-color: rgba(11, 116, 229, 0.12);
    color: #4C9BF5;
}
.badge-ambar {
    background-color: rgba(245, 158, 11, 0.12);
    color: #F59E0B;
}
.badge-verde {
    background-color: rgba(34, 197, 94, 0.12);
    color: #22C55E;
}
.badge-vermelho {
    background-color: rgba(239, 68, 68, 0.12);
    color: #EF4444;
}

/* === SCROLLBAR === */
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}
::-webkit-scrollbar-track {
    background: #0A0D12;
}
::-webkit-scrollbar-thumb {
    background: #1A212B;
    border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
    background: #4C9BF5;
}

/* === SPINNER === */
.stSpinner > div {
    border-top-color: #0B74E5 !important;
}

/* === ESCONDER UI PADRAO DO STREAMLIT === */
header[data-testid="stHeader"] {
    background: transparent !important;
    backdrop-filter: none !important;
}
#MainMenu { visibility: hidden !important; }
footer { visibility: hidden !important; }

/* === PLOTLY CONTAINER === */
div[data-testid="stPlotlyChart"] {
    border-radius: 10px !important;
    overflow: hidden !important;
    border: 1px solid #1A212B !important;
}

/* === POLISH: TRANSICOES E GLOW === */
.iso-card {
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}
.iso-card:hover {
    border-color: #4C9BF5 !important;
    box-shadow: 0 0 20px rgba(11, 116, 229, 0.08) !important;
}
div[data-testid="stMetric"] {
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}
div[data-testid="stMetric"]:hover {
    box-shadow: 0 0 16px rgba(76, 155, 245, 0.1) !important;
}

/* === KPI DELTA STYLING === */
div[data-testid="stMetricDelta"] svg {
    width: 14px !important;
    height: 14px !important;
}
div[data-testid="stMetricDelta"][style*="color: rgb(9, 171, 59)"] {
    color: #22C55E !important;
}
div[data-testid="stMetricDelta"][style*="color: rgb(255, 43, 43)"] {
    color: #EF4444 !important;
}

/* === MULTISELECT / SELECT DROPDOWN === */
div[data-baseweb="popover"] {
    background-color: #0E1218 !important;
    border: 1px solid #1A212B !important;
    border-radius: 8px !important;
}
div[data-baseweb="popover"] li {
    background-color: #0E1218 !important;
}
div[data-baseweb="popover"] li:hover {
    background-color: rgba(76, 155, 245, 0.1) !important;
}

/* === VG-CARD (card generico) === */
.vg-card {
    background: linear-gradient(135deg, #0E1218 0%, #111820 100%);
    border: 1px solid #1A212B;
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 12px;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.vg-card:hover {
    border-color: #4C9BF5;
    box-shadow: 0 0 16px rgba(76, 155, 245, 0.08);
}

/* === VG-MUTED (texto fonte/rodape) === */
.vg-muted {
    color: #9AA4B2 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 11.5px !important;
    line-height: 1.4;
}

/* === VG-KPI (card de indicador) === */
.vg-kpi-label {
    color: #9AA4B2 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 11px !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 6px;
}
.vg-kpi-value {
    color: #F2F5F9 !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 26px !important;
    font-weight: 700;
    line-height: 1.2;
}
.vg-kpi-sub {
    font-family: 'Inter', sans-serif !important;
    font-size: 12px !important;
    margin-top: 6px;
    line-height: 1.3;
}
.vg-kpi-row {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-top: 4px;
}

/* === VG-PILL (pilula de status) === */
.vg-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    height: 22px;
    padding: 0 10px;
    border-radius: 999px;
    font-family: 'Inter', sans-serif;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
}
.vg-pill-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}
.vg-pill--ok { background: rgba(74, 222, 128, 0.10); color: #4ADE80; }
.vg-pill--ok .vg-pill-dot { background: #4ADE80; }
.vg-pill--warn { background: rgba(250, 204, 21, 0.10); color: #FACC15; }
.vg-pill--warn .vg-pill-dot { background: #FACC15; }
.vg-pill--bad { background: rgba(248, 113, 113, 0.10); color: #F87171; }
.vg-pill--bad .vg-pill-dot { background: #F87171; }
.vg-pill--info { background: rgba(76, 155, 245, 0.10); color: #4C9BF5; }
.vg-pill--info .vg-pill-dot { background: #4C9BF5; }
.vg-pill--iso { background: rgba(251, 191, 36, 0.10); color: #FBBF24; }
.vg-pill--iso .vg-pill-dot { background: #FBBF24; }

/* Selo "Dado simulado" (demo, secao 9): contorno na cor mute, sem ambar
   (reservado ao ISO) e sem cores de status. */
.vg-selo-simulado {
    display: inline-block;
    border: 1px solid #9AA4B2;
    color: #9AA4B2;
    background: transparent;
    border-radius: 999px;
    padding: 1px 9px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.02em;
    vertical-align: middle;
    margin-left: 6px;
}
.vg-selo-real {
    display: inline-block;
    color: #4C9BF5;
    font-size: 11px;
    font-weight: 600;
    margin-left: 6px;
    vertical-align: middle;
}

/* Alerta de 5 partes: o que, quanto, onde, quem age, proximo passo */
.vg-alerta5 {
    background: #0E1218;
    border: 1px solid #1A212B;
    border-left: 4px solid #4C9BF5;
    border-radius: 10px;
    padding: 12px 16px;
    margin-bottom: 10px;
}
.vg-alerta5--critico { border-left-color: #F87171; }
.vg-alerta5--atencao { border-left-color: #FACC15; }
.vg-alerta5--informativo { border-left-color: #4C9BF5; }
.vg-alerta5-titulo { color: #F2F5F9; font-weight: 600; font-size: 15px; }
.vg-alerta5-grade {
    display: grid;
    grid-template-columns: 120px 1fr;
    gap: 2px 12px;
    margin-top: 8px;
    font-size: 13px;
}
.vg-alerta5-rotulo { color: #9AA4B2; }
.vg-alerta5-valor { color: #C3CBD6; }
@media (max-width: 640px) {
    .vg-alerta5-grade { grid-template-columns: 1fr; }
}

/* === VG-CHART (titulo e rodape de grafico) === */
.vg-chart-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 15px;
    font-weight: 600;
    color: #F2F5F9;
    margin-bottom: 2px;
}
.vg-chart-conclusion {
    font-family: 'Inter', sans-serif;
    font-size: 12.5px;
    color: #9AA4B2;
    margin-bottom: 8px;
}
.vg-chart-footer {
    font-family: 'Inter', sans-serif;
    font-size: 11.5px;
    color: #9AA4B2;
    margin-top: 4px;
    padding-top: 4px;
}

/* === VG-ALERT (card de alerta 5 partes) === */
.vg-alert-card {
    background: linear-gradient(135deg, #0E1218 0%, #111820 100%);
    border: 1px solid #1A212B;
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 10px;
    border-left: 4px solid #4C9BF5;
}
.vg-alert-card--critico {
    border-left-color: #F87171;
    background: linear-gradient(135deg, rgba(248,113,113,0.06) 0%, #111820 100%);
}
.vg-alert-card--alto {
    border-left-color: #FACC15;
    background: linear-gradient(135deg, rgba(250,204,21,0.06) 0%, #111820 100%);
}
.vg-alert-card--medio {
    border-left-color: #4C9BF5;
    background: linear-gradient(135deg, rgba(76,155,245,0.06) 0%, #111820 100%);
}
.vg-alert-title {
    font-family: 'Inter', sans-serif;
    font-size: 14px;
    font-weight: 600;
    color: #F2F5F9;
    margin-bottom: 6px;
}
.vg-alert-detail {
    font-family: 'Inter', sans-serif;
    font-size: 13px;
    color: #C3CBD6;
    margin-bottom: 8px;
}
.vg-alert-meta {
    display: flex;
    gap: 16px;
    flex-wrap: wrap;
}
.vg-alert-meta-item {
    font-family: 'Inter', sans-serif;
    font-size: 11.5px;
    color: #9AA4B2;
}
.vg-alert-meta-item strong {
    color: #C3CBD6;
}

/* === VG-HEADER BAR === */
.vg-header-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 0 16px 0;
    margin-bottom: 8px;
    border-bottom: 1px solid #1A212B;
}
.vg-header-municipio {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 16px !important;
    font-weight: 600;
    color: #F2F5F9 !important;
}
.vg-header-sep {
    color: #1A212B;
    font-size: 18px;
}
.vg-header-secretaria {
    font-family: 'Inter', sans-serif !important;
    font-size: 13px !important;
    color: #9AA4B2 !important;
}

/* === VG-SIDEBAR USER === */
.vg-sidebar-user {
    text-align: center;
    padding: 12px 0 8px 0;
}
.vg-sidebar-avatar {
    width: 44px;
    height: 44px;
    border-radius: 50%;
    background: linear-gradient(135deg, #0B74E5 0%, #4C9BF5 100%);
    color: #FFFFFF;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 18px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 8px;
}
.vg-sidebar-name {
    font-family: 'Inter', sans-serif;
    font-size: 14px;
    font-weight: 600;
    color: #F2F5F9;
    margin-bottom: 2px;
}
.vg-sidebar-role {
    font-family: 'Inter', sans-serif;
    font-size: 12px;
    color: #9AA4B2;
    margin-bottom: 2px;
}
.vg-sidebar-muni {
    font-family: 'Inter', sans-serif;
    font-size: 11px;
    color: #9AA4B2;
    opacity: 0.7;
}

/* === BLOCK CONTAINER MAX WIDTH === */
.block-container {
    max-width: 1360px;
}

/* === MOBILE RESPONSIVE === */
@media (max-width: 768px) {
    /* Layout geral */
    .stApp {
        font-size: 14px !important;
    }
    .stApp h1 { font-size: 22px !important; }
    .stApp h2 { font-size: 18px !important; }
    .stApp h3 { font-size: 16px !important; }

    /* Main content padding */
    .block-container {
        padding: 1rem 0.75rem !important;
    }

    /* KPI cards */
    div[data-testid="stMetric"] {
        padding: 14px 12px !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        font-size: 20px !important;
    }
    div[data-testid="stMetric"] label {
        font-size: 11px !important;
    }

    /* Tabs mobile: scroll horizontal */
    div[data-baseweb="tab-list"] {
        overflow-x: auto !important;
        -webkit-overflow-scrolling: touch !important;
        flex-wrap: nowrap !important;
        scrollbar-width: none !important;
    }
    div[data-baseweb="tab-list"]::-webkit-scrollbar {
        display: none !important;
    }
    button[data-baseweb="tab"] {
        font-size: 12px !important;
        padding: 6px 12px !important;
        white-space: nowrap !important;
    }

    /* Graficos minimos */
    div[data-testid="stPlotlyChart"] {
        min-height: 250px !important;
    }

    /* Login mobile */
    .login-container {
        padding: 24px 16px !important;
        margin: 0 8px !important;
    }
    .login-titulo { font-size: 18px !important; }
    .login-subtitulo { font-size: 13px !important; }

    /* Section header */
    .section-header {
        font-size: 15px !important;
    }

    /* ISO cards */
    .iso-card {
        padding: 14px !important;
    }
    .iso-numero { font-size: 14px !important; }
    .iso-nome { font-size: 13px !important; }

    /* Sidebar navigation */
    div[data-testid="stRadio"] > div > label {
        padding: 8px 12px !important;
    }

    /* Alertas */
    .alerta-critico, .alerta-alto, .alerta-medio {
        padding: 10px 14px !important;
        font-size: 13px !important;
    }

    /* Tabelas */
    div[data-testid="stDataFrame"] {
        font-size: 12px !important;
    }

    /* File uploader */
    section[data-testid="stFileUploader"] {
        padding: 12px !important;
    }

    /* VG components mobile */
    .vg-kpi-value { font-size: 20px !important; }
    .vg-kpi-label { font-size: 10px !important; }
    .vg-card { padding: 14px !important; }
    .vg-chart-title { font-size: 13px !important; }
    .vg-header-bar { flex-wrap: wrap; gap: 6px; }
    .vg-header-municipio { font-size: 14px !important; }
    .vg-alert-card { padding: 12px 14px !important; }
    .vg-alert-meta { gap: 8px; }
}

/* Telas muito pequenas (celular em retrato) */
@media (max-width: 480px) {
    .stApp h1 { font-size: 20px !important; }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        font-size: 18px !important;
    }
    .block-container {
        padding: 0.5rem 0.5rem !important;
    }
}
</style>
"""


def aplicar_estilo():
    """Injeta o CSS customizado da VerGov no painel."""
    st.markdown(_CSS, unsafe_allow_html=True)


def logo_sidebar():
    """Mostra o logo VerGov na sidebar."""
    if _LOGO_PATH.exists():
        svg = _LOGO_PATH.read_text(encoding="utf-8")
        b64 = base64.b64encode(svg.encode()).decode()
        st.markdown(
            f'<div class="sidebar-logo">'
            f'<img src="data:image/svg+xml;base64,{b64}" alt="VerGov">'
            f"</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown("### VerGov")


def logo_login():
    """Mostra o logo VerGov centralizado na tela de login."""
    if _LOGO_PATH.exists():
        svg = _LOGO_PATH.read_text(encoding="utf-8")
        b64 = base64.b64encode(svg.encode()).decode()
        st.markdown(
            f'<div style="text-align: center; padding: 24px 0 16px 0;">'
            f'<img src="data:image/svg+xml;base64,{b64}" alt="VerGov" '
            f'style="max-width: 200px; height: auto;">'
            f"</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown("# VerGov")
