"""
Modulo de autenticacao: login e verificacao de senha.

Valida email+senha contra operacao.usuarios (bcrypt),
retorna dados do usuario e registra tentativa em auditoria.acessos.

Padrao: lvgalvao/data-engineering-roadmap (funcoes pequenas e tipadas)

Uso:
    from vergov.acesso.autenticacao import autenticar

    usuario = autenticar("cultura@tiradentes.gov.br", "teste123")
    if usuario:
        print(f"Logado como {usuario['nome']}")
"""

import os

import bcrypt
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def _conectar():
    """Cria conexao com o Postgres."""
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )


def criar_senha_hash(senha: str) -> str:
    """Gera hash bcrypt de uma senha em texto puro.

    Args:
        senha: Senha em texto puro.

    Returns:
        Hash bcrypt como string (ex: '$2b$12$...')
    """
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_senha(senha: str, senha_hash: str) -> bool:
    """Compara senha em texto puro com o hash bcrypt armazenado.

    Args:
        senha: Senha digitada pelo usuario.
        senha_hash: Hash bcrypt armazenado no banco.

    Returns:
        True se a senha confere.
    """
    return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))


def _registrar_acesso(
    email: str,
    secretaria: str | None,
    permitido: bool,
    motivo_recusa: str | None = None,
    ip: str | None = None,
) -> None:
    """Registra tentativa de login em auditoria.acessos (regra 8: nunca apagar)."""
    conexao = _conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "INSERT INTO auditoria.acessos "
            "(usuario, secretaria, acao, recurso, permitido, motivo_recusa, ip) "
            "VALUES (%s, %s, 'login', 'painel', %s, %s, %s);",
            (email, secretaria, permitido, motivo_recusa, ip),
        )
        conexao.commit()
    except Exception:
        conexao.rollback()
    finally:
        conexao.close()


def autenticar(email: str, senha: str, ip: str | None = None) -> dict | None:
    """Autentica um usuario por email e senha.

    Busca o usuario no banco, verifica a senha com bcrypt e
    registra a tentativa em auditoria.acessos.

    Args:
        email: Email do usuario.
        senha: Senha em texto puro.
        ip: IP do cliente (opcional, para auditoria).

    Returns:
        Dicionario com dados do usuario ou None se falhou.
        Ex: {"usuario_id": 1, "email": "...", "nome": "...",
             "secretaria": "cultura_turismo", "cod_ibge": "3168804"}
    """
    conexao = _conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT usuario_id, email, nome, senha_hash, secretaria, "
            "municipio_cod_ibge, ativo "
            "FROM operacao.usuarios WHERE email = %s;",
            (email,),
        )
        resultado = cursor.fetchone()

        if not resultado:
            _registrar_acesso(email, None, False, "usuario nao encontrado", ip)
            return None

        usuario_id, _, nome, senha_hash, secretaria, cod_ibge, ativo = resultado

        if not ativo:
            _registrar_acesso(email, secretaria, False, "usuario inativo", ip)
            return None

        if not verificar_senha(senha, senha_hash):
            _registrar_acesso(email, secretaria, False, "senha incorreta", ip)
            return None

        # Login OK — atualiza ultimo_acesso
        cursor.execute(
            "UPDATE operacao.usuarios SET ultimo_acesso = now() WHERE usuario_id = %s;",
            (usuario_id,),
        )
        conexao.commit()

        _registrar_acesso(email, secretaria, True, None, ip)

        return {
            "usuario_id": usuario_id,
            "email": email,
            "nome": nome,
            "secretaria": secretaria,
            "cod_ibge": cod_ibge,
        }

    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()
