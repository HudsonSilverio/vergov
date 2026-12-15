"""
Carrega tudo que a demo de Tiradentes usa, pelo caminho oficial (regra 1):
coletores publicos e kit simulado viram envios -> processador -> dbt + views.

Pode rodar quantas vezes quiser: arquivo igual vira 'repetido' e nao duplica.

Uso:
    uv run python scripts/carregar_dados_demo.py            # tudo
    uv run python scripts/carregar_dados_demo.py --sem-rede # so o kit simulado
    uv run task demo
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from vergov.processador.processador import (  # noqa: E402
    atualizar_camadas,
    processar_fila,
    receber_arquivo,
)

TIRADENTES = "3168804"
SJDR = "3162500"
# Vizinhos do Campo das Vertentes usados na comparacao regional (decisao 015)
VIZINHOS = ["3162500", "3157336", "3152709", "3119708", "3154200", "3156106"]
SECRETARIA = "cultura_turismo"

PASTA_KIT = RAIZ / "dados_teste" / "tiradentes"
PASTA_KIT_TURISMO = RAIZ / "dados_teste" / "turismo_tiradentes"


def _passo(titulo: str) -> None:
    print(f"\n=== {titulo} ===", flush=True)


def coletar_siconfi() -> None:
    from vergov.publicos.siconfi import ColetorSiconfi

    _passo("SICONFI (RREO, RGF e DCA)")
    coletor = ColetorSiconfi()
    for ibge in (TIRADENTES, SJDR):
        for ano in (2024, 2025):
            for bimestre in range(1, 7):
                _tentar(coletor.coletar_rreo, ibge, ano, bimestre)
            for quadrimestre in range(1, 4):
                _tentar(coletor.coletar_rgf, ibge, ano, quadrimestre)
    for ibge in [TIRADENTES, *VIZINHOS]:
        for ano in (2024, 2025):
            _tentar(coletor.coletar_dca, ibge, ano)


def coletar_robin_hood(hoje: date) -> None:
    from vergov.publicos.coletor_robin_hood import ColetorRobinHood

    _passo("Lei Robin Hood / FJP (ICMS por criterio) - 1 requisicao por segundo")
    coletor = ColetorRobinHood()
    for ibge in [TIRADENTES, *VIZINHOS]:
        # A API da FJP tem dados a partir de 2024 (/api/valores/anos, decisao 021)
        novos = _tentar(coletor.coletar_periodo, ibge, [2024, 2025, 2026], hoje) or []
        print(f"  {ibge}: {len(novos)} mes(es) novo(s)", flush=True)


def coletar_iepha() -> None:
    from vergov.publicos.iepha import ColetorIEPHA

    _passo("IEPHA-MG (pontuacao definitiva do ICMS Patrimonio Cultural, PDF)")
    print(f"  exercicio 2027: envio {_tentar(ColetorIEPHA().coletar_pontuacao_definitiva, 2027)}")


def coletar_cadastur() -> None:
    from vergov.publicos.cadastur import ColetorCadastur

    _passo("Cadastur / MTur (14 conjuntos de pessoa juridica, trimestre mais recente)")
    _tentar(ColetorCadastur().coletar_todos)


def coletar_caged(hoje: date) -> None:
    from vergov.publicos.caged import ColetorCaged

    _passo("Novo CAGED / MTE (12 meses mais recentes; ~48 MB por mes no 1o download)")
    coletor = ColetorCaged()
    municipios = [TIRADENTES, *VIZINHOS]
    meses_ok = 0
    ano, mes = hoje.year, hoje.month
    for _ in range(14):  # anda para tras ate juntar 12 meses publicados
        mes -= 1
        if mes == 0:
            ano, mes = ano - 1, 12
        if meses_ok == 12:
            break
        try:
            coletor.coletar_mes(ano, mes, municipios, recorte="vertentes")
            meses_ok += 1
        except Exception as erro:
            print(f"  {ano}-{mes:02d}: ainda nao publicado ou indisponivel ({erro})")


def registrar_prazos() -> None:
    _passo("Prazos de conformidade (planilha manual, com fonte de cada data)")
    arquivo = RAIZ / "dados_manuais" / "tiradentes" / "prazos_conformidade.csv"
    resultado = receber_arquivo(
        conteudo=arquivo.read_bytes(),
        nome_arquivo=arquivo.name,
        origem="manual",
        fonte="prazos_conformidade",
        enviado_por="carregar_dados_demo",
        secretaria=SECRETARIA,
        cod_ibge=TIRADENTES,
    )
    print(f"  {arquivo.name}: {resultado.situacao} -> {resultado.status}")


def registrar_kit() -> None:
    _passo("Kit simulado da secretaria (SIM_)")
    arquivos = (
        sorted(PASTA_KIT.glob("SIM_TIR_*"))
        + sorted(PASTA_KIT_TURISMO.glob("SIM_TIR_*"))
        # arquivos corrigidos entram depois dos originais (T2: substituem o periodo)
        + sorted((PASTA_KIT_TURISMO / "reenvios").glob("SIM_TIR_*"))
    )
    for arquivo in arquivos:
        resultado = receber_arquivo(
            conteudo=arquivo.read_bytes(),
            nome_arquivo=arquivo.name,
            origem="secretaria",
            fonte="kit_simulado",
            enviado_por="carregar_dados_demo",
            secretaria=SECRETARIA,
            cod_ibge=TIRADENTES,
        )
        print(
            f"  {arquivo.name}: {resultado.situacao} -> {resultado.status} "
            f"({resultado.validos} validas, {resultado.rejeitados} rejeitadas)"
            + (f" {resultado.mensagem}" if resultado.mensagem and not resultado.ok else "")
        )


def _tentar(funcao, *args):
    try:
        return funcao(*args)
    except Exception as erro:  # uma fonte fora do ar nao para as outras
        print(f"  AVISO: {funcao.__name__}{args} falhou: {erro}", flush=True)
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sem-rede", action="store_true", help="so o kit simulado")
    parser.add_argument("--sem-dbt", action="store_true", help="nao roda dbt build + views")
    args = parser.parse_args()
    hoje = date.today()

    if not args.sem_rede:
        coletar_siconfi()
        coletar_robin_hood(hoje)
        coletar_iepha()
        coletar_cadastur()
        coletar_caged(hoje)

    _passo("Processando a fila (leitor -> validador -> conciliacao)")
    resultados = processar_fila()
    problemas = [r for r in resultados if not r.ok]
    print(f"  {len(resultados)} envio(s) processado(s), {len(problemas)} com problema")
    for r in problemas:
        print(f"    envio {r.envio_id}: {r.mensagem}")

    registrar_prazos()
    registrar_kit()

    if not args.sem_dbt:
        _passo("dbt build + views das secretarias")
        ok, resumo = atualizar_camadas()
        print(f"  {resumo.strip()}")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
