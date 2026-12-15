"""
Leitor generico guiado por regras YAML.

Le um arquivo (JSON, CSV, planilha) seguindo as instrucoes de um arquivo
de regras YAML. Extrai as linhas e grava em bruta.linhas_extraidas.

Padrao: FabioCantarimM/pdf-extractor (regras configuraveis)
        mas com YAML em vez de dicts Python (mais acessivel)

Uso:
    from vergov.leitor.leitor import Leitor

    leitor = Leitor()
    total = leitor.processar_envio(envio_id=1)
"""

import json
import os
from pathlib import Path

import pandas as pd
import psycopg2
import yaml
from dotenv import load_dotenv

load_dotenv()

PASTA_REGRAS = Path(__file__).parent.parent.parent / "regras"


def _conectar():
    """Cria conexao com o Postgres."""
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )


def carregar_regras() -> dict[str, dict]:
    """Carrega todas as regras YAML disponíveis, indexadas por id."""
    regras = {}
    for arquivo in PASTA_REGRAS.rglob("*.yaml"):
        with open(arquivo, encoding="utf-8") as f:
            regra = yaml.safe_load(f)
            if regra and "id" in regra:
                regras[regra["id"]] = regra
    return regras


def identificar_regra(dados: list[dict], regras: dict[str, dict]) -> dict | None:
    """Identifica qual regra se aplica ao arquivo, comparando a assinatura."""
    if not dados:
        return None

    primeiro = dados[0]

    for regra in regras.values():
        assinatura = regra.get("assinatura", {})
        campos_obrig = assinatura.get("campos_obrigatorios", [])
        identificador = assinatura.get("campo_identificador")

        # Regra sem nenhum criterio que o leitor entenda nunca reconhece
        # um arquivo sozinha (senao casaria com qualquer arquivo).
        if not campos_obrig and not identificador:
            continue

        # Verifica campos obrigatorios
        if not all(campo in primeiro for campo in campos_obrig):
            continue

        # Verifica campo identificador (ex: anexo = "RREO-Anexo 02")
        if identificador:
            campo = identificador["campo"]
            valor_esperado = identificador["valor"]
            if primeiro.get(campo) != valor_esperado:
                continue

        return regra

    return None


def _deve_ignorar(registro: dict, regra: dict) -> bool:
    """Verifica se a linha deve ser ignorada (totalizadores, etc.)."""
    for filtro in regra.get("ignorar_linhas", []):
        campo = filtro["campo"]
        valor = registro.get(campo, "")
        if valor and any(termo in str(valor) for termo in filtro["contem"]):
            return True
    return False


def _ler_csv_auto(caminho: Path) -> pd.DataFrame:
    """Le CSV detectando o separador e encoding automaticamente.

    CSVs brasileiros costumam usar ponto-e-virgula (;) como separador
    e encoding Latin-1 (com acentos como ç, ã, é).
    Tenta UTF-8 primeiro, depois Latin-1.
    """
    for enc in ("utf-8-sig", "latin-1"):
        # Abordagem 1: deteccao automatica de separador
        try:
            df = pd.read_csv(caminho, sep=None, engine="python", encoding=enc)
            if len(df.columns) > 1:
                return df
        except Exception:
            pass

        # Abordagem 2: ponto-e-virgula (padrao brasileiro)
        try:
            df = pd.read_csv(caminho, sep=";", encoding=enc)
            if len(df.columns) > 1:
                return df
        except Exception:
            pass

        # Abordagem 3: virgula (padrao internacional)
        try:
            df = pd.read_csv(caminho, sep=",", encoding=enc)
            if len(df.columns) > 1:
                return df
        except Exception:
            pass

    # Ultimo recurso: latin-1 com virgula (latin-1 nunca falha na decodificacao)
    return pd.read_csv(caminho, sep=",", encoding="latin-1")


def _df_para_lista(df: pd.DataFrame) -> list[dict]:
    """Converte DataFrame para lista de dicts, trocando NaN por None."""
    registros = df.to_dict(orient="records")
    for reg in registros:
        for chave, valor in reg.items():
            try:
                if pd.isna(valor):
                    reg[chave] = None
            except (ValueError, TypeError):
                pass
    return registros


class Leitor:
    """Leitor generico que interpreta arquivos usando regras YAML."""

    def __init__(self):
        self.regras = carregar_regras()
        print(f"Leitor carregado com {len(self.regras)} regra(s): {list(self.regras.keys())}")

    def _ler_arquivo(self, caminho: str) -> list[dict]:
        """Le o conteudo do arquivo baseado no formato.

        Suporta JSON (SICONFI), CSV e Excel (planilhas da secretaria).
        """
        caminho = Path(caminho)

        if caminho.suffix == ".json":
            with open(caminho, encoding="utf-8") as f:
                dados = json.load(f)
                if isinstance(dados, dict) and "items" in dados:
                    return dados["items"]
                return dados

        if caminho.suffix == ".csv":
            df = _ler_csv_auto(caminho)
            return _df_para_lista(df)

        if caminho.suffix in (".xlsx", ".xls"):
            df = pd.read_excel(caminho)
            return _df_para_lista(df)

        raise ValueError(f"Formato nao suportado: {caminho.suffix}")

    def ler_bytes(self, nome_arquivo: str, conteudo: bytes) -> list[dict]:
        """Le conteudo de um arquivo a partir de bytes (upload).

        Salva em arquivo temporario, le e retorna lista de dicts.
        Util para preview antes de gravar no pipeline.
        """
        import tempfile

        sufixo = Path(nome_arquivo).suffix
        with tempfile.NamedTemporaryFile(suffix=sufixo, delete=False) as tmp:
            tmp.write(conteudo)
            tmp_path = tmp.name

        try:
            return self._ler_arquivo(tmp_path)
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    def processar_envio(self, envio_id: int) -> int:
        """Processa um envio: le o arquivo, identifica a regra, extrai linhas.

        Args:
            envio_id: ID do envio na tabela bruta.envios

        Returns:
            Numero de linhas extraidas
        """
        conexao = _conectar()
        try:
            cursor = conexao.cursor()

            # Busca dados do envio
            cursor.execute(
                "SELECT nome_arquivo, fonte, status FROM bruta.envios WHERE envio_id = %s;",
                (envio_id,),
            )
            envio = cursor.fetchone()
            if not envio:
                raise ValueError(f"Envio {envio_id} nao encontrado")

            nome_arquivo, fonte, status = envio

            if status != "recebido":
                print(f"  Envio {envio_id} ja foi processado (status={status}). Pulando.")
                return 0

            # Atualiza status para processando
            cursor.execute(
                "UPDATE bruta.envios SET status = 'processando', atualizado_em = now() "
                "WHERE envio_id = %s;",
                (envio_id,),
            )
            conexao.commit()

            # Le o arquivo
            pasta_publico = Path(__file__).parent.parent.parent / "dados_teste" / "publico"
            caminho = pasta_publico / nome_arquivo
            dados = self._ler_arquivo(caminho)

            if not dados:
                cursor.execute(
                    "UPDATE bruta.envios SET status = 'com_problema', "
                    "mensagem_erro = 'Arquivo vazio', atualizado_em = now() "
                    "WHERE envio_id = %s;",
                    (envio_id,),
                )
                conexao.commit()
                return 0

            # Identifica a regra
            regra = identificar_regra(dados, self.regras)
            if not regra:
                cursor.execute(
                    "UPDATE bruta.envios SET status = 'com_problema', "
                    "mensagem_erro = 'Nenhuma regra reconheceu este arquivo', "
                    "atualizado_em = now() "
                    "WHERE envio_id = %s;",
                    (envio_id,),
                )
                conexao.commit()
                print(f"  Nenhuma regra reconheceu o envio {envio_id}")
                return 0

            regra_id = regra["id"]
            regra_versao = regra["versao"]
            mapeamento = regra.get("mapeamento", {})

            print(f"  Regra identificada: {regra_id} v{regra_versao}")

            # Atualiza regra no envio
            cursor.execute(
                "UPDATE bruta.envios SET regra_id = %s, regra_versao = %s, atualizado_em = now() "
                "WHERE envio_id = %s;",
                (regra_id, regra_versao, envio_id),
            )

            # Extrai linhas
            linhas_inseridas = 0
            for i, registro in enumerate(dados):
                if _deve_ignorar(registro, regra):
                    continue

                # Aplica mapeamento: renomeia campos conforme a regra
                dados_mapeados = {}
                for campo_origem, campo_destino in mapeamento.items():
                    if campo_origem in registro:
                        dados_mapeados[campo_destino] = registro[campo_origem]

                # Campos que nao estao no mapeamento vao como estao
                for campo, valor in registro.items():
                    if campo not in mapeamento:
                        dados_mapeados[campo] = valor

                cursor.execute(
                    """
                    INSERT INTO bruta.linhas_extraidas
                        (envio_id, numero_linha, dados, regra_id, regra_versao)
                    VALUES (%s, %s, %s, %s, %s);
                    """,
                    (
                        envio_id,
                        i + 1,
                        json.dumps(dados_mapeados, ensure_ascii=False),
                        regra_id,
                        regra_versao,
                    ),
                )
                linhas_inseridas += 1

            # Atualiza status
            cursor.execute(
                "UPDATE bruta.envios SET status = 'aprovado', atualizado_em = now() "
                "WHERE envio_id = %s;",
                (envio_id,),
            )
            conexao.commit()
            print(f"  {linhas_inseridas} linhas extraidas do envio {envio_id}")
            return linhas_inseridas

        except Exception as erro:
            conexao.rollback()
            # Marca como com_problema
            try:
                cursor.execute(
                    "UPDATE bruta.envios SET status = 'com_problema', "
                    "mensagem_erro = %s, atualizado_em = now() WHERE envio_id = %s;",
                    (str(erro)[:500], envio_id),
                )
                conexao.commit()
            except Exception:
                pass
            raise
        finally:
            conexao.close()

    def processar_fila(self) -> int:
        """Processa todos os envios com status 'recebido'.

        Returns:
            Total de linhas extraidas
        """
        conexao = _conectar()
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT envio_id FROM bruta.envios WHERE status = 'recebido' ORDER BY envio_id;"
        )
        pendentes = [row[0] for row in cursor.fetchall()]
        conexao.close()

        if not pendentes:
            print("Nenhum envio pendente na fila.")
            return 0

        print(f"Processando {len(pendentes)} envio(s) pendente(s)...\n")
        total = 0
        for envio_id in pendentes:
            total += self.processar_envio(envio_id)

        print(f"\nTotal: {total} linhas extraidas de {len(pendentes)} envio(s).")
        return total


if __name__ == "__main__":
    leitor = Leitor()
    leitor.processar_fila()
