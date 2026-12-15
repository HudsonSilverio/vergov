"""
Gera transformacao/seeds/municipios_mg.csv com os 853 municipios de MG.

Fontes publicas do IBGE (conferidas em 15/12/2026, decisao 018):
- Nomes, codigos e microrregiao: API de localidades
  https://servicodados.ibge.gov.br/api/v1/localidades/estados/31/municipios
- Populacao: Censo 2022, SIDRA tabela 4709, variavel 93 (populacao residente)
  https://apisidra.ibge.gov.br/values/t/4709/n6/in%20n3%2031/v/93/p/2022

Uso (so quando quiser atualizar o seed):
    uv run python scripts/gerar_seed_municipios_mg.py
"""

from __future__ import annotations

import csv
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "transformacao" / "seeds" / "municipios_mg.csv"

URL_MUNICIPIOS = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/31/municipios"
URL_POPULACAO = "https://apisidra.ibge.gov.br/values/t/4709/n6/in%20n3%2031/v/93/p/2022"


def main() -> None:
    cliente = httpx.Client(timeout=60.0, headers={"User-Agent": "vergov-coletor"})
    municipios = cliente.get(URL_MUNICIPIOS).json()
    populacao_linhas = cliente.get(URL_POPULACAO).json()

    # SIDRA: a primeira linha e o cabecalho; D1C = codigo do municipio, V = valor
    populacao = {
        linha["D1C"]: int(linha["V"])
        for linha in populacao_linhas[1:]
        if linha.get("V", "").isdigit()
    }

    linhas = []
    for m in municipios:
        cod = str(m["id"])
        micro = (m.get("microrregiao") or {}).get("nome", "")
        linhas.append([cod, m["nome"], "MG", populacao.get(cod, ""), micro])
    linhas.sort(key=lambda linha: linha[0])

    with open(DESTINO, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow(["cod_ibge", "nome", "uf", "populacao", "microrregiao"])
        escritor.writerows(linhas)

    sem_pop = sum(1 for linha in linhas if linha[3] == "")
    print(f"{len(linhas)} municipios gravados em {DESTINO.name} ({sem_pop} sem populacao)")


if __name__ == "__main__":
    main()
