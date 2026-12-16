"""
Pagina ISO 37120 da secretaria de turismo e cultura (decisao 023).

Testa que:
- o catalogo liga os 6 indicadores da norma a secretaria (migracao 015);
- o arquivo de textos passa no contrato e cobre todos os indicadores;
- o valor do 17.2 bate com o DCA (conta refeita aqui, fora do dbt);
- a consulta so devolve o municipio da secretaria e o papel nao le o dbt direto;
- a pagina monta a situacao (com dado, parcial, a completar) e a ordem certas.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import psycopg2
import pytest
from pydantic import ValidationError

from vergov.banco.conexao import conectar
from vergov.consultas.consultas import Consultas
from vergov.contratos.recomendacao_iso import TextosIso, carregar_textos_iso
from vergov.painel.paginas.certificacao_iso import formatar_valor, montar_indicadores

INDICADORES = {"cul_17_1", "cul_17_2", "cul_17_3", "rec_14_1", "rec_14_2", "eco_5_7"}


@pytest.fixture(scope="module")
def consultas() -> Consultas:
    return Consultas("cultura_turismo")


@pytest.fixture(scope="module")
def catalogo(consultas) -> pd.DataFrame:
    return consultas.indicadores_iso()


@pytest.fixture(scope="module")
def valores(consultas) -> pd.DataFrame:
    return consultas.iso_valores()


@pytest.fixture
def catalogo_falso() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"indicador_id": "rec_14_1", "numero_iso": "14.1", "tema": "Recreacao"},
            {"indicador_id": "eco_5_7", "numero_iso": "5.7", "tema": "Economia"},
            {"indicador_id": "cul_17_1", "numero_iso": "17.1", "tema": "Esporte e cultura"},
            {"indicador_id": "cul_17_2", "numero_iso": "17.2", "tema": "Esporte e cultura"},
        ]
    )


@pytest.fixture
def valores_falsos() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"indicador_id": "cul_17_2", "ano": 2025, "valor": 6.5, "situacao": "completo"},
            {"indicador_id": "cul_17_2", "ano": 2024, "valor": 6.7, "situacao": "completo"},
            {"indicador_id": "eco_5_7", "ano": 2025, "valor": 2e6, "situacao": "completo"},
            {"indicador_id": "cul_17_1", "ano": 2025, "valor": 25.8, "situacao": "parcial"},
        ]
    )


# === Catalogo e textos ===


def test_catalogo_tem_os_6_indicadores_da_secretaria(catalogo):
    assert set(catalogo["indicador_id"]) == INDICADORES


def test_catalogo_nao_mostra_indicador_de_outra_secretaria(catalogo):
    assert not catalogo["tema"].isin(["Saude", "Seguranca", "Educacao", "Financas"]).any()


def test_textos_cobrem_todos_os_indicadores_do_catalogo(catalogo):
    textos = carregar_textos_iso()
    assert set(catalogo["indicador_id"]) <= set(textos.indicadores)


def test_indicador_que_falta_tem_o_que_falta_preenchido():
    textos = carregar_textos_iso()
    for indicador_id in ("cul_17_1", "rec_14_1", "rec_14_2"):
        assert textos.indicadores[indicador_id].falta


def test_contrato_recusa_indicador_sem_passos():
    with pytest.raises(ValidationError):
        TextosIso.model_validate(
            {
                "norma": "ISO 37120:2018",
                "introducao": "x",
                "indicadores": {
                    "cul_17_2": {"ja_feito": "x", "responsavel": "x", "passos": [], "fontes": ["x"]}
                },
            }
        )


def test_contrato_le_arquivo_alternativo(tmp_path: Path):
    arquivo = tmp_path / "iso.yaml"
    arquivo.write_text(
        "norma: N\nintroducao: I\nindicadores:\n  cul_17_2:\n    ja_feito: J\n"
        "    responsavel: R\n    passos: [P]\n    fontes: [F]\n",
        encoding="utf-8",
    )
    textos = carregar_textos_iso(arquivo)
    assert textos.indicadores["cul_17_2"].falta == ""


# === Valores do dbt ===


def test_valores_so_do_municipio_da_secretaria(valores, consultas):
    cod_ibge = consultas.municipio().iloc[0]["cod_ibge"]
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT count(DISTINCT cod_ibge) FROM pronta.indicador_iso_cultura_turismo "
            "WHERE indicador_id = 'cul_17_2'"
        )
        municipios_no_dbt = cur.fetchone()[0]
    assert not valores.empty
    assert municipios_no_dbt > 1  # o DCA traz os vizinhos; a view filtra
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT count(*) FROM pronta.indicador_iso_cultura_turismo WHERE cod_ibge = %s",
            (cod_ibge,),
        )
        assert cur.fetchone()[0] == len(valores)


def test_17_2_bate_com_o_dca(valores, consultas):
    cod_ibge = consultas.municipio().iloc[0]["cod_ibge"]
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT exercicio, "
            "sum(empenhado) FILTER (WHERE conta_codigo IN ('13', '27')) / sum(empenhado) * 100 "
            "FROM pronta.fato_despesa_funcao_anual "
            "WHERE cod_ibge = %s AND nivel = 'funcao' GROUP BY exercicio",
            (cod_ibge,),
        )
        esperado = {ano: round(float(pct), 2) for ano, pct in cur.fetchall()}
    serie = valores[valores["indicador_id"] == "cul_17_2"]
    assert not serie.empty
    for _, linha in serie.iterrows():
        assert float(linha["valor"]) == pytest.approx(esperado[int(linha["ano"])], abs=0.01)
    assert not serie["simulado"].any()


def test_dado_do_kit_vem_rotulado_simulado(valores):
    do_kit = valores[valores["indicador_id"].isin(["cul_17_1", "cul_17_3", "eco_5_7"])]
    assert not do_kit.empty
    assert do_kit["simulado"].all()


def test_17_1_e_parcial(valores):
    assert set(valores.loc[valores["indicador_id"] == "cul_17_1", "situacao"]) == {"parcial"}


@pytest.mark.isolamento
def test_papel_nao_le_o_modelo_iso_direto(consultas):
    with pytest.raises(psycopg2.errors.InsufficientPrivilege):
        consultas._consultar("SELECT 1 FROM pronta.indicador_iso_cultura_turismo LIMIT 1;")


# === Montagem da pagina (sem banco) ===


def test_indicador_sem_valor_fica_a_completar(catalogo_falso, valores_falsos):
    por_id = {i["indicador_id"]: i for i in montar_indicadores(catalogo_falso, valores_falsos)}
    assert por_id["rec_14_1"]["situacao"] == "a_completar"
    assert por_id["rec_14_1"]["serie"].empty
    assert por_id["cul_17_1"]["situacao"] == "parcial"


def test_ordem_com_dado_parcial_a_completar_e_numero(catalogo_falso, valores_falsos):
    ordem = [i["numero_iso"] for i in montar_indicadores(catalogo_falso, valores_falsos)]
    assert ordem == ["5.7", "17.2", "17.1", "14.1"]


def test_serie_em_ordem_de_ano(catalogo_falso, valores_falsos):
    por_id = {i["indicador_id"]: i for i in montar_indicadores(catalogo_falso, valores_falsos)}
    assert por_id["cul_17_2"]["serie"]["ano"].tolist() == [2024, 2025]


def test_sem_valores_tudo_a_completar(catalogo_falso):
    montados = montar_indicadores(catalogo_falso, pd.DataFrame())
    assert {i["situacao"] for i in montados} == {"a_completar"}


@pytest.mark.parametrize(
    ("valor", "unidade", "esperado"),
    [
        (6.48, "%", "6,48%"),
        (77.5, "por 100 mil hab.", "77,5 por 100 mil hab."),
        (2009737, "por 100 mil hab.", "2.009.737 por 100 mil hab."),
    ],
)
def test_formatar_valor(valor, unidade, esperado):
    assert formatar_valor(valor, unidade) == esperado
