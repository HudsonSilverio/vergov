"""
Processador: leva um envio do arquivo ate a camada pronta (regra 1).

    envio registrado (ingestao) -> leitor (regra YAML) -> validador (contrato
    Pydantic + carga) -> conciliacao -> status
    e, quando pedido: dbt build -> recria as views sec_* (decisao 012)

Coletores, upload do painel e a linha de comando usam as mesmas funcoes.

Uso (linha de comando):
    uv run python -m vergov.processador fila        # processa envios pendentes
    uv run python -m vergov.processador atualizar   # dbt build + views
    uv run python -m vergov.processador tudo        # os dois
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from vergov.banco.conexao import conectar
from vergov.banco.views import recriar_views
from vergov.ingestao.ingestao import registrar_envio
from vergov.leitor.leitor import Leitor, carregar_regras
from vergov.processador.conciliacao import conciliar
from vergov.validador.validador import CONTRATOS, Validador

RAIZ = Path(__file__).resolve().parent.parent.parent
PASTA_DBT = RAIZ / "transformacao"


@dataclass
class ResultadoProcessamento:
    """O que aconteceu com um envio."""

    envio_id: int
    situacao: str = "novo"  # novo | repetido
    status: str = "recebido"
    regra_id: str | None = None
    linhas_lidas: int = 0
    validos: int = 0
    rejeitados: int = 0
    mensagem: str | None = None
    avisos: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.status in ("aprovado", "aprovado_com_avisos")


def _status_envio(envio_id: int) -> tuple[str, str | None, str | None]:
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT status, regra_id, mensagem_erro FROM bruta.envios WHERE envio_id = %s;",
            (envio_id,),
        )
        return cursor.fetchone()
    finally:
        conexao.close()


def processar_envio(envio_id: int, regras: dict[str, dict] | None = None) -> ResultadoProcessamento:
    """Le, valida e concilia um envio. Nunca levanta erro: o erro vira status."""
    regras = regras if regras is not None else carregar_regras()
    resultado = ResultadoProcessamento(envio_id=envio_id)
    try:
        resultado.linhas_lidas = Leitor(regras).processar_envio(envio_id)
        status, regra_id, mensagem = _status_envio(envio_id)
        resultado.regra_id = regra_id
        if status == "lido":
            validacao = Validador(regras).validar_envio(envio_id)
            resultado.validos = validacao["validos"]
            resultado.rejeitados = validacao["rejeitados"]
            aviso = conciliar(envio_id, regras.get(regra_id) or {})
            if aviso:
                resultado.avisos.append(aviso)
        status, regra_id, mensagem = _status_envio(envio_id)
        resultado.status, resultado.regra_id, resultado.mensagem = status, regra_id, mensagem
    except Exception as erro:
        resultado.status = "com_problema"
        resultado.mensagem = str(erro)[:500]
        _marcar_problema(envio_id, resultado.mensagem)
    return resultado


def _marcar_problema(envio_id: int, mensagem: str) -> None:
    """Erro no meio do caminho vira status: o envio nunca fica parado em 'lido'."""
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "UPDATE bruta.envios SET status = 'com_problema', mensagem_erro = %s, "
            "atualizado_em = now() WHERE envio_id = %s "
            "AND status IN ('processando', 'lido', 'recebido');",
            (mensagem, envio_id),
        )
        conexao.commit()
    finally:
        conexao.close()


def retomar_lidos(regras: dict[str, dict] | None = None) -> list[ResultadoProcessamento]:
    """Valida envios que pararam em 'lido' (ex.: o validador caiu no meio)."""
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute("SELECT envio_id FROM bruta.envios WHERE status = 'lido' ORDER BY 1;")
        pendentes = [linha[0] for linha in cursor.fetchall()]
    finally:
        conexao.close()
    return [processar_envio(envio_id, regras) for envio_id in pendentes]


def receber_arquivo(
    conteudo: bytes,
    nome_arquivo: str,
    origem: str,
    fonte: str,
    enviado_por: str,
    secretaria: str | None = None,
    cod_ibge: str | None = None,
    regras: dict[str, dict] | None = None,
) -> ResultadoProcessamento:
    """Registra o arquivo (ingestao) e ja processa. Reenvio identico vira 'repetido'."""
    registro = registrar_envio(
        conteudo=conteudo,
        nome_arquivo=nome_arquivo,
        origem=origem,
        fonte=fonte,
        enviado_por=enviado_por,
        secretaria=secretaria,
        cod_ibge=cod_ibge,
    )
    if not registro.novo:
        status, regra_id, _ = _status_envio(registro.envio_id)
        return ResultadoProcessamento(
            envio_id=registro.envio_id,
            situacao="repetido",
            status=status,
            regra_id=regra_id,
            mensagem="Arquivo identico ja enviado antes: nada foi reprocessado.",
        )
    return processar_envio(registro.envio_id, regras)


def reprocessar_envio(envio_id: int, forcar: bool = False) -> ResultadoProcessamento:
    """Volta um envio para a fila e processa de novo, a partir do original guardado.

    Sem 'forcar', so envios 'com_problema'. Com 'forcar' (ex.: a regra ou o leitor
    mudou depois da carga), qualquer envio. Remove apenas o que o proprio envio
    gerou na bruta/tratada (sempre WHERE envio_id); o original continua guardado.
    """
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT status, regra_id FROM bruta.envios WHERE envio_id = %s FOR UPDATE;",
            (envio_id,),
        )
        linha = cursor.fetchone()
        if not linha:
            raise ValueError(f"Envio {envio_id} nao encontrado")
        status, regra_id = linha
        if status != "com_problema" and not forcar:
            raise ValueError(
                f"Envio {envio_id} esta '{status}': so envios com problema sao reprocessados"
            )
        if regra_id in CONTRATOS:
            cursor.execute(
                f"DELETE FROM {CONTRATOS[regra_id]['tabela']} WHERE envio_id = %s;", (envio_id,)
            )
        cursor.execute("DELETE FROM tratada.rejeicoes WHERE envio_id = %s;", (envio_id,))
        cursor.execute("DELETE FROM bruta.linhas_extraidas WHERE envio_id = %s;", (envio_id,))
        cursor.execute(
            "UPDATE bruta.envios SET status = 'recebido', regra_id = NULL, regra_versao = NULL, "
            "mensagem_erro = NULL, atualizado_em = now() WHERE envio_id = %s;",
            (envio_id,),
        )
        conexao.commit()
    finally:
        conexao.close()
    return processar_envio(envio_id)


def _pegar_proximo_da_fila() -> int | None:
    """Reserva o proximo envio 'recebido' (FOR UPDATE SKIP LOCKED: varios
    processadores podem rodar juntos sem pegar o mesmo envio)."""
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            """
            UPDATE bruta.envios SET status = 'processando', atualizado_em = now()
            WHERE envio_id = (
                SELECT envio_id FROM bruta.envios
                WHERE status = 'recebido'
                ORDER BY envio_id
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            RETURNING envio_id;
            """
        )
        linha = cursor.fetchone()
        conexao.commit()
        return linha[0] if linha else None
    finally:
        conexao.close()


def processar_fila(limite: int | None = None) -> list[ResultadoProcessamento]:
    """Processa os envios pendentes, um de cada vez (e retoma os parados em 'lido')."""
    regras = carregar_regras()
    resultados = retomar_lidos(regras)
    while limite is None or len(resultados) < limite:
        envio_id = _pegar_proximo_da_fila()
        if envio_id is None:
            break
        resultados.append(processar_envio(envio_id, regras))
    return resultados


# ---------------------------------------------------------------------------
# dbt + views
# ---------------------------------------------------------------------------


def _comando_dbt() -> list[str] | None:
    """Acha o dbt no mesmo ambiente Python, no PATH ou via uv."""
    pasta_bin = Path(sys.executable).resolve().parent
    for nome in ("dbt.exe", "dbt"):
        candidato = pasta_bin / nome
        if candidato.exists():
            return [str(candidato)]
    if shutil.which("dbt"):
        return [shutil.which("dbt")]
    if shutil.which("uv"):
        return [shutil.which("uv"), "run", "dbt"]
    return None


def rodar_dbt(*argumentos: str, timeout: int = 900) -> tuple[bool, str]:
    """Roda um comando do dbt na pasta transformacao/. Devolve (ok, saida)."""
    comando = _comando_dbt()
    if not comando:
        return False, "Executavel 'dbt' nao encontrado (rode: uv sync --all-extras)."
    try:
        execucao = subprocess.run(
            [*comando, *argumentos],
            cwd=str(PASTA_DBT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env={**os.environ, "DBT_PROFILES_DIR": str(PASTA_DBT)},
        )
    except subprocess.TimeoutExpired:
        return False, f"dbt {' '.join(argumentos)} passou de {timeout}s."
    saida = (execucao.stdout or "") + (execucao.stderr or "")
    return execucao.returncode == 0, saida


def atualizar_camadas(vars_dbt: str | None = None) -> tuple[bool, str]:
    """dbt build (tratada -> pronta) e recria as views das secretarias.

    As views sao recriadas mesmo se algum teste do dbt falhar: as tabelas
    que foram construidas continuam valendo e o painel nao pode ficar sem views.
    """
    argumentos = ["build"]
    if vars_dbt:
        argumentos += ["--vars", vars_dbt]
    ok, saida = rodar_dbt(*argumentos)
    try:
        recriar_views()
    except Exception as erro:
        return False, f"{saida[-1500:]}\nErro ao recriar views: {erro}"
    resumo = next((linha for linha in reversed(saida.splitlines()) if "Done." in linha), "")
    return ok, resumo or saida[-1500:]


def _imprimir(resultado: ResultadoProcessamento) -> None:
    detalhe = resultado.mensagem or ""
    print(
        f"  Envio {resultado.envio_id} ({resultado.regra_id or 'sem regra'}): "
        f"{resultado.linhas_lidas} lidas, {resultado.validos} validas, "
        f"{resultado.rejeitados} rejeitadas -> {resultado.status} {detalhe}".rstrip()
    )
    for aviso in resultado.avisos:
        print(f"    aviso: {aviso}")


def main(argumentos: list[str]) -> int:
    acao = argumentos[0] if argumentos else "tudo"
    if acao not in ("fila", "atualizar", "tudo"):
        print("Uso: python -m vergov.processador [fila|atualizar|tudo]")
        return 2
    codigo = 0
    if acao in ("fila", "tudo"):
        resultados = processar_fila()
        print(f"Fila: {len(resultados)} envio(s) processado(s).")
        for resultado in resultados:
            _imprimir(resultado)
    if acao in ("atualizar", "tudo"):
        ok, resumo = atualizar_camadas()
        print(f"dbt build + views: {'ok' if ok else 'COM ERRO'} - {resumo.strip()}")
        codigo = 0 if ok else 1
    return codigo


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
