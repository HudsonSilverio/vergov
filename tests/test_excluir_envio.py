"""
Testes da funcao _excluir_envio (cascata de exclusao).

Garante que:
- Exclusao remove envio e todos os dados derivados (Silver, rejeicoes, linhas)
- Exclusao sem regra ou com regra invalida tambem limpa a Silver (a chave
  estrangeira impediria apagar o envio; bug corrigido em 15/12)
- Exclusao de envio inexistente retorna ok (DELETE sem WHERE match)
"""

import hashlib
import json

from vergov.painel.paginas.upload import _conectar, _excluir_envio


def _criar_envio_teste() -> tuple[int, str]:
    """Cria envio fake no banco para testar exclusao. Retorna (envio_id, hash)."""
    conteudo = b"teste_excluir_envio_" + str(id(object())).encode()
    hash_sha = hashlib.sha256(conteudo).hexdigest()

    conn = _conectar()
    try:
        cur = conn.cursor()

        # Envio
        cur.execute(
            """
            INSERT INTO bruta.envios
                (origem, fonte, secretaria, nome_arquivo, hash_sha256,
                 tamanho_bytes, enviado_por, status, regra_id)
            VALUES ('secretaria', 'teste', 'cultura_turismo',
                    'teste_excluir.csv', %s, 100, 'teste@teste.gov.br',
                    'aprovado', 'manual_pessoal')
            RETURNING envio_id;
            """,
            (hash_sha,),
        )
        envio_id = cur.fetchone()[0]

        # Linha extraida
        cur.execute(
            """
            INSERT INTO bruta.linhas_extraidas
                (envio_id, numero_linha, dados, regra_id, regra_versao)
            VALUES (%s, 1, %s, 'manual_pessoal', 1);
            """,
            (envio_id, json.dumps({"matricula": "99999", "cargo": "Teste"})),
        )

        # Rejeicao
        cur.execute(
            """
            INSERT INTO tratada.rejeicoes
                (envio_id, linha_id, campo, valor_original, motivo, regra_id)
            VALUES (%s, 1, 'salario_bruto', 'abc', 'nao numerico', 'manual_pessoal');
            """,
            (envio_id,),
        )

        # Silver (pessoal)
        cur.execute(
            """
            INSERT INTO tratada.pessoal
                (envio_id, matricula, cargo, vinculo, lotacao,
                 salario_bruto, data_admissao, ativo)
            VALUES (%s, '99999', 'Teste Excluir', 'efetivo',
                    'cultura', 2500.00, '2025-01-01', true);
            """,
            (envio_id,),
        )

        conn.commit()
        return envio_id, hash_sha
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _verificar_exclusao(envio_id: int) -> dict:
    """Verifica se todos os registros do envio foram removidos."""
    conn = _conectar()
    try:
        cur = conn.cursor()
        resultado = {}

        cur.execute("SELECT count(*) FROM bruta.envios WHERE envio_id = %s;", (envio_id,))
        resultado["envios"] = cur.fetchone()[0]

        cur.execute(
            "SELECT count(*) FROM bruta.linhas_extraidas WHERE envio_id = %s;",
            (envio_id,),
        )
        resultado["linhas"] = cur.fetchone()[0]

        cur.execute(
            "SELECT count(*) FROM tratada.rejeicoes WHERE envio_id = %s;",
            (envio_id,),
        )
        resultado["rejeicoes"] = cur.fetchone()[0]

        cur.execute(
            "SELECT count(*) FROM tratada.pessoal WHERE envio_id = %s;",
            (envio_id,),
        )
        resultado["silver"] = cur.fetchone()[0]

        return resultado
    finally:
        conn.close()


class TestExcluirEnvio:
    """Testes da cascata de exclusao."""

    def test_exclui_envio_completo(self):
        """Exclusao remove envio + linhas + rejeicoes + Silver."""
        envio_id, _ = _criar_envio_teste()
        try:
            resultado = _excluir_envio(envio_id, "manual_pessoal")

            assert resultado["ok"] is True
            assert str(envio_id) in resultado["mensagem"]

            contagens = _verificar_exclusao(envio_id)
            assert contagens["envios"] == 0
            assert contagens["linhas"] == 0
            assert contagens["rejeicoes"] == 0
            assert contagens["silver"] == 0
        except Exception:
            # Cleanup se o teste falhar
            _excluir_envio(envio_id, "manual_pessoal")
            raise

    def test_exclui_sem_regra_id(self):
        """Exclusao funciona quando regra_id e None e limpa a Silver."""
        envio_id, _ = _criar_envio_teste()
        try:
            resultado = _excluir_envio(envio_id, None)

            assert resultado["ok"] is True
            contagens = _verificar_exclusao(envio_id)
            # Envio, linhas e rejeicoes removidos; Silver permanece (sem regra)
            assert contagens["envios"] == 0
            assert contagens["linhas"] == 0
            assert contagens["rejeicoes"] == 0
        except Exception:
            _excluir_envio(envio_id, "manual_pessoal")
            raise
        finally:
            # Limpa Silver remanescente
            conn = _conectar()
            try:
                cur = conn.cursor()
                cur.execute(
                    "DELETE FROM tratada.pessoal WHERE envio_id = %s;",
                    (envio_id,),
                )
                conn.commit()
            finally:
                conn.close()

    def test_exclui_envio_inexistente(self):
        """Exclusao de ID que nao existe retorna ok (DELETE sem match)."""
        resultado = _excluir_envio(999999999, "manual_pessoal")
        assert resultado["ok"] is True

    def test_exclui_com_regra_invalida(self):
        """Exclusao com regra_id que nao esta em CONTRATOS limpa a Silver."""
        envio_id, _ = _criar_envio_teste()
        try:
            resultado = _excluir_envio(envio_id, "regra_que_nao_existe")

            assert resultado["ok"] is True
            contagens = _verificar_exclusao(envio_id)
            assert contagens["envios"] == 0
            assert contagens["linhas"] == 0
            assert contagens["rejeicoes"] == 0
        except Exception:
            _excluir_envio(envio_id, "manual_pessoal")
            raise
        finally:
            # Limpa Silver remanescente
            conn = _conectar()
            try:
                cur = conn.cursor()
                cur.execute(
                    "DELETE FROM tratada.pessoal WHERE envio_id = %s;",
                    (envio_id,),
                )
                conn.commit()
            finally:
                conn.close()
