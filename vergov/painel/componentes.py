"""
Componentes HTML reutilizaveis do painel VerGov.

Cada funcao devolve uma string HTML segura para uso com
st.markdown(..., unsafe_allow_html=True).

Todo texto vindo de dados passa por html.escape() (Regra 7 do PRD).
"""

from __future__ import annotations

import html

# ---------------------------------------------------------------------------
# Formatadores
# ---------------------------------------------------------------------------


def fmt_reais(valor: float | int | None) -> str:
    """Formata valor monetario no padrao brasileiro: R$ 1,23M ou R$ 456mil."""
    if valor is None:
        return "R$ —"
    v = float(valor)
    if abs(v) >= 1_000_000:
        return f"R$ {v / 1_000_000:,.2f}M".replace(",", "X").replace(".", ",").replace("X", ".")
    if abs(v) >= 1_000:
        return f"R$ {v / 1_000:,.0f}mil".replace(",", ".")
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_numero(valor: float | int | None) -> str:
    """Formata numero com separador de milhar brasileiro."""
    if valor is None:
        return "—"
    v = float(valor)
    if v == int(v):
        return f"{int(v):,}".replace(",", ".")
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------------------
# Pilula de status
# ---------------------------------------------------------------------------

_PILL_KINDS = {"ok", "warn", "bad", "info", "iso"}


def status_pill(kind: str, text: str) -> str:
    """Retorna HTML de uma pilula de status com bolinha colorida.

    kind: ok | warn | bad | info | iso
    """
    if kind not in _PILL_KINDS:
        kind = "info"
    t = html.escape(str(text))
    return f'<span class="vg-pill vg-pill--{kind}"><span class="vg-pill-dot"></span>{t}</span>'


# ---------------------------------------------------------------------------
# Card KPI
# ---------------------------------------------------------------------------


def kpi_card(
    label: str,
    value: str,
    sub: str = "",
    sub_color: str = "",
    pill_html: str = "",
) -> str:
    """Retorna HTML de um card KPI profissional.

    label:     texto do rotulo (ex: "Dotacao Atualizada")
    value:     valor formatado (ex: "R$ 12,3M")
    sub:       subtitulo opcional (ex: "+12% vs ano anterior")
    sub_color: cor CSS do subtitulo (ex: "#4ADE80")
    pill_html: saida de status_pill() para exibir ao lado do valor
    """
    lbl = html.escape(str(label))
    val = html.escape(str(value))

    parts = [
        '<div class="vg-card">',
        f'<div class="vg-kpi-label">{lbl}</div>',
    ]

    if pill_html:
        parts.append('<div class="vg-kpi-row">')
        parts.append(f'<span class="vg-kpi-value">{val}</span>')
        parts.append(pill_html)
        parts.append("</div>")
    else:
        parts.append(f'<div class="vg-kpi-value">{val}</div>')

    if sub:
        s = html.escape(str(sub))
        style = f' style="color:{sub_color}"' if sub_color else ""
        parts.append(f'<div class="vg-kpi-sub"{style}>{s}</div>')

    parts.append("</div>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Card de alerta (5 partes)
# ---------------------------------------------------------------------------

_ALERT_LEVELS = {"critico", "alto", "medio"}


def alert_card(
    level: str,
    title: str,
    detail: str = "",
    owner: str = "",
    action_label: str = "",
) -> str:
    """Retorna HTML de um card de alerta com ate 5 partes.

    Partes vazias sao omitidas graciosamente.
    level: critico | alto | medio
    """
    cls = f"vg-alert-card--{level}" if level in _ALERT_LEVELS else ""
    t = html.escape(str(title))

    parts = [f'<div class="vg-alert-card {cls}">']
    parts.append(f'<div class="vg-alert-title">{t}</div>')

    if detail:
        parts.append(f'<div class="vg-alert-detail">{html.escape(str(detail))}</div>')

    meta_items = []
    if owner:
        ow = html.escape(str(owner))
        meta_items.append(
            f'<span class="vg-alert-meta-item"><strong>Responsavel:</strong> {ow}</span>'
        )
    if action_label:
        act = html.escape(str(action_label))
        meta_items.append(f'<span class="vg-alert-meta-item"><strong>Acao:</strong> {act}</span>')

    if meta_items:
        parts.append('<div class="vg-alert-meta">')
        parts.extend(meta_items)
        parts.append("</div>")

    parts.append("</div>")
    return "\n".join(parts)


def selo_simulado() -> str:
    """Selo "Dado simulado" para todo cartao, grafico e tabela que use o kit SIM_."""
    return (
        '<span class="vg-selo-simulado" title="Numero do kit simulado (SIM_)">Dado simulado</span>'
    )


def selo_real(fonte: str = "") -> str:
    """Rotulo discreto de dado real (fonte publica)."""
    texto = f"dado real · {html.escape(fonte)}" if fonte else "dado real"
    return f'<span class="vg-selo-real">{texto}</span>'


_NIVEL_ROTULO = {"critico": "Critico", "atencao": "Atencao", "informativo": "Informativo"}


def alerta_5_partes(alerta: dict) -> str:
    """Card do alerta com as 5 partes (o que, quanto, onde, quem age, proximo passo).

    alerta: saida de vergov.consultas.alertas_texto.montar().
    """
    nivel = alerta.get("nivel", "informativo")
    pill_kind = {"critico": "bad", "atencao": "warn"}.get(nivel, "info")
    titulo = html.escape(alerta.get("titulo", ""))
    extras = status_pill(pill_kind, _NIVEL_ROTULO.get(nivel, nivel))
    if alerta.get("historico"):
        extras += status_pill("info", "historico")
    if alerta.get("simulado"):
        extras += selo_simulado()
    linhas = []
    for rotulo, chave in (
        ("O que", "o_que"),
        ("Quanto", "quanto"),
        ("Onde", "onde"),
        ("Quem age", "quem_age"),
        ("Proximo passo", "proximo_passo"),
    ):
        linhas.append(
            f'<div class="vg-alerta5-rotulo">{rotulo}</div>'
            f'<div class="vg-alerta5-valor">{html.escape(str(alerta.get(chave, "")))}</div>'
        )
    return (
        f'<div class="vg-alerta5 vg-alerta5--{html.escape(nivel)}">'
        f'<div class="vg-alerta5-titulo">{titulo} {extras}</div>'
        f'<div class="vg-alerta5-grade">{"".join(linhas)}</div>'
        f"</div>"
    )


# ---------------------------------------------------------------------------
# Titulo e rodape de grafico
# ---------------------------------------------------------------------------


def chart_header(title: str, conclusion: str = "") -> str:
    """Retorna HTML do titulo + conclusao para colocar acima do grafico."""
    t = html.escape(str(title))
    parts = [f'<div class="vg-chart-title">{t}</div>']
    if conclusion:
        parts.append(f'<div class="vg-chart-conclusion">{html.escape(str(conclusion))}</div>')
    return "\n".join(parts)


def chart_footer(fonte: str, periodo: str = "") -> str:
    """Retorna HTML do rodape 'Fonte: X · periodo' para colocar abaixo do grafico."""
    f = html.escape(str(fonte))
    text = f"Fonte: {f}"
    if periodo:
        text += f" &middot; {html.escape(str(periodo))}"
    return f'<div class="vg-chart-footer">{text}</div>'
