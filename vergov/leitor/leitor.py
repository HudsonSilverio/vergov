"""
Leitor generico guiado por regras YAML.

Le um arquivo (JSON, CSV, planilha) seguindo as instrucoes de um arquivo de
regras em regras/ e grava cada linha em bruta.linhas_extraidas, com a origem
(aba ou pagina, numero da linha no arquivo, regra e versao) - regra 3.

Nenhuma regra de municipio ou de ERP fica aqui (regra 2): o que muda de um
arquivo para outro vai no YAML. Chaves que o leitor entende (todas opcionais,
ver regras/LEIA-ME.md):

    assinatura:   formato, campos_obrigatorios, campo_identificador, nome_arquivo
    leitura:      aba, cabecalho_linha, registros, juntar, campos_do_nome,
                  normalizar_colunas, manter_linhas, somente_colunas_mapeadas
    ignorar_linhas, mapeamento

Padrao: FabioCantarimM/pdf-extractor (regras configuraveis), com YAML.

Uso:
    from vergov.leitor.leitor import Leitor

    Leitor().processar_envio(envio_id=1)
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import yaml
from psycopg2.extras import execute_values

from vergov.banco.conexao import conectar
from vergov.ingestao.ingestao import caminho_do_envio

PASTA_REGRAS = Path(__file__).resolve().parent.parent.parent / "regras"

FORMATOS = {
    ".json": "json",
    ".csv": "csv",
    ".xlsx": "xlsx",
    ".xls": "xlsx",
    ".pdf": "pdf",
}


@dataclass
class Linha:
    """Uma linha extraida do arquivo, com a origem exata."""

    numero_linha: int
    aba_ou_pagina: str | None
    dados: dict


# ---------------------------------------------------------------------------
# Regras
# ---------------------------------------------------------------------------


def carregar_regras() -> dict[str, dict]:
    """Carrega todas as regras YAML, indexadas por id (ordem alfabetica)."""
    regras = {}
    for arquivo in sorted(PASTA_REGRAS.rglob("*.yaml")):
        with open(arquivo, encoding="utf-8") as f:
            regra = yaml.safe_load(f)
        if regra and "id" in regra:
            regras[regra["id"]] = regra
    return dict(sorted(regras.items()))


def _leitura(regra: dict) -> dict:
    """Instrucoes de leitura da regra (aceita cabecalho_linha legado na assinatura)."""
    leitura = dict(regra.get("leitura") or {})
    legado = (regra.get("assinatura") or {}).get("cabecalho_linha")
    if legado and "cabecalho_linha" not in leitura:
        leitura["cabecalho_linha"] = legado
    return leitura


def _formatos_da_regra(regra: dict) -> set[str]:
    formato = (regra.get("assinatura") or {}).get("formato")
    if not formato:
        return set(FORMATOS.values())
    if isinstance(formato, str):
        formato = [formato]
    return {"xlsx" if f == "xls" else f for f in formato}


def _assinatura_confere(primeiro: dict, regra: dict, nome_arquivo: str) -> bool:
    """O primeiro registro (e o nome do arquivo) batem com a assinatura da regra?"""
    assinatura = regra.get("assinatura") or {}
    campos = assinatura.get("campos_obrigatorios") or []
    identificador = assinatura.get("campo_identificador")
    padrao_nome = assinatura.get("nome_arquivo")

    # Regra sem nenhum criterio nunca reconhece um arquivo sozinha (decisao 011).
    if not campos and not identificador and not padrao_nome:
        return False
    if padrao_nome and not re.search(padrao_nome, Path(nome_arquivo).name):
        return False
    if not all(campo in primeiro for campo in campos):
        return False
    if identificador and primeiro.get(identificador["campo"]) != identificador["valor"]:
        return False
    return True


def identificar_regra(
    dados: list[dict], regras: dict[str, dict], nome_arquivo: str = ""
) -> dict | None:
    """Regra cuja assinatura confere com registros ja lidos (sem leitura especial)."""
    if not dados:
        return None
    for regra in regras.values():
        if (regra.get("assinatura") or {}).get("nome_arquivo") and not nome_arquivo:
            continue
        if _assinatura_confere(dados[0], regra, nome_arquivo or "arquivo"):
            return regra
    return None


def _deve_ignorar(registro: dict, regra: dict) -> bool:
    """A linha e um totalizador ou outra linha que a regra manda pular?"""
    for filtro in regra.get("ignorar_linhas", []) or []:
        valor = registro.get(filtro["campo"], "")
        if valor and any(termo in str(valor) for termo in filtro.get("contem", [])):
            return True
        if "vazio" in filtro and filtro["vazio"] and (valor is None or str(valor).strip() == ""):
            return True
    return False


# ---------------------------------------------------------------------------
# Leitura de formatos
# ---------------------------------------------------------------------------


def normalizar_nome_coluna(nome: object) -> str:
    """'Município ' -> 'municipio'; 'Unidade Habitacionais' -> 'unidade_habitacionais'."""
    texto = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    texto = re.sub(r"[^0-9a-zA-Z]+", "_", texto.strip().lower())
    return texto.strip("_")


def _valor_json(valor: object) -> object:
    """Converte valores do pandas/numpy em tipos que o JSON aceita."""
    if valor is None:
        return None
    try:
        if pd.isna(valor):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(valor, pd.Timestamp | datetime):
        sem_hora = (valor.hour, valor.minute, valor.second) == (0, 0, 0)
        return valor.date().isoformat() if sem_hora else valor.isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    if hasattr(valor, "item"):  # numpy int64/float64
        return valor.item()
    return valor


def _df_para_lista(df: pd.DataFrame) -> list[dict]:
    """DataFrame -> lista de dicts, com NaN virando None."""
    return [
        {str(k): _valor_json(v) for k, v in registro.items()}
        for registro in df.to_dict(orient="records")
    ]


def _ler_csv_auto(caminho: Path, cabecalho_linha: int = 1) -> pd.DataFrame:
    """Le CSV detectando separador e encoding (UTF-8 primeiro, depois Latin-1).

    CSVs brasileiros costumam usar ';' e Latin-1. Tudo e lido como texto
    quando o separador decimal e virgula: o contrato Pydantic converte.
    """
    pular = max(cabecalho_linha - 1, 0)
    for encoding in ("utf-8-sig", "latin-1"):
        for sep in (None, ";", ","):
            try:
                df = pd.read_csv(
                    caminho,
                    sep=sep,
                    engine="python",
                    encoding=encoding,
                    skiprows=pular,
                )
            except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
                continue
            if len(df.columns) > 1:
                return df
    return pd.read_csv(caminho, sep=",", encoding="latin-1", skiprows=pular)


def _ler_planilha(caminho: Path, aba: str | int | None, cabecalho_linha: int) -> pd.DataFrame:
    return pd.read_excel(
        caminho, sheet_name=aba if aba is not None else 0, header=max(cabecalho_linha - 1, 0)
    )


def _caminho_json(dados: object, caminho: str | None) -> object:
    """Navega 'valores.transferencias' dentro do JSON."""
    if not caminho:
        if isinstance(dados, dict) and "items" in dados:
            return dados["items"]
        return dados
    atual = dados
    for parte in caminho.split("."):
        if not isinstance(atual, dict):
            return []
        atual = atual.get(parte, [])
    return atual


def _juntar(registros: list[dict], raiz: object, juncoes: list[dict]) -> list[dict]:
    """Junta campos de outra lista do mesmo JSON (ex.: indice do criterio)."""
    for juncao in juncoes or []:
        lista = _caminho_json(raiz, juncao["lista"]) or []
        chave_destino = juncao.get("com", juncao["chave"])
        indice = {str(item.get(juncao["chave"])): item for item in lista if isinstance(item, dict)}
        for registro in registros:
            outro = indice.get(str(registro.get(chave_destino)), {})
            for campo_origem, campo_novo in (juncao.get("campos") or {}).items():
                registro[campo_novo] = outro.get(campo_origem)
    return registros


def _filtrar(registros: list[Linha], filtros: list[dict]) -> list[Linha]:
    """manter_linhas: [{campo: uf, igual: MG}] ou [{campo: x, em: [a, b]}]."""
    if not filtros:
        return registros
    resultado = []
    for linha in registros:
        manter = True
        for filtro in filtros:
            valor = linha.dados.get(filtro["campo"])
            texto = "" if valor is None else str(valor).strip()
            if "igual" in filtro and texto != str(filtro["igual"]):
                manter = False
            if "em" in filtro and texto not in {str(v) for v in filtro["em"]}:
                manter = False
            if "comeca_com" in filtro and not any(
                texto.startswith(str(p)) for p in filtro["comeca_com"]
            ):
                manter = False
        if manter:
            resultado.append(linha)
    return resultado


def ler_arquivo(caminho: Path, regra: dict | None = None, nome_arquivo: str = "") -> list[Linha]:
    """Le o arquivo seguindo as instrucoes de leitura da regra (ou o padrao).

    Devolve cada linha com o numero real no arquivo e a aba.
    """
    caminho = Path(caminho)
    nome_arquivo = nome_arquivo or caminho.name
    formato = FORMATOS.get(caminho.suffix.lower())
    if not formato:
        raise ValueError(f"Formato nao suportado: {caminho.suffix}")

    leitura = _leitura(regra) if regra else {}
    cabecalho = int(leitura.get("cabecalho_linha", 1))
    linhas: list[Linha] = []

    if formato == "json":
        with open(caminho, encoding="utf-8") as f:
            raiz = json.load(f)
        registros = _caminho_json(raiz, leitura.get("registros"))
        if isinstance(registros, dict):
            registros = [registros]
        registros = [dict(r) for r in registros if isinstance(r, dict)]
        registros = _juntar(registros, raiz, leitura.get("juntar"))
        linhas = [Linha(i + 1, leitura.get("registros"), r) for i, r in enumerate(registros)]

    elif formato == "csv":
        df = _ler_csv_auto(caminho, cabecalho)
        linhas = [Linha(i + cabecalho + 1, None, r) for i, r in enumerate(_df_para_lista(df))]

    elif formato == "xlsx":
        aba = leitura.get("aba")
        df = _ler_planilha(caminho, aba, cabecalho)
        nome_aba = str(aba) if aba is not None else None
        linhas = [Linha(i + cabecalho + 1, nome_aba, r) for i, r in enumerate(_df_para_lista(df))]

    elif formato == "pdf":
        from vergov.leitor.pdf import ler_tabelas_pdf

        linhas = [Linha(n, pagina, r) for n, pagina, r in ler_tabelas_pdf(caminho, leitura)]

    # Linha totalmente vazia (separador antes do rodape) nao e dado.
    linhas = [
        linha
        for linha in linhas
        if any(v is not None and str(v).strip() != "" for v in linha.dados.values())
    ]

    if leitura.get("normalizar_colunas"):
        for linha in linhas:
            linha.dados = {normalizar_nome_coluna(k): v for k, v in linha.dados.items()}

    padrao_nome = leitura.get("campos_do_nome")
    if padrao_nome:
        encontrado = re.search(padrao_nome, Path(nome_arquivo).name)
        if encontrado:
            extras = encontrado.groupdict()
            for linha in linhas:
                linha.dados.update(extras)

    return _filtrar(linhas, leitura.get("manter_linhas"))


def aplicar_mapeamento(registro: dict, regra: dict) -> dict:
    """Renomeia campos conforme a regra; o resto vai como veio (ou e descartado)."""
    mapeamento = regra.get("mapeamento") or {}
    somente_mapeadas = (regra.get("leitura") or {}).get("somente_colunas_mapeadas", False)
    extras_nome = set()
    padrao = (regra.get("leitura") or {}).get("campos_do_nome")
    if padrao:
        extras_nome = set(re.compile(padrao).groupindex)

    resultado = {}
    for origem, destino in mapeamento.items():
        if origem in registro:
            resultado[destino] = registro[origem]
    for campo, valor in registro.items():
        if campo in mapeamento:
            continue
        if somente_mapeadas and campo not in extras_nome:
            continue
        resultado.setdefault(campo, valor)
    return resultado


def identificar_e_ler(
    caminho: Path, regras: dict[str, dict], nome_arquivo: str = ""
) -> tuple[dict | None, list[Linha]]:
    """Acha a regra do arquivo lendo-o do jeito que cada regra pede.

    Devolve (regra, linhas). Sem regra, devolve (None, leitura padrao) para
    o painel mostrar as colunas encontradas.
    """
    caminho = Path(caminho)
    nome_arquivo = nome_arquivo or caminho.name
    formato = FORMATOS.get(caminho.suffix.lower())
    if not formato:
        raise ValueError(f"Formato nao suportado: {caminho.suffix}")

    cache: dict[str, list[Linha]] = {}
    for regra in regras.values():
        if formato not in _formatos_da_regra(regra):
            continue
        # Regra que exige um padrao de nome nem abre arquivo com outro nome.
        padrao_nome = (regra.get("assinatura") or {}).get("nome_arquivo")
        if padrao_nome and not re.search(padrao_nome, Path(nome_arquivo).name):
            continue
        chave = json.dumps(_leitura(regra), sort_keys=True, default=str)
        if chave not in cache:
            try:
                cache[chave] = ler_arquivo(caminho, regra, nome_arquivo)
            except Exception:
                cache[chave] = []
        linhas = cache[chave]
        if linhas and _assinatura_confere(linhas[0].dados, regra, nome_arquivo):
            return regra, linhas

    try:
        return None, ler_arquivo(caminho, None, nome_arquivo)
    except Exception:
        return None, []


# ---------------------------------------------------------------------------
# Leitor (grava na bruta)
# ---------------------------------------------------------------------------


class Leitor:
    """Leitor generico que interpreta arquivos usando regras YAML."""

    def __init__(self, regras: dict[str, dict] | None = None):
        self.regras = regras if regras is not None else carregar_regras()

    # Compatibilidade: leitura simples, sem regra (testes e pre-visualizacao).
    def _ler_arquivo(self, caminho: str) -> list[dict]:
        return [linha.dados for linha in ler_arquivo(Path(caminho))]

    def ler_bytes(self, nome_arquivo: str, conteudo: bytes) -> list[dict]:
        """Le bytes (upload) com a regra reconhecida, para pre-visualizar."""
        regra, linhas = self.identificar_bytes(nome_arquivo, conteudo)
        return [linha.dados for linha in linhas]

    def identificar_bytes(
        self, nome_arquivo: str, conteudo: bytes
    ) -> tuple[dict | None, list[Linha]]:
        """Identifica a regra de um arquivo em memoria (pre-visualizacao do upload)."""
        import tempfile

        sufixo = Path(nome_arquivo).suffix
        with tempfile.NamedTemporaryFile(suffix=sufixo, delete=False) as tmp:
            tmp.write(conteudo)
            caminho = Path(tmp.name)
        try:
            return identificar_e_ler(caminho, self.regras, nome_arquivo)
        finally:
            caminho.unlink(missing_ok=True)

    def processar_envio(self, envio_id: int) -> int:
        """Le o arquivo do envio, identifica a regra e grava as linhas na bruta.

        Status: recebido -> processando -> lido (ou com_problema).
        Returns: numero de linhas extraidas.
        """
        conexao = conectar()
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "SELECT nome_arquivo, caminho_arquivo, status FROM bruta.envios "
                "WHERE envio_id = %s;",
                (envio_id,),
            )
            envio = cursor.fetchone()
            if not envio:
                raise ValueError(f"Envio {envio_id} nao encontrado")
            nome_arquivo, caminho_arquivo, status = envio
            if status not in ("recebido", "processando"):
                return 0

            cursor.execute(
                "UPDATE bruta.envios SET status = 'processando', atualizado_em = now() "
                "WHERE envio_id = %s;",
                (envio_id,),
            )
            conexao.commit()

            caminho = caminho_do_envio(nome_arquivo, caminho_arquivo)
            if not caminho.exists():
                raise FileNotFoundError(f"Arquivo original nao encontrado: {caminho}")

            regra, linhas = identificar_e_ler(caminho, self.regras, nome_arquivo)
            if not linhas:
                self._marcar_problema(cursor, envio_id, "Arquivo vazio")
                conexao.commit()
                return 0
            if not regra:
                colunas = ", ".join(list(linhas[0].dados.keys())[:15])
                self._marcar_problema(
                    cursor,
                    envio_id,
                    f"Nenhuma regra reconheceu este arquivo. Colunas: {colunas}",
                )
                conexao.commit()
                return 0

            valores = [
                (
                    envio_id,
                    linha.aba_ou_pagina,
                    linha.numero_linha,
                    json.dumps(
                        aplicar_mapeamento(linha.dados, regra), ensure_ascii=False, default=str
                    ),
                    regra["id"],
                    regra["versao"],
                )
                for linha in linhas
                if not _deve_ignorar(linha.dados, regra)
            ]
            if valores:
                execute_values(
                    cursor,
                    "INSERT INTO bruta.linhas_extraidas "
                    "(envio_id, aba_ou_pagina, numero_linha, dados, regra_id, regra_versao) "
                    "VALUES %s;",
                    valores,
                    page_size=1000,
                )
            cursor.execute(
                "UPDATE bruta.envios SET status = 'lido', regra_id = %s, regra_versao = %s, "
                "mensagem_erro = NULL, atualizado_em = now() WHERE envio_id = %s;",
                (regra["id"], regra["versao"], envio_id),
            )
            conexao.commit()
            return len(valores)

        except Exception as erro:
            conexao.rollback()
            self._marcar_problema(cursor, envio_id, str(erro)[:500])
            conexao.commit()
            raise
        finally:
            conexao.close()

    @staticmethod
    def _marcar_problema(cursor, envio_id: int, mensagem: str) -> None:
        cursor.execute(
            "UPDATE bruta.envios SET status = 'com_problema', mensagem_erro = %s, "
            "atualizado_em = now() WHERE envio_id = %s;",
            (mensagem, envio_id),
        )

    def processar_fila(self) -> int:
        """Le todos os envios 'recebido'. Prefira vergov.processador, que tambem valida."""
        from vergov.processador.processador import processar_fila

        return sum(r.linhas_lidas for r in processar_fila())


if __name__ == "__main__":
    Leitor().processar_fila()
