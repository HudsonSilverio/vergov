"""
Coletor do Cadastur (Ministerio do Turismo) pela API CKAN.

Para cada conjunto de pessoa juridica, baixa o recurso mais recente (um XLSX
por trimestre, Brasil inteiro) e registra como envio com o trimestre no nome
(cadastur_<conjunto>_<AAAA>T<N>.xlsx). A regra regras/publico/cadastur/
prestadores.yaml le so MG e so as colunas permitidas (decisao 007).

O conjunto de guias de turismo (pessoa fisica) nunca e baixado.

Uso:
    from vergov.publicos.cadastur import ColetorCadastur

    ColetorCadastur().coletar_todos()
"""

from __future__ import annotations

import re

import httpx

from vergov.ingestao.ingestao import registrar_envio

BASE_URL = "https://dados.turismo.gov.br/api/3/action"

# Conjuntos de pessoa fisica: nunca coletar (LGPD).
CONJUNTOS_PROIBIDOS = ("guia-turismo", "guia-de-turismo")

_TRIMESTRES = {"primeiro": 1, "segundo": 2, "terceiro": 3, "quarto": 4}


def trimestre_do_recurso(nome: str) -> str | None:
    """'Terceiro Trimestre 2026' -> '2026T3'; 'Quarto Trimestre de 2024' -> '2024T4'."""
    texto = nome.lower()
    ano = re.search(r"(20\d{2})", texto)
    for palavra, numero in _TRIMESTRES.items():
        if palavra in texto and ano:
            return f"{ano[1]}T{numero}"
    return None


def _slug(nome: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", nome.lower()).strip("_")[:40]


class ColetorCadastur:
    def __init__(self, cliente: httpx.Client | None = None):
        self.client = cliente or httpx.Client(
            timeout=300.0, follow_redirects=True, headers={"User-Agent": "vergov-coletor"}
        )

    def listar_conjuntos(self) -> list[dict]:
        resposta = self.client.get(
            f"{BASE_URL}/package_search", params={"q": "cadastur", "rows": 100}
        )
        resposta.raise_for_status()
        return resposta.json()["result"]["results"]

    def coletar_todos(self) -> list[int]:
        """Baixa o trimestre mais recente de cada conjunto PJ. Devolve envios novos."""
        novos = []
        for conjunto in self.listar_conjuntos():
            nome = conjunto["name"]
            if any(proibido in nome for proibido in CONJUNTOS_PROIBIDOS):
                continue
            envio_id = self._coletar_conjunto(conjunto)
            if envio_id:
                novos.append(envio_id)
        return novos

    def _coletar_conjunto(self, conjunto: dict) -> int | None:
        recursos = [
            r
            for r in conjunto.get("resources", [])
            if (r.get("format") or "").upper() in ("XLSX", "XLS")
            and trimestre_do_recurso(r.get("name") or "")
        ]
        if not recursos:
            return None
        recurso = max(recursos, key=lambda r: trimestre_do_recurso(r["name"]))
        trimestre = trimestre_do_recurso(recurso["name"])
        resposta = self.client.get(recurso["url"])
        resposta.raise_for_status()
        resultado = registrar_envio(
            conteudo=resposta.content,
            nome_arquivo=f"cadastur_{_slug(conjunto['name'])}_{trimestre}.xlsx",
            origem="publica",
            fonte="cadastur",
            enviado_por="coletor_cadastur",
        )
        print(f"  {conjunto['name']} {trimestre}: {resultado.situacao}", flush=True)
        return resultado.envio_id if resultado.novo else None
