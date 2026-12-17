from datetime import datetime

import pandas as pd
import pytest

from indicators.sources.tipos import INVALIDO, converter, para_codigo, para_data, para_decimal, para_inteiro


@pytest.mark.parametrize("bruto, esperado", [
    ("160.000", 160.0),      # SAP: quantidade com 3 casas
    ("11188.80", 11188.8),
    ("1.234,56", 1234.56),
    ("1,234.56", 1234.56),
    ("0,5", 0.5),
    ("20-", -20.0),          # negativo no estilo SAP
    ("-110", -110.0),
    (7870, 7870.0),
    ("", None),
    (None, None),
])
def test_decimal(bruto, esperado):
    assert para_decimal(bruto) == esperado


def test_decimal_invalido():
    assert para_decimal("abc") is INVALIDO


def test_inteiro_rejeita_fracao():
    assert para_inteiro("10") == 10
    assert para_inteiro(10.0) == 10
    assert para_inteiro("10.5") is INVALIDO


@pytest.mark.parametrize("bruto, esperado", [
    ("05502054", "5502054"),   # zero à esquerda do SAP some: casa com o WMS
    ("0", "0"),
    (4100309.0, "4100309"),    # Excel guardou como número
    ("38TBVCC12M5", "38TBVCC12M5"),
    ("  B158 ", "B158"),
    ("", None),
])
def test_codigo(bruto, esperado):
    assert para_codigo(bruto) == esperado


@pytest.mark.parametrize("bruto, esperado", [
    (46377, datetime(2026, 12, 21)),                       # serial do Excel
    ("46377", datetime(2026, 12, 21)),
    ("14.12.2026", datetime(2026, 12, 14)),
    ("14/12/2026 22:57:42", datetime(2026, 12, 14, 22, 57, 42)),
    ("2026-12-14", datetime(2026, 12, 14)),
    (datetime(2026, 1, 2, 3, 4), datetime(2026, 1, 2, 3, 4)),
    ("00.00.0000", None),                                  # data vazia do SAP
    ("", None),
])
def test_data(bruto, esperado):
    assert para_data(bruto) == esperado


def test_data_invalida():
    assert para_data("31/02/2026") is INVALIDO
    assert para_data(12) is INVALIDO  # número pequeno não é data


def test_converter_conta_invalidos_e_mantem_vazios():
    serie, n, ex = converter(pd.Series(["1", "x", "", None, "2,5"]), "decimal")
    assert n == 1 and ex == ["x"]
    assert serie.tolist()[0] == 1.0 and serie.tolist()[4] == 2.5
    assert serie.isna().sum() == 3
