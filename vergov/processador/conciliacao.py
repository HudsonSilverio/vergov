"""
Conciliacao: o total do arquivo bate com o total carregado no banco?

O tipo de conciliacao vem da regra YAML (chave 'conciliacao.tipo'). Regras
so com 'descricao' (sem 'tipo') sao documentacao e nao rodam aqui.

Tipos:
    total_em_aba: a planilha tem uma aba de total digitada a mao.
        conciliacao:
          tipo: total_em_aba
          aba: Total              # aba com o total
          cabecalho_linha: 1
          coluna_total: visitantes  # coluna somada na aba de total
          campo: visitantes         # campo somado nas linhas carregadas
          tolerancia: 0             # diferenca aceita

Se nao bater, o envio vira 'aprovado_com_avisos' e a diferenca vai para
a mensagem do envio. Nada e bloqueado: quem decide e a secretaria.
"""

from __future__ import annotations

import pandas as pd

from vergov.banco.conexao import conectar
from vergov.ingestao.ingestao import caminho_do_envio


def _total_carregado(cursor, envio_id: int, regra_id: str, campo: str) -> float:
    from vergov.validador.validador import CONTRATOS

    tabela = CONTRATOS[regra_id]["tabela"]
    cursor.execute(
        f"SELECT COALESCE(SUM({campo}), 0) FROM {tabela} WHERE envio_id = %s;", (envio_id,)
    )
    return float(cursor.fetchone()[0])


def _total_em_aba(cursor, envio_id: int, regra: dict, conf: dict) -> str | None:
    cursor.execute(
        "SELECT nome_arquivo, caminho_arquivo FROM bruta.envios WHERE envio_id = %s;",
        (envio_id,),
    )
    nome_arquivo, caminho_arquivo = cursor.fetchone()
    caminho = caminho_do_envio(nome_arquivo, caminho_arquivo)
    if caminho.suffix.lower() not in (".xlsx", ".xls"):
        return None  # CSV nao tem aba de total: nada a conciliar
    try:
        aba = pd.read_excel(
            caminho, sheet_name=conf["aba"], header=int(conf.get("cabecalho_linha", 1)) - 1
        )
    except (ValueError, KeyError):
        return f"Conciliacao: aba '{conf['aba']}' nao encontrada no arquivo"

    coluna = conf["coluna_total"]
    if coluna not in aba.columns:
        return f"Conciliacao: coluna '{coluna}' nao encontrada na aba '{conf['aba']}'"
    total_arquivo = float(pd.to_numeric(aba[coluna], errors="coerce").fillna(0).sum())
    total_banco = _total_carregado(cursor, envio_id, regra["id"], conf["campo"])
    diferenca = total_arquivo - total_banco
    if abs(diferenca) <= float(conf.get("tolerancia", 0)):
        return None

    def br(valor: float, sinal: str = "") -> str:
        return f"{valor:{sinal},.0f}".replace(",", ".")

    return (
        f"Conciliacao: a aba '{conf['aba']}' soma {br(total_arquivo)}, mas as linhas "
        f"carregadas somam {br(total_banco)} (diferenca de {br(diferenca, '+')})"
    )


TIPOS = {"total_em_aba": _total_em_aba}


def conciliar(envio_id: int, regra: dict) -> str | None:
    """Roda a conciliacao da regra. Devolve o aviso (ou None se bateu ou nao ha)."""
    conf = regra.get("conciliacao") or {}
    funcao = TIPOS.get(conf.get("tipo"))
    if not funcao:
        return None

    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute("SELECT status FROM bruta.envios WHERE envio_id = %s;", (envio_id,))
        status = cursor.fetchone()[0]
        if status not in ("aprovado", "aprovado_com_avisos"):
            return None
        aviso = funcao(cursor, envio_id, regra, conf)
        if aviso:
            cursor.execute(
                "UPDATE bruta.envios SET status = 'aprovado_com_avisos', mensagem_erro = %s, "
                "atualizado_em = now() WHERE envio_id = %s;",
                (aviso[:500], envio_id),
            )
            conexao.commit()
        return aviso
    finally:
        conexao.close()
