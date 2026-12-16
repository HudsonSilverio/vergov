"""
Porta unica de leitura de dados (Regra 4 do CLAUDE.md).

Todas as consultas do painel, IA e (futuro) MCP passam por aqui.
Cada funcao recebe a secretaria do usuario e le das views sec_<secretaria>.
Timeout de 3 segundos por consulta (requisito nao funcional do PRD).

Padrao: caio-moliveira/sales-pipeline-project (analysis/ com funcoes separadas)

Uso:
    from vergov.consultas.consultas import Consultas

    c = Consultas("cultura_turismo")
    df = c.despesas_por_funcao(exercicio=2024, bimestre=5)
"""

import json
import re
import sys
import time

import pandas as pd
from psycopg2 import sql as psql

from vergov.banco.conexao import conectar

TIMEOUT_MS = 3000  # 3 segundos por consulta (PRD secao 8)


class Consultas:
    """Porta unica de leitura para uma secretaria.

    Cada instancia e vinculada a uma secretaria e le apenas das views do
    schema sec_<secretaria>, com o papel de banco da secretaria (SET ROLE):
    mesmo que uma consulta tente ler outra tabela, o banco recusa (regra 5).
    Toda consulta fica registrada em auditoria.consultas (regra 8).
    """

    def __init__(self, secretaria: str, usuario: str | None = None):
        if not re.fullmatch(r"[a-z][a-z0-9_]*", secretaria or ""):
            raise ValueError(f"Secretaria invalida: {secretaria!r}")
        self.secretaria = secretaria
        self.schema = f"sec_{secretaria}"
        self.papel = f"sec_{secretaria}_ro"
        self.usuario = usuario

    def _consultar(self, sql: str, params: tuple = ()) -> pd.DataFrame:
        """Executa SQL com o papel da secretaria e devolve DataFrame.

        Conexao aberta e fechada a cada chamada; limite de 3 s por consulta.
        """
        funcao = sys._getframe(1).f_code.co_name
        inicio = time.monotonic()
        conn = conectar(statement_timeout=TIMEOUT_MS)
        try:
            cursor = conn.cursor()
            cursor.execute(psql.SQL("SET ROLE {}").format(psql.Identifier(self.papel)))
            cursor.execute(sql, params or None)
            colunas = [coluna[0] for coluna in cursor.description]
            df = pd.DataFrame.from_records(cursor.fetchall(), columns=colunas, coerce_float=True)
            cursor.execute("RESET ROLE;")
            self._auditar(cursor, funcao, params, inicio, len(df))
            conn.commit()
            return df
        finally:
            conn.close()

    def _auditar(self, cursor, funcao: str, params: tuple, inicio: float, linhas: int) -> None:
        """Registra a consulta em auditoria.consultas (nunca apagada)."""
        cursor.execute(
            "INSERT INTO auditoria.consultas "
            "(usuario, secretaria, funcao, parametros, duracao_ms, linhas_retorno) "
            "VALUES (%s, %s, %s, %s, %s, %s);",
            (
                self.usuario,
                self.secretaria,
                funcao,
                json.dumps(list(params), default=str),
                int((time.monotonic() - inicio) * 1000),
                linhas,
            ),
        )

    def municipio(self) -> pd.DataFrame:
        """Retorna dados do municipio da secretaria."""
        return self._consultar(
            f"SELECT cod_ibge, nome, uf, populacao, microrregiao FROM {self.schema}.v_municipio;"
        )

    def despesas_por_funcao(
        self,
        exercicio: int | None = None,
        bimestre: int | None = None,
    ) -> pd.DataFrame:
        """Despesa por funcao (RREO).

        Args:
            exercicio: Filtrar por ano. Se None, retorna todos.
            bimestre: Filtrar por bimestre. Se None, retorna todos.

        Returns:
            DataFrame com funcao_subfuncao, dotacao_atualizada, empenhado, etc.
        """
        sql = (
            f"SELECT exercicio, bimestre, funcao_subfuncao, "
            f"dotacao_atualizada, empenhado, liquidado, pct_execucao "
            f"FROM {self.schema}.v_despesa_funcao "
            f"WHERE 1=1 "
        )
        params = []

        if exercicio is not None:
            sql += "AND exercicio = %s "
            params.append(exercicio)
        if bimestre is not None:
            sql += "AND bimestre = %s "
            params.append(bimestre)

        sql += "ORDER BY dotacao_atualizada DESC;"
        return self._consultar(sql, tuple(params))

    def indicador_pessoal_rcl(self, exercicio: int | None = None) -> pd.DataFrame:
        """Indicador de pessoal sobre RCL (RGF).

        Returns:
            DataFrame com quadrimestre, percentual_rcl, limite_maximo, situacao.
        """
        sql = (
            f"SELECT exercicio, quadrimestre, indicador, "
            f"despesa_pessoal_12m, percentual_rcl, limite_maximo, situacao "
            f"FROM {self.schema}.v_indicador_pessoal_rcl "
            f"WHERE 1=1 "
        )
        params = []

        if exercicio is not None:
            sql += "AND exercicio = %s "
            params.append(exercicio)

        sql += "ORDER BY exercicio, quadrimestre;"
        return self._consultar(sql, tuple(params))

    def execucao_por_funcao(
        self,
        exercicio: int | None = None,
        bimestre: int | None = None,
    ) -> pd.DataFrame:
        """Execucao orcamentaria por funcao com semaforo.

        Returns:
            DataFrame com funcao_subfuncao, pct_execucao, situacao_execucao.
        """
        sql = (
            f"SELECT exercicio, bimestre, funcao_subfuncao, "
            f"dotacao_atualizada, empenhado, pct_execucao, situacao_execucao "
            f"FROM {self.schema}.v_execucao_funcao "
            f"WHERE 1=1 "
        )
        params = []

        if exercicio is not None:
            sql += "AND exercicio = %s "
            params.append(exercicio)
        if bimestre is not None:
            sql += "AND bimestre = %s "
            params.append(bimestre)

        sql += "ORDER BY pct_execucao ASC;"
        return self._consultar(sql, tuple(params))

    def alertas(self, exercicio: int | None = None) -> pd.DataFrame:
        """Alertas fiscais ativos.

        Returns:
            DataFrame com gravidade, indicador, mensagem, periodo.
        """
        sql = (
            f"SELECT exercicio, periodo, tipo_periodo, "
            f"gravidade, indicador, mensagem, valor_atual, valor_referencia "
            f"FROM {self.schema}.v_alertas "
            f"WHERE 1=1 "
        )
        params = []

        if exercicio is not None:
            sql += "AND exercicio = %s "
            params.append(exercicio)

        sql += "ORDER BY gravidade, periodo;"
        return self._consultar(sql, tuple(params))

    def exercicios_disponiveis(self) -> list[int]:
        """Lista exercicios com dados disponveis."""
        df = self._consultar(
            f"SELECT DISTINCT exercicio FROM {self.schema}.v_despesa_funcao "
            f"ORDER BY exercicio DESC;"
        )
        return df["exercicio"].tolist() if not df.empty else []

    def bimestres_disponiveis(self, exercicio: int) -> list[int]:
        """Lista bimestres com dados para um exercicio."""
        df = self._consultar(
            f"SELECT DISTINCT bimestre FROM {self.schema}.v_despesa_funcao "
            f"WHERE exercicio = %s ORDER BY bimestre DESC;",
            (exercicio,),
        )
        return df["bimestre"].tolist() if not df.empty else []

    # === DADOS DA SECRETARIA DE CULTURA E TURISMO ===

    def orcamento_secretaria(self, exercicio: int | None = None) -> pd.DataFrame:
        """Orcamento da secretaria por funcao/subfuncao/programa/acao."""
        sql = (
            f"SELECT exercicio, funcao, subfuncao, programa, acao, "
            f"dotacao_inicial, credito_adicional, dotacao_atualizada, "
            f"empenhado, liquidado, pago, pct_execucao "
            f"FROM {self.schema}.v_orcamento_secretaria WHERE 1=1 "
        )
        params = []
        if exercicio is not None:
            sql += "AND exercicio = %s "
            params.append(exercicio)
        sql += "ORDER BY dotacao_atualizada DESC;"
        return self._consultar(sql, tuple(params))

    def eventos(self, exercicio: int | None = None, tipo: str | None = None) -> pd.DataFrame:
        """Eventos culturais e turisticos."""
        sql = (
            f"SELECT evento_id, nome, tipo, data_inicio, data_fim, exercicio, "
            f"orcamento_previsto, despesa_realizada, publico_estimado, publico_real, "
            f"patrocinio_captado, local, status, pct_execucao_evento, pct_publico_atingido, "
            f"origem_recurso, situacao_prestacao_contas, custo_por_participante "
            f"FROM {self.schema}.v_eventos WHERE 1=1 "
        )
        params = []
        if exercicio is not None:
            sql += "AND exercicio = %s "
            params.append(exercicio)
        if tipo is not None:
            sql += "AND tipo = %s "
            params.append(tipo)
        sql += "ORDER BY data_inicio DESC NULLS LAST;"
        return self._consultar(sql, tuple(params))

    def patrimonio(self, estado_conservacao: str | None = None) -> pd.DataFrame:
        """Bens do patrimonio historico."""
        sql = (
            f"SELECT patrimonio_id, nome, tipo, endereco, tombamento, "
            f"ano_tombamento, estado_conservacao, ultima_vistoria, "
            f"intervencao_necessaria, custo_estimado_restauro, "
            f"responsavel, prioridade_restauro "
            f"FROM {self.schema}.v_patrimonio WHERE 1=1 "
        )
        params = []
        if estado_conservacao is not None:
            sql += "AND estado_conservacao = %s "
            params.append(estado_conservacao)
        sql += "ORDER BY prioridade_restauro;"
        return self._consultar(sql, tuple(params))

    def editais(self, exercicio: int | None = None, status: str | None = None) -> pd.DataFrame:
        """Editais de fomento cultural."""
        sql = (
            f"SELECT edital_id, nome_edital, lei_base, valor_total, vagas, "
            f"data_abertura, data_encerramento, exercicio, "
            f"inscritos, aprovados, valor_por_projeto, status, taxa_aprovacao, "
            f"valor_pago, pct_pago, prazo_prestacao_contas, dias_para_prestacao_contas "
            f"FROM {self.schema}.v_editais WHERE 1=1 "
        )
        params = []
        if exercicio is not None:
            sql += "AND exercicio = %s "
            params.append(exercicio)
        if status is not None:
            sql += "AND status = %s "
            params.append(status)
        sql += "ORDER BY data_abertura DESC NULLS LAST;"
        return self._consultar(sql, tuple(params))

    def visitacao(self, ano: int | None = None, mes: int | None = None) -> pd.DataFrame:
        """Visitacao mensal em pontos turisticos."""
        sql = (
            f"SELECT visitacao_id, nome, tipo, mes, ano, "
            f"visitantes, receita_ingresso, "
            f"horario_funcionamento, necessita_manutencao, ano_mes "
            f"FROM {self.schema}.v_visitacao WHERE 1=1 "
        )
        params = []
        if ano is not None:
            sql += "AND ano = %s "
            params.append(ano)
        if mes is not None:
            sql += "AND mes = %s "
            params.append(mes)
        sql += "ORDER BY ano DESC, mes DESC, visitantes DESC;"
        return self._consultar(sql, tuple(params))

    def contratos_secretaria(self, situacao: str | None = None) -> pd.DataFrame:
        """Contratos da secretaria."""
        sql = (
            f"SELECT contrato_id, fornecedor, cnpj, objeto, tipo, "
            f"valor, data_inicio, data_fim, evento_relacionado, "
            f"situacao, dias_restantes "
            f"FROM {self.schema}.v_contratos WHERE 1=1 "
        )
        params = []
        if situacao is not None:
            sql += "AND situacao = %s "
            params.append(situacao)
        sql += "ORDER BY data_fim ASC NULLS LAST;"
        return self._consultar(sql, tuple(params))

    def pessoal(self, lotacao: str | None = None) -> pd.DataFrame:
        """Pessoal da secretaria."""
        sql = (
            f"SELECT pessoal_id, matricula, cargo, vinculo, lotacao, "
            f"salario_bruto, data_admissao, ativo, anos_servico "
            f"FROM {self.schema}.v_pessoal WHERE 1=1 "
        )
        params = []
        if lotacao is not None:
            sql += "AND lotacao = %s "
            params.append(lotacao)
        sql += "ORDER BY lotacao, cargo;"
        return self._consultar(sql, tuple(params))

    # === CATALOGO ISO 37120 ===

    def indicadores_iso(self) -> pd.DataFrame:
        """Indicadores ISO 37120 mapeados para esta secretaria.

        Cruza catalogo_iso.indicadores com indicador_secretaria
        e indicador_fonte para mostrar quais indicadores esta
        secretaria alimenta e de onde vem cada dado.
        """
        # Extrai nome da secretaria sem prefixo (cultura_turismo -> cultura_turismo)
        secretaria = self.secretaria
        return self._consultar(
            """
            SELECT
                i.indicador_id,
                i.numero_iso,
                i.tema,
                i.nome,
                i.descricao,
                i.tipo,
                i.unidade,
                i.formula,
                isec.papel,
                COALESCE(
                    string_agg(DISTINCT f.fonte_tipo, ', '),
                    'nao_mapeado'
                ) AS fontes,
                COALESCE(
                    string_agg(DISTINCT f.fonte_detalhe, ', '),
                    ''
                ) AS fontes_detalhe
            FROM catalogo_iso.indicadores i
            JOIN catalogo_iso.indicador_secretaria isec
                ON i.indicador_id = isec.indicador_id
            LEFT JOIN catalogo_iso.indicador_fonte f
                ON i.indicador_id = f.indicador_id
            WHERE isec.secretaria = %s
            GROUP BY i.indicador_id, i.numero_iso, i.tema, i.nome, i.descricao,
                     i.tipo, i.unidade, i.formula, isec.papel
            ORDER BY i.numero_iso;
            """,
            (secretaria,),
        )

    def iso_valores(self) -> pd.DataFrame:
        """Valores por ano dos indicadores ISO 37120 da secretaria (dbt, decisao 023).

        Indicador sem dado nao tem linha: o painel cruza com indicadores_iso().
        """
        return self._consultar(
            f"SELECT indicador_id, numero_iso, ano, valor, numerador, denominador, unidade, "
            f"tipo_dado, simulado, situacao, ano_completo, fonte, formula "
            f"FROM {self.schema}.v_indicador_iso ORDER BY indicador_id, ano;"
        )

    def indicadores_iso_todos(self) -> pd.DataFrame:
        """Todos os indicadores ISO 37120 do catalogo, com status por secretaria."""
        return self._consultar(
            """
            SELECT
                i.indicador_id,
                i.numero_iso,
                i.tema,
                i.nome,
                i.tipo,
                i.unidade,
                COALESCE(
                    string_agg(DISTINCT isec.secretaria, ', '),
                    'nao_atribuido'
                ) AS secretarias,
                COALESCE(
                    string_agg(DISTINCT f.fonte_tipo, ', '),
                    'nao_mapeado'
                ) AS fontes
            FROM catalogo_iso.indicadores i
            LEFT JOIN catalogo_iso.indicador_secretaria isec
                ON i.indicador_id = isec.indicador_id
            LEFT JOIN catalogo_iso.indicador_fonte f
                ON i.indicador_id = f.indicador_id
            GROUP BY i.indicador_id, i.numero_iso, i.tema, i.nome,
                     i.tipo, i.unidade
            ORDER BY i.numero_iso;
            """
        )

    def alertas_secretaria(self) -> pd.DataFrame:
        """Alertas da secretaria (contratos, patrimonio, editais, manutencao)."""
        return self._consultar(
            f"SELECT tipo_alerta, gravidade, mensagem, "
            f"valor_referencia, data_referencia "
            f"FROM {self.schema}.v_alertas_secretaria "
            f"ORDER BY gravidade;"
        )

    def exercicios_secretaria(self) -> list[int]:
        """Lista exercicios com dados de orcamento da secretaria."""
        df = self._consultar(
            f"SELECT DISTINCT exercicio FROM {self.schema}.v_orcamento_secretaria "
            f"ORDER BY exercicio DESC;"
        )
        return df["exercicio"].tolist() if not df.empty else []

    # === REPASSES ICMS (Lei Robin Hood / FJP) ===

    def repasse_icms(
        self,
        criterio: str | None = None,
        ano: int | None = None,
        mes: int | None = None,
    ) -> pd.DataFrame:
        """Repasses mensais de ICMS por criterio (Turismo, Patrimonio Cultural, Esportes).

        Args:
            criterio: Filtrar por criterio. Se None, retorna todos.
            ano: Filtrar por ano. Se None, retorna todos.
            mes: Filtrar por mes. Se None, retorna todos.

        Returns:
            DataFrame com ano, mes, criterio, indice, valor_rs, fonte.
        """
        sql = (
            f"SELECT repasse_id, cod_ibge, ano, mes, criterio, "
            f"indice, valor_rs, fonte, ano_mes "
            f"FROM {self.schema}.v_repasse_icms WHERE 1=1 "
        )
        params = []

        if criterio is not None:
            sql += "AND criterio = %s "
            params.append(criterio)
        if ano is not None:
            sql += "AND ano = %s "
            params.append(ano)
        if mes is not None:
            sql += "AND mes = %s "
            params.append(mes)

        sql += "ORDER BY ano, mes, criterio;"
        return self._consultar(sql, tuple(params))

    def repasse_icms_acumulado_ano(self, ano: int) -> pd.DataFrame:
        """Soma acumulada de repasses por criterio no ano.

        Returns:
            DataFrame com criterio, total_rs, indice_medio.
        """
        return self._consultar(
            f"SELECT criterio, "
            f"SUM(valor_rs) AS total_rs, "
            f"AVG(indice) AS indice_medio, "
            f"COUNT(*) AS meses "
            f"FROM {self.schema}.v_repasse_icms "
            f"WHERE ano = %s "
            f"GROUP BY criterio "
            f"ORDER BY total_rs DESC;",
            (ano,),
        )

    def repasse_icms_total_ano(self, ano: int) -> float:
        """Soma total dos criterios de interesse no ano (TUR01)."""
        df = self._consultar(
            f"SELECT COALESCE(SUM(valor_rs), 0) AS total "
            f"FROM {self.schema}.v_repasse_icms "
            f"WHERE ano = %s;",
            (ano,),
        )
        return float(df["total"].iloc[0]) if not df.empty else 0.0

    def repasse_icms_mensal(self, ano: int) -> pd.DataFrame:
        """Repasses mensais empilhados (para grafico de linhas por criterio).

        Returns:
            DataFrame com mes, criterio, valor_rs.
        """
        return self._consultar(
            f"SELECT mes, criterio, valor_rs "
            f"FROM {self.schema}.v_repasse_icms "
            f"WHERE ano = %s "
            f"ORDER BY mes, criterio;",
            (ano,),
        )

    def anos_repasse_disponiveis(self) -> list[int]:
        """Lista anos com dados de repasse ICMS."""
        df = self._consultar(
            f"SELECT DISTINCT ano FROM {self.schema}.v_repasse_icms ORDER BY ano DESC;"
        )
        return df["ano"].tolist() if not df.empty else []

    # === AREA DE TURISMO (demo de Tiradentes, D1-D4) ===

    def icms_total_mensal(self, ano: int | None = None) -> pd.DataFrame:
        """ICMS total do municipio e da area por mes (base do TUR02)."""
        sql = (
            f"SELECT ano, mes, ano_mes, icms_total_rs, icms_area_rs "
            f"FROM {self.schema}.v_icms_total_mensal WHERE 1=1 "
        )
        params: list = []
        if ano is not None:
            sql += "AND ano = %s "
            params.append(ano)
        return self._consultar(sql + "ORDER BY ano_mes;", tuple(params))

    def comparativo_icms(self, ano: int) -> pd.DataFrame:
        """ICMS da area por municipio e criterio no ano (comparacao regional, dado publico)."""
        return self._consultar(
            f"SELECT cod_ibge, municipio, criterio, sum(valor_rs) AS total_rs, "
            f"count(DISTINCT mes) AS meses, avg(indice) AS indice_medio "
            f"FROM {self.schema}.v_comparativo_icms WHERE ano = %s "
            f"GROUP BY cod_ibge, municipio, criterio ORDER BY municipio, criterio;",
            (ano,),
        )

    def indices_icms(self, cod_ibge: str | None = None) -> pd.DataFrame:
        """Serie mensal dos indices por criterio (aba Dinheiro)."""
        sql = (
            f"SELECT ano_mes, criterio, indice FROM {self.schema}.v_comparativo_icms "
            f"WHERE cod_ibge = COALESCE(%s, (SELECT cod_ibge FROM {self.schema}.v_municipio)) "
            f"ORDER BY ano_mes, criterio;"
        )
        return self._consultar(sql, (cod_ibge,))

    def comparativo_patrimonio(self, exercicio: int | None = None) -> pd.DataFrame:
        """Pontuacao do ICMS Patrimonio Cultural (IEPHA) - TUR04, dado publico."""
        sql = (
            f"SELECT cod_ibge, municipio, exercicio, politica_cultural, investimentos, "
            f"inventario, soma_tombamentos, soma_registros, educacao_difusao, "
            f"pontuacao_total, fonte FROM {self.schema}.v_comparativo_patrimonio WHERE 1=1 "
        )
        params: list = []
        if exercicio is not None:
            sql += "AND exercicio = %s "
            params.append(exercicio)
        return self._consultar(sql + "ORDER BY exercicio DESC, municipio;", tuple(params))

    def comparativo_gasto_area(self) -> pd.DataFrame:
        """Gasto da area no SICONFI (TUR05) por municipio e exercicio, dado publico."""
        return self._consultar(
            f"SELECT cod_ibge, municipio, populacao, exercicio, cultura_empenhado, "
            f"desporto_lazer_empenhado, turismo_empenhado, total_empenhado, total_pago, fonte "
            f"FROM {self.schema}.v_comparativo_gasto_area ORDER BY exercicio, municipio;"
        )

    def comparativo_oferta(self) -> pd.DataFrame:
        """Oferta cadastrada no Cadastur por municipio e atividade (TUR14)."""
        return self._consultar(
            f"SELECT cod_ibge, municipio, data_referencia, atividade, quantidade, "
            f"quantidade_regular, unidades_habitacionais, leitos, fonte "
            f"FROM {self.schema}.v_comparativo_oferta ORDER BY municipio, atividade;"
        )

    def comparativo_emprego(self) -> pd.DataFrame:
        """Empregos formais no turismo por municipio, mes e grupo (TUR13)."""
        return self._consultar(
            f"SELECT cod_ibge, municipio, ano_mes, grupo, admissoes, desligamentos, saldo, "
            f"fonte FROM {self.schema}.v_comparativo_emprego ORDER BY ano_mes, municipio;"
        )

    def prazos_conformidade(self, dias: int | None = None) -> pd.DataFrame:
        """Prazos (estaduais e de editais), com a fonte de cada data."""
        sql = (
            f"SELECT programa, etapa, data_limite, dias_restantes, responsavel, fonte, "
            f"situacao_fonte, observacao, simulado FROM {self.schema}.v_prazos WHERE 1=1 "
        )
        params: list = []
        if dias is not None:
            sql += "AND dias_restantes BETWEEN 0 AND %s "
            params.append(dias)
        return self._consultar(sql + "ORDER BY data_limite NULLS LAST;", tuple(params))

    def ocupacao_mensal(self) -> pd.DataFrame:
        """TUR07, TUR08 e TUR09 por mes (simulado)."""
        return self._consultar(
            f"SELECT ano, mes, ano_mes, pousadas_amostra, uhs_amostra, taxa_ocupacao, "
            f"taxa_ocupacao_uteis, taxa_ocupacao_fds, diarias, hospedes_amostra, receita, "
            f"diaria_media, revpar, uhs_cadastur, hospedes_estimados, "
            f"formula_hospedes_estimados, media_mesmo_mes_anos_anteriores, pousadas_sem_fds, "
            f"simulado FROM {self.schema}.v_indicador_ocupacao ORDER BY ano_mes;"
        )

    def atendimentos_cat(self, ano_mes_inicio=None, ano_mes_fim=None) -> pd.DataFrame:
        """Atendimentos no CAT por mes, tipo de publico e origem (TUR10, simulado)."""
        sql = (
            f"SELECT ano_mes, tipo_publico, uf_pais_origem, sum(quantidade) AS quantidade "
            f"FROM {self.schema}.v_atendimento_cat WHERE 1=1 "
        )
        params: list = []
        if ano_mes_inicio is not None:
            sql += "AND ano_mes >= %s "
            params.append(ano_mes_inicio)
        if ano_mes_fim is not None:
            sql += "AND ano_mes <= %s "
            params.append(ano_mes_fim)
        sql += "GROUP BY ano_mes, tipo_publico, uf_pais_origem ORDER BY ano_mes;"
        return self._consultar(sql, tuple(params))

    def atendimentos_cat_diarios(self, inicio, fim) -> pd.DataFrame:
        """Atendimentos por dia num intervalo (antes, durante e depois de um evento)."""
        return self._consultar(
            f"SELECT data, sum(quantidade) AS quantidade FROM {self.schema}.v_atendimento_cat "
            f"WHERE data BETWEEN %s AND %s GROUP BY data ORDER BY data;",
            (inicio, fim),
        )

    def alertas_turismo_dados(self) -> pd.DataFrame:
        """Alertas da area (dbt pronta.alertas_turismo); texto em alertas_texto.montar."""
        return self._consultar(
            f"SELECT alerta_chave, tipo, nivel, simulado, data_alerta, fonte, parametros "
            f"FROM {self.schema}.v_alertas_turismo ORDER BY data_alerta DESC;"
        )

    def alertas_turismo(self) -> list[dict]:
        """Alertas da area com as 5 partes em texto, ordenados (critico primeiro)."""
        from vergov.consultas.alertas_texto import montar, ordenar

        df = self.alertas_turismo_dados()
        return ordenar([montar(linha) for linha in df.to_dict(orient="records")])

    # === HISTORICO DE ENVIOS ===

    def historico_envios(self, limite: int = 50) -> pd.DataFrame:
        """Historico de envios da secretaria, do mais recente ao mais antigo.

        Retorna envio_id, nome_arquivo, status, regra_id, criado_em,
        total de linhas extraidas e total de rejeicoes.
        """
        return self._consultar(
            f"SELECT envio_id, nome_arquivo, status, mensagem_erro, regra_id, "
            f"tamanho_bytes, criado_em, atualizado_em, total_linhas, total_rejeicoes, "
            f"total_repetidos "
            f"FROM {self.schema}.v_envios ORDER BY criado_em DESC LIMIT %s;",
            (limite,),
        )

    def rejeicoes_envio(self, envio_id: int, limite: int = 20) -> pd.DataFrame:
        """Motivos de rejeicao de um envio, com a linha do arquivo (para o upload)."""
        return self._consultar(
            f"SELECT numero_linha, aba_ou_pagina, campo, valor_original, motivo "
            f"FROM {self.schema}.v_rejeicoes WHERE envio_id = %s "
            f"ORDER BY numero_linha LIMIT %s;",
            (envio_id, limite),
        )
