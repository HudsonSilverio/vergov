"""
Contrato do arquivo de textos da pagina ISO 37120 (config/iso_cultura_turismo.yaml).

Os numeros vem do dbt; o YAML so traz o que a secretaria ja faz e como
completar o que falta (decisao 023). O contrato garante que o arquivo
tem os campos que o painel usa.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

ARQUIVO = Path(__file__).resolve().parent.parent.parent / "config" / "iso_cultura_turismo.yaml"


class RecomendacaoIso(BaseModel):
    """Textos de um indicador ISO na pagina da secretaria."""

    ja_feito: str = Field(min_length=1)
    falta: str = ""
    responsavel: str = Field(min_length=1)
    passos: list[str] = Field(min_length=1)
    fontes: list[str] = Field(min_length=1)


class TextosIso(BaseModel):
    """Arquivo inteiro: norma, introducao e um bloco por indicador_id."""

    norma: str = Field(min_length=1)
    introducao: str = Field(min_length=1)
    indicadores: dict[str, RecomendacaoIso]


@lru_cache(maxsize=1)
def carregar_textos_iso(arquivo: Path = ARQUIVO) -> TextosIso:
    """Le e valida o YAML. Erro de campo aparece na hora, nao na tela."""
    with open(arquivo, encoding="utf-8") as f:
        return TextosIso.model_validate(yaml.safe_load(f))
