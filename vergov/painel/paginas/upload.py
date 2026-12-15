"""
Pagina: Upload de Arquivos.

Permite enviar CSV ou Excel pelo painel. O arquivo passa pelo mesmo
caminho de qualquer envio (regra 1): ingestao (hash + original guardado)
-> processador (leitor -> validador -> conciliacao) -> dbt build + views.
"""

import logging

import pandas as pd
import streamlit as st

from vergov.banco.conexao import conectar as _conectar
from vergov.leitor.leitor import Leitor
from vergov.processador.processador import (
    atualizar_camadas,
    receber_arquivo,
    reprocessar_envio,
)
from vergov.validador.validador import CONTRATOS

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


def _excluir_envio(envio_id: int, regra_id: str | None) -> dict:
    """Remove um envio e tudo que ele gerou (so por pedido confirmado na tela).

    Ordem: tratada -> rejeicoes -> linhas -> repetidos -> envio. O arquivo
    original continua guardado em armazenamento/ (evidencia).
    """
    conexao = _conectar()
    try:
        cursor = conexao.cursor()
        # Limpa em todas as tabelas de contrato: um envio sem regra (ou com regra
        # antiga) ainda pode ter linhas na tratada, e a chave estrangeira impediria
        # apagar o envio. regra_id fica no parametro por compatibilidade.
        _ = regra_id
        for tabela in sorted({c["tabela"] for c in CONTRATOS.values()}):
            cursor.execute(f"DELETE FROM {tabela} WHERE envio_id = %s;", (envio_id,))
        cursor.execute("DELETE FROM tratada.rejeicoes WHERE envio_id = %s;", (envio_id,))
        cursor.execute("DELETE FROM bruta.linhas_extraidas WHERE envio_id = %s;", (envio_id,))
        cursor.execute(
            "DELETE FROM bruta.envios_repetidos WHERE envio_original_id = %s;", (envio_id,)
        )
        cursor.execute("DELETE FROM bruta.envios WHERE envio_id = %s;", (envio_id,))
        conexao.commit()
        return {"ok": True, "mensagem": f"Envio #{envio_id} removido com sucesso."}
    except Exception as e:
        conexao.rollback()
        return {"ok": False, "mensagem": str(e)[:300]}
    finally:
        conexao.close()


def _atualizar_painel() -> None:
    """dbt build + views, com aviso amigavel se falhar."""
    with st.spinner("Atualizando indicadores e alertas (pode levar 1 minuto)..."):
        ok, resumo = atualizar_camadas()
    st.cache_data.clear()
    if ok:
        st.success("Dados prontos! Volte ao Dashboard para ver os resultados.")
    else:
        _logger.warning("dbt build com erro: %s", resumo)
        st.warning(
            "O arquivo foi carregado, mas a atualizacao dos indicadores teve um problema. "
            f"Detalhe tecnico: {resumo[-300:]}"
        )


_BADGE = {
    "aprovado": '<span class="badge badge-verde">aprovado</span>',
    "aprovado_com_avisos": '<span class="badge badge-ambar">com avisos</span>',
    "com_problema": '<span class="badge badge-vermelho">com problema</span>',
    "processando": '<span class="badge badge-azul">processando</span>',
    "lido": '<span class="badge badge-azul">lido</span>',
    "recebido": '<span class="badge badge-azul">recebido</span>',
}


def _secao_historico(consultas) -> None:
    """Historico de envios com reprocessamento e exclusao."""
    st.markdown("---")
    st.markdown(
        '<div class="section-header">Historico de Envios</div>',
        unsafe_allow_html=True,
    )

    historico = consultas.historico_envios(limite=50)
    if historico.empty:
        st.markdown(
            '<div class="iso-card"><div class="iso-meta">Nenhum arquivo enviado ainda.</div></div>',
            unsafe_allow_html=True,
        )
        return

    for _, row in historico.iterrows():
        eid = int(row["envio_id"])
        badge = _BADGE.get(row["status"], f'<span class="badge">{row["status"]}</span>')
        regra_id = row.get("regra_id") or ""
        tipo_info = _TIPOS_DADO.get(regra_id, {})
        nome_tipo = tipo_info.get("nome", regra_id or "Nao reconhecido")
        icone = tipo_info.get("icone", "📄")
        total = int(row["total_linhas"])
        rejeicoes = int(row["total_rejeicoes"])
        validas = max(0, total - rejeicoes)
        repetidos = int(row.get("total_repetidos") or 0)
        data_str = row["criado_em"].strftime("%d/%m/%Y %H:%M") if row["criado_em"] else ""
        texto_rep = f" &middot; reenviado igual {repetidos}x" if repetidos else ""

        col_info, col_num, col_acao = st.columns([4, 2, 1])
        with col_info:
            st.markdown(
                f'<div style="padding: 6px 0;">'
                f'<span style="font-weight: 600; color: #F2F5F9;">'
                f"{icone} {row['nome_arquivo']}</span> {badge}<br>"
                f'<span style="color: #9AA4B2; font-size: 12px;">'
                f"#{eid} &middot; {nome_tipo} &middot; {data_str}{texto_rep}"
                f"</span></div>",
                unsafe_allow_html=True,
            )
        with col_num:
            st.markdown(
                f'<div style="padding: 8px 0; font-size: 12px; color: #9AA4B2;">'
                f'Validas: <strong style="color: #22C55E;">{validas}</strong> &middot; '
                f'Rejeitadas: <strong style="color: #EF4444;">{rejeicoes}</strong>'
                f"</div>",
                unsafe_allow_html=True,
            )
        with col_acao:
            if row["status"] == "com_problema" and st.button(
                "↻", key=f"rep_{eid}", help="Reprocessar (ex.: depois de corrigir a regra)"
            ):
                resultado = reprocessar_envio(eid)
                if resultado.ok:
                    _atualizar_painel()
                st.rerun()
            if st.button("🗑️", key=f"del_{eid}", help="Excluir envio"):
                st.session_state[f"confirmar_del_{eid}"] = True

        # Confirmacao em 2 passos (regra 9: banco e permanente)
        if st.session_state.get(f"confirmar_del_{eid}"):
            st.warning(
                f"Tem certeza? Isso remove '{row['nome_arquivo']}' "
                "e todos os dados derivados. Esta acao nao pode ser desfeita."
            )
            col_sim, col_nao, _ = st.columns([1, 1, 3])
            with col_sim:
                if st.button("Sim, excluir", key=f"sim_{eid}", type="primary"):
                    resultado = _excluir_envio(eid, regra_id or None)
                    st.session_state.pop(f"confirmar_del_{eid}", None)
                    if resultado["ok"]:
                        _atualizar_painel()
                        st.rerun()
                    else:
                        st.error(f"Erro: {resultado['mensagem']}")
            with col_nao:
                if st.button("Cancelar", key=f"nao_{eid}"):
                    st.session_state.pop(f"confirmar_del_{eid}", None)
                    st.rerun()

        if row["status"] in ("com_problema", "aprovado_com_avisos") and row.get("mensagem_erro"):
            st.caption(f"Aviso: {row['mensagem_erro']}")

        st.markdown(
            '<hr style="margin: 4px 0; border-color: #1A212B; opacity: 0.5;">',
            unsafe_allow_html=True,
        )


def _mostrar_resultado(consultas, resultado) -> None:
    """Mostra o resultado do processamento de um envio."""
    if resultado.situacao == "repetido":
        st.info(
            f"Este arquivo e identico ao envio #{resultado.envio_id} "
            f"(situacao: {resultado.status}). Nada foi reprocessado nem duplicado."
        )
        return

    if not resultado.ok:
        st.error(f"Nao foi possivel carregar o arquivo: {resultado.mensagem}")
        if resultado.rejeitados:
            _mostrar_rejeicoes(consultas, resultado)
        return

    tipo_info = _TIPOS_DADO.get(resultado.regra_id or "", {})
    st.markdown(
        '<div class="alerta-medio" style="border-left-color: #22C55E;">'
        "<strong>Arquivo processado com sucesso!</strong></div>",
        unsafe_allow_html=True,
    )
    col1, col2, col3 = st.columns(3)
    col1.metric("Tipo", tipo_info.get("nome", resultado.regra_id))
    col2.metric("Linhas validas", resultado.validos)
    col3.metric("Rejeitadas", resultado.rejeitados)
    for aviso in resultado.avisos:
        st.warning(aviso)
    if resultado.rejeitados:
        _mostrar_rejeicoes(consultas, resultado)
    _atualizar_painel()


def _mostrar_rejeicoes(consultas, resultado) -> None:
    rejeicoes = consultas.rejeicoes_envio(resultado.envio_id)
    with st.expander(
        f"Ver motivos das rejeicoes ({resultado.rejeitados} linha(s))",
        expanded=resultado.validos == 0,
    ):
        for _, r in rejeicoes.iterrows():
            st.write(
                f"- Linha {r['numero_linha']}: **{r['campo']}** "
                f"(`{r['valor_original']}`): {r['motivo']}"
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

    st.markdown(
        '<div class="section-header">Tipos de arquivo aceitos</div>', unsafe_allow_html=True
    )
    cols = st.columns(4)
    for i, (_, info) in enumerate(_TIPOS_DADO.items()):
        with cols[i % 4]:
            st.markdown(
                f'<div class="iso-card" style="text-align: center; padding: 14px;">'
                f'<div style="font-size: 24px; margin-bottom: 4px;">{info["icone"]}</div>'
                f'<div class="iso-nome" style="font-size: 13px;">{info["nome"]}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)
    arquivo = st.file_uploader(
        "Arraste ou selecione o arquivo",
        type=_EXTENSOES,
        help="Aceita CSV (separador , ou ;), XLSX e XLS.",
        key="uploaded_file_uploader",
    )

    if arquivo is not None:
        conteudo = arquivo.read()
        st.markdown(
            f'<div class="iso-card"><div class="iso-nome">{arquivo.name}</div>'
            f'<div class="iso-meta">{len(conteudo):,} bytes</div></div>',
            unsafe_allow_html=True,
        )

        with st.expander("Pre-visualizar dados", expanded=True):
            try:
                regra, linhas = Leitor().identificar_bytes(arquivo.name, conteudo)
                if linhas:
                    df = pd.DataFrame([linha.dados for linha in linhas[:10]])
                    st.dataframe(df, width="stretch", hide_index=True)
                    st.caption(f"Mostrando {min(10, len(linhas))} de {len(linhas)} linha(s)")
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
        col_enviar, col_cancelar = st.columns([3, 1])
        with col_enviar:
            enviar = st.button("Enviar para o pipeline", type="primary", width="stretch")
        with col_cancelar:
            cancelar = st.button(
                "Cancelar", width="stretch", help="Remove o arquivo selecionado sem enviar."
            )

        if cancelar:
            st.session_state.pop("uploaded_file_uploader", None)
            st.info("Upload cancelado. O arquivo foi descartado.")
            st.rerun()

        if enviar:
            with st.spinner("Processando: registro, leitura e validacao..."):
                resultado = receber_arquivo(
                    conteudo=conteudo,
                    nome_arquivo=arquivo.name,
                    origem="secretaria",
                    fonte="upload_painel",
                    enviado_por=usuario["email"],
                    secretaria=usuario["secretaria"],
                    cod_ibge=usuario.get("cod_ibge"),
                )
            _mostrar_resultado(consultas, resultado)

    _secao_historico(consultas)
