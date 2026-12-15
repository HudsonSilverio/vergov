"""
Leitura de tabelas em PDF com texto (pdfplumber). PDF escaneado esta fora
do escopo (OCR, CLAUDE.md).

A regra YAML diz como a tabela esta organizada:

    leitura:
      tabela_pdf:
        colunas: [municipio, politica_cultural, ...]  # nome de cada coluna, na ordem
        linha_valida:                                 # so linhas de dado (pula cabecalho)
          campo: pontuacao_total
          regex: '^\\d+,\\d{2}$'

Cada linha volta com a pagina e a posicao na tabela (regra 3: origem).
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import pdfplumber


def _limpar(celula: str | None) -> str | None:
    if celula is None:
        return None
    texto = " ".join(str(celula).split())
    return texto or None


def ler_tabelas_pdf(caminho: Path, leitura: dict) -> Iterator[tuple[int, str, dict]]:
    """Devolve (numero_da_linha_na_tabela, 'pagina N', registro) de cada linha valida."""
    conf = leitura.get("tabela_pdf") or {}
    colunas = conf.get("colunas")
    if not colunas:
        raise ValueError("Regra de PDF sem 'leitura.tabela_pdf.colunas'")
    valida = conf.get("linha_valida") or {}
    padrao = re.compile(valida["regex"]) if valida.get("regex") else None

    with pdfplumber.open(caminho) as pdf:
        for numero_pagina, pagina in enumerate(pdf.pages, start=1):
            for tabela in pagina.extract_tables():
                for numero_linha, linha in enumerate(tabela, start=1):
                    if len(linha) != len(colunas):
                        continue
                    registro = {
                        coluna: _limpar(celula)
                        for coluna, celula in zip(colunas, linha, strict=True)
                    }
                    if padrao and not padrao.match(registro.get(valida["campo"]) or ""):
                        continue
                    yield numero_linha, f"pagina {numero_pagina}", registro
