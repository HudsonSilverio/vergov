"""
Recria as views das secretarias (schemas sec_*) depois do dbt build.

Por que fora das migracoes (decisao 012): as views leem tabelas que o dbt
cria. Numa migracao, um banco novo falhava (a tabela ainda nao existia) e, a
cada dbt build, o dbt apagava a tabela antiga e as views caiam junto.

Schemas, papeis e permissoes continuam nas migracoes (CLAUDE.md). Aqui ficam
so as definicoes das views, em vergov/banco/views/<schema>.sql.

Uso:
    uv run python -m vergov.banco.views
"""

from __future__ import annotations

from pathlib import Path

from vergov.banco.conexao import conectar

PASTA_VIEWS = Path(__file__).resolve().parent / "views"


def arquivos_de_views() -> list[Path]:
    return sorted(PASTA_VIEWS.glob("*.sql"))


def recriar_views(verbose: bool = False) -> int:
    """Executa cada arquivo de views numa transacao. Devolve quantos rodaram."""
    arquivos = arquivos_de_views()
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        for arquivo in arquivos:
            cursor.execute(arquivo.read_text(encoding="utf-8"))
            conexao.commit()
            if verbose:
                print(f"  OK: {arquivo.name}")
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()
    return len(arquivos)


if __name__ == "__main__":
    total = recriar_views(verbose=True)
    print(f"{total} arquivo(s) de views aplicados.")
