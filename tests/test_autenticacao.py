"""
Testes do modulo de autenticacao.

Testa que:
- Hash bcrypt e gerado e verificado corretamente
- Login com credenciais corretas retorna dados do usuario
- Login com senha errada retorna None
- Login com email inexistente retorna None
- Tentativas sao registradas em auditoria.acessos
"""

import os

import psycopg2
from dotenv import load_dotenv

from vergov.acesso.autenticacao import (
    autenticar,
    criar_senha_hash,
    verificar_senha,
)

load_dotenv()


def _conectar():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )


# === TESTES DE HASH ===


class TestHashSenha:
    """Testes das funcoes de hash bcrypt."""

    def test_criar_hash_retorna_string(self):
        h = criar_senha_hash("minhasenha")
        assert isinstance(h, str)
        assert h.startswith("$2b$")

    def test_verificar_senha_correta(self):
        h = criar_senha_hash("teste123")
        assert verificar_senha("teste123", h) is True

    def test_verificar_senha_errada(self):
        h = criar_senha_hash("teste123")
        assert verificar_senha("outrasenha", h) is False

    def test_hashes_diferentes_para_mesma_senha(self):
        h1 = criar_senha_hash("mesma")
        h2 = criar_senha_hash("mesma")
        assert h1 != h2  # salt diferente


# === TESTES DE LOGIN (precisa do banco) ===


class TestAutenticar:
    """Testes de login contra o banco (usuario seed)."""

    def test_login_correto(self):
        resultado = autenticar("cultura@tiradentes.gov.br", "teste123")
        assert resultado is not None
        assert resultado["email"] == "cultura@tiradentes.gov.br"
        assert resultado["secretaria"] == "cultura_turismo"
        assert resultado["cod_ibge"] == "3168804"
        assert resultado["nome"] == "Usuario Teste - Cultura"

    def test_login_senha_errada(self):
        resultado = autenticar("cultura@tiradentes.gov.br", "senhaerrada")
        assert resultado is None

    def test_login_email_inexistente(self):
        resultado = autenticar("naoexiste@teste.com", "qualquer")
        assert resultado is None

    def test_login_registra_auditoria(self):
        conn = _conectar()
        cur = conn.cursor()

        # Conta acessos antes
        cur.execute("SELECT count(*) FROM auditoria.acessos WHERE acao = 'login';")
        antes = cur.fetchone()[0]
        conn.close()

        # Faz uma tentativa
        autenticar("cultura@tiradentes.gov.br", "teste123")

        conn = _conectar()
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM auditoria.acessos WHERE acao = 'login';")
        depois = cur.fetchone()[0]
        conn.close()

        assert depois > antes
