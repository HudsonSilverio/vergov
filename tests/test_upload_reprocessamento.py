"""
Testes de regressao do fluxo de upload e reprocessamento.

Garante que:
- Arquivos com erro anterior (status='com_problema' ou 0 validos) podem ser
  reenviados e reprocessados sem ficar bloqueados por hash duplicado.
- Arquivos ja validados exigem forcar_reprocessamento=True para reprocessar.
"""

import hashlib
from pathlib import Path

from vergov.painel.paginas.upload import (
    _conectar,
    _processar_envio_upload,
    _registrar_envio,
)


def _limpar_envio_teste(envio_id: int, hash_sha: str, nome: str) -> None:
    """Remove dados do envio de teste do banco e do disco."""
    conn = _conectar()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM tratada.pessoal WHERE envio_id = %s;", (envio_id,))
        cur.execute("DELETE FROM tratada.rejeicoes WHERE envio_id = %s;", (envio_id,))
        cur.execute("DELETE FROM bruta.linhas_extraidas WHERE envio_id = %s;", (envio_id,))
        cur.execute("DELETE FROM bruta.envios WHERE envio_id = %s;", (envio_id,))
        conn.commit()
    finally:
        conn.close()

    pasta_uploads = Path(__file__).resolve().parent.parent / "dados_teste" / "uploads"
    (pasta_uploads / f"{hash_sha[:12]}_{nome}").unlink(missing_ok=True)


def test_reprocessa_envio_que_falhou_antes():
    conteudo = (
        b"matricula;cargo;vinculo;lotacao;salario_bruto;data_admissao;ativo\n"
        b"99901;Agente Teste Regressao;efetivo;cultura;2500.00;02/01/2025;sim\n"
    )
    nome = "teste_regressao_pessoal.csv"
    hash_sha = hashlib.sha256(conteudo).hexdigest()

    envio_id, sit1 = _registrar_envio(
        nome_arquivo=nome,
        conteudo=conteudo,
        secretaria="cultura_turismo",
        usuario_email="cultura@tiradentes.gov.br",
    )
    assert envio_id is not None
    assert sit1 == "novo"

    try:
        # Simula falha anterior no envio
        conn = _conectar()
        cur = conn.cursor()
        cur.execute(
            "UPDATE bruta.envios SET status = 'com_problema' WHERE envio_id = %s;",
            (envio_id,),
        )
        conn.commit()
        conn.close()

        # Reenvio sem flag deve liberar reprocessamento automaticamente
        envio_id_2, sit2 = _registrar_envio(
            nome_arquivo=nome,
            conteudo=conteudo,
            secretaria="cultura_turismo",
            usuario_email="cultura@tiradentes.gov.br",
        )
        assert envio_id_2 == envio_id
        assert sit2 == "reprocessado"

        res = _processar_envio_upload(envio_id, conteudo, nome)
        assert res["status"] == "ok"
        assert res["validos"] == 1
        assert res["rejeitados"] == 0

        # Agora que tem 1 valido e status aprovado, reenvio sem flag deve bloquear
        envio_id_3, sit3 = _registrar_envio(
            nome_arquivo=nome,
            conteudo=conteudo,
            secretaria="cultura_turismo",
            usuario_email="cultura@tiradentes.gov.br",
        )
        assert envio_id_3 is None
        assert sit3 == "duplicado"

        # Com forcar_reprocessamento=True, deve permitir reprocessar
        envio_id_4, sit4 = _registrar_envio(
            nome_arquivo=nome,
            conteudo=conteudo,
            secretaria="cultura_turismo",
            usuario_email="cultura@tiradentes.gov.br",
            forcar_reprocessamento=True,
        )
        assert envio_id_4 == envio_id
        assert sit4 == "reprocessado"
    finally:
        _limpar_envio_teste(envio_id, hash_sha, nome)
