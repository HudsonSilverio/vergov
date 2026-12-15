"""
Coletor da Lei Robin Hood (Fundacao Joao Pinheiro): ICMS por criterio.

Baixa o JSON mensal de um municipio e registra como envio (ingestao: hash +
original guardado). Quem le, valida e carrega e o processador, com a regra
regras/publico/fjp_robin_hood/valores_mes.yaml e o contrato RepasseICMS
(regra 1: nada entra no banco por fora do processador).

API conferida em 14/12/2026 (nao documentada publicamente). Cuidados da
demo, secao 4.1: so leitura, no maximo 1 requisicao por segundo e cache local.

Uso:
    from vergov.publicos.coletor_robin_hood import ColetorRobinHood

    coletor = ColetorRobinHood()
    coletor.coletar_mes(cod_ibge="3168804", ano=2026, mes=10)
    coletor.coletar_periodo("3168804", anos=[2024, 2025, 2026])
"""

from __future__ import annotations

import json
import time
from datetime import date

import httpx

from vergov.ingestao.ingestao import RAIZ, registrar_envio

BASE_URL = "https://robin-hood-config.fjp.mg.gov.br/api"
FONTE = "fjp_robin_hood"
PASTA_CACHE = RAIZ / "armazenamento" / "cache"

# Intervalo minimo entre requisicoes (segundos)
_INTERVALO_REQUISICAO = 1.0
_ultima_requisicao: float = 0.0


def _rate_limit() -> None:
    """Garante no maximo 1 requisicao por segundo."""
    global _ultima_requisicao
    espera = _INTERVALO_REQUISICAO - (time.monotonic() - _ultima_requisicao)
    if espera > 0:
        time.sleep(espera)
    _ultima_requisicao = time.monotonic()


def nome_arquivo_mes(cod_ibge: str, ano: int, mes: int) -> str:
    """Nome do envio. A regra YAML tira o cod_ibge daqui (campos_do_nome)."""
    return f"fjp_robin_hood_{cod_ibge}_{ano}_{mes:02d}.json"


class ColetorRobinHood:
    """Coletor de dados da Lei Robin Hood (FJP)."""

    def __init__(self, cliente: httpx.Client | None = None):
        self.client = cliente or httpx.Client(
            timeout=30.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://robin-hood.fjp.mg.gov.br/",
                "Accept": "application/json",
            },
        )
        self._municipios: list[dict] | None = None

    def _baixar(self, endpoint: str) -> dict | list:
        """GET na API com limite de requisicoes."""
        _rate_limit()
        resposta = self.client.get(f"{BASE_URL}/{endpoint}")
        resposta.raise_for_status()
        return resposta.json()

    def listar_municipios(self) -> list[dict]:
        """Municipios da API (id interno + IBGE de 6 digitos), com cache local."""
        if self._municipios is not None:
            return self._municipios
        cache = PASTA_CACHE / "fjp_robin_hood_municipios.json"
        if cache.exists():
            self._municipios = json.loads(cache.read_text(encoding="utf-8"))
            return self._municipios
        dados = self._baixar("municipios")
        lista = dados if isinstance(dados, list) else dados.get("data", dados)
        PASTA_CACHE.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(lista, ensure_ascii=False), encoding="utf-8")
        self._municipios = lista
        return lista

    def municipio_id(self, cod_ibge: str) -> int:
        """Id interno da FJP a partir do codigo IBGE de 7 digitos."""
        ibge6 = str(cod_ibge)[:6]
        for municipio in self.listar_municipios():
            if str(municipio.get("ibge6") or municipio.get("ibge") or "")[:6] == ibge6:
                return int(municipio["id"])
        raise ValueError(f"Municipio {cod_ibge} nao encontrado na API da FJP")

    def coletar_mes(self, cod_ibge: str, ano: int, mes: int) -> int | None:
        """Baixa um mes e registra como envio. None se ja coletado ou sem dados."""
        municipio_id = self.municipio_id(cod_ibge)
        try:
            dados = self._baixar(f"valores/mes/{mes}/ano/{ano}/municipio/{municipio_id}/ordenado")
        except httpx.HTTPStatusError as erro:
            if erro.response.status_code == 404:
                return None
            raise
        transferencias = ((dados or {}).get("valores") or {}).get("transferencias") or []
        if not transferencias:
            return None

        conteudo = json.dumps(dados, ensure_ascii=False, sort_keys=True).encode("utf-8")
        resultado = registrar_envio(
            conteudo=conteudo,
            nome_arquivo=nome_arquivo_mes(cod_ibge, ano, mes),
            origem="publica",
            fonte=FONTE,
            enviado_por="coletor_robin_hood",
            cod_ibge=cod_ibge,
        )
        return resultado.envio_id if resultado.novo else None

    def coletar_periodo(self, cod_ibge: str, anos: list[int], ate: date | None = None) -> list[int]:
        """Coleta todos os meses dos anos pedidos, ate o mes anterior a 'ate'."""
        ate = ate or date.today()
        envios = []
        for ano in anos:
            for mes in range(1, 13):
                if (ano, mes) >= (ate.year, ate.month):
                    break
                envio_id = self.coletar_mes(cod_ibge, ano, mes)
                if envio_id:
                    envios.append(envio_id)
        return envios


if __name__ == "__main__":
    novos = ColetorRobinHood().coletar_periodo("3168804", anos=[2024, 2025, 2026])
    print(f"{len(novos)} envio(s) novo(s). Rode: uv run python -m vergov.processador")
