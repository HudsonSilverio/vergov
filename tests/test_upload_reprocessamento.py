"""
Testes de regressao do fluxo de envio (upload do painel e coletores).

Garante que:
- Reenvio identico nao duplica nada: vira 'repetido' (padrao T2).
- Validar o mesmo envio duas vezes nao duplica as linhas (bug corrigido
  em 15/12: o status ficava 'aprovado' e o validador recarregava tudo).
- Envio com problema pode ser reprocessado; envio aprovado, nao.
"""

import pytest

from vergov.banco.conexao import conectar
from vergov.processador.processador import receber_arquivo, reprocessar_envio
from vergov.validador.validador import Validador

CONTEUDO = (
    b"matricula;cargo;vinculo;lotacao;salario_bruto;data_admissao;ativo\n"
    b"99901;Agente Teste Regressao;efetivo;cultura;2500.00;02/01/2025;sim\n"
    b"99902;Agente Teste Regressao 2;efetivo;cultura;2600.00;03/01/2025;sim\n"
)
NOME = "teste_regressao_pessoal.csv"


def _apagar_envio(envio_id: int) -> None:
    """Remove o envio de teste e tudo que ele gerou."""
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM tratada.pessoal WHERE envio_id = %s;", (envio_id,))
        cur.execute("DELETE FROM tratada.rejeicoes WHERE envio_id = %s;", (envio_id,))
        cur.execute("DELETE FROM bruta.linhas_extraidas WHERE envio_id = %s;", (envio_id,))
        cur.execute("DELETE FROM bruta.envios_repetidos WHERE envio_original_id = %s;", (envio_id,))
        cur.execute("DELETE FROM bruta.envios WHERE envio_id = %s;", (envio_id,))
        conn.commit()
    finally:
        conn.close()


def _contar(sql: str, params: tuple) -> int:
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchone()[0]
    finally:
        conn.close()


@pytest.fixture
def envio_pessoal():
    resultado = receber_arquivo(
        conteudo=CONTEUDO,
        nome_arquivo=NOME,
        origem="secretaria",
        fonte="upload_painel",
        enviado_por="teste@vergov",
        secretaria="cultura_turismo",
        cod_ibge="3168804",
    )
    yield resultado
    _apagar_envio(resultado.envio_id)


def test_envio_novo_e_aprovado(envio_pessoal):
    assert envio_pessoal.situacao == "novo"
    assert envio_pessoal.status == "aprovado"
    assert envio_pessoal.regra_id == "manual_pessoal"
    assert envio_pessoal.validos == 2
    assert envio_pessoal.rejeitados == 0


def test_reenvio_identico_vira_repetido_sem_duplicar(envio_pessoal):
    segundo = receber_arquivo(
        conteudo=CONTEUDO,
        nome_arquivo=NOME,
        origem="secretaria",
        fonte="upload_painel",
        enviado_por="teste@vergov",
        secretaria="cultura_turismo",
        cod_ibge="3168804",
    )
    assert segundo.situacao == "repetido"
    assert segundo.envio_id == envio_pessoal.envio_id
    assert (
        _contar("SELECT count(*) FROM tratada.pessoal WHERE envio_id = %s;", (segundo.envio_id,))
        == 2
    )
    assert (
        _contar(
            "SELECT count(*) FROM bruta.envios_repetidos WHERE envio_original_id = %s;",
            (segundo.envio_id,),
        )
        == 1
    )


def test_validar_duas_vezes_nao_duplica(envio_pessoal):
    Validador().validar_envio(envio_pessoal.envio_id)
    Validador().validar_todos()
    assert (
        _contar(
            "SELECT count(*) FROM tratada.pessoal WHERE envio_id = %s;",
            (envio_pessoal.envio_id,),
        )
        == 2
    )


def test_aprovado_nao_pode_ser_reprocessado(envio_pessoal):
    with pytest.raises(ValueError, match="so envios com problema"):
        reprocessar_envio(envio_pessoal.envio_id)


def test_reprocessa_envio_com_problema(envio_pessoal):
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE bruta.envios SET status = 'com_problema' WHERE envio_id = %s;",
            (envio_pessoal.envio_id,),
        )
        conn.commit()
    finally:
        conn.close()

    resultado = reprocessar_envio(envio_pessoal.envio_id)
    assert resultado.status == "aprovado"
    assert resultado.validos == 2
    assert (
        _contar(
            "SELECT count(*) FROM tratada.pessoal WHERE envio_id = %s;",
            (envio_pessoal.envio_id,),
        )
        == 2
    )
