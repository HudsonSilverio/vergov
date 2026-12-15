"""
Monta o texto de 5 partes de um alerta (o que, quanto, onde, quem age,
proximo passo) a partir de config/alertas_turismo.yaml e dos numeros que o
dbt calculou (pronta.alertas_turismo.parametros).

Usado pelo painel e pelo boletim mensal: o mesmo alerta tem o mesmo texto
em qualquer lugar.
"""

from __future__ import annotations

import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import yaml

ARQUIVO = Path(__file__).resolve().parent.parent.parent / "config" / "alertas_turismo.yaml"

NIVEIS = {"critico": 0, "atencao": 1, "informativo": 2}

_CAMPOS_REAIS = {"valor_atual", "valor_anterior", "total_comparado", "custo_pp", "mediana_pp"}


@lru_cache(maxsize=1)
def carregar_textos() -> dict:
    with open(ARQUIVO, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _br(valor: float, casas: int = 2) -> str:
    texto = f"{float(valor):,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _parametros(alerta: dict) -> dict:
    bruto = alerta.get("parametros") or {}
    if isinstance(bruto, str):
        bruto = json.loads(bruto)
    params = dict(bruto)
    for campo in _CAMPOS_REAIS:
        if params.get(campo) is not None:
            params[campo] = _br(params[campo])
    for campo in ("variacao", "valor", "media"):
        if params.get(campo) is not None:
            params[campo] = _br(params[campo], 1)
    if params.get("ano") is not None:
        params["ano_anterior"] = int(params["ano"]) - 1
    if params.get("criterio"):
        params["orgao"] = (
            carregar_textos().get("orgaos", {}).get(params["criterio"], "orgao responsavel")
        )
    return params


def montar(alerta: dict) -> dict:
    """Devolve o alerta com as 5 partes em texto, prontas para a tela ou o PDF."""
    modelo = carregar_textos()["alertas"].get(alerta["tipo"], {})
    valores = defaultdict(lambda: "?", _parametros(alerta))
    partes = {
        chave: str(modelo.get(chave, "")).format_map(valores)
        for chave in ("titulo", "o_que", "quanto", "onde", "quem_age", "proximo_passo")
    }
    return {
        **partes,
        "tipo": alerta["tipo"],
        "nivel": alerta["nivel"],
        "simulado": bool(alerta.get("simulado")),
        "fonte": alerta.get("fonte", ""),
        "historico": bool(_parametros(alerta).get("historico")),
    }


def ordenar(alertas: list[dict]) -> list[dict]:
    """Critico primeiro; historico por ultimo."""
    return sorted(alertas, key=lambda a: (a["historico"], NIVEIS.get(a["nivel"], 9)))
