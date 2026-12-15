"""
Gera o kit simulado da Secretaria de Turismo de Tiradentes (demo, secao 5).

    dados_teste/turismo_tiradentes/SIM_TIR_TUR_*

Semente fixa: o kit sai identico byte a byte a cada execucao (o hash de cada
arquivo nao muda, entao reenviar o mesmo arquivo vira 'repetido').
24 meses (dez/2024 a nov/2026) com a sazonalidade de Tiradentes: alta em
janeiro (Mostra de Cinema e ferias), Semana Santa, julho, agosto (Festival
Cultura e Gastronomia) e fins de semana; baixa nos dias uteis fora de temporada.

Nada de nome real de pousada ou pessoa (demo, secao 0): "Pousada A" a "J",
"Museu A", "Igreja B". Eventos publicos usam o nome real; numeros sao simulados.

Padroes plantados (tests/test_padroes_turismo.py):
  T1  BOH 2026-01: Pousada C com UHs ocupadas acima das disponiveis
  T2  BOH 2026-04: arquivo corrigido em reenvios/ (substitui o periodo)
  T3  CAT: junho de 2026 sem nenhum registro
  T4  BOH 2026-08: ocupacao do Festival bem acima de agosto/2025
  T5  Eventos 2026: um evento com custo por participante ~3x a media
  T6  Editais 2026: prestacao de contas vencendo em menos de 30 dias (ref. 15/12/2026)
  T7  CAT: datas em 3 formatos e numeros em texto
  T8  BOH 2025-10: Pousada F sem fins de semana preenchidos

Uso:
    uv run python scripts/gerar_kit_turismo.py
"""

from __future__ import annotations

import calendar
import io
import re
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
from openpyxl import Workbook

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "dados_teste" / "turismo_tiradentes"
SEMENTE = 20261215
DATA_FIXA = datetime(2026, 12, 1, 0, 0, 0)
RODAPE = "DADO SIMULADO - kit de demonstracao VerGov (SIM_). Nao e dado oficial."

MESES = [(2024, 12)] + [(2025, m) for m in range(1, 13)] + [(2026, m) for m in range(1, 12)]

POUSADAS = [  # (nome, UHs, padrao: 1 = mais procurada)
    ("Pousada A", 12, 1.10),
    ("Pousada B", 8, 0.95),
    ("Pousada C", 20, 1.05),
    ("Pousada D", 6, 0.85),
    ("Pousada E", 15, 1.00),
    ("Pousada F", 10, 0.90),
    ("Pousada G", 25, 1.08),
    ("Pousada H", 9, 0.80),
    ("Pousada I", 14, 0.97),
    ("Pousada J", 18, 1.02),
]

# Ocupacao base por mes (dias uteis, fim de semana), antes do ruido.
SAZONALIDADE = {
    1: (0.55, 0.95),
    2: (0.35, 0.80),
    3: (0.30, 0.75),
    4: (0.38, 0.85),
    5: (0.25, 0.70),
    6: (0.28, 0.72),
    7: (0.48, 0.92),
    8: (0.42, 0.88),
    9: (0.27, 0.72),
    10: (0.30, 0.78),
    11: (0.29, 0.76),
    12: (0.40, 0.85),
}

UFS = ["MG", "SP", "RJ", "MG", "SP", "MG", "DF", "ES", "PR"]


# ---------------------------------------------------------------------------
# Saida deterministica
# ---------------------------------------------------------------------------


def _xlsx_deterministico(wb: Workbook, caminho: Path) -> None:
    """Salva o xlsx com datas fixas (propriedades e zip): mesmo conteudo, mesmo hash."""
    wb.properties.created = DATA_FIXA
    wb.properties.modified = DATA_FIXA
    wb.properties.creator = "VerGov - kit simulado"
    wb.properties.title = "DADO SIMULADO"
    bruto = io.BytesIO()
    wb.save(bruto)
    bruto.seek(0)
    with (
        zipfile.ZipFile(bruto) as origem,
        zipfile.ZipFile(caminho, "w", compression=zipfile.ZIP_DEFLATED) as destino,
    ):
        for item in sorted(origem.infolist(), key=lambda i: i.filename):
            info = zipfile.ZipInfo(item.filename, date_time=(2026, 12, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            conteudo = origem.read(item.filename)
            if item.filename == "docProps/core.xml":
                # O openpyxl grava a hora do save em dcterms:modified.
                conteudo = re.sub(
                    rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*(</dcterms:)",
                    rb"\g<1>2026-12-01T00:00:00Z\g<2>",
                    conteudo,
                )
            destino.writestr(info, conteudo)


def _planilha(
    titulo_aba: str, cabecalho: list[str], linhas: list[list], titulo: str, linha_cabecalho: int = 1
) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = titulo_aba
    if linha_cabecalho > 1:
        ws.cell(row=1, column=1, value=titulo)
        ws.cell(row=2, column=1, value=RODAPE)
    for coluna, nome in enumerate(cabecalho, start=1):
        ws.cell(row=linha_cabecalho, column=coluna, value=nome)
    for i, linha in enumerate(linhas, start=linha_cabecalho + 1):
        for coluna, valor in enumerate(linha, start=1):
            ws.cell(row=i, column=coluna, value=valor)
    ws.cell(row=linha_cabecalho + len(linhas) + 2, column=1, value=RODAPE)
    return wb


def _dias(ano: int, mes: int) -> tuple[int, int]:
    """(dias uteis, dias de fim de semana: sexta a domingo) do mes."""
    total = calendar.monthrange(ano, mes)[1]
    fds = sum(1 for d in range(1, total + 1) if date(ano, mes, d).weekday() >= 4)
    return total - fds, fds


# ---------------------------------------------------------------------------
# BOH
# ---------------------------------------------------------------------------


def _ocupacao(rng, ano: int, mes: int) -> tuple[float, float]:
    util, fds = SAZONALIDADE[mes]
    if (ano, mes) == (2026, 8):  # T4: Festival 2026 (21 a 30/08) recorde
        util, fds = 0.74, 0.99
    if (ano, mes) == (2025, 4) or (ano, mes) == (2026, 3):  # Semana Santa
        util += 0.12
    return util, fds


def gerar_boh(rng) -> dict[tuple[int, int], list[list]]:
    cabecalho = [
        "pousada",
        "uh_disponiveis",
        "uh_ocupadas_uteis",
        "uh_ocupadas_fds",
        "diarias_vendidas",
        "hospedes",
        "receita_hospedagem",
        "uf_origem_principal",
    ]
    meses = {}
    for ano, mes in MESES:
        util_base, fds_base = _ocupacao(rng, ano, mes)
        n_uteis, n_fds = _dias(ano, mes)
        linhas = []
        for nome, uhs, fator in POUSADAS:
            ocup_util = min(util_base * fator * rng.normal(1, 0.06), 0.98)
            ocup_fds = min(fds_base * fator * rng.normal(1, 0.04), 1.0)
            uh_util = round(uhs * ocup_util)
            uh_fds = round(uhs * ocup_fds)
            diarias = uh_util * n_uteis + uh_fds * n_fds
            hospedes = round(diarias / rng.uniform(1.6, 2.2))
            diaria_media = {12: 420, 1: 450, 7: 430, 8: 460}.get(mes, 360) * rng.uniform(0.9, 1.15)
            receita = round(diarias * diaria_media, 2)
            uf = UFS[int(rng.integers(0, len(UFS)))]
            linha = [nome, uhs, uh_util, uh_fds, diarias, hospedes, receita, uf]
            if (ano, mes) == (2026, 1) and nome == "Pousada C":  # T1
                linha[2] = uhs + 3
            if (ano, mes) == (2025, 10) and nome == "Pousada F":  # T8
                linha[3] = None
            linhas.append(linha)
        meses[(ano, mes)] = linhas
        wb = _planilha(
            "BOH",
            cabecalho,
            linhas,
            f"Boletim de Ocupacao Hoteleira - Tiradentes - {mes:02d}/{ano}",
            linha_cabecalho=3,
        )
        _xlsx_deterministico(wb, PASTA / f"SIM_TIR_TUR_boh_{ano}-{mes:02d}.xlsx")

    # T2: abril/2026 corrigido (Pousada E tinha digitado as UHs ocupadas a menor)
    corrigido = [list(linha) for linha in meses[(2026, 4)]]
    for linha in corrigido:
        if linha[0] == "Pousada E":
            linha[2] = min(linha[2] + 4, linha[1])
    wb = _planilha(
        "BOH",
        cabecalho,
        corrigido,
        "Boletim de Ocupacao Hoteleira - Tiradentes - 04/2026 (corrigido)",
        linha_cabecalho=3,
    )
    (PASTA / "reenvios").mkdir(exist_ok=True)
    _xlsx_deterministico(wb, PASTA / "reenvios" / "SIM_TIR_TUR_boh_2026-04_corrigido.xlsx")
    return meses


# ---------------------------------------------------------------------------
# CAT
# ---------------------------------------------------------------------------


def gerar_cat(rng) -> None:
    formatos = ["%d/%m/%Y", "%Y-%m-%d", "%d.%m.%y"]  # T7: 3 formatos de data
    por_ano: dict[int, list[str]] = {}
    inicio, fim = date(2024, 12, 1), date(2026, 11, 30)
    dia = inicio
    while dia <= fim:
        if (dia.year, dia.month) != (2026, 6):  # T3: junho/2026 sem registro
            util, fds = SAZONALIDADE[dia.month]
            fator = fds if dia.weekday() >= 4 else util
            base = 70 * fator * rng.uniform(0.8, 1.2)
            publicos = [
                ("morador", "MG", base * 0.10),
                ("turista_nacional", UFS[int(rng.integers(0, len(UFS)))], base * 0.55),
                ("turista_nacional", "SP", base * 0.20),
                (
                    "turista_internacional",
                    ["Portugal", "Argentina", "Franca"][dia.day % 3],
                    base * 0.06,
                ),
            ]
            for tipo, origem, media in publicos:
                quantidade = int(rng.poisson(max(media, 0.5)))
                if quantidade == 0:
                    continue
                formato = formatos[(dia.toordinal() + len(tipo)) % 3]
                texto_qtd = f" {quantidade} " if dia.day % 7 == 0 else str(quantidade)  # T7
                por_ano.setdefault(dia.year, []).append(
                    ";".join([dia.strftime(formato), "CAT Centro", tipo, origem, texto_qtd])
                )
        dia += timedelta(days=1)

    for ano, linhas in por_ano.items():
        conteudo = "data;ponto_atendimento;tipo_publico;uf_pais_origem;quantidade\n"
        conteudo += "\n".join(linhas) + "\n"
        (PASTA / f"SIM_TIR_TUR_cat_atendimentos_{ano}.csv").write_bytes(conteudo.encode("latin-1"))


# ---------------------------------------------------------------------------
# Visitacao (planilha mensal com aba de total digitada a mao)
# ---------------------------------------------------------------------------

ATRATIVOS = [
    ("AT-01", "Museu A", "museu", 1800),
    ("AT-02", "Museu B", "museu", 900),
    ("AT-03", "Igreja A", "igreja", 2600),
    ("AT-04", "Igreja B", "igreja", 1200),
    ("AT-05", "Estacao ferroviaria", "passeio", 3100),
    ("AT-06", "Trilha A", "natureza", 700),
]


def gerar_visitacao(rng) -> None:
    cabecalho = [
        "ponto_id",
        "nome",
        "tipo",
        "mes",
        "ano",
        "visitantes",
        "receita_ingresso",
        "horario_funcionamento",
        "necessita_manutencao",
    ]
    por_ano: dict[int, list[list]] = {}
    for ano, mes in MESES:
        util, fds = _ocupacao(rng, ano, mes)
        for ponto, nome, tipo, base in ATRATIVOS:
            visitantes = int(base * (util + fds) * rng.uniform(0.85, 1.15))
            receita = round(visitantes * (15 if tipo == "museu" else 0), 2)
            manutencao = "sim" if (ponto == "AT-02" and ano == 2026) else "nao"
            por_ano.setdefault(ano, []).append(
                [ponto, nome, tipo, mes, ano, visitantes, receita, "Ter a Dom", manutencao]
            )
    for ano, linhas in por_ano.items():
        wb = _planilha("Visitacao", cabecalho, linhas, f"Visitacao aos atrativos - {ano}")
        total = wb.create_sheet("Total")
        total.append(["ano", "visitantes"])
        soma = sum(linha[5] for linha in linhas)
        # Conciliacao: o total de 2026 foi digitado a mao com erro (+350)
        total.append([ano, soma + (350 if ano == 2026 else 0)])
        _xlsx_deterministico(wb, PASTA / f"SIM_TIR_TUR_visitacao_{ano}.xlsx")


# ---------------------------------------------------------------------------
# Eventos e editais
# ---------------------------------------------------------------------------

EVENTOS = [  # (nome publico, mes, dia_ini, duracao, publico_base, custo_base, origem)
    ("Mostra de Cinema de Tiradentes", 1, 23, 9, 32000, 280000, "incentivo"),
    ("Carnaval de Tiradentes", 2, 14, 5, 36000, 310000, "proprio"),
    ("Semana Santa de Tiradentes", 4, 13, 7, 18000, 95000, "proprio"),
    ("Festival de Inverno", 7, 10, 4, 9000, 70000, "icms"),
    ("Festival Cultura e Gastronomia", 8, 21, 10, 42000, 360000, "incentivo"),
    ("Encontro de Bandas", 10, 11, 2, 4000, 30000, "pnab"),
]


def gerar_eventos(rng) -> None:
    cabecalho = [
        "evento_id",
        "nome",
        "tipo",
        "data_inicio",
        "data_fim",
        "orcamento_previsto",
        "despesa_realizada",
        "publico_estimado",
        "publico_real",
        "patrocinio_captado",
        "local",
        "status",
        "origem_recurso",
        "situacao_prestacao_contas",
    ]
    for ano in (2025, 2026):
        linhas = []
        for i, (nome, mes, dia, duracao, publico, custo, origem) in enumerate(EVENTOS, 1):
            if ano == 2026 and mes == 8:
                dia = 21  # Festival 2026: 21 a 30/08 (demo, secao 5)
            inicio = date(ano, mes, dia)
            fim = inicio + timedelta(days=duracao - 1)
            real = int(publico * rng.uniform(0.85, 1.1))
            despesa = round(custo * rng.uniform(0.92, 1.05), 2)
            if ano == 2026 and nome == "Festival de Inverno":  # T5
                real = 1200
                despesa = round(custo * 1.0, 2)
            tipo = "religioso" if "Semana Santa" in nome else "festival"
            linhas.append(
                [
                    f"EVT-{ano}-{i:02d}",
                    f"{nome} {ano}",
                    tipo,
                    inicio.strftime("%d/%m/%Y"),
                    fim.strftime("%d/%m/%Y"),
                    round(custo * 1.02, 2),
                    despesa,
                    publico,
                    real,
                    round(despesa * rng.uniform(0.1, 0.45), 2),
                    "Centro Historico",
                    "realizado",
                    origem,
                    "aprovada" if ano == 2025 else "em_analise",
                ]
            )
        wb = _planilha("Eventos", cabecalho, linhas, f"Calendario de eventos - {ano}")
        _xlsx_deterministico(wb, PASTA / f"SIM_TIR_TUR_eventos_{ano}.xlsx")


def gerar_editais() -> None:
    cabecalho = [
        "edital_id",
        "nome_edital",
        "lei_base",
        "valor_total",
        "vagas",
        "data_abertura",
        "data_encerramento",
        "inscritos",
        "aprovados",
        "valor_por_projeto",
        "valor_pago",
        "prazo_prestacao_contas",
        "status",
    ]
    linhas = [
        [
            "ED-2025-01",
            "PNAB 2025 - Producao cultural",
            "pnab",
            120000,
            8,
            "10/03/2025",
            "10/04/2025",
            21,
            8,
            15000,
            120000,
            "30/06/2026",
            "encerrado",
        ],
        [
            "ED-2025-02",
            "Edital municipal de patrimonio imaterial",
            "municipal",
            40000,
            4,
            "05/05/2025",
            "05/06/2025",
            9,
            4,
            10000,
            40000,
            "31/03/2026",
            "encerrado",
        ],
        [
            "ED-2026-01",
            "PNAB 2026 - Festivais e mostras",
            "pnab",
            150000,
            10,
            "02/03/2026",
            "02/04/2026",
            27,
            10,
            15000,
            135000,
            "05/01/2027",
            "prestacao_contas",
        ],  # T6
        [
            "ED-2026-02",
            "Edital municipal de culturas populares",
            "municipal",
            60000,
            6,
            "01/06/2026",
            "01/07/2026",
            14,
            6,
            10000,
            30000,
            "30/06/2027",
            "em_execucao",
        ],
    ]
    wb = _planilha("Editais", cabecalho, linhas, "Editais culturais (dados agregados)")
    _xlsx_deterministico(wb, PASTA / "SIM_TIR_TUR_editais_cultura_2026.xlsx")


def main() -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEMENTE)
    gerar_boh(rng)
    gerar_cat(rng)
    gerar_visitacao(rng)
    gerar_eventos(rng)
    gerar_editais()
    arquivos = sorted(PASTA.rglob("SIM_TIR_TUR_*"))
    print(f"{len(arquivos)} arquivos em {PASTA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
