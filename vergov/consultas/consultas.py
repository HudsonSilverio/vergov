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

import pandas as pd

from vergov.banco.conexao import conectar

TIMEOUT_MS = 3000  # 3 segundos por consulta (PRD secao 8)


class Consultas:
    """Porta unica de leitura para uma secretaria.

    Cada instancia e vinculada a uma secretaria e le apenas
    das views do schema sec_<secretaria>.
    """

    def __init__(self, secretaria: str):
        self.secretaria = secretaria
        self.schema = f"sec_{secretaria}"

    def _consultar(self, sql: str, params: tuple = ()) -> pd.DataFrame:
        """Executa SQL e retorna DataFrame. Conexao aberta e fechada a cada chamada."""
        conn = conectar(statement_timeout=TIMEOUT_MS)
        try:
            return pd.read_sql(sql, conn, params=params)
        finally:
            conn.close()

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
            f"patrocinio_captado, local, status, pct_execucao_evento, pct_publico_atingido "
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
            f"inscritos, aprovados, valor_por_projeto, status, taxa_aprovacao "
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
            f"horario_funcionamento, necessita_manutencao "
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
            GROUP BY i.indicador_id, i.numero_iso, i.tema, i.nome,
                     i.tipo, i.unidade, i.formula, isec.papel
            ORDER BY i.numero_iso;
            """,
            (secretaria,),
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
            f"indice, valor_rs, fonte "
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

    # === ALERTAS DE TURISMO (baseados em dados reais de ICMS) ===

    def alertas_turismo(self) -> list[dict]:
        """Calcula alertas de turismo baseados nos dados reais de ICMS.

        Regras em config/alertas_turismo.yaml (anatomia de 5 partes).
        R1: queda >25% no acumulado do ano vs mesmo periodo do ano anterior.
        R2: criterio zerado em ano que recebia no anterior.

        Returns:
            Lista de dicts com nivel, titulo, detalhe, responsavel, proximo_passo.
        """
        alertas = []
        try:
            anos = self.anos_repasse_disponiveis()
        except Exception:
            return alertas

        if len(anos) < 2:
            return alertas

        ano_atual = anos[0]
        ano_anterior = anos[1]

        try:
            acum_atual = self.repasse_icms_acumulado_ano(ano_atual)
            acum_anterior = self.repasse_icms_acumulado_ano(ano_anterior)
        except Exception:
            return alertas

        if acum_atual.empty or acum_anterior.empty:
            return alertas

        orgaos = {
            "Turismo": "Secult-MG",
            "Esportes": "SEDESE",
            "Patrimônio Cultural": "IEPHA-MG",
        }

        for _, row_ant in acum_anterior.iterrows():
            criterio = row_ant["criterio"]
            total_ant = float(row_ant["total_rs"])

            # Buscar mesmo criterio no ano atual
            row_atual = acum_atual[acum_atual["criterio"] == criterio]

            if row_atual.empty:
                total_at = 0.0
                meses_at = 0
            else:
                total_at = float(row_atual.iloc[0]["total_rs"])
                meses_at = int(row_atual.iloc[0]["meses"])

            # Proporcionalizar o ano anterior ao mesmo numero de meses
            meses_ant = int(row_ant["meses"])
            if meses_ant > 0 and meses_at > 0:
                total_ant_prop = total_ant / meses_ant * meses_at
            else:
                total_ant_prop = total_ant

            # R2: criterio zerado
            if total_at == 0 and total_ant > 0:
                indice_ant = float(row_ant["indice_medio"])
                alertas.append(
                    {
                        "nivel": "critico",
                        "titulo": f"ICMS {criterio} zerado em {ano_atual}",
                        "detalhe": (
                            f"Indice = 0 em {ano_atual} "
                            f"(ano anterior: {indice_ant:.6f}). "
                            f"Em {ano_anterior} o repasse foi R$ {total_ant:,.2f}."
                        ),
                        "responsavel": "Secretaria de Turismo",
                        "proximo_passo": ("Verificar habilitacao no programa e prazos de envio"),
                        "fonte": "FJP - Lei Robin Hood",
                    }
                )
                continue

            # R1: queda >25%
            if total_ant_prop > 0:
                variacao = (total_at - total_ant_prop) / total_ant_prop * 100
                if variacao < -25:
                    orgao = orgaos.get(criterio, "orgao responsavel")
                    alertas.append(
                        {
                            "nivel": "atencao",
                            "titulo": f"Queda no ICMS {criterio}",
                            "detalhe": (
                                f"R$ {total_at:,.2f} contra R$ {total_ant_prop:,.2f} "
                                f"no mesmo periodo ({variacao:+.0f}%). "
                                f"Comparando {meses_at} meses de {ano_atual} "
                                f"com proporcional de {ano_anterior}."
                            ),
                            "responsavel": "Secretaria de Turismo",
                            "proximo_passo": (
                                f"Verificar com a {orgao} o motivo da mudanca do indice"
                            ),
                            "fonte": "FJP - Lei Robin Hood",
                        }
                    )

        return alertas

    # === HISTORICO DE ENVIOS ===

    def historico_envios(self, limite: int = 50) -> pd.DataFrame:
        """Historico de envios da secretaria, do mais recente ao mais antigo.

        Retorna envio_id, nome_arquivo, status, regra_id, criado_em,
        total de linhas extraidas e total de rejeicoes.
        """
        return self._consultar(
            """
            SELECT
                e.envio_id,
                e.nome_arquivo,
                e.status,
                e.mensagem_erro,
                e.regra_id,
                e.tamanho_bytes,
                e.criado_em,
                e.atualizado_em,
                COALESCE(le.total_linhas, 0) AS total_linhas,
                COALESCE(rej.total_rejeicoes, 0) AS total_rejeicoes
            FROM bruta.envios e
            LEFT JOIN (
                SELECT envio_id, COUNT(*) AS total_linhas
                FROM bruta.linhas_extraidas
                GROUP BY envio_id
            ) le ON le.envio_id = e.envio_id
            LEFT JOIN (
                SELECT envio_id, COUNT(*) AS total_rejeicoes
                FROM tratada.rejeicoes
                GROUP BY envio_id
            ) rej ON rej.envio_id = e.envio_id
            WHERE e.secretaria = %s
            ORDER BY e.criado_em DESC
            LIMIT %s;
            """,
            (self.secretaria, limite),
        )
