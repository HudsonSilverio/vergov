"""
Validador: Bronze → Silver.

Le linhas da bruta.linhas_extraidas, valida com contrato Pydantic,
e grava os validos em tratada.* e os invalidos em tratada.rejeicoes.

Padrao: caio-moliveira/sales-pipeline-project (transform.py)
        lvgalvao/data-engineering-roadmap (ProdutoSchema + validacao)

Uso:
    from vergov.validador.validador import Validador

    validador = Validador()
    resultado = validador.validar_envio(envio_id=1)
"""

import json
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from pydantic import ValidationError

from vergov.contratos.despesa_funcao import DespesaFuncao
from vergov.contratos.despesa_pessoal import DespesaPessoal

load_dotenv()

# Mapeamento: regra_id → (contrato Pydantic, tabela destino, campos da tabela)
CONTRATOS = {
    "siconfi_rreo_anexo_02": {
        "modelo": DespesaFuncao,
        "tabela": "tratada.despesa_funcao",
        "campos": [
            "envio_id", "linha_id", "exercicio", "periodo", "cod_ibge",
            "coluna", "conta", "cod_conta", "valor", "rotulo", "populacao",
        ],
    },
    "siconfi_rgf_anexo_01": {
        "modelo": DespesaPessoal,
        "tabela": "tratada.despesa_pessoal",
        "campos": [
            "envio_id", "linha_id", "exercicio", "periodo", "cod_ibge",
            "coluna", "conta", "cod_conta", "valor", "populacao",
            "poder", "instituicao",
        ],
    },
}


def _conectar():
    """Cria conexao com o Postgres."""
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "vergov"),
        user=os.getenv("POSTGRES_USER", "vergov"),
        password=os.getenv("POSTGRES_PASSWORD", "vergov_dev"),
    )


class Validador:
    """Valida linhas extraidas usando contratos Pydantic."""

    def validar_envio(self, envio_id: int) -> dict:
        """Valida todas as linhas de um envio.

        Returns:
            {"validos": int, "rejeitados": int, "regra_id": str}
        """
        conexao = _conectar()
        try:
            cursor = conexao.cursor()

            # Busca regra do envio
            cursor.execute(
                "SELECT regra_id FROM bruta.envios WHERE envio_id = %s;",
                (envio_id,),
            )
            resultado = cursor.fetchone()
            if not resultado:
                raise ValueError(f"Envio {envio_id} nao encontrado")

            regra_id = resultado[0]
            if not regra_id:
                raise ValueError(f"Envio {envio_id} nao tem regra associada")

            if regra_id not in CONTRATOS:
                raise ValueError(f"Sem contrato Pydantic para regra: {regra_id}")

            config = CONTRATOS[regra_id]
            modelo = config["modelo"]
            tabela = config["tabela"]
            campos = config["campos"]

            # Busca linhas extraidas
            cursor.execute(
                "SELECT linha_id, dados FROM bruta.linhas_extraidas "
                "WHERE envio_id = %s ORDER BY numero_linha;",
                (envio_id,),
            )
            linhas = cursor.fetchall()

            validos = 0
            rejeitados = 0
            lote_validos = []
            lote_rejeicoes = []

            placeholders = ", ".join(["%s"] * len(campos))
            campos_sql = ", ".join(campos)
            sql_insert = f"INSERT INTO {tabela} ({campos_sql}) VALUES ({placeholders})"

            for linha_id, dados_json in linhas:
                dados = json.loads(dados_json) if isinstance(dados_json, str) else dados_json

                try:
                    # Valida com Pydantic
                    registro = modelo(**dados)
                    registro_dict = registro.model_dump()

                    # Monta valores para INSERT em lote
                    valores = []
                    for campo in campos:
                        if campo == "envio_id":
                            valores.append(envio_id)
                        elif campo == "linha_id":
                            valores.append(linha_id)
                        else:
                            valores.append(registro_dict.get(campo))

                    lote_validos.append(tuple(valores))
                    validos += 1

                except ValidationError as erro:
                    for detalhe in erro.errors():
                        campo_erro = ".".join(str(loc) for loc in detalhe["loc"])
                        valor_original = dados.get(campo_erro, "")
                        lote_rejeicoes.append((
                            envio_id, linha_id, campo_erro,
                            str(valor_original)[:200], detalhe["msg"][:500],
                        ))
                    rejeitados += 1

            # Batch insert validos
            if lote_validos:
                cursor.executemany(sql_insert, lote_validos)

            # Batch insert rejeicoes
            if lote_rejeicoes:
                cursor.executemany(
                    "INSERT INTO tratada.rejeicoes "
                    "(envio_id, linha_id, campo, valor_original, motivo, gravidade) "
                    "VALUES (%s, %s, %s, %s, %s, 'erro')",
                    lote_rejeicoes,
                )

            conexao.commit()
            print(f"  Envio {envio_id} ({regra_id}): {validos} validos, {rejeitados} rejeitados")
            return {"validos": validos, "rejeitados": rejeitados, "regra_id": regra_id}

        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def validar_todos(self) -> dict:
        """Valida todos os envios aprovados que ainda nao foram validados.

        Returns:
            {"total_validos": int, "total_rejeitados": int, "envios": int}
        """
        conexao = _conectar()
        cursor = conexao.cursor()

        # Busca envios aprovados (leitor processou) que tenham regra conhecida
        cursor.execute(
            "SELECT envio_id, regra_id FROM bruta.envios "
            "WHERE status = 'aprovado' AND regra_id IS NOT NULL "
            "ORDER BY envio_id;"
        )
        envios = cursor.fetchall()
        conexao.close()

        if not envios:
            print("Nenhum envio pendente de validacao.")
            return {"total_validos": 0, "total_rejeitados": 0, "envios": 0}

        # Filtra so os que tem contrato disponivel
        envios_validos = [(eid, rid) for eid, rid in envios if rid in CONTRATOS]

        print(f"Validando {len(envios_validos)} envio(s)...\n")
        total_validos = 0
        total_rejeitados = 0

        for envio_id, regra_id in envios_validos:
            resultado = self.validar_envio(envio_id)
            total_validos += resultado["validos"]
            total_rejeitados += resultado["rejeitados"]

        print(f"\nTotal: {total_validos} validos, {total_rejeitados} rejeitados "
              f"de {len(envios_validos)} envio(s).")
        return {
            "total_validos": total_validos,
            "total_rejeitados": total_rejeitados,
            "envios": len(envios_validos),
        }


if __name__ == "__main__":
    validador = Validador()
    validador.validar_todos()
