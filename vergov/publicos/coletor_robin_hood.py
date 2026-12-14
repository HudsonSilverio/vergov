"""
Coletor de dados da Lei Robin Hood (Fundacao Joao Pinheiro).

Baixa indices e transferencias mensais de ICMS por criterio via API JSON,
registra cada download como um envio no banco (com hash SHA-256)
e salva o JSON bruto para rastreabilidade.

API conferida em 14/12/2026 (nao documentada publicamente).
Cuidados: cache local, max 1 req/s, so leitura.

Padrao: caio-moliveira/sales-pipeline-project (extract.py separado)

Uso:
    from vergov.publicos.coletor_robin_hood import ColetorRobinHood

    coletor = ColetorRobinHood()
    envio_id = coletor.coletar_mes(municipio_id=808, ano=2026, mes=10)
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import httpx
import psycopg2
from dotenv import load_dotenv
from pydantic import BaseModel, field_validator

load_dotenv()

BASE_URL = "https://robin-hood-config.fjp.mg.gov.br/api"

# Pasta para salvar os arquivos originais baixados
PASTA_ORIGINAIS = Path(__file__).parent.parent.parent / "dados_teste" / "publico"

# Criterios que interessam a secretaria de Turismo, Cultura e Esporte
CRITERIOS_TURISMO = {"Turismo", "Patrimônio Cultural", "Esportes"}

# Intervalo minimo entre requisicoes (segundos)
_INTERVALO_REQUISICAO = 1.0
_ultima_requisicao: float = 0.0


def numero_br(texto: str) -> float:
    """Converte numero no formato brasileiro (13.633,27) para float."""
    if not texto or texto.strip() == "":
        return 0.0
    return float(texto.replace(".", "").replace(",", "."))


class TransferenciaICMS(BaseModel):
    """Contrato Pydantic para uma linha de transferencia."""

    municipio_id: int
    cod_ibge: str
    municipio: str
    ano: int
    mes: int
    criterio: str
    indice: float
    valor_rs: float
    fonte: str = "FJP - Lei Robin Hood"

    @field_validator("valor_rs", mode="before")
    @classmethod
    def converter_valor(cls, v: str | float) -> float:
        if isinstance(v, str):
            return numero_br(v)
        return v

    @field_validator("indice", mode="before")
    @classmethod
    def converter_indice(cls, v: str | float) -> float:
        if isinstance(v, str):
            return numero_br(v)
        return v


def _conectar():
    """Cria conexao com o Postgres."""
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )


def _calcular_hash(conteudo: bytes) -> str:
    """Calcula SHA-256 do conteudo."""
    return hashlib.sha256(conteudo).hexdigest()


def _rate_limit():
    """Garante intervalo minimo entre requisicoes."""
    global _ultima_requisicao
    agora = time.monotonic()
    espera = _INTERVALO_REQUISICAO - (agora - _ultima_requisicao)
    if espera > 0:
        time.sleep(espera)
    _ultima_requisicao = time.monotonic()


class ColetorRobinHood:
    """Coletor de dados da Lei Robin Hood (FJP)."""

    def __init__(self):
        self.client = httpx.Client(
            timeout=30.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://robin-hood.fjp.mg.gov.br/",
                "Accept": "application/json",
            },
        )

    def _baixar(self, endpoint: str) -> dict:
        """Faz GET na API com rate limiting e retorna o JSON."""
        _rate_limit()
        url = f"{BASE_URL}/{endpoint}"
        resposta = self.client.get(url)
        resposta.raise_for_status()
        return resposta.json()

    def listar_municipios(self) -> list[dict]:
        """Lista municipios disponiveis na API."""
        return self._baixar("municipios")

    def _registrar_envio(
        self,
        dados_brutos: dict,
        nome_arquivo: str,
        cod_ibge: str,
    ) -> int | None:
        """Salva JSON bruto e registra envio. Retorna envio_id ou None se duplicado."""
        conteudo = json.dumps(dados_brutos, ensure_ascii=False, sort_keys=True).encode("utf-8")
        hash_sha256 = _calcular_hash(conteudo)

        PASTA_ORIGINAIS.mkdir(parents=True, exist_ok=True)
        caminho = PASTA_ORIGINAIS / nome_arquivo
        caminho.write_bytes(conteudo)

        conexao = _conectar()
        try:
            cursor = conexao.cursor()

            cursor.execute(
                "SELECT envio_id FROM bruta.envios WHERE hash_sha256 = %s;",
                (hash_sha256,),
            )
            existente = cursor.fetchone()
            if existente:
                print(f"  Arquivo ja existe (envio_id={existente[0]}). Ignorando.")
                return None

            cursor.execute(
                """
                INSERT INTO bruta.envios
                    (origem, fonte, secretaria, cod_ibge, nome_arquivo,
                     hash_sha256, tamanho_bytes, status, regra_id, enviado_por)
                VALUES
                    ('publica', 'fjp_robin_hood', %s, %s, %s, %s, %s,
                     'processado', 'fjp_robin_hood_valores_mes', 'coletor_robin_hood')
                RETURNING envio_id;
                """,
                (
                    "cultura_turismo",
                    cod_ibge,
                    nome_arquivo,
                    hash_sha256,
                    len(conteudo),
                ),
            )
            envio_id = cursor.fetchone()[0]
            conexao.commit()
            print(f"  Envio registrado: id={envio_id}, {len(conteudo)} bytes")
            return envio_id

        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def _extrair_transferencias(
        self,
        dados: dict,
        municipio_id: int,
        cod_ibge: str,
        ano: int,
        mes: int,
    ) -> list[TransferenciaICMS]:
        """Extrai e valida transferencias dos criterios de interesse."""
        valores = dados.get("valores", {})
        transferencias = valores.get("transferencias", [])
        indices = valores.get("indices", [])

        # Mapeia nome do criterio -> indice
        mapa_indices: dict[str, str] = {}
        for idx in indices:
            mapa_indices[idx.get("nome", "")] = idx.get("valor", "0")

        resultado = []
        for t in transferencias:
            nome = t.get("nome", "")
            if nome not in CRITERIOS_TURISMO:
                continue

            resultado.append(
                TransferenciaICMS(
                    municipio_id=municipio_id,
                    cod_ibge=cod_ibge,
                    municipio=t.get("municipio", ""),
                    ano=ano,
                    mes=mes,
                    criterio=nome,
                    indice=mapa_indices.get(nome, "0"),
                    valor_rs=t.get("valor", "0"),
                )
            )

        return resultado

    def _carregar_banco(
        self,
        envio_id: int,
        registros: list[TransferenciaICMS],
    ) -> int:
        """Insere registros validados na tabela tratada.repasse_icms."""
        if not registros:
            return 0

        conexao = _conectar()
        try:
            cursor = conexao.cursor()
            inseridos = 0

            for r in registros:
                cursor.execute(
                    """
                    INSERT INTO tratada.repasse_icms
                        (envio_id, cod_ibge, ano, mes, criterio,
                         indice, valor_rs, fonte)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (cod_ibge, ano, mes, criterio)
                    DO UPDATE SET
                        envio_id = EXCLUDED.envio_id,
                        indice = EXCLUDED.indice,
                        valor_rs = EXCLUDED.valor_rs,
                        atualizado_em = now();
                    """,
                    (
                        envio_id,
                        r.cod_ibge,
                        r.ano,
                        r.mes,
                        r.criterio,
                        r.indice,
                        r.valor_rs,
                        r.fonte,
                    ),
                )
                inseridos += 1

            conexao.commit()
            print(f"  {inseridos} registros carregados em tratada.repasse_icms")
            return inseridos

        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def coletar_mes(
        self,
        municipio_id: int,
        ano: int,
        mes: int,
        cod_ibge: str = "3168804",
    ) -> int | None:
        """Coleta dados de um mes especifico.

        Args:
            municipio_id: ID interno na API (Tiradentes = 808)
            ano: Ano (ex: 2026)
            mes: Mes (1 a 12)
            cod_ibge: Codigo IBGE do municipio (default: Tiradentes)

        Returns:
            envio_id ou None se ja existia (hash duplicado)
        """
        print(f"Coletando Robin Hood: municipio={municipio_id}, {mes:02d}/{ano}...")

        dados = self._baixar(f"valores/mes/{mes}/ano/{ano}/municipio/{municipio_id}/ordenado")

        nome_arquivo = f"fjp_robin_hood_{cod_ibge}_{ano}_{mes:02d}.json"
        envio_id = self._registrar_envio(dados, nome_arquivo, cod_ibge)

        if envio_id is None:
            return None

        registros = self._extrair_transferencias(dados, municipio_id, cod_ibge, ano, mes)
        self._carregar_banco(envio_id, registros)

        return envio_id

    def coletar_ano(
        self,
        municipio_id: int,
        ano: int,
        cod_ibge: str = "3168804",
    ) -> list[int]:
        """Coleta todos os meses de um ano.

        Returns:
            Lista de envio_ids criados
        """
        print(f"\n=== Coleta Robin Hood: {cod_ibge}, ano {ano} ===\n")
        envios = []

        for mes in range(1, 13):
            try:
                envio_id = self.coletar_mes(municipio_id, ano, mes, cod_ibge)
                if envio_id:
                    envios.append(envio_id)
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    print(f"  Mes {mes:02d}/{ano}: sem dados (404)")
                else:
                    print(f"  Mes {mes:02d}/{ano}: erro HTTP {e.response.status_code}")

        print(f"\n=== Concluido: {len(envios)} envios registrados ===")
        return envios

    def coletar_tiradentes(
        self,
        anos: list[int] | None = None,
    ) -> list[int]:
        """Atalho para coletar dados de Tiradentes (municipio_id=808, ibge=3168804)."""
        anos = anos or [2024, 2025, 2026]
        envios = []
        for ano in anos:
            envios.extend(
                self.coletar_ano(
                    municipio_id=808,
                    ano=ano,
                    cod_ibge="3168804",
                )
            )
        return envios


if __name__ == "__main__":
    coletor = ColetorRobinHood()
    coletor.coletar_tiradentes()
