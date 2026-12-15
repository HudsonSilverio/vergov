"""
Fontes publicas da demo (D1 e D2), sem banco: regra YAML + leitor + contrato.

Amostras em dados_teste/amostras_publicas/ (publicas, sem dado pessoal,
decisao 010 item 6):
- fjp_robin_hood_3168804_2026_10.json  Lei Robin Hood, Tiradentes, out/2026
- iepha_pontuacao_definitiva_2027.pdf  IEPHA-MG, pontuacao definitiva 2027
Cadastur e CAGED usam arquivos montados no teste (os originais sao grandes).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError

from vergov.contratos.emprego_caged import EmpregoCaged
from vergov.contratos.oferta_cadastur import OfertaCadastur
from vergov.contratos.pontuacao_patrimonio import PontuacaoPatrimonio
from vergov.contratos.repasse_icms import RepasseICMS
from vergov.leitor.leitor import aplicar_mapeamento, carregar_regras, identificar_e_ler
from vergov.publicos.cadastur import trimestre_do_recurso
from vergov.publicos.coletor_robin_hood import nome_arquivo_mes

AMOSTRAS = Path(__file__).resolve().parent.parent / "dados_teste" / "amostras_publicas"


@pytest.fixture(scope="module")
def regras():
    return carregar_regras()


def _validar(caminho: Path, regras: dict, nome: str, modelo):
    regra, linhas = identificar_e_ler(caminho, regras, nome)
    validos, erros = [], []
    for linha in linhas:
        try:
            validos.append(modelo(**aplicar_mapeamento(linha.dados, regra)))
        except ValidationError as erro:
            erros.append(erro)
    return regra, linhas, validos, erros


# --- D1: Lei Robin Hood -------------------------------------------------------


class TestRobinHood:
    NOME = nome_arquivo_mes("3168804", 2026, 10)

    def test_nome_do_arquivo(self):
        assert self.NOME == "fjp_robin_hood_3168804_2026_10.json"

    def test_valores_de_referencia_outubro_2026(self, regras):
        regra, linhas, validos, erros = _validar(
            AMOSTRAS / "fjp_robin_hood_3168804_2026_10.json", regras, self.NOME, RepasseICMS
        )
        assert regra["id"] == "fjp_robin_hood_valores_mes"
        assert not erros
        assert len(validos) == 18  # todos os criterios entram (decisao 016)
        por_criterio = {r.criterio: r for r in validos}
        assert por_criterio["Turismo"].valor_rs == pytest.approx(13633.27)
        assert por_criterio["Patrimônio Cultural"].valor_rs == pytest.approx(45657.41)
        assert por_criterio["Esportes"].valor_rs == pytest.approx(8142.48)
        assert por_criterio["Esportes"].indice == pytest.approx(0.108901745)
        assert all(r.cod_ibge == "3168804" and (r.ano, r.mes) == (2026, 10) for r in validos)

    def test_criterio_sem_indice_fica_vazio_nao_zero(self, regras):
        _, _, validos, _ = _validar(
            AMOSTRAS / "fjp_robin_hood_3168804_2026_10.json", regras, self.NOME, RepasseICMS
        )
        conservacao = [r for r in validos if r.criterio.startswith("Meio Ambiente - Conserv")]
        assert conservacao and conservacao[0].indice is None

    def test_municipio_do_nome_diferente_do_dado_e_rejeitado(self):
        with pytest.raises(ValidationError, match="diferente do dado"):
            RepasseICMS(
                cod_ibge="3162500",
                ibge6="316880",
                ano=2026,
                mes=10,
                criterio="Turismo",
                valor_rs="1,00",
            )


# --- D2: IEPHA (PDF) -----------------------------------------------------------


NOME_IEPHA = "iepha_pontuacao_definitiva_2027.pdf"


@pytest.fixture(scope="module")
def resultado(regras):
    """O PDF tem 33 paginas: le uma vez so para todos os testes."""
    return _validar(AMOSTRAS / NOME_IEPHA, regras, NOME_IEPHA, PontuacaoPatrimonio)


class TestIEPHA:
    def test_todas_as_linhas_do_pdf_passam(self, resultado):
        regra, linhas, validos, erros = resultado
        assert regra["id"] == "iepha_pontuacao_definitiva"
        assert len(validos) == 853 and not erros

    def test_tiradentes_32_e_sao_joao_del_rei_34_70(self, resultado):
        _, _, validos, _ = resultado
        por_nome = {p.municipio: p for p in validos}
        assert por_nome["Tiradentes"].pontuacao_total == pytest.approx(32.00)
        assert por_nome["São João del Rei"].pontuacao_total == pytest.approx(34.70)
        assert all(p.exercicio == 2027 for p in validos)

    def test_origem_tem_a_pagina(self, resultado):
        _, linhas, _, _ = resultado
        tiradentes = [li for li in linhas if li.dados["municipio"] == "Tiradentes"][0]
        assert tiradentes.aba_ou_pagina == "pagina 30"

    def test_total_que_nao_bate_com_as_partes_e_rejeitado(self):
        with pytest.raises(ValidationError, match="soma das partes"):
            PontuacaoPatrimonio(
                exercicio=2027, municipio="X", politica_cultural="3,00", pontuacao_total="9,00"
            )


# --- D2: Cadastur --------------------------------------------------------------


class TestCadastur:
    @pytest.fixture
    def arquivo(self, tmp_path):
        df = pd.DataFrame(
            {
                "Atividade Turística": [
                    "Meio de Hospedagem",
                    "Meio de Hospedagem",
                    "Meio de Hospedagem",
                ],
                "Número de Inscrição do CNPJ": [
                    "12345678000190",
                    "98765432000110",
                    "11111111000111",
                ],
                "Nome Fantasia": ["POUSADA X", "POUSADA Y", "HOTEL Z"],
                "Telefone Comercial": ["(32)0000-0000", "(32)1111-1111", "(11)2222-2222"],
                "E-mail Comercial": ["a@a.com", "b@b.com", "c@c.com"],
                "UF": ["MG", "MG", "SP"],
                "Município": ["Tiradentes", "São João del Rei", "Campinas"],
                "Situação Cadastral": ["Regular", "Regular", "Regular"],
                "Unidade Habitacionais": [10, 20, 30],
                "Leitos": [25, 50, 70],
            }
        )
        caminho = tmp_path / "cadastur_meios_de_hospedagem_2026T3.xlsx"
        df.to_excel(caminho, index=False)
        return caminho

    def test_so_mg_e_sem_contato(self, arquivo, regras):
        regra, linhas, validos, erros = _validar(arquivo, regras, arquivo.name, OfertaCadastur)
        assert regra["id"] == "cadastur_prestadores"
        assert len(linhas) == 2 and not erros  # Campinas/SP fica de fora
        mapeado = aplicar_mapeamento(linhas[0].dados, regra)
        for proibido in ("nome_fantasia", "telefone_comercial", "e_mail_comercial"):
            assert proibido not in mapeado  # LGPD: decisao 007
        assert validos[0].data_referencia.isoformat() == "2026-09-30"

    @pytest.mark.parametrize(
        "nome, esperado",
        [
            ("Terceiro Trimestre 2026", "2026T3"),
            ("Quarto Trimestre de 2024", "2024T4"),
            ("Planilha antiga", None),
        ],
    )
    def test_trimestre_do_recurso(self, nome, esperado):
        assert trimestre_do_recurso(nome) == esperado


# --- D2: Novo CAGED ------------------------------------------------------------


class TestCaged:
    def test_recorte_e_lido_e_validado(self, tmp_path, regras):
        caminho = tmp_path / "caged_mov_202610_vertentes.csv"
        caminho.write_text(
            "competenciamov;municipio;subclasse;saldomovimentacao;arquivo_fonte;"
            "arquivo_fonte_sha256\n"
            "202610;316880;5510801;1;CAGEDMOV202610.7z;abc\n"
            "202610;316880;5611201;-1;CAGEDMOV202610.7z;abc\n",
            encoding="utf-8",
        )
        regra, linhas, validos, erros = _validar(caminho, regras, caminho.name, EmpregoCaged)
        assert regra["id"] == "caged_movimentacao"
        assert not erros and [v.saldo for v in validos] == [1, -1]
        assert validos[0].competencia.isoformat() == "2026-10-01"

    def test_cnae_com_zero_a_esquerda_lido_como_numero(self):
        """Bug de 15/12: 0151202 (agricultura) chegava como 151202 e era rejeitado."""
        mov = EmpregoCaged(competencia=202610, cod_ibge6=316880, subclasse_cnae=151202, saldo=1)
        assert mov.subclasse_cnae == "0151202"

    def test_saldo_diferente_de_mais_ou_menos_um_e_rejeitado(self):
        with pytest.raises(ValidationError):
            EmpregoCaged(
                competencia="202610", cod_ibge6="316880", subclasse_cnae="5510801", saldo=3
            )
