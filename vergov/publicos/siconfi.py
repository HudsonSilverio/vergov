"""
Coletor de dados publicos do SICONFI (Tesouro Nacional).

Baixa relatorios fiscais (RREO, RGF, DCA) de municipios via API REST,
registra cada download como um envio no banco (com hash SHA-256)
e salva o JSON original para rastreabilidade.

Padrao: caio-moliveira/sales-pipeline-project (extract.py separado)

Uso:
    from vergov.publicos.siconfi import ColetorSiconfi

    coletor = ColetorSiconfi()
    envio_id = coletor.coletar_rreo(cod_ibge="3162500", exercicio=2024, periodo=6)
"""

import hashlib
import json
import os
from pathlib import Path

import httpx
import psycopg2
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"

# Pasta para salvar os arquivos originais baixados
PASTA_ORIGINAIS = Path(__file__).parent.parent.parent / "dados_teste" / "publico"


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
    """Calcula SHA-256 do conteudo do arquivo."""
    return hashlib.sha256(conteudo).hexdigest()


class ColetorSiconfi:
    """Coletor de dados do SICONFI."""

    def __init__(self):
        self.client = httpx.Client(timeout=30.0)

    def _baixar(self, endpoint: str, params: dict) -> list[dict]:
        """Faz GET na API e retorna a lista de registros."""
        url = f"{BASE_URL}/{endpoint}"
        resposta = self.client.get(url, params=params)
        resposta.raise_for_status()

        dados = resposta.json()
        # A API retorna {"items": [...]} ou diretamente [...]
        if isinstance(dados, dict) and "items" in dados:
            return dados["items"]
        if isinstance(dados, list):
            return dados
        return []

    def _registrar_envio(
        self,
        dados: list[dict],
        fonte: str,
        cod_ibge: str,
        nome_arquivo: str,
    ) -> int | None:
        """Salva o arquivo original e registra o envio no banco.

        Retorna o envio_id ou None se o arquivo ja existia (hash duplicado).
        """
        # Serializa pra calcular hash e salvar
        conteudo = json.dumps(dados, ensure_ascii=False, sort_keys=True).encode("utf-8")
        hash_sha256 = _calcular_hash(conteudo)

        # Salva arquivo original em disco
        PASTA_ORIGINAIS.mkdir(parents=True, exist_ok=True)
        caminho = PASTA_ORIGINAIS / nome_arquivo
        caminho.write_bytes(conteudo)

        # Registra no banco
        conexao = _conectar()
        try:
            cursor = conexao.cursor()

            # Verifica se hash ja existe
            cursor.execute(
                "SELECT envio_id FROM bruta.envios WHERE hash_sha256 = %s;",
                (hash_sha256,),
            )
            existente = cursor.fetchone()
            if existente:
                # Registra como repetido
                print(f"  Arquivo ja existe (envio_id={existente[0]}). Ignorando.")
                return None

            # Insere novo envio
            cursor.execute(
                """
                INSERT INTO bruta.envios
                    (origem, fonte, secretaria, cod_ibge, nome_arquivo,
                     hash_sha256, tamanho_bytes, status, enviado_por)
                VALUES
                    ('publica', %s, NULL, %s, %s, %s, %s, 'recebido', 'coletor_siconfi')
                RETURNING envio_id;
                """,
                (fonte, cod_ibge, nome_arquivo, hash_sha256, len(conteudo)),
            )
            envio_id = cursor.fetchone()[0]
            conexao.commit()
            print(
                f"  Envio registrado: id={envio_id}, {len(dados)} registros, {len(conteudo)} bytes"
            )
            return envio_id

        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def coletar_rreo(
        self,
        cod_ibge: str,
        exercicio: int,
        periodo: int,
        anexo: str = "RREO-Anexo 02",
    ) -> int | None:
        """Coleta RREO (execucao orcamentaria) de um municipio.

        Args:
            cod_ibge: Codigo IBGE do municipio (ex: '3162500')
            exercicio: Ano (ex: 2024)
            periodo: Bimestre (1 a 6)
            anexo: Anexo do RREO (default: Anexo 02 - despesa por funcao)

        Returns:
            envio_id ou None se ja existia
        """
        print(f"Coletando RREO {anexo} de {cod_ibge}, exercicio {exercicio}, bimestre {periodo}...")

        params = {
            "an_exercicio": exercicio,
            "nr_periodo": periodo,
            "co_tipo_demonstrativo": "RREO",
            "no_anexo": anexo,
            "id_ente": cod_ibge,
        }
        dados = self._baixar("rreo", params)

        if not dados:
            print("  Nenhum dado retornado pela API.")
            return None

        # Monta nome do arquivo descritivo
        anexo_limpo = anexo.replace(" ", "_").replace("-", "_").lower()
        nome = f"siconfi_rreo_{anexo_limpo}_{cod_ibge}_{exercicio}_bim{periodo}.json"

        fonte = f"siconfi_rreo_{anexo_limpo}"
        return self._registrar_envio(dados, fonte, cod_ibge, nome)

    def coletar_rgf(
        self,
        cod_ibge: str,
        exercicio: int,
        periodo: int,
        anexo: str = "RGF-Anexo 01",
        poder: str = "E",
    ) -> int | None:
        """Coleta RGF (gestao fiscal) de um municipio.

        Args:
            cod_ibge: Codigo IBGE do municipio
            exercicio: Ano (ex: 2024)
            periodo: Quadrimestre (1 a 3)
            anexo: Anexo do RGF (default: Anexo 01 - pessoal/RCL)
            poder: E=Executivo, L=Legislativo

        Returns:
            envio_id ou None se ja existia
        """
        print(
            f"Coletando RGF {anexo} de {cod_ibge}, exercicio {exercicio}, quadrimestre {periodo}..."
        )

        params = {
            "an_exercicio": exercicio,
            "in_periodicidade": "Q",
            "nr_periodo": periodo,
            "co_tipo_demonstrativo": "RGF",
            "no_anexo": anexo,
            "co_poder": poder,
            "id_ente": cod_ibge,
        }
        dados = self._baixar("rgf", params)

        if not dados:
            print("  Nenhum dado retornado pela API.")
            return None

        anexo_limpo = anexo.replace(" ", "_").replace("-", "_").lower()
        nome = f"siconfi_rgf_{anexo_limpo}_{cod_ibge}_{exercicio}_quad{periodo}.json"

        fonte = f"siconfi_rgf_{anexo_limpo}"
        return self._registrar_envio(dados, fonte, cod_ibge, nome)

    def coletar_dca(
        self,
        cod_ibge: str,
        exercicio: int,
        anexo: str = "DCA-Anexo I-E",
    ) -> int | None:
        """Coleta DCA (balanco anual) de um municipio.

        O Anexo I-E traz a despesa do ano por funcao e subfuncao
        (empenhada, liquidada, paga e restos a pagar).

        Args:
            cod_ibge: Codigo IBGE do municipio (ex: '3168804')
            exercicio: Ano (ex: 2025). Sai no ano seguinte.
            anexo: Anexo do DCA (default: Anexo I-E - despesa por funcao)

        Returns:
            envio_id ou None se ja existia ou se a API nao retornou dados
        """
        print(f"Coletando DCA {anexo} de {cod_ibge}, exercicio {exercicio}...")

        params = {
            "an_exercicio": exercicio,
            "no_anexo": anexo,
            "id_ente": cod_ibge,
        }
        dados = self._baixar("dca", params)

        if not dados:
            print("  Nenhum dado retornado pela API.")
            return None

        anexo_limpo = anexo.replace(" ", "_").replace("-", "_").lower()
        nome = f"siconfi_{anexo_limpo}_{cod_ibge}_{exercicio}.json"

        fonte = f"siconfi_{anexo_limpo}"
        return self._registrar_envio(dados, fonte, cod_ibge, nome)

    def coletar_municipio_completo(
        self,
        cod_ibge: str,
        exercicio: int = 2024,
    ) -> list[int]:
        """Coleta todos os relatorios de um municipio para um exercicio.

        Returns:
            Lista de envio_ids criados
        """
        print(f"\n=== Coleta completa: {cod_ibge}, exercicio {exercicio} ===\n")
        envios = []

        # RREO: 6 bimestres, Anexo 02 (despesa por funcao)
        for bimestre in range(1, 7):
            envio_id = self.coletar_rreo(cod_ibge, exercicio, bimestre)
            if envio_id:
                envios.append(envio_id)

        # RGF: 3 quadrimestres, Anexo 01 (pessoal/RCL)
        for quadrimestre in range(1, 4):
            envio_id = self.coletar_rgf(cod_ibge, exercicio, quadrimestre)
            if envio_id:
                envios.append(envio_id)

        print(f"\n=== Concluido: {len(envios)} envios registrados ===")
        return envios


if __name__ == "__main__":
    coletor = ColetorSiconfi()
    # Coleta dados de SJDR (piloto)
    coletor.coletar_municipio_completo("3162500", 2024)
