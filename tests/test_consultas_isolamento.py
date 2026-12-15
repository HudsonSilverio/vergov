"""
Regra 5: a porta de leitura usa o papel de banco da secretaria.

Mesmo que uma funcao de consultas tente ler uma tabela fora do schema
sec_<secretaria>, o banco recusa. E toda consulta fica na auditoria (regra 8).
"""

import psycopg2
import pytest

from vergov.banco.conexao import conectar
from vergov.consultas.consultas import Consultas


@pytest.mark.isolamento
def test_consulta_roda_com_papel_da_secretaria():
    c = Consultas("cultura_turismo")
    df = c._consultar("SELECT current_user AS usuario;")
    assert df.iloc[0]["usuario"] == "sec_cultura_turismo_ro"


@pytest.mark.isolamento
@pytest.mark.parametrize(
    "tabela",
    [
        "bruta.envios",
        "tratada.repasse_icms",
        "pronta.fato_repasse_icms",
        "operacao.usuarios",
        "auditoria.consultas",
    ],
)
def test_papel_nao_le_fora_do_schema(tabela):
    c = Consultas("cultura_turismo")
    with pytest.raises(psycopg2.errors.InsufficientPrivilege):
        c._consultar(f"SELECT 1 FROM {tabela} LIMIT 1;")


@pytest.mark.isolamento
def test_views_legadas_sem_acesso():
    c = Consultas("cultura_turismo")
    with pytest.raises(psycopg2.errors.InsufficientPrivilege):
        c._consultar("SELECT 1 FROM sec_cultura_turismo.v_repasse_icms_legado LIMIT 1;")


def test_secretaria_invalida_e_recusada():
    with pytest.raises(ValueError):
        Consultas("cultura; DROP TABLE x")


def test_consulta_fica_na_auditoria():
    c = Consultas("cultura_turismo", usuario="teste@vergov")
    c.historico_envios(limite=1)
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT funcao FROM auditoria.consultas WHERE usuario = 'teste@vergov' "
            "ORDER BY consulta_id DESC LIMIT 1;"
        )
        assert cur.fetchone()[0] == "historico_envios"
    finally:
        conn.close()
