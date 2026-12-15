"""
Coletor do Novo CAGED (MTE/PDET): movimentacoes de emprego formal.

O microdado mensal (CAGEDMOV<AAAAMM>.7z, ~48 MB, Brasil inteiro) e grande
demais para virar envio inteiro (decisao 008). O coletor:
  1. baixa o .7z do FTP para o cache local (armazenamento/cache/caged/);
  2. abre o .7z e le so as colunas competencia, municipio, subclasse e saldo;
  3. guarda so as linhas dos municipios pedidos;
  4. registra o recorte como envio (caged_mov_<AAAAMM>_<recorte>.csv), com o
     nome e o SHA-256 do arquivo nacional em colunas, como evidencia.

Quais atividades sao "turismo" (CNAE) fica no seed cnae_turismo do dbt,
nao aqui: o recorte guarda todas as atividades dos municipios.

Uso:
    from vergov.publicos.caged import ColetorCaged

    ColetorCaged().coletar_mes(2026, 10, municipios=["3168804", "3162500"])
"""

from __future__ import annotations

import hashlib
import io
import tempfile
from ftplib import FTP
from pathlib import Path

import pandas as pd

from vergov.ingestao.ingestao import RAIZ, registrar_envio
from vergov.leitor.leitor import normalizar_nome_coluna

FTP_HOST = "ftp.mtps.gov.br"
FTP_PASTA = "/pdet/microdados/NOVO CAGED"
PASTA_CACHE = RAIZ / "armazenamento" / "cache" / "caged"

COLUNAS = {
    "competenciamov": "competenciamov",
    "municipio": "municipio",
    "subclasse": "subclasse",
    "saldomovimentacao": "saldomovimentacao",
}


def _sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


class ColetorCaged:
    def baixar_mes(self, ano: int, mes: int) -> Path:
        """Baixa CAGEDMOV<AAAAMM>.7z para o cache (se ainda nao estiver la)."""
        competencia = f"{ano}{mes:02d}"
        nome = f"CAGEDMOV{competencia}.7z"
        destino = PASTA_CACHE / nome
        if destino.exists() and destino.stat().st_size > 0:
            return destino
        PASTA_CACHE.mkdir(parents=True, exist_ok=True)
        temporario = destino.with_suffix(".parcial")
        with FTP(FTP_HOST, timeout=120) as ftp:
            ftp.login()
            ftp.encoding = "latin-1"
            ftp.cwd(f"{FTP_PASTA}/{ano}/{competencia}")
            with open(temporario, "wb") as f:
                ftp.retrbinary(f"RETR {nome}", f.write, blocksize=1 << 20)
        temporario.replace(destino)
        return destino

    @staticmethod
    def recortar(arquivo_7z: Path, municipios6: set[str]) -> pd.DataFrame:
        """Le o .7z em pedacos e devolve so as linhas dos municipios (6 digitos)."""
        import py7zr

        with tempfile.TemporaryDirectory() as pasta:
            with py7zr.SevenZipFile(arquivo_7z, mode="r") as z:
                z.extractall(path=pasta)
            texto = next(Path(pasta).glob("*.txt"), None) or next(Path(pasta).iterdir())
            pedacos = []
            for encoding in ("utf-8", "latin-1"):
                try:
                    leitor = pd.read_csv(
                        texto, sep=";", dtype=str, encoding=encoding, chunksize=500_000
                    )
                    for pedaco in leitor:
                        pedaco.columns = [normalizar_nome_coluna(c) for c in pedaco.columns]
                        pedaco = pedaco[list(COLUNAS)]
                        pedacos.append(pedaco[pedaco["municipio"].isin(municipios6)])
                    break
                except UnicodeDecodeError:
                    pedacos = []
                    continue
        return pd.concat(pedacos, ignore_index=True) if pedacos else pd.DataFrame(columns=COLUNAS)

    def coletar_mes(self, ano: int, mes: int, municipios: list[str], recorte: str) -> int | None:
        """Baixa, recorta e registra um mes. None se o recorte ja foi registrado."""
        arquivo = self.baixar_mes(ano, mes)
        municipios6 = {str(m)[:6] for m in municipios}
        df = self.recortar(arquivo, municipios6)
        df["arquivo_fonte"] = arquivo.name
        df["arquivo_fonte_sha256"] = _sha256_arquivo(arquivo)
        buffer = io.StringIO()
        df.to_csv(buffer, sep=";", index=False)
        resultado = registrar_envio(
            conteudo=buffer.getvalue().encode("utf-8"),
            nome_arquivo=f"caged_mov_{ano}{mes:02d}_{recorte}.csv",
            origem="publica",
            fonte="novo_caged",
            enviado_por="coletor_caged",
        )
        print(f"  CAGED {ano}-{mes:02d}: {len(df)} movimentacoes, {resultado.situacao}", flush=True)
        return resultado.envio_id if resultado.novo else None
