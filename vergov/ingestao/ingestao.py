"""
Ingestao: porta de entrada de todo arquivo (regra 1 do CLAUDE.md).

Registra o envio, guarda o arquivo original e calcula o hash SHA-256.
Coletores publicos, upload do painel e oficios passam por aqui; depois
o processador (vergov/processador) le, valida e carrega.

Reenvio identico (mesmo hash) nao vira envio novo: fica registrado em
bruta.envios_repetidos e nada e reprocessado (padrao T2 da demo).

Uso:
    from vergov.ingestao.ingestao import registrar_envio

    resultado = registrar_envio(
        conteudo=b"...", nome_arquivo="SIM_TIR_TUR_boh_2026-08.xlsx",
        origem="secretaria", fonte="upload_painel",
        secretaria="cultura_turismo", cod_ibge="3168804", enviado_por="email",
    )
    resultado.envio_id, resultado.situacao  # 'novo' ou 'repetido'
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path

from vergov.banco.conexao import conectar

RAIZ = Path(__file__).resolve().parent.parent.parent

# Originais ficam fora do git (podem ser dados reais da secretaria).
PASTA_ORIGINAIS = Path(os.getenv("VERGOV_ARMAZENAMENTO", RAIZ / "armazenamento")) / "originais"

# Envios antigos (antes da migracao 013) nao guardavam o caminho: os
# coletores salvavam em dados_teste/publico/<nome_arquivo>.
PASTA_LEGADA = RAIZ / "dados_teste" / "publico"


@dataclass(frozen=True)
class ResultadoRegistro:
    """Resultado do registro de um envio."""

    envio_id: int
    situacao: str  # 'novo' ou 'repetido'

    @property
    def novo(self) -> bool:
        return self.situacao == "novo"


def calcular_hash(conteudo: bytes) -> str:
    """SHA-256 do conteudo do arquivo."""
    return hashlib.sha256(conteudo).hexdigest()


def _nome_seguro(nome_arquivo: str) -> str:
    """Remove caminho e caracteres problematicos do nome do arquivo."""
    nome = Path(nome_arquivo).name
    return re.sub(r"[^\w.\-]", "_", nome)


def _guardar_original(conteudo: bytes, hash_sha256: str, nome_arquivo: str) -> Path:
    """Salva o original em armazenamento/originais/<hash12>_<nome>."""
    PASTA_ORIGINAIS.mkdir(parents=True, exist_ok=True)
    caminho = PASTA_ORIGINAIS / f"{hash_sha256[:12]}_{_nome_seguro(nome_arquivo)}"
    if not caminho.exists():
        caminho.write_bytes(conteudo)
    return caminho


def caminho_do_envio(nome_arquivo: str, caminho_arquivo: str | None) -> Path:
    """Onde esta o original de um envio (inclui envios antigos sem caminho)."""
    if caminho_arquivo:
        caminho = Path(caminho_arquivo)
        return caminho if caminho.is_absolute() else RAIZ / caminho
    return PASTA_LEGADA / nome_arquivo


def registrar_envio(
    conteudo: bytes,
    nome_arquivo: str,
    origem: str,
    fonte: str,
    enviado_por: str,
    secretaria: str | None = None,
    cod_ibge: str | None = None,
) -> ResultadoRegistro:
    """Registra um arquivo como envio, ou como repetido se o hash ja existe.

    Args:
        conteudo: bytes do arquivo original
        nome_arquivo: nome com que o arquivo chegou (o leitor usa o nome
            para tirar o periodo, ex.: SIM_TIR_TUR_boh_2026-08.xlsx)
        origem: 'publica', 'secretaria' ou 'manual'
        fonte: ex. 'siconfi_dca_anexo_i_e', 'fjp_robin_hood', 'upload_painel'
        enviado_por: e-mail do usuario ou nome do coletor
        secretaria: secretaria dona do dado (None para dado publico)
        cod_ibge: municipio do dado
    """
    hash_sha256 = calcular_hash(conteudo)
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT envio_id FROM bruta.envios WHERE hash_sha256 = %s;",
            (hash_sha256,),
        )
        existente = cursor.fetchone()
        if existente:
            cursor.execute(
                """
                INSERT INTO bruta.envios_repetidos
                    (envio_original_id, nome_arquivo, secretaria, enviado_por)
                VALUES (%s, %s, %s, %s);
                """,
                (existente[0], nome_arquivo, secretaria, enviado_por),
            )
            conexao.commit()
            return ResultadoRegistro(envio_id=existente[0], situacao="repetido")

        caminho = _guardar_original(conteudo, hash_sha256, nome_arquivo)
        try:
            caminho_rel = caminho.relative_to(RAIZ).as_posix()
        except ValueError:
            caminho_rel = str(caminho)

        cursor.execute(
            """
            INSERT INTO bruta.envios
                (origem, fonte, secretaria, cod_ibge, nome_arquivo, caminho_arquivo,
                 hash_sha256, tamanho_bytes, status, enviado_por)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'recebido', %s)
            RETURNING envio_id;
            """,
            (
                origem,
                fonte,
                secretaria,
                cod_ibge,
                nome_arquivo,
                caminho_rel,
                hash_sha256,
                len(conteudo),
                enviado_por,
            ),
        )
        envio_id = cursor.fetchone()[0]
        conexao.commit()
        return ResultadoRegistro(envio_id=envio_id, situacao="novo")
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()
