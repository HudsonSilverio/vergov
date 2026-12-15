"""
Catalogo dos indicadores da area de turismo (demo, secao 7: TUR01 a TUR15).

Cada indicador diz de onde vem a serie (funcao de vergov.consultas), se e
real, simulado ou calculado, a formula e a fonte. A pagina padrao de
indicador, a Visao Geral e o boletim usam este catalogo.

Regra da demo (secao 11): indicador que usa dado simulado herda o rotulo
"simulado"; estimativa sempre mostra a formula.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from vergov.consultas.consultas import Consultas


@dataclass(frozen=True)
class Indicador:
    codigo: str
    nome: str
    tipo: str  # real | simulado | calculado
    unidade: str  # R$ | % | pessoas | pontos | unidades | R$/R$
    periodicidade: str  # mensal | anual
    agregacao: str  # soma | media | ultimo (como o ano resume os meses)
    formula: str
    fonte: str
    serie: Callable[[Consultas], pd.DataFrame]  # colunas: periodo (date ou int), valor
    aviso: str = ""


def _mensal(df: pd.DataFrame, coluna_data: str, coluna_valor: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["periodo", "valor"])
    saida = df[[coluna_data, coluna_valor]].rename(
        columns={coluna_data: "periodo", coluna_valor: "valor"}
    )
    saida["periodo"] = pd.to_datetime(saida["periodo"])
    return saida.groupby("periodo", as_index=False)["valor"].sum()


def _tur01(c: Consultas) -> pd.DataFrame:
    return _mensal(c.icms_total_mensal(), "ano_mes", "icms_area_rs")


def _tur02(c: Consultas) -> pd.DataFrame:
    df = c.icms_total_mensal()
    if df.empty:
        return pd.DataFrame(columns=["periodo", "valor"])
    df["valor"] = (df["icms_area_rs"] / df["icms_total_rs"] * 100).round(2)
    return _mensal(df, "ano_mes", "valor")


def _tur04(c: Consultas) -> pd.DataFrame:
    df = c.comparativo_patrimonio()
    mun = c.municipio()
    if df.empty or mun.empty:
        return pd.DataFrame(columns=["periodo", "valor"])
    df = df[df["cod_ibge"] == mun.iloc[0]["cod_ibge"]]
    return df.rename(columns={"exercicio": "periodo", "pontuacao_total": "valor"})[
        ["periodo", "valor"]
    ]


def _gasto(c: Consultas) -> pd.DataFrame:
    df = c.comparativo_gasto_area()
    mun = c.municipio()
    if df.empty or mun.empty:
        return pd.DataFrame(columns=["exercicio", "total_empenhado"])
    return df[df["cod_ibge"] == mun.iloc[0]["cod_ibge"]]


def _tur05(c: Consultas) -> pd.DataFrame:
    return _gasto(c).rename(columns={"exercicio": "periodo", "total_empenhado": "valor"})[
        ["periodo", "valor"]
    ]


def _tur06(c: Consultas) -> pd.DataFrame:
    gasto = _gasto(c).set_index("exercicio")["total_empenhado"]
    icms = _tur01(c)
    if icms.empty or gasto.empty:
        return pd.DataFrame(columns=["periodo", "valor"])
    icms["ano"] = icms["periodo"].dt.year
    por_ano = icms.groupby("ano")["valor"].sum()
    comum = [a for a in por_ano.index if a in gasto.index and gasto[a]]
    return pd.DataFrame(
        {"periodo": comum, "valor": [round(por_ano[a] / gasto[a], 2) for a in comum]}
    )


def _ocupacao(coluna: str) -> Callable[[Consultas], pd.DataFrame]:
    def serie(c: Consultas) -> pd.DataFrame:
        return _mensal(c.ocupacao_mensal(), "ano_mes", coluna)

    return serie


def _tur10(c: Consultas) -> pd.DataFrame:
    return _mensal(c.atendimentos_cat(), "ano_mes", "quantidade")


def _tur11(c: Consultas) -> pd.DataFrame:
    return _mensal(c.visitacao(), "ano_mes", "visitantes")


def _tur12(c: Consultas) -> pd.DataFrame:
    df = c.eventos()
    if df.empty:
        return pd.DataFrame(columns=["periodo", "valor"])
    df = df.dropna(subset=["custo_por_participante"])
    return (
        df.groupby("exercicio", as_index=False)["custo_por_participante"]
        .median()
        .rename(columns={"exercicio": "periodo", "custo_por_participante": "valor"})
    )


def _tur13(c: Consultas) -> pd.DataFrame:
    df = c.comparativo_emprego()
    mun = c.municipio()
    if df.empty or mun.empty:
        return pd.DataFrame(columns=["periodo", "valor"])
    return _mensal(df[df["cod_ibge"] == mun.iloc[0]["cod_ibge"]], "ano_mes", "saldo")


def _tur14(c: Consultas) -> pd.DataFrame:
    df = c.comparativo_oferta()
    mun = c.municipio()
    if df.empty or mun.empty:
        return pd.DataFrame(columns=["periodo", "valor"])
    return _mensal(df[df["cod_ibge"] == mun.iloc[0]["cod_ibge"]], "data_referencia", "quantidade")


def _tur15(c: Consultas) -> pd.DataFrame:
    df = c.editais()
    if df.empty or "pct_pago" not in df:
        return pd.DataFrame(columns=["periodo", "valor"])
    df = df.dropna(subset=["valor_pago"])
    agrupado = df.groupby("exercicio").agg(pago=("valor_pago", "sum"), total=("valor_total", "sum"))
    agrupado["valor"] = (agrupado["pago"] / agrupado["total"] * 100).round(1)
    return agrupado.reset_index().rename(columns={"exercicio": "periodo"})[["periodo", "valor"]]


FJP = "Fundacao Joao Pinheiro - Lei Robin Hood"
KIT = "Kit simulado da secretaria (SIM_)"

INDICADORES: dict[str, Indicador] = {
    i.codigo: i
    for i in [
        Indicador(
            "TUR01",
            "ICMS da area (Turismo + Patrimonio Cultural + Esportes)",
            "real",
            "R$",
            "mensal",
            "soma",
            "soma dos tres criterios no periodo",
            FJP,
            _tur01,
        ),
        Indicador(
            "TUR02",
            "Participacao da area no ICMS do municipio",
            "real",
            "%",
            "mensal",
            "media",
            "TUR01 / ICMS total registrado na FJP x 100",
            FJP,
            _tur02,
        ),
        Indicador(
            "TUR04",
            "Pontuacao no ICMS Patrimonio Cultural",
            "real",
            "pontos",
            "anual",
            "ultimo",
            "pontuacao definitiva do exercicio",
            "IEPHA-MG, pontuacao definitiva",
            _tur04,
        ),
        Indicador(
            "TUR05",
            "Gasto municipal da area (empenhado)",
            "real",
            "R$",
            "anual",
            "soma",
            "funcoes 13 (Cultura) e 27 (Desporto e Lazer) + subfuncao 23.695",
            "SICONFI, DCA Anexo I-E",
            _tur05,
        ),
        Indicador(
            "TUR06",
            "Repasse de ICMS da area por real gasto na area",
            "calculado",
            "R$/R$",
            "anual",
            "ultimo",
            "TUR01 / TUR05",
            "FJP e SICONFI",
            _tur06,
            aviso="Comparacao, nao causa: o gasto nao gera o repasse sozinho.",
        ),
        Indicador(
            "TUR07",
            "Ocupacao das pousadas",
            "simulado",
            "%",
            "mensal",
            "media",
            "UH-dia ocupadas / UH-dia disponiveis (amostra do BOH)",
            KIT,
            _ocupacao("taxa_ocupacao"),
        ),
        Indicador(
            "TUR08",
            "Diaria media",
            "simulado",
            "R$",
            "mensal",
            "media",
            "receita de hospedagem / diarias vendidas",
            KIT,
            _ocupacao("diaria_media"),
        ),
        Indicador(
            "TUR09",
            "Hospedes estimados no municipio",
            "calculado",
            "pessoas",
            "mensal",
            "soma",
            "hospedes da amostra x (UHs no Cadastur / UHs da amostra)",
            f"{KIT} e Cadastur",
            _ocupacao("hospedes_estimados"),
            aviso="Estimativa: supoe que as pousadas fora da amostra se comportam igual.",
        ),
        Indicador(
            "TUR10",
            "Atendimentos no CAT",
            "simulado",
            "pessoas",
            "mensal",
            "soma",
            "soma dos atendimentos diarios",
            KIT,
            _tur10,
        ),
        Indicador(
            "TUR11",
            "Visitacao aos atrativos",
            "simulado",
            "pessoas",
            "mensal",
            "soma",
            "soma dos visitantes por atrativo",
            KIT,
            _tur11,
        ),
        Indicador(
            "TUR12",
            "Custo por participante de evento (mediana)",
            "simulado",
            "R$",
            "anual",
            "ultimo",
            "custo para a prefeitura / publico",
            KIT,
            _tur12,
        ),
        Indicador(
            "TUR13",
            "Empregos formais no turismo (saldo)",
            "real",
            "pessoas",
            "mensal",
            "soma",
            "admissoes - desligamentos nas atividades do turismo (CNAE)",
            "Novo CAGED / MTE",
            _tur13,
        ),
        Indicador(
            "TUR14",
            "Oferta cadastrada no Cadastur",
            "real",
            "unidades",
            "mensal",
            "ultimo",
            "prestadores PJ cadastrados (todas as atividades)",
            "Cadastur / Ministerio do Turismo",
            _tur14,
        ),
        Indicador(
            "TUR15",
            "Editais culturais: valor pago / valor total",
            "simulado",
            "%",
            "anual",
            "ultimo",
            "valor pago / valor total x 100",
            KIT,
            _tur15,
        ),
    ]
}
