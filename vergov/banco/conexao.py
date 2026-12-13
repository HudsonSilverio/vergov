"""
Conexao centralizada com o Postgres.

Fonte unica de verdade para credenciais e conexao.
Le de st.secrets (Streamlit Cloud) ou variaveis de ambiente / .env (local).
Adiciona sslmode=require automaticamente para hosts remotos (ex: Neon).

Uso:
    from vergov.banco.conexao import conectar

    conn = conectar()
    # ... usar conn ...
    conn.close()
"""

import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()


_secrets_erro: str | None = None


def _ler_config() -> dict:
    """Le credenciais de st.secrets (Cloud) ou variaveis de ambiente (local)."""
    global _secrets_erro
    _secrets_erro = None

    # Tenta st.secrets primeiro (Streamlit Cloud)
    try:
        import streamlit as st

        s = st.secrets["postgres"]
        return {
            "host": s["host"],
            "port": int(s.get("port", 5432)),
            "dbname": s["dbname"],
            "user": s["user"],
            "password": s["password"],
        }
    except ImportError:
        _secrets_erro = "streamlit nao importado"
    except Exception as e:
        _secrets_erro = f"{type(e).__name__}: {e}"

    # Fallback: variaveis de ambiente / .env (local)
    return {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
        "dbname": os.getenv("POSTGRES_DB", "vergov"),
        "user": os.getenv("POSTGRES_USER", "vergov"),
        "password": os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    }


def conectar(statement_timeout: int | None = None) -> psycopg2.extensions.connection:
    """Cria e retorna uma conexao com o Postgres.

    Adiciona sslmode=require para hosts remotos (Neon exige SSL).

    Args:
        statement_timeout: timeout em ms para o Postgres.
                           None = sem timeout aplicado.
    """
    cfg = _ler_config()
    kwargs: dict = {**cfg}

    if cfg["host"] not in ("localhost", "127.0.0.1"):
        kwargs["sslmode"] = "require"

    conn = psycopg2.connect(**kwargs)

    if statement_timeout is not None:
        cur = conn.cursor()
        cur.execute(f"SET statement_timeout = {int(statement_timeout)};")
        cur.close()

    return conn
