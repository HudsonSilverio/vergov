"""
Testes dos contratos Pydantic para dados da Secretaria de Cultura e Turismo.

Valida que cada contrato aceita dados corretos e rejeita dados invalidos.
"""

import pytest
from pydantic import ValidationError

from vergov.contratos.contrato_secretaria import ContratoSecretaria
from vergov.contratos.edital_fomento import EditalFomento
from vergov.contratos.evento import Evento
from vergov.contratos.orcamento_secretaria import OrcamentoSecretaria
from vergov.contratos.patrimonio import Patrimonio
from vergov.contratos.pessoal import Pessoal
from vergov.contratos.visitacao import Visitacao


class TestOrcamentoSecretaria:
    def test_valido(self):
        orc = OrcamentoSecretaria(
            exercicio=2024,
            funcao="Cultura",
            subfuncao="Patrimonio Historico",
            programa="Preservacao",
            acao="Restauracao",
            dotacao_inicial=250000,
        )
        assert orc.exercicio == 2024
        assert orc.dotacao_inicial == 250000.0

    def test_exercicio_invalido(self):
        with pytest.raises(ValidationError):
            OrcamentoSecretaria(
                exercicio=1999,
                funcao="Cultura",
                subfuncao="X",
                programa="Y",
                acao="Z",
            )

    def test_valores_nulos_viram_zero(self):
        orc = OrcamentoSecretaria(
            exercicio=2024,
            funcao="Cultura",
            subfuncao="X",
            programa="Y",
            acao="Z",
            empenhado=None,
        )
        assert orc.empenhado == 0.0


class TestEvento:
    def test_valido(self):
        evt = Evento(
            nome="Carnaval",
            tipo="festival",
            data_inicio="2024-02-10",
            status="realizado",
        )
        assert evt.tipo == "festival"
        assert evt.status == "realizado"

    def test_tipo_invalido(self):
        with pytest.raises(ValidationError):
            Evento(nome="Teste", tipo="invalido")

    def test_status_invalido(self):
        with pytest.raises(ValidationError):
            Evento(nome="Teste", tipo="festival", status="desconhecido")

    def test_publico_nulo(self):
        evt = Evento(nome="Teste", tipo="festival", publico_real=None)
        assert evt.publico_real is None


class TestPatrimonio:
    def test_valido(self):
        pat = Patrimonio(
            nome="Igreja Matriz",
            tipo="edificacao",
            tombamento="federal",
            estado_conservacao="bom",
        )
        assert pat.tombamento == "federal"

    def test_tipo_invalido(self):
        with pytest.raises(ValidationError):
            Patrimonio(nome="X", tipo="invalido", tombamento="federal", estado_conservacao="bom")

    def test_bool_flexivel(self):
        pat = Patrimonio(
            nome="X",
            tipo="edificacao",
            tombamento="federal",
            estado_conservacao="bom",
            intervencao_necessaria="sim",
        )
        assert pat.intervencao_necessaria is True


class TestEditalFomento:
    def test_valido(self):
        ed = EditalFomento(
            nome_edital="PNAB 2024",
            lei_base="aldir_blanc",
            valor_total=76200,
            status="encerrado",
        )
        assert ed.lei_base == "aldir_blanc"
        assert ed.valor_total == 76200.0

    def test_lei_invalida(self):
        with pytest.raises(ValidationError):
            EditalFomento(nome_edital="X", lei_base="inexistente")


class TestVisitacao:
    def test_valido(self):
        vis = Visitacao(
            nome="Museu da Liturgia",
            tipo="museu",
            mes=7,
            ano=2024,
            visitantes=3500,
        )
        assert vis.visitantes == 3500

    def test_mes_invalido(self):
        with pytest.raises(ValidationError):
            Visitacao(nome="X", tipo="museu", mes=13, ano=2024)

    def test_manutencao_flexivel(self):
        vis = Visitacao(nome="X", tipo="museu", mes=1, ano=2024, necessita_manutencao="sim")
        assert vis.necessita_manutencao is True


class TestContratoSecretaria:
    def test_valido(self):
        ctr = ContratoSecretaria(
            fornecedor="Som e Luz Ltda",
            objeto="Sonorizacao do Carnaval",
            tipo="servico",
            valor=45000,
        )
        assert ctr.tipo == "servico"

    def test_tipo_invalido(self):
        with pytest.raises(ValidationError):
            ContratoSecretaria(fornecedor="X", objeto="Y", tipo="invalido", valor=100)


class TestPessoal:
    def test_valido(self):
        pes = Pessoal(
            matricula="SRV-001",
            cargo="Agente Cultural",
            vinculo="efetivo",
            lotacao="cultura",
            salario_bruto=3200,
        )
        assert pes.vinculo == "efetivo"

    def test_vinculo_invalido(self):
        with pytest.raises(ValidationError):
            Pessoal(
                matricula="X",
                cargo="Y",
                vinculo="invalido",
                lotacao="Z",
            )

    def test_ativo_flexivel(self):
        pes = Pessoal(
            matricula="X",
            cargo="Y",
            vinculo="efetivo",
            lotacao="Z",
            ativo="sim",
        )
        assert pes.ativo is True

    def test_matricula_int_e_data_br(self):
        pes = Pessoal(
            matricula=1040,
            cargo="Secretario",
            vinculo="comissionado",
            lotacao="turismo",
            salario_bruto="6.800,50",
            data_admissao="02/01/2025",
            ativo="nao",
        )
        assert pes.matricula == "1040"
        assert pes.salario_bruto == 6800.50
        assert str(pes.data_admissao) == "2025-01-02"
        assert pes.ativo is False


class TestRegressaoDatasEValores:
    def test_edital_data_br_e_valores_vazios(self):
        ed = EditalFomento(
            nome_edital="PNAB 2025",
            lei_base="pnab",
            valor_total="76.200,00",
            vagas="",
            data_abertura="10/03/2025",
            data_encerramento="20-04-2025",
        )
        assert ed.valor_total == 76200.0
        assert ed.vagas == 0
        assert str(ed.data_abertura) == "2025-03-10"
        assert str(ed.data_encerramento) == "2025-04-20"

    def test_patrimonio_data_br_e_ano_vazio(self):
        pat = Patrimonio(
            nome="Chafariz",
            tipo="edificacao",
            tombamento="federal",
            estado_conservacao="regular",
            ano_tombamento="",
            ultima_vistoria="15/05/2025",
            custo_estimado_restauro="147600.00",
        )
        assert pat.ano_tombamento is None
        assert str(pat.ultima_vistoria) == "2025-05-15"
        assert pat.custo_estimado_restauro == 147600.0

    def test_visitacao_tipos_monumento_e_passeio(self):
        for tipo in ("monumento", "passeio", "gastronomia"):
            vis = Visitacao(nome="Ponto", tipo=tipo, mes=1, ano=2025, visitantes=100)
            assert vis.tipo == tipo
