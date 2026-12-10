"""
Sistema de migracoes SQL numeradas.

Cada arquivo em vergov/banco/migracoes/ segue o padrao NNN_descricao.sql.
O sistema registra quais migracoes ja foram aplicadas na tabela
publica.migracoes_aplicadas, garantindo que nenhuma rode duas vezes.

Uso:
    uv run python -m vergov.banco.migrar
"""

import os
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

load_dotenv()

PASTA_MIGRACOES = Path(__file__).parent / "migracoes"


def conectar():
    """Cria conexao com o Postgres usando variaveis de ambiente."""
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )


def garantir_tabela_controle(cursor):
    """Cria a tabela que registra quais migracoes ja rodaram."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS migracoes_aplicadas (
            id SERIAL PRIMARY KEY,
            arquivo TEXT NOT NULL UNIQUE,
            aplicada_em TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    """)


def migracoes_ja_aplicadas(cursor) -> set[str]:
    """Retorna o conjunto de nomes de arquivo ja aplicados."""
    cursor.execute("SELECT arquivo FROM migracoes_aplicadas;")
    return {row[0] for row in cursor.fetchall()}


def listar_migracoes() -> list[Path]:
    """Lista os arquivos .sql na pasta de migracoes, em ordem numerica."""
    if not PASTA_MIGRACOES.exists():
        return []
    arquivos = sorted(PASTA_MIGRACOES.glob("*.sql"))
    return arquivos


def aplicar(verbose: bool = True):
    """Aplica todas as migracoes pendentes, em ordem."""
    conexao = conectar()
    conexao.autocommit = False

    try:
        cursor = conexao.cursor()
        garantir_tabela_controle(cursor)
        conexao.commit()

        aplicadas = migracoes_ja_aplicadas(cursor)
        pendentes = [m for m in listar_migracoes() if m.name not in aplicadas]

        if not pendentes:
            if verbose:
                print("Nenhuma migracao pendente.")
            return 0

        for arquivo in pendentes:
            sql = arquivo.read_text(encoding="utf-8")
            if verbose:
                print(f"Aplicando {arquivo.name}...")
            cursor.execute(sql)
            cursor.execute(
                "INSERT INTO migracoes_aplicadas (arquivo) VALUES (%s);",
                (arquivo.name,),
            )
            conexao.commit()
            if verbose:
                print(f"  OK: {arquivo.name}")

        if verbose:
            print(f"\n{len(pendentes)} migracao(oes) aplicada(s).")
        return len(pendentes)

    except Exception as erro:
        conexao.rollback()
        print(f"ERRO na migracao: {erro}", file=sys.stderr)
        raise
    finally:
        conexao.close()


if __name__ == "__main__":
    aplicar()
