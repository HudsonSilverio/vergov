"""
Pagina: Upload de Arquivos.

Permite enviar CSV ou Excel pelo painel. O arquivo passa pelo
pipeline completo: registro de envio -> leitor -> validador (Regra 1).
"""

import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

import streamlit as st

from vergov.banco.conexao import conectar as _conectar
from vergov.leitor.leitor import Leitor, _deve_ignorar, carregar_regras, identificar_regra
from vergov.validador.validador import CONTRATOS, Validador

_logger = logging.getLogger(__name__)

_EXTENSOES = ["csv", "xlsx", "xls"]

# Tipos de dado e o que esperar
_TIPOS_DADO = {
    "manual_orcamento_secretaria": {
        "nome": "Orcamento da Secretaria",
        "icone": "💰",
        "colunas": "exercicio, funcao, subfuncao, programa, acao, dotacao_inicial...",
    },
    "manual_eventos": {
        "nome": "Eventos Culturais",
        "icone": "🎭",
        "colunas": "evento_id, nome, tipo, data_inicio, data_fim, orcamento_previsto...",
    },
    "manual_patrimonio": {
        "nome": "Patrimonio Historico",
        "icone": "🏛️",
        "colunas": "bem_id, nome, tipo, tombamento, estado_conservacao...",
    },
    "manual_editais_fomento": {
        "nome": "Editais de Fomento",
        "icone": "📜",
        "colunas": "edital_id, nome_edital, lei_base, valor_total, vagas...",
    },
    "manual_visitacao": {
        "nome": "Visitacao Turistica",
        "icone": "🎫",
        "colunas": "ponto_id, nome, tipo, mes, ano, visitantes, receita_ingresso...",
    },
    "manual_contratos": {
        "nome": "Contratos",
        "icone": "📋",
        "colunas": "contrato_id, fornecedor, cnpj, objeto, tipo, valor...",
    },
    "manual_pessoal": {
        "nome": "Pessoal",
        "icone": "👥",
        "colunas": "matricula, cargo, vinculo, lotacao, salario_bruto...",
    },
    "manual_cat_atendimentos": {
        "nome": "Atendimento CAT",
        "icone": "🏢",
        "colunas": "data, ponto_atendimento, tipo_publico, uf_pais_origem, quantidade",
    },
    "manual_boh": {
        "nome": "Ocupacao Hoteleira (BOH)",
        "icone": "🏨",
        "colunas": "pousada, uh_disponiveis, uh_ocupadas_uteis, hospedes, receita...",
    },
}


def _contar_validos_envio(cursor, envio_id: int, regra_id: str | None) -> int:
    """Conta quantas linhas validas existem na Silver para um envio."""
    if not regra_id or regra_id not in CONTRATOS:
        return 0
    tabela = CONTRATOS[regra_id]["tabela"]
    cursor.execute(f"SELECT count(*) FROM {tabela} WHERE envio_id = %s;", (envio_id,))
    return cursor.fetchone()[0]


def _limpar_envio_para_reprocessar(cursor, envio_id: int, regra_id: str | None) -> None:
    """Remove dados anteriores do envio para permitir reprocessamento limpo."""
    if regra_id and regra_id in CONTRATOS:
        tabela = CONTRATOS[regra_id]["tabela"]
        cursor.execute(f"DELETE FROM {tabela} WHERE envio_id = %s;", (envio_id,))
    cursor.execute("DELETE FROM tratada.rejeicoes WHERE envio_id = %s;", (envio_id,))
    cursor.execute("DELETE FROM bruta.linhas_extraidas WHERE envio_id = %s;", (envio_id,))
    cursor.execute(
        "UPDATE bruta.envios "
        "SET status = 'recebido', regra_id = NULL, regra_versao = NULL, "
        "mensagem_erro = NULL, atualizado_em = now() "
        "WHERE envio_id = %s;",
        (envio_id,),
    )


def _registrar_envio(
    nome_arquivo: str,
    conteudo: bytes,
    secretaria: str,
    usuario_email: str,
    forcar_reprocessamento: bool = False,
) -> tuple[int | None, str]:
    """Registra o envio no banco ou libera reprocessamento se falhou antes.

    Returns:
        (envio_id, situacao): situacao pode ser 'novo', 'reprocessado' ou 'duplicado'.
    """
    hash_sha = hashlib.sha256(conteudo).hexdigest()
    conexao = _conectar()
    try:
        cursor = conexao.cursor()

        cursor.execute(
            "SELECT envio_id, status, regra_id FROM bruta.envios WHERE hash_sha256 = %s;",
            (hash_sha,),
        )
        existente = cursor.fetchone()
        if existente:
            envio_id, status_ant, regra_ant = existente
            validos_ant = _contar_validos_envio(cursor, envio_id, regra_ant)
            falhou_antes = status_ant in ("com_problema", "recebido") or validos_ant == 0

            if not falhou_antes and not forcar_reprocessamento:
                return None, "duplicado"

            _limpar_envio_para_reprocessar(cursor, envio_id, regra_ant)
            conexao.commit()
            return envio_id, "reprocessado"

        cursor.execute(
            """
            INSERT INTO bruta.envios
                (origem, fonte, secretaria, nome_arquivo, hash_sha256,
                 tamanho_bytes, enviado_por, status)
            VALUES ('secretaria', 'upload_painel', %s, %s, %s, %s, %s, 'recebido')
            RETURNING envio_id;
            """,
            (
                secretaria,
                nome_arquivo,
                hash_sha,
                len(conteudo),
                usuario_email,
            ),
        )
        envio_id = cursor.fetchone()[0]
        conexao.commit()
        return envio_id, "novo"
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()


def _processar_envio_upload(envio_id: int, conteudo: bytes, nome_arquivo: str) -> dict:
    """Processa envio: leitor + validador. Respeita Regra 1."""
    conexao = _conectar()
    try:
        cursor = conexao.cursor()

        cursor.execute(
            "UPDATE bruta.envios SET status = 'processando', atualizado_em = now() "
            "WHERE envio_id = %s;",
            (envio_id,),
        )
        conexao.commit()

        leitor = Leitor()
        dados = leitor.ler_bytes(nome_arquivo, conteudo)

        if not dados:
            cursor.execute(
                "UPDATE bruta.envios SET status = 'com_problema', "
                "mensagem_erro = 'Arquivo vazio', atualizado_em = now() "
                "WHERE envio_id = %s;",
                (envio_id,),
            )
            conexao.commit()
            return {"status": "erro", "mensagem": "Arquivo vazio"}

        regras = carregar_regras()
        regra = identificar_regra(dados, regras)

        if not regra:
            cursor.execute(
                "UPDATE bruta.envios SET status = 'com_problema', "
                "mensagem_erro = 'Nenhuma regra reconheceu este arquivo', "
                "atualizado_em = now() WHERE envio_id = %s;",
                (envio_id,),
            )
            conexao.commit()
            campos = list(dados[0].keys()) if dados else []
            return {
                "status": "erro",
                "mensagem": f"Nenhuma regra reconheceu este arquivo. Campos: {campos}",
            }

        regra_id = regra["id"]
        regra_versao = regra["versao"]
        mapeamento = regra.get("mapeamento", {})

        cursor.execute(
            "UPDATE bruta.envios SET regra_id = %s, regra_versao = %s, atualizado_em = now() "
            "WHERE envio_id = %s;",
            (regra_id, regra_versao, envio_id),
        )

        linhas_inseridas = 0
        for i, registro in enumerate(dados):
            if _deve_ignorar(registro, regra):
                continue

            dados_mapeados = {}
            for campo_origem, campo_destino in mapeamento.items():
                if campo_origem in registro:
                    dados_mapeados[campo_destino] = registro[campo_origem]
            for campo, valor in registro.items():
                if campo not in mapeamento:
                    dados_mapeados[campo] = valor

            cursor.execute(
                "INSERT INTO bruta.linhas_extraidas "
                "(envio_id, numero_linha, dados, regra_id, regra_versao) "
                "VALUES (%s, %s, %s, %s, %s);",
                (
                    envio_id,
                    i + 1,
                    json.dumps(dados_mapeados, ensure_ascii=False, default=str),
                    regra_id,
                    regra_versao,
                ),
            )
            linhas_inseridas += 1

        cursor.execute(
            "UPDATE bruta.envios SET status = 'aprovado', atualizado_em = now() "
            "WHERE envio_id = %s;",
            (envio_id,),
        )
        conexao.commit()

        validador = Validador()
        resultado = validador.validar_envio(envio_id)

        amostra_rejeicoes = []
        if resultado["rejeitados"] > 0:
            cursor.execute(
                "SELECT campo, valor_original, motivo "
                "FROM tratada.rejeicoes WHERE envio_id = %s "
                "ORDER BY rejeicao_id LIMIT 10;",
                (envio_id,),
            )
            amostra_rejeicoes = cursor.fetchall()

        if resultado["validos"] == 0 and resultado["rejeitados"] > 0:
            cursor.execute(
                "UPDATE bruta.envios SET status = 'com_problema', "
                "mensagem_erro = 'Todas as linhas foram rejeitadas na validacao', "
                "atualizado_em = now() WHERE envio_id = %s;",
                (envio_id,),
            )
            conexao.commit()
        elif resultado["rejeitados"] > 0:
            cursor.execute(
                "UPDATE bruta.envios SET status = 'aprovado_com_avisos', "
                "atualizado_em = now() WHERE envio_id = %s;",
                (envio_id,),
            )
            conexao.commit()

        tipo_info = _TIPOS_DADO.get(regra_id, {})
        nome_tipo = tipo_info.get("nome", regra_id)

        return {
            "status": "ok",
            "regra": regra_id,
            "nome_tipo": nome_tipo,
            "linhas_extraidas": linhas_inseridas,
            "validos": resultado["validos"],
            "rejeitados": resultado["rejeitados"],
            "amostra_rejeicoes": amostra_rejeicoes,
        }

    except Exception as erro:
        conexao.rollback()
        try:
            cursor = conexao.cursor()
            cursor.execute(
                "UPDATE bruta.envios SET status = 'com_problema', "
                "mensagem_erro = %s, atualizado_em = now() WHERE envio_id = %s;",
                (str(erro)[:500], envio_id),
            )
            conexao.commit()
        except Exception:
            pass
        return {"status": "erro", "mensagem": str(erro)}
    finally:
        conexao.close()


def _recriar_views_secretaria() -> None:
    """Recria views sec_cultura_turismo que sao invalidadas pelo dbt build (Decisao 005)."""
    caminho_sql = (
        Path(__file__).resolve().parent.parent.parent
        / "banco"
        / "migracoes"
        / "009_atualizar_views_cultura_turismo.sql"
    )
    sql = caminho_sql.read_text(encoding="utf-8")
    conexao = _conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(sql)
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()


def _comando_dbt() -> list[str] | None:
    """Resolve o executavel do dbt no mesmo venv ou via uv."""
    pasta_bin = Path(sys.executable).resolve().parent
    for nome in ("dbt.exe", "dbt"):
        candidato = pasta_bin / nome
        if candidato.exists():
            return [str(candidato), "build"]
    dbt_path = shutil.which("dbt")
    if dbt_path:
        return [dbt_path, "build"]
    uv_path = shutil.which("uv")
    if uv_path:
        return [uv_path, "run", "dbt", "build"]
    return None


def _rodar_dbt_build() -> dict:
    """Roda dbt build e recria as views da secretaria.

    O dbt transforma os dados da Silver (tratada) em tabelas prontas
    para o dashboard: calcula % de execucao, dias restantes de contrato,
    gera alertas automaticos, etc.

    Returns:
        {"ok": bool, "mensagem": str}
    """
    pasta_dbt = Path(__file__).resolve().parent.parent.parent.parent / "transformacao"
    cmd = _comando_dbt()
    if not cmd:
        return {
            "ok": False,
            "mensagem": (
                "Executavel 'dbt' nao encontrado. "
                "Rode manualmente: cd transformacao && uv run dbt build"
            ),
        }

    try:
        resultado = subprocess.run(
            cmd,
            cwd=str(pasta_dbt),
            capture_output=True,
            text=True,
            timeout=120,
            env={**os.environ, "DBT_PROFILES_DIR": str(pasta_dbt)},
        )
        if resultado.returncode == 0:
            _recriar_views_secretaria()
            return {"ok": True, "mensagem": "dbt build e views atualizados com sucesso."}
        erro = (resultado.stderr or resultado.stdout or "")[-500:]
        return {"ok": False, "mensagem": erro}
    except subprocess.TimeoutExpired:
        return {"ok": False, "mensagem": "dbt build excedeu o tempo limite (120s)."}
    except Exception as e:
        return {"ok": False, "mensagem": str(e)[:500]}


def _excluir_envio(envio_id: int, regra_id: str | None) -> dict:
    """Remove envio e todos os dados derivados (cascata manual).

    Ordem de exclusao: Silver -> rejeicoes -> linhas_extraidas -> envio.
    Regra 9 do CLAUDE.md: banco e permanente, exclusao com confirmacao.

    Returns:
        {"ok": bool, "mensagem": str}
    """
    conexao = _conectar()
    try:
        cursor = conexao.cursor()

        # 1. Tabela Silver (pela regra_id)
        if regra_id and regra_id in CONTRATOS:
            tabela = CONTRATOS[regra_id]["tabela"]
            cursor.execute(f"DELETE FROM {tabela} WHERE envio_id = %s;", (envio_id,))

        # 2. Rejeicoes
        cursor.execute("DELETE FROM tratada.rejeicoes WHERE envio_id = %s;", (envio_id,))

        # 3. Linhas extraidas
        cursor.execute("DELETE FROM bruta.linhas_extraidas WHERE envio_id = %s;", (envio_id,))

        # 4. Envio
        cursor.execute("DELETE FROM bruta.envios WHERE envio_id = %s;", (envio_id,))

        conexao.commit()
        return {"ok": True, "mensagem": f"Envio #{envio_id} removido com sucesso."}
    except Exception as e:
        conexao.rollback()
        return {"ok": False, "mensagem": str(e)[:300]}
    finally:
        conexao.close()


def _secao_historico(consultas) -> None:
    """Renderiza a secao de historico de envios com opcao de exclusao."""
    st.markdown("---")
    st.markdown(
        '<div class="section-header">Historico de Envios</div>',
        unsafe_allow_html=True,
    )

    historico = consultas.historico_envios(limite=50)

    if historico.empty:
        st.markdown(
            '<div class="iso-card">'
            '<div class="iso-meta">Nenhum arquivo enviado ainda.</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        return

    _BADGE = {
        "aprovado": '<span class="badge badge-verde">aprovado</span>',
        "aprovado_com_avisos": '<span class="badge badge-ambar">com avisos</span>',
        "com_problema": '<span class="badge badge-vermelho">com problema</span>',
        "processando": '<span class="badge badge-azul">processando</span>',
        "recebido": '<span class="badge badge-azul">recebido</span>',
    }

    for _, row in historico.iterrows():
        eid = row["envio_id"]
        badge = _BADGE.get(row["status"], f'<span class="badge">{row["status"]}</span>')
        regra_id = row.get("regra_id") or ""
        tipo_info = _TIPOS_DADO.get(regra_id, {})
        nome_tipo = tipo_info.get("nome", regra_id or "Desconhecido")
        icone = tipo_info.get("icone", "📄")
        validos = max(0, int(row["total_linhas"]) - int(row["total_rejeicoes"]))
        rejeicoes = int(row["total_rejeicoes"])
        data_str = row["criado_em"].strftime("%d/%m/%Y %H:%M") if row["criado_em"] else ""

        col_info, col_num, col_acao = st.columns([4, 2, 1])

        with col_info:
            st.markdown(
                f'<div style="padding: 6px 0;">'
                f'<span style="font-weight: 600; color: #F2F5F9;">'
                f"{icone} {row['nome_arquivo']}</span> {badge}<br>"
                f'<span style="color: #9AA4B2; font-size: 12px;">'
                f"{nome_tipo} &middot; {data_str}"
                f"</span></div>",
                unsafe_allow_html=True,
            )

        with col_num:
            st.markdown(
                f'<div style="padding: 8px 0; font-size: 12px; color: #9AA4B2;">'
                f'Validas: <strong style="color: #22C55E;">{validos}</strong> &middot; '
                f'Rejeitadas: <strong style="color: #EF4444;">{rejeicoes}</strong>'
                f"</div>",
                unsafe_allow_html=True,
            )

        with col_acao:
            if st.button("🗑️", key=f"del_{eid}", help="Excluir envio"):
                st.session_state[f"confirmar_del_{eid}"] = True

        # Confirmacao em 2 passos (Regra 9: banco e permanente)
        if st.session_state.get(f"confirmar_del_{eid}"):
            st.warning(
                f"Tem certeza? Isso remove '{row['nome_arquivo']}' "
                "e todos os dados derivados. Esta acao nao pode ser desfeita."
            )
            col_sim, col_nao, _ = st.columns([1, 1, 3])
            with col_sim:
                if st.button("Sim, excluir", key=f"sim_{eid}", type="primary"):
                    resultado = _excluir_envio(eid, regra_id or None)
                    if resultado["ok"]:
                        st.success(resultado["mensagem"])
                        st.session_state.pop(f"confirmar_del_{eid}", None)
                        st.rerun()
                    else:
                        st.error(f"Erro: {resultado['mensagem']}")
            with col_nao:
                if st.button("Cancelar", key=f"nao_{eid}"):
                    st.session_state.pop(f"confirmar_del_{eid}", None)
                    st.rerun()

        # Mensagem de erro (se houver)
        if row["status"] == "com_problema" and row.get("mensagem_erro"):
            st.caption(f"Erro: {row['mensagem_erro']}")

        st.markdown(
            '<hr style="margin: 4px 0; border-color: #1A212B; opacity: 0.5;">',
            unsafe_allow_html=True,
        )


def mostrar(consultas, usuario: dict):
    """Renderiza a pagina de upload."""
    st.markdown(
        '<h1 style="margin-bottom: 4px;">Upload de Dados</h1>'
        '<p style="color: #9AA4B2; font-size: 14px; margin-bottom: 24px;">'
        "Envie arquivos CSV ou Excel. O sistema identifica automaticamente "
        "o tipo de dado e valida antes de gravar.</p>",
        unsafe_allow_html=True,
    )

    # Tipos aceitos em cards
    st.markdown(
        '<div class="section-header">Tipos de arquivo aceitos</div>',
        unsafe_allow_html=True,
    )

    cols = st.columns(4)
    for i, (regra_id, info) in enumerate(_TIPOS_DADO.items()):
        with cols[i % 4]:
            st.markdown(
                f'<div class="iso-card" style="text-align: center; padding: 14px;">'
                f'<div style="font-size: 24px; margin-bottom: 4px;">{info["icone"]}</div>'
                f'<div class="iso-nome" style="font-size: 13px;">{info["nome"]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # Upload
    arquivo = st.file_uploader(
        "Arraste ou selecione o arquivo",
        type=_EXTENSOES,
        help="Aceita CSV (separador , ou ;), XLSX e XLS.",
    )

    if arquivo is not None:
        conteudo = arquivo.read()

        st.markdown(
            f'<div class="iso-card">'
            f'<div class="iso-nome">{arquivo.name}</div>'
            f'<div class="iso-meta">{len(conteudo):,} bytes</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

        # Preview
        with st.expander("Pre-visualizar dados", expanded=True):
            try:
                leitor = Leitor()
                dados = leitor.ler_bytes(arquivo.name, conteudo)
                if dados:
                    import pandas as pd

                    df = pd.DataFrame(dados[:10])
                    st.dataframe(df, width="stretch", hide_index=True)
                    st.caption(f"Mostrando {min(10, len(dados))} de {len(dados)} linha(s)")

                    regras = carregar_regras()
                    regra = identificar_regra(dados, regras)
                    if regra:
                        tipo_info = _TIPOS_DADO.get(regra["id"], {})
                        nome = tipo_info.get("nome", regra["id"])
                        icone = tipo_info.get("icone", "📄")
                        st.success(f"{icone} Tipo identificado: **{nome}** (v{regra['versao']})")
                    else:
                        st.warning(
                            "Nenhuma regra reconheceu este arquivo. "
                            "Verifique se os nomes das colunas estao corretos."
                        )
                else:
                    st.warning("Arquivo vazio.")
            except Exception as e:
                st.error(f"Erro ao ler: {e}")

        st.markdown("<br>", unsafe_allow_html=True)

        reprocessar = st.checkbox(
            "Substituir e reprocessar se este arquivo ja tiver sido enviado antes",
            value=False,
            help=(
                "Envios anteriores que falharam ou tiveram 0 linhas validas "
                "sao reprocessados automaticamente."
            ),
        )

        # Botoes: Enviar e Cancelar lado a lado
        col_enviar, col_cancelar = st.columns([3, 1])
        with col_enviar:
            enviar = st.button(
                "Enviar para o pipeline",
                type="primary",
                use_container_width=True,
            )
        with col_cancelar:
            cancelar = st.button(
                "Cancelar",
                use_container_width=True,
                help="Remove o arquivo selecionado sem enviar.",
            )

        if cancelar:
            st.session_state.pop("uploaded_file_uploader", None)
            st.info("Upload cancelado. O arquivo foi descartado.")
            st.rerun()

        if enviar:
            with st.spinner("Registrando envio..."):
                envio_id, situacao = _registrar_envio(
                    nome_arquivo=arquivo.name,
                    conteudo=conteudo,
                    secretaria=usuario["secretaria"],
                    usuario_email=usuario["email"],
                    forcar_reprocessamento=reprocessar,
                )

            if envio_id is None:
                st.warning(
                    "Este arquivo ja foi enviado e validado anteriormente (hash duplicado). "
                    "Marque a opcao acima caso queira reprocessar."
                )
                return

            if situacao == "reprocessado":
                st.info("Reprocessando envio anterior com o mesmo arquivo...")

            with st.spinner("Processando: leitura + validacao..."):
                resultado = _processar_envio_upload(envio_id, conteudo, arquivo.name)

            if resultado["status"] == "ok":
                if resultado["validos"] > 0:
                    st.markdown(
                        '<div class="alerta-medio" style="border-left-color: #22C55E;">'
                        "<strong>Arquivo processado com sucesso!</strong></div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.error("Nenhuma linha foi validada. Verifique os motivos de rejeicao abaixo.")

                col1, col2, col3 = st.columns(3)
                col1.metric("Tipo", resultado["nome_tipo"])
                col2.metric("Linhas Validas", resultado["validos"])
                col3.metric("Rejeitadas", resultado["rejeitados"])

                if resultado.get("amostra_rejeicoes"):
                    with st.expander(
                        f"Ver motivos das rejeicoes ({resultado['rejeitados']})",
                        expanded=resultado["validos"] == 0,
                    ):
                        for campo, valor_orig, motivo in resultado["amostra_rejeicoes"]:
                            st.write(f"- **{campo}** (`{valor_orig}`): {motivo}")

                if resultado["validos"] > 0:
                    # Roda dbt build automaticamente para atualizar dashboard
                    with st.spinner("Atualizando indicadores e alertas (dbt build)..."):
                        dbt = _rodar_dbt_build()

                    if dbt["ok"]:
                        st.success("Dados prontos! Volte ao Dashboard para ver os resultados.")
                    else:
                        _logger.warning("dbt build nao executado: %s", dbt["mensagem"])
                        st.success(
                            "Arquivo processado e validado com sucesso! "
                            "Os indicadores derivados serao atualizados em breve."
                        )
            else:
                st.error(f"Erro: {resultado['mensagem']}")

    # Historico de envios anteriores
    _secao_historico(consultas)
