"""
Padroes plantados no kit simulado de Tiradentes (demo, secao 5): T1 a T8.

O kit (scripts/gerar_kit_turismo.py) e carregado pelo caminho oficial
(ingestao -> processador -> dbt build + views), com a data de referencia
fixa em 15/12/2026 para os prazos nao dependerem do dia em que o teste roda.
Carregar de novo nao duplica nada (reenvio identico vira 'repetido').
"""

from __future__ import annotations

from pathlib import Path

import pytest

from vergov.banco.conexao import conectar
from vergov.processador.processador import atualizar_camadas, receber_arquivo

RAIZ = Path(__file__).resolve().parent.parent
PASTA_KIT = RAIZ / "dados_teste" / "turismo_tiradentes"
TIRADENTES = "3168804"

pytestmark = pytest.mark.demo


def _enviar(arquivo: Path):
    return receber_arquivo(
        conteudo=arquivo.read_bytes(),
        nome_arquivo=arquivo.name,
        origem="secretaria",
        fonte="kit_simulado",
        enviado_por="teste_padroes_turismo",
        secretaria="cultura_turismo",
        cod_ibge=TIRADENTES,
    )


def _consulta(sql: str, params: tuple = ()) -> list[tuple]:
    conn = conectar()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()


def _envio_do_arquivo(nome: str) -> tuple[int, str]:
    linhas = _consulta(
        "SELECT envio_id, status FROM bruta.envios WHERE nome_arquivo = %s "
        "ORDER BY envio_id DESC LIMIT 1;",
        (nome,),
    )
    assert linhas, f"{nome} nao foi enviado"
    return linhas[0]


def _alertas(tipo: str) -> list[dict]:
    linhas = _consulta(
        "SELECT parametros, nivel, simulado FROM pronta.alertas_turismo "
        "WHERE cod_ibge = %s AND tipo = %s;",
        (TIRADENTES, tipo),
    )
    return [{**p, "_nivel": nivel, "_simulado": simulado} for p, nivel, simulado in linhas]


@pytest.fixture(scope="module", autouse=True)
def kit_carregado():
    arquivos = sorted(PASTA_KIT.glob("SIM_TIR_TUR_*")) + sorted(
        (PASTA_KIT / "reenvios").glob("SIM_TIR_TUR_*")
    )
    assert len(arquivos) >= 30, "Kit nao gerado: rode scripts/gerar_kit_turismo.py"
    for arquivo in arquivos:
        _enviar(arquivo)
    ok, resumo = atualizar_camadas(vars_dbt='{"data_referencia": "2026-12-15"}')
    assert ok, resumo


def test_t1_ocupacao_acima_de_100_vai_para_rejeicoes():
    envio_id, status = _envio_do_arquivo("SIM_TIR_TUR_boh_2026-01.xlsx")
    assert status == "aprovado_com_avisos"
    motivos = _consulta(
        "SELECT r.motivo, l.dados->>'pousada' FROM tratada.rejeicoes r "
        "JOIN bruta.linhas_extraidas l ON l.linha_id = r.linha_id WHERE r.envio_id = %s;",
        (envio_id,),
    )
    assert any("acima de 100%" in motivo and pousada == "Pousada C" for motivo, pousada in motivos)


def test_t2_reenvio_identico_e_repetido_e_corrigido_substitui():
    repetido = _enviar(PASTA_KIT / "SIM_TIR_TUR_boh_2026-08.xlsx")
    assert repetido.situacao == "repetido"

    corrigido_id, _ = _envio_do_arquivo("SIM_TIR_TUR_boh_2026-04_corrigido.xlsx")
    linhas = _consulta(
        "SELECT envio_id, pousada FROM pronta.fato_ocupacao "
        "WHERE cod_ibge = %s AND ano = 2026 AND mes = 4;",
        (TIRADENTES,),
    )
    assert len(linhas) == 10, "abril/2026 nao pode somar em dobro"
    assert {envio for envio, _ in linhas} == {corrigido_id}


def test_t3_mes_sem_cat_gera_aviso_quem_nao_enviou():
    alertas = _alertas("arquivo_nao_enviado")
    assert any(a["tipo_arquivo"] == "CAT" and a["mes_referencia"] == "06/2026" for a in alertas)


def test_t4_agosto_do_festival_e_destaque_positivo():
    alertas = _alertas("ocupacao_fora_normal")
    agosto = [a for a in alertas if a["mes"] == "08/2026"]
    assert agosto and agosto[0]["direcao"] == "acima"
    assert agosto[0]["_simulado"] is True


def test_t5_custo_por_participante_muito_acima_gera_alerta():
    alertas = _alertas("custo_evento")
    assert any("Festival de Inverno 2026" in a["evento"] for a in alertas)
    assert all(a["_nivel"] == "atencao" for a in alertas)


def test_t6_prestacao_de_contas_em_menos_de_30_dias():
    alertas = _alertas("prazo_conformidade")
    pnab = [a for a in alertas if "PNAB 2026" in a["etapa"]]
    assert pnab and 0 <= pnab[0]["dias"] < 30


def test_t7_datas_e_numeros_mistos_entram_convertidos():
    for ano in (2025, 2026):
        envio_id, status = _envio_do_arquivo(f"SIM_TIR_TUR_cat_atendimentos_{ano}.csv")
        assert status == "aprovado", f"CAT {ano} teve rejeicoes"
    dias = _consulta(
        "SELECT count(DISTINCT data) FROM pronta.fato_atendimento_cat "
        "WHERE cod_ibge = %s AND data BETWEEN '2026-01-01' AND '2026-01-31';",
        (TIRADENTES,),
    )[0][0]
    assert dias == 31


def test_t8_fim_de_semana_vazio_e_aviso_sem_bloquear():
    _, status = _envio_do_arquivo("SIM_TIR_TUR_boh_2025-10.xlsx")
    assert status == "aprovado"
    alertas = _alertas("qualidade_dado")
    assert any(a["pousada"] == "Pousada F" and a["mes"] == "10/2025" for a in alertas)


def _tem_icms() -> bool:
    return bool(
        _consulta(
            "SELECT 1 FROM pronta.fato_repasse_icms WHERE cod_ibge = %s LIMIT 1;", (TIRADENTES,)
        )
    )


def test_r1_queda_do_icms_esportes_em_2026():
    """Demo, secao 5: ICMS Esportes de jan-out/2026 ~60% abaixo de 2025 (dado real)."""
    if not _tem_icms():
        pytest.skip("ICMS nao coletado: rode uv run task demo")
    alertas = [a for a in _alertas("queda_repasse") if a["criterio"] == "Esportes"]
    assert alertas, "R1 nao disparou"
    assert alertas[0]["ano"] == 2026 and alertas[0]["variacao"] < -50
    assert alertas[0]["_simulado"] is False


def test_r2_turismo_zerado_em_2024_aparece_como_historico():
    """Demo, secao 5: ICMS Turismo zerado em 2024 (indice 0 nos 12 meses), dado real."""
    if not _tem_icms():
        pytest.skip("ICMS nao coletado: rode uv run task demo")
    alertas = [a for a in _alertas("criterio_zerado") if a["criterio"] == "Turismo"]
    assert alertas and alertas[0]["ano"] == 2024
    assert alertas[0]["historico"] is True
    assert alertas[0]["_nivel"] == "critico"


def test_tudo_que_usa_o_kit_vem_rotulado_simulado():
    sem_rotulo = _consulta(
        "SELECT count(*) FROM pronta.fato_ocupacao WHERE NOT simulado "
        "UNION ALL SELECT count(*) FROM pronta.fato_atendimento_cat WHERE NOT simulado;"
    )
    assert all(total == 0 for (total,) in sem_rotulo)
