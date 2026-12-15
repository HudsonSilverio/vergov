"""
Validador: bruta -> tratada.

Le as linhas de um envio ja lido (status 'lido'), valida cada uma com o
contrato Pydantic da regra, grava as validas na tabela da tratada e as
invalidas em tratada.rejeicoes com o motivo. No fim, da o status do envio:

    todas validas            -> aprovado
    validas e rejeitadas     -> aprovado_com_avisos
    nenhuma valida           -> com_problema

Modos de carga (chave 'carga.modo' da regra YAML):
    acrescentar / substituir_periodo -> INSERT. Nada e apagado: o dbt usa so o
        envio mais recente de cada periodo (decisao 013).
    upsert -> INSERT ... ON CONFLICT (chave_unica) DO UPDATE.

Padrao: caio-moliveira/sales-pipeline-project (validacao linha a linha).

Uso:
    from vergov.validador.validador import Validador

    Validador().validar_envio(envio_id=1)
"""

from __future__ import annotations

import json

from psycopg2.extras import execute_values
from pydantic import ValidationError

from vergov.banco.conexao import conectar
from vergov.contratos.atendimento_cat import AtendimentoCAT
from vergov.contratos.contrato_secretaria import ContratoSecretaria
from vergov.contratos.despesa_funcao import DespesaFuncao
from vergov.contratos.despesa_funcao_anual import DespesaFuncaoAnual
from vergov.contratos.despesa_pessoal import DespesaPessoal
from vergov.contratos.edital_fomento import EditalFomento
from vergov.contratos.emprego_caged import EmpregoCaged
from vergov.contratos.evento import Evento
from vergov.contratos.ocupacao_hoteleira import OcupacaoHoteleira
from vergov.contratos.oferta_cadastur import OfertaCadastur
from vergov.contratos.orcamento_secretaria import OrcamentoSecretaria
from vergov.contratos.patrimonio import Patrimonio
from vergov.contratos.pessoal import Pessoal
from vergov.contratos.pontuacao_patrimonio import PontuacaoPatrimonio
from vergov.contratos.prazo_conformidade import PrazoConformidade
from vergov.contratos.repasse_icms import RepasseICMS
from vergov.contratos.visitacao import Visitacao
from vergov.leitor.leitor import carregar_regras

# regra_id -> contrato Pydantic, tabela da tratada e colunas gravadas.
# envio_id e linha_id vem do envio; as outras colunas vem do contrato.
CONTRATOS: dict[str, dict] = {
    "fjp_robin_hood_valores_mes": {
        "modelo": RepasseICMS,
        "tabela": "tratada.repasse_icms",
        "campos": [
            "envio_id",
            "linha_id",
            "cod_ibge",
            "ano",
            "mes",
            "criterio",
            "indice",
            "valor_rs",
            "fonte",
        ],
    },
    "siconfi_rreo_anexo_02": {
        "modelo": DespesaFuncao,
        "tabela": "tratada.despesa_funcao",
        "campos": [
            "envio_id",
            "linha_id",
            "exercicio",
            "periodo",
            "cod_ibge",
            "coluna",
            "conta",
            "cod_conta",
            "valor",
            "rotulo",
            "populacao",
        ],
    },
    "siconfi_dca_anexo_i_e": {
        "modelo": DespesaFuncaoAnual,
        "tabela": "tratada.despesa_funcao_anual",
        "campos": [
            "envio_id",
            "linha_id",
            "exercicio",
            "cod_ibge",
            "instituicao",
            "coluna",
            "conta",
            "funcao_codigo",
            "subfuncao_codigo",
            "valor",
            "populacao",
        ],
    },
    "siconfi_rgf_anexo_01": {
        "modelo": DespesaPessoal,
        "tabela": "tratada.despesa_pessoal",
        "campos": [
            "envio_id",
            "linha_id",
            "exercicio",
            "periodo",
            "cod_ibge",
            "coluna",
            "conta",
            "cod_conta",
            "valor",
            "populacao",
            "poder",
            "instituicao",
        ],
    },
    "manual_orcamento_secretaria": {
        "modelo": OrcamentoSecretaria,
        "tabela": "tratada.orcamento_secretaria",
        "campos": [
            "envio_id",
            "linha_id",
            "exercicio",
            "funcao",
            "subfuncao",
            "programa",
            "acao",
            "dotacao_inicial",
            "credito_adicional",
            "dotacao_atualizada",
            "empenhado",
            "liquidado",
            "pago",
        ],
    },
    "manual_eventos": {
        "modelo": Evento,
        "tabela": "tratada.evento",
        "campos": [
            "envio_id",
            "linha_id",
            "evento_id_externo",
            "nome",
            "tipo",
            "data_inicio",
            "data_fim",
            "orcamento_previsto",
            "despesa_realizada",
            "publico_estimado",
            "publico_real",
            "patrocinio_captado",
            "local",
            "status",
            "origem_recurso",
            "situacao_prestacao_contas",
        ],
    },
    "manual_patrimonio": {
        "modelo": Patrimonio,
        "tabela": "tratada.patrimonio",
        "campos": [
            "envio_id",
            "linha_id",
            "bem_id_externo",
            "nome",
            "tipo",
            "endereco",
            "tombamento",
            "ano_tombamento",
            "estado_conservacao",
            "ultima_vistoria",
            "intervencao_necessaria",
            "custo_estimado_restauro",
            "responsavel",
        ],
    },
    "manual_editais_fomento": {
        "modelo": EditalFomento,
        "tabela": "tratada.edital_fomento",
        "campos": [
            "envio_id",
            "linha_id",
            "edital_id_externo",
            "nome_edital",
            "lei_base",
            "valor_total",
            "vagas",
            "data_abertura",
            "data_encerramento",
            "inscritos",
            "aprovados",
            "valor_por_projeto",
            "valor_pago",
            "prazo_prestacao_contas",
            "status",
        ],
    },
    "manual_visitacao": {
        "modelo": Visitacao,
        "tabela": "tratada.visitacao",
        "campos": [
            "envio_id",
            "linha_id",
            "ponto_id_externo",
            "nome",
            "tipo",
            "mes",
            "ano",
            "visitantes",
            "receita_ingresso",
            "horario_funcionamento",
            "necessita_manutencao",
        ],
    },
    "manual_contratos": {
        "modelo": ContratoSecretaria,
        "tabela": "tratada.contrato",
        "campos": [
            "envio_id",
            "linha_id",
            "contrato_id_externo",
            "fornecedor",
            "cnpj",
            "objeto",
            "tipo",
            "valor",
            "data_inicio",
            "data_fim",
            "evento_relacionado",
            "situacao",
        ],
    },
    "manual_cat_atendimentos": {
        "modelo": AtendimentoCAT,
        "tabela": "tratada.atendimento_cat",
        "campos": [
            "envio_id",
            "linha_id",
            "data",
            "ponto_atendimento",
            "tipo_publico",
            "uf_pais_origem",
            "quantidade",
        ],
    },
    "manual_boh": {
        "modelo": OcupacaoHoteleira,
        "tabela": "tratada.ocupacao_hoteleira",
        "campos": [
            "envio_id",
            "linha_id",
            "ano",
            "mes",
            "pousada",
            "uh_disponiveis",
            "uh_ocupadas_uteis",
            "uh_ocupadas_fds",
            "diarias_vendidas",
            "hospedes",
            "receita_hospedagem",
            "uf_origem_principal",
        ],
    },
    "manual_pessoal": {
        "modelo": Pessoal,
        "tabela": "tratada.pessoal",
        "campos": [
            "envio_id",
            "linha_id",
            "matricula",
            "cargo",
            "vinculo",
            "lotacao",
            "salario_bruto",
            "data_admissao",
            "ativo",
        ],
    },
    "manual_prazos_conformidade": {
        "modelo": PrazoConformidade,
        "tabela": "tratada.prazo_conformidade",
        "campos": [
            "envio_id",
            "linha_id",
            "programa",
            "etapa",
            "data_limite",
            "responsavel",
            "fonte",
            "situacao_fonte",
            "observacao",
        ],
    },
    "iepha_pontuacao_definitiva": {
        "modelo": PontuacaoPatrimonio,
        "tabela": "tratada.pontuacao_patrimonio",
        "campos": [
            "envio_id",
            "linha_id",
            "exercicio",
            "municipio",
            "politica_cultural",
            "investimentos",
            "inventario",
            "protecao_municipal",
            "soma_tombamentos",
            "soma_registros",
            "educacao_difusao",
            "pontuacao_total",
        ],
    },
    "cadastur_prestadores": {
        "modelo": OfertaCadastur,
        "tabela": "tratada.oferta_cadastur",
        "campos": [
            "envio_id",
            "linha_id",
            "data_referencia",
            "atividade",
            "cnpj",
            "uf",
            "municipio",
            "situacao_cadastral",
            "situacao_atividade",
            "tipo_estabelecimento",
            "tipo_hospedagem",
            "unidades_habitacionais",
            "leitos",
        ],
    },
    "caged_movimentacao": {
        "modelo": EmpregoCaged,
        "tabela": "tratada.emprego_caged",
        "campos": [
            "envio_id",
            "linha_id",
            "competencia",
            "cod_ibge6",
            "subclasse_cnae",
            "saldo",
            "quantidade",
        ],
    },
}


def registrar_contrato(regra_id: str, modelo, tabela: str, campos: list[str]) -> None:
    """Registra o contrato de uma regra nova (usado pelas fontes da D2 e D3)."""
    CONTRATOS[regra_id] = {"modelo": modelo, "tabela": tabela, "campos": campos}


def _sql_insert(tabela: str, campos: list[str], carga: dict) -> str:
    """Monta o INSERT do modo de carga da regra (execute_values usa VALUES %s)."""
    sql = f"INSERT INTO {tabela} ({', '.join(campos)}) VALUES %s"
    if carga.get("modo") == "upsert":
        chave = carga.get("chave_unica") or []
        atualizar = [c for c in campos if c not in chave]
        sets = ", ".join(f"{c} = EXCLUDED.{c}" for c in atualizar)
        sql += f" ON CONFLICT ({', '.join(chave)}) DO UPDATE SET {sets}"
    return sql


def _status_final(validos: int, rejeitados: int) -> str:
    if validos == 0:
        return "com_problema"
    if rejeitados > 0:
        return "aprovado_com_avisos"
    return "aprovado"


class Validador:
    """Valida linhas extraidas usando contratos Pydantic."""

    def __init__(self, regras: dict[str, dict] | None = None):
        self._regras = regras

    @property
    def regras(self) -> dict[str, dict]:
        if self._regras is None:
            self._regras = carregar_regras()
        return self._regras

    def validar_envio(self, envio_id: int) -> dict:
        """Valida todas as linhas de um envio 'lido' e da o status final.

        Returns:
            {"validos": int, "rejeitados": int, "regra_id": str, "status": str}
        """
        conexao = conectar()
        try:
            cursor = conexao.cursor()
            cursor.execute(
                "SELECT regra_id, status FROM bruta.envios WHERE envio_id = %s;",
                (envio_id,),
            )
            resultado = cursor.fetchone()
            if not resultado:
                raise ValueError(f"Envio {envio_id} nao encontrado")
            regra_id, status = resultado
            if not regra_id:
                raise ValueError(f"Envio {envio_id} nao tem regra associada")
            if regra_id not in CONTRATOS:
                raise ValueError(f"Sem contrato Pydantic para regra: {regra_id}")

            config = CONTRATOS[regra_id]
            tabela, campos, modelo = config["tabela"], config["campos"], config["modelo"]

            # Idempotente: envio ja validado nao e carregado de novo.
            if status != "lido":
                cursor.execute(f"SELECT count(*) FROM {tabela} WHERE envio_id = %s;", (envio_id,))
                validos = cursor.fetchone()[0]
                cursor.execute(
                    "SELECT count(DISTINCT linha_id) FROM tratada.rejeicoes WHERE envio_id = %s;",
                    (envio_id,),
                )
                return {
                    "validos": validos,
                    "rejeitados": cursor.fetchone()[0],
                    "regra_id": regra_id,
                    "status": status,
                }

            cursor.execute(
                "SELECT linha_id, dados FROM bruta.linhas_extraidas "
                "WHERE envio_id = %s ORDER BY numero_linha;",
                (envio_id,),
            )
            linhas = cursor.fetchall()

            lote_validos, lote_rejeicoes = [], []
            for linha_id, dados_json in linhas:
                dados = json.loads(dados_json) if isinstance(dados_json, str) else dados_json
                try:
                    registro = modelo(**dados).model_dump()
                except ValidationError as erro:
                    for detalhe in erro.errors():
                        campo = ".".join(str(loc) for loc in detalhe["loc"]) or "linha"
                        lote_rejeicoes.append(
                            (
                                envio_id,
                                linha_id,
                                campo,
                                str(dados.get(campo, ""))[:200],
                                detalhe["msg"][:500],
                                regra_id,
                            )
                        )
                    continue

                valores = []
                for campo in campos:
                    if campo == "envio_id":
                        valores.append(envio_id)
                    elif campo == "linha_id":
                        valores.append(linha_id)
                    else:
                        valores.append(registro.get(campo))
                lote_validos.append(tuple(valores))

            carga = (self.regras.get(regra_id) or {}).get("carga") or {}
            if lote_validos:
                execute_values(
                    cursor, _sql_insert(tabela, campos, carga), lote_validos, page_size=1000
                )
            if lote_rejeicoes:
                execute_values(
                    cursor,
                    "INSERT INTO tratada.rejeicoes "
                    "(envio_id, linha_id, campo, valor_original, motivo, regra_id) VALUES %s",
                    lote_rejeicoes,
                )

            validos = len(lote_validos)
            rejeitados = len({r[1] for r in lote_rejeicoes})
            status_final = _status_final(validos, rejeitados)
            mensagem = None
            if status_final == "com_problema":
                mensagem = "Nenhuma linha passou na validacao"
            cursor.execute(
                "UPDATE bruta.envios SET status = %s, mensagem_erro = %s, atualizado_em = now() "
                "WHERE envio_id = %s;",
                (status_final, mensagem, envio_id),
            )
            conexao.commit()
            return {
                "validos": validos,
                "rejeitados": rejeitados,
                "regra_id": regra_id,
                "status": status_final,
            }

        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def validar_todos(self) -> dict:
        """Valida todos os envios 'lido' (o leitor terminou, falta validar)."""
        conexao = conectar()
        try:
            cursor = conexao.cursor()
            cursor.execute(
                "SELECT envio_id FROM bruta.envios WHERE status = 'lido' ORDER BY envio_id;"
            )
            envios = [linha[0] for linha in cursor.fetchall()]
        finally:
            conexao.close()

        total_validos = total_rejeitados = 0
        for envio_id in envios:
            resultado = self.validar_envio(envio_id)
            total_validos += resultado["validos"]
            total_rejeitados += resultado["rejeitados"]
            print(
                f"  Envio {envio_id} ({resultado['regra_id']}): {resultado['validos']} "
                f"validos, {resultado['rejeitados']} rejeitados -> {resultado['status']}"
            )
        if not envios:
            print("Nenhum envio pendente de validacao.")
        return {
            "total_validos": total_validos,
            "total_rejeitados": total_rejeitados,
            "envios": len(envios),
        }


if __name__ == "__main__":
    Validador().validar_todos()
