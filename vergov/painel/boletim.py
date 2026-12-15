"""
Boletim mensal automatico: "Panorama do Turismo de Tiradentes - mes/ano"
(demo, secao 9). PDF de 3 paginas com destaques, graficos, alertas e fontes.

fpdf2 (Python puro) monta o PDF e matplotlib desenha os graficos: nada de
Chrome nem dependencia de sistema (servidor ARM). Tudo vem de vergov/consultas
(regra 4). Numero do kit simulado leva o aviso "DADO SIMULADO".
"""

from __future__ import annotations

import io
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from fpdf import FPDF  # noqa: E402

from vergov.consultas.consultas import Consultas  # noqa: E402

MESES = [
    "janeiro",
    "fevereiro",
    "marco",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]
AZUL, AZUL_CLARO, VERDE, AMBAR, CINZA = "#0B74E5", "#4C9BF5", "#22C55E", "#F59E0B", "#9AA4B2"
CORES = {"Turismo": AZUL_CLARO, "Patrimônio Cultural": VERDE, "Esportes": AMBAR}


def _txt(texto: object) -> str:
    """As fontes padrao do PDF so tem Latin-1: troca o que nao cabe."""
    trocas = {"—": "-", "–": "-", "“": '"', "”": '"', "’": "'", "…": "...", " ": " "}
    texto = str(texto)
    for antigo, novo in trocas.items():
        texto = texto.replace(antigo, novo)
    return texto.encode("latin-1", "replace").decode("latin-1")


def _reais(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _png(fig) -> io.BytesIO:
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    buffer.seek(0)
    return buffer


def _grafico_icms(rep: pd.DataFrame) -> io.BytesIO | None:
    if rep.empty:
        return None
    rep = rep.copy()
    rep["ano_mes"] = pd.to_datetime(rep["ano_mes"])
    rep = rep[rep["ano_mes"] > rep["ano_mes"].max() - pd.DateOffset(months=24)]
    fig, ax = plt.subplots(figsize=(8, 3))
    for criterio, grupo in rep.groupby("criterio"):
        ax.plot(
            grupo["ano_mes"],
            grupo["valor_rs"] / 1000,
            marker="o",
            markersize=3,
            label=criterio,
            color=CORES.get(criterio, CINZA),
        )
    ax.set_ylabel("R$ mil")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    return _png(fig)


def _grafico_ocupacao(ocup: pd.DataFrame) -> io.BytesIO | None:
    if ocup.empty:
        return None
    ocup = ocup.copy()
    ocup["ano_mes"] = pd.to_datetime(ocup["ano_mes"])
    fig, ax = plt.subplots(figsize=(8, 2.8))
    ax.plot(ocup["ano_mes"], ocup["taxa_ocupacao_fds"], label="Fim de semana", color=AZUL_CLARO)
    ax.plot(ocup["ano_mes"], ocup["taxa_ocupacao_uteis"], label="Dias uteis", color=CINZA)
    ax.set_ylabel("% ocupacao")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    ax.text(
        0.99, 0.02, "DADO SIMULADO", transform=ax.transAxes, ha="right", fontsize=8, color=CINZA
    )
    return _png(fig)


class _PDF(FPDF):
    titulo = ""

    def header(self):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(11, 116, 229)
        self.cell(0, 6, _txt("VerGov · " + self.titulo), new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 7)
        self.set_text_color(120, 120, 120)
        self.cell(
            0,
            5,
            _txt(
                f"Pagina {self.page_no()} · Gerado em {date.today():%d/%m/%Y}. "
                "Numeros marcados como simulados vem do kit de demonstracao."
            ),
            align="C",
        )


def _secao(pdf: FPDF, texto: str) -> None:
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(0, 7, _txt(texto), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)


def _paragrafo(pdf: FPDF, texto: str, cor=(40, 40, 40), tamanho: int = 10) -> None:
    pdf.set_font("Helvetica", "", tamanho)
    pdf.set_text_color(*cor)
    pdf.multi_cell(0, 5, _txt(texto), new_x="LMARGIN", new_y="NEXT")


def gerar_boletim(consultas: Consultas, referencia: date | None = None) -> bytes:
    """Monta o boletim do ultimo mes com dado. Devolve os bytes do PDF."""
    icms = consultas.icms_total_mensal()
    rep = consultas.repasse_icms()
    ocup = consultas.ocupacao_mensal()
    cat = consultas.atendimentos_cat()
    alertas = consultas.alertas_turismo()
    mun = consultas.municipio()
    nome = mun.iloc[0]["nome"] if not mun.empty else "Municipio"

    if referencia is None:
        candidatas = [pd.Timestamp(icms["ano_mes"].max())] if not icms.empty else []
        referencia = max(candidatas).date() if candidatas else date.today()
    titulo = f"Panorama do Turismo de {nome} - {MESES[referencia.month - 1]}/{referencia.year}"

    pdf = _PDF(orientation="P", unit="mm", format="A4")
    pdf.titulo = titulo
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 15, 15)
    pdf.multi_cell(0, 9, _txt(titulo), new_x="LMARGIN", new_y="NEXT")
    _paragrafo(
        pdf,
        "Secretaria Municipal de Turismo, Cultura, Esporte e Lazer. Junta o que a "
        "secretaria registra com o que o Estado e a Uniao publicam sobre o municipio.",
        cor=(90, 90, 90),
        tamanho=9,
    )

    _secao(pdf, "Destaques")
    destaques = []
    if not icms.empty:
        ano = int(icms["ano"].max())
        no_ano = icms[icms["ano"] == ano]
        area, total = no_ano["icms_area_rs"].sum(), no_ano["icms_total_rs"].sum()
        meses = int(no_ano["mes"].max())
        anterior = icms[(icms["ano"] == ano - 1) & (icms["mes"] <= meses)]["icms_area_rs"].sum()
        texto = (
            f"ICMS de turismo, patrimonio cultural e esportes em {ano} (jan a "
            f"{MESES[meses - 1][:3]}): {_reais(area)}, {area / total * 100:.1f}% do ICMS "
            f"registrado na FJP para o municipio"
        )
        if anterior:
            texto += (
                f" ({(area - anterior) / anterior * 100:+.0f}% contra o mesmo periodo de {ano - 1})"
            )
        destaques.append(texto + ". [real - FJP]")
    if not ocup.empty:
        u = ocup.iloc[-1]
        mes = pd.Timestamp(u["ano_mes"])
        destaques.append(
            f"Ocupacao das pousadas em {MESES[mes.month - 1]}/{mes.year}: "
            f"{u['taxa_ocupacao']:.0f}% (fins de semana {u['taxa_ocupacao_fds'] or 0:.0f}%, "
            f"dias uteis {u['taxa_ocupacao_uteis']:.0f}%). [DADO SIMULADO]"
        )
    if not cat.empty:
        ultimo = cat["ano_mes"].max()
        mes = pd.Timestamp(ultimo)
        destaques.append(
            f"Atendimentos no CAT em {MESES[mes.month - 1]}/{mes.year}: "
            f"{int(cat[cat['ano_mes'] == ultimo]['quantidade'].sum())}. [DADO SIMULADO]"
        )
    criticos = [a for a in alertas if a["nivel"] == "critico" and not a["historico"]]
    destaques.append(f"{len(alertas)} alerta(s) ativo(s), {len(criticos)} critico(s).")
    for d in destaques:
        _paragrafo(pdf, "- " + d)

    grafico = _grafico_icms(rep)
    if grafico:
        _secao(pdf, "Repasse mensal de ICMS por criterio (ultimos 24 meses)")
        pdf.image(grafico, w=180)
        _paragrafo(
            pdf,
            "Fonte: Fundacao Joao Pinheiro - Lei Robin Hood. Dado real.",
            cor=(110, 110, 110),
            tamanho=8,
        )

    grafico = _grafico_ocupacao(ocup)
    if grafico:
        _secao(pdf, "Ocupacao das pousadas: fins de semana x dias uteis")
        pdf.image(grafico, w=180)
        _paragrafo(
            pdf,
            "Fonte: Boletim de Ocupacao Hoteleira - kit simulado (SIM_). DADO SIMULADO.",
            cor=(110, 110, 110),
            tamanho=8,
        )

    pdf.add_page()
    _secao(pdf, "Alertas")
    if not alertas:
        _paragrafo(pdf, "Nenhum alerta ativo.")
    for alerta in alertas[:8]:
        rotulo = {"critico": "CRITICO", "atencao": "ATENCAO"}.get(alerta["nivel"], "INFORMATIVO")
        extras = (" (historico)" if alerta["historico"] else "") + (
            " [DADO SIMULADO]" if alerta["simulado"] else ""
        )
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(20, 20, 20)
        pdf.multi_cell(
            0, 5, _txt(f"[{rotulo}] {alerta['titulo']}{extras}"), new_x="LMARGIN", new_y="NEXT"
        )
        for rotulo_parte, chave in (
            ("O que", "o_que"),
            ("Quanto", "quanto"),
            ("Onde", "onde"),
            ("Quem age", "quem_age"),
            ("Proximo passo", "proximo_passo"),
        ):
            _paragrafo(pdf, f"{rotulo_parte}: {alerta[chave]}", cor=(60, 60, 60), tamanho=9)
        pdf.ln(2)

    _secao(pdf, "Fontes e metodo")
    for linha in (
        "ICMS por criterio: Fundacao Joao Pinheiro, Lei Robin Hood (API publica, coleta mensal).",
        "Pontuacao do ICMS Patrimonio Cultural: IEPHA-MG, pontuacao definitiva (PDF oficial).",
        "Gasto da area: SICONFI, DCA Anexo I-E (Tesouro Nacional).",
        "Oferta turistica: Cadastur, Ministerio do Turismo (so contagens de pessoas juridicas).",
        "Empregos: Novo CAGED, Ministerio do Trabalho (atividades caracteristicas do turismo).",
        "Ocupacao, CAT, visitacao, eventos e editais: kit simulado de demonstracao (SIM_). "
        "Com os arquivos reais da secretaria, o simulado vira real.",
        "Estimativas mostram formula e premissas; a VerGov nao afirma causa de variacoes.",
    ):
        _paragrafo(pdf, "- " + linha, tamanho=9)

    return bytes(pdf.output())
