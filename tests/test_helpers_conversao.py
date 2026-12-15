"""
Conversores de numero e data dos contratos (padrao T7 da demo: datas e
numeros em formatos mistos entram convertidos).

Bug corrigido em 15/12: int_flexivel("1.234") virava 1 (o ponto de milhar
era lido como decimal e a parte fracionaria era cortada).
"""

from datetime import date

import pytest

from vergov.contratos._helpers import data_flexivel, float_flexivel, int_flexivel


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("1.234", 1234),
        ("1.234.567", 1234567),
        ("1234", 1234),
        ("10.0", 10),
        ("12", 12),
        (" 7 ", 7),
    ],
)
def test_int_flexivel(texto, esperado):
    assert int_flexivel(texto) == esperado


def test_int_flexivel_recusa_fracao():
    with pytest.raises(ValueError):
        int_flexivel("10,5")


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("1.234,56", 1234.56),
        ("R$ 1.234,56", 1234.56),
        ("13.633,27", 13633.27),
        ("0,014187522", 0.014187522),
        ("0.125", 0.125),
        ("1.500", 1500.0),
        ("(1.000,00)", -1000.0),
        ("12,5%", 12.5),
        ("", 0.0),
        ("-", 0.0),
    ],
)
def test_float_flexivel(texto, esperado):
    assert float_flexivel(texto) == pytest.approx(esperado)


@pytest.mark.parametrize(
    "texto",
    [
        "2026-08-21",
        "21/08/2026",
        "21-08-2026",
        "21.08.2026",
        "21/08/26",
        "20260821",
        "21 ago 2026",
        "21 de agosto de 2026",
        "2026-08-21T00:00:00",
        "2026/08/21",
    ],
)
def test_data_flexivel_formatos(texto):
    assert data_flexivel(texto) == date(2026, 8, 21)


def test_data_invalida_gera_erro():
    with pytest.raises(ValueError):
        data_flexivel("31/02/2026")
    with pytest.raises(ValueError):
        data_flexivel("ontem")
