"""
Testes da fatia SICONFI DCA Anexo I-E (despesa anual por funcao).

Cobre, sem precisar do banco:
- contrato DespesaFuncaoAnual com casos bons e ruins (PRD secao 7)
- regra YAML reconhece o arquivo e ignora o total geral
- conciliacao: soma das funcoes = total geral, por coluna
- valores de referencia de Tiradentes 2025 (decisao 006)
- coletor monta a chamada certa da API

Amostra: dados_teste/amostras_publicas/siconfi_dca_anexo_i_e_3168804_2025.json
(resposta real e publica da API, so totais de orcamento, sem dado pessoal).
"""

import json
from collections import defaultdict
from pathlib import Path

import pytest
from pydantic import ValidationError

from vergov.contratos.despesa_funcao_anual import (
    SUBFUNCAO_DEMAIS,
    DespesaFuncaoAnual,
    extrair_codigos,
)
from vergov.leitor.leitor import _deve_ignorar, carregar_regras, identificar_regra
from vergov.publicos.siconfi import ColetorSiconfi

AMOSTRA = (
    Path(__file__).parent.parent
    / "dados_teste"
    / "amostras_publicas"
    / "siconfi_dca_anexo_i_e_3168804_2025.json"
)
REGRA_ID = "siconfi_dca_anexo_i_e"
EMPENHADAS = "Despesas Empenhadas"


# === FIXTURES ===


@pytest.fixture(scope="module")
def registros_api() -> list[dict]:
    """Linhas cruas da amostra, como a API devolveu."""
    return json.loads(AMOSTRA.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def regra() -> dict:
    return carregar_regras()[REGRA_ID]


@pytest.fixture(scope="module")
def linhas_validadas(registros_api, regra) -> list[DespesaFuncaoAnual]:
    """Simula leitor + contrato: ignora o total e valida o resto."""
    validas = []
    for registro in registros_api:
        if _deve_ignorar(registro, regra):
            continue
        mapeado = {destino: registro[origem] for origem, destino in regra["mapeamento"].items()}
        validas.append(DespesaFuncaoAnual(**mapeado))
    return validas


def _linha_boa(**trocas) -> dict:
    base = {
        "exercicio": 2025,
        "cod_ibge": 3168804,
        "instituicao": "Prefeitura Municipal de Tiradentes - MG",
        "coluna": EMPENHADAS,
        "conta": "23.695 - Turismo",
        "valor": 244895.79,
        "populacao": 7508,
    }
    base.update(trocas)
    return base


# === CONTRATO ===


class TestExtrairCodigos:
    def test_funcao(self):
        assert extrair_codigos("13 - Cultura") == ("13", None)

    def test_subfuncao(self):
        assert extrair_codigos("23.695 - Turismo") == ("23", "695")

    def test_demais_subfuncoes(self):
        assert extrair_codigos("FU24 - Demais Subfunções") == ("24", SUBFUNCAO_DEMAIS)

    @pytest.mark.parametrize(
        "conta", ["Despesas Exceto Intraorçamentárias", "Cultura", "1 - X", "13 Cultura"]
    )
    def test_conta_fora_do_padrao(self, conta):
        with pytest.raises(ValueError):
            extrair_codigos(conta)


class TestDespesaFuncaoAnual:
    def test_linha_valida_preenche_codigos(self):
        linha = DespesaFuncaoAnual(**_linha_boa())
        assert linha.cod_ibge == "3168804"
        assert linha.funcao_codigo == "23"
        assert linha.subfuncao_codigo == "695"

    def test_numero_em_texto_brasileiro(self):
        linha = DespesaFuncaoAnual(**_linha_boa(valor="1.234,56"))
        assert linha.valor == pytest.approx(1234.56)

    def test_valor_vazio_rejeita(self):
        with pytest.raises(ValidationError, match="Valor ausente"):
            DespesaFuncaoAnual(**_linha_boa(valor=""))

    def test_valor_texto_invalido_rejeita(self):
        with pytest.raises(ValidationError):
            DespesaFuncaoAnual(**_linha_boa(valor="abc"))

    def test_exercicio_impossivel_rejeita(self):
        with pytest.raises(ValidationError, match="Exercicio"):
            DespesaFuncaoAnual(**_linha_boa(exercicio=1899))

    def test_cod_ibge_curto_rejeita(self):
        with pytest.raises(ValidationError, match="7 digitos"):
            DespesaFuncaoAnual(**_linha_boa(cod_ibge="316880"))

    def test_conta_vazia_rejeita(self):
        with pytest.raises(ValidationError):
            DespesaFuncaoAnual(**_linha_boa(conta="  "))

    def test_conta_fora_do_padrao_rejeita(self):
        with pytest.raises(ValidationError, match="fora do padrao"):
            DespesaFuncaoAnual(**_linha_boa(conta="Turismo"))


# === REGRA YAML ===


class TestRegraDca:
    def test_regra_reconhece_amostra(self, registros_api):
        escolhida = identificar_regra(registros_api, carregar_regras())
        assert escolhida is not None
        assert escolhida["id"] == REGRA_ID

    def test_regra_rreo_nao_confunde_com_dca(self, registros_api):
        # O DCA nao tem "periodo"; as regras do RREO/RGF nao podem casar.
        escolhida = identificar_regra(registros_api, carregar_regras())
        assert escolhida["id"] not in ("siconfi_rreo_anexo_02", "siconfi_rgf_anexo_01")

    def test_regra_sem_criterio_nao_reconhece_nada(self):
        # Bug achado em 15/12/2026: a regra do Robin Hood nao tem
        # campos_obrigatorios nem campo_identificador e casava com qualquer
        # arquivo, inclusive os do SICONFI.
        regras = {"sem_criterio": {"id": "sem_criterio", "assinatura": {"formato": "json"}}}
        assert identificar_regra([{"qualquer": 1}], regras) is None

    def test_total_geral_e_ignorado(self, registros_api, regra):
        totais = [r for r in registros_api if r["conta"].startswith("Despesas Exceto Intra")]
        assert len(totais) == 5  # um por coluna
        assert all(_deve_ignorar(r, regra) for r in totais)

    def test_demais_subfuncoes_nao_e_ignorado(self, registros_api, regra):
        demais = [r for r in registros_api if r["conta"].startswith("FU")]
        assert demais
        assert not any(_deve_ignorar(r, regra) for r in demais)

    def test_todas_as_linhas_restantes_passam_no_contrato(self, registros_api, linhas_validadas):
        assert len(linhas_validadas) == len(registros_api) - 5


# === CONCILIACAO E VALORES DE REFERENCIA ===


class TestConciliacaoDca:
    def test_soma_das_funcoes_bate_com_total_por_coluna(self, registros_api, linhas_validadas):
        total_arquivo = {
            r["coluna"]: r["valor"]
            for r in registros_api
            if r["conta"].startswith("Despesas Exceto Intra")
        }
        soma_funcoes = defaultdict(float)
        for linha in linhas_validadas:
            if linha.subfuncao_codigo is None:
                soma_funcoes[linha.coluna] += linha.valor

        assert set(soma_funcoes) == set(total_arquivo)
        for coluna, total in total_arquivo.items():
            assert soma_funcoes[coluna] == pytest.approx(total, abs=0.01), coluna

    @pytest.mark.parametrize(
        ("funcao", "subfuncao", "esperado"),
        [
            ("13", None, 2921869.85),  # Cultura
            ("23", "695", 244895.79),  # Turismo
            ("27", None, 421454.17),  # Desporto e Lazer
        ],
    )
    def test_valores_de_referencia_tiradentes_2025(
        self, linhas_validadas, funcao, subfuncao, esperado
    ):
        achadas = [
            linha.valor
            for linha in linhas_validadas
            if linha.coluna == EMPENHADAS
            and linha.funcao_codigo == funcao
            and linha.subfuncao_codigo == subfuncao
        ]
        assert achadas == [pytest.approx(esperado, abs=0.01)]

    def test_amostra_e_da_prefeitura_nao_do_consorcio(self, linhas_validadas):
        # Decisao 006: o DCA traz a Prefeitura de Tiradentes.
        assert {linha.instituicao for linha in linhas_validadas} == {
            "Prefeitura Municipal de Tiradentes - MG"
        }


# === COLETOR ===


class TestColetorDca:
    def test_monta_chamada_e_nome_do_arquivo(self, monkeypatch):
        coletor = ColetorSiconfi()
        chamadas = {}

        def falso_baixar(endpoint, params):
            chamadas["endpoint"] = endpoint
            chamadas["params"] = params
            return [{"exercicio": 2025}]

        def falso_registrar(dados, fonte, cod_ibge, nome_arquivo):
            chamadas.update(fonte=fonte, cod_ibge=cod_ibge, nome=nome_arquivo)
            return 99

        monkeypatch.setattr(coletor, "_baixar", falso_baixar)
        monkeypatch.setattr(coletor, "_registrar_envio", falso_registrar)

        assert coletor.coletar_dca("3168804", 2025) == 99
        assert chamadas["endpoint"] == "dca"
        assert chamadas["params"] == {
            "an_exercicio": 2025,
            "no_anexo": "DCA-Anexo I-E",
            "id_ente": "3168804",
        }
        assert chamadas["fonte"] == "siconfi_dca_anexo_i_e"
        assert chamadas["nome"] == "siconfi_dca_anexo_i_e_3168804_2025.json"

    def test_api_vazia_nao_registra_envio(self, monkeypatch):
        coletor = ColetorSiconfi()
        monkeypatch.setattr(coletor, "_baixar", lambda endpoint, params: [])

        def nao_pode_chamar(*args, **kwargs):
            raise AssertionError("nao deveria registrar envio vazio")

        monkeypatch.setattr(coletor, "_registrar_envio", nao_pode_chamar)
        assert coletor.coletar_dca("3168804", 2030) is None
