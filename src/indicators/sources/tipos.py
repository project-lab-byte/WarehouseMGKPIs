"""Conversão dos valores das extrações SAP/WMS para tipos do pandas.

Cada conversor devolve (série convertida, quantidade de inválidos, exemplos de inválidos).
Vazio NÃO é inválido: vira nulo. Inválido é um valor preenchido que não deu para converter.
"""
from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta

import pandas as pd

ORIGEM_EXCEL = datetime(1899, 12, 30)
SERIAL_MIN, SERIAL_MAX = 20000, 80000  # 1954 a 2119: números fora disso não são datas
FORMATOS_DATA = [
    "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y",
    "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d.%m.%Y",
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d",
]
DATAS_VAZIAS_SAP = {"00.00.0000", "00/00/0000", "0000-00-00"}
_MAX_EXEMPLOS = 5


class _Invalido:
    pass


INVALIDO = _Invalido()


def _vazio(v: object) -> bool:
    if v is None or v is pd.NA or v is pd.NaT:
        return True
    if isinstance(v, float) and math.isnan(v):
        return True
    return isinstance(v, str) and v.strip() == ""


def _como_texto(v: object) -> str:
    """Números inteiros que o Excel guardou como float (1234.0) voltam a '1234'."""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    return str(v).strip()


def para_texto(v: object):
    return None if _vazio(v) else _como_texto(v)


def para_codigo(v: object):
    """Código SAP/WMS: texto; se for só dígitos, sem zeros à esquerda ('05502054' == '5502054')."""
    if _vazio(v):
        return None
    s = _como_texto(v)
    if s.isdigit():
        return s.lstrip("0") or "0"
    return s


def para_decimal(v: object):
    """Aceita número do Excel, '160.000' (SAP, ponto decimal), '1.234,56' e '1,234.56'.

    Com um só separador, ele é o decimal: no SAP as quantidades vêm com 3 casas ('160.000' = 160).
    """
    if _vazio(v):
        return None
    if isinstance(v, bool):
        return INVALIDO
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(" ", "")
    negativo = s.endswith("-")  # SAP escreve negativo como '20-'
    if negativo:
        s = s[:-1]
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    if not re.fullmatch(r"[-+]?\d+(\.\d+)?", s):
        return INVALIDO
    n = float(s)
    return -n if negativo else n


def para_inteiro(v: object):
    n = para_decimal(v)
    if n is None or n is INVALIDO:
        return n
    return int(n) if float(n).is_integer() else INVALIDO


def para_data(v: object):
    if _vazio(v):
        return None
    if isinstance(v, pd.Timestamp):
        return v.to_pydatetime()
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if SERIAL_MIN <= v <= SERIAL_MAX:
            return ORIGEM_EXCEL + timedelta(days=float(v))
        return INVALIDO
    s = str(v).strip()
    if s in DATAS_VAZIAS_SAP:
        return None
    if re.fullmatch(r"\d{5}(\.\d+)?", s):  # serial do Excel salvo como texto
        return para_data(float(s))
    for fmt in FORMATOS_DATA:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return INVALIDO


CONVERSORES = {
    "texto": (para_texto, "string"),
    "codigo": (para_codigo, "string"),
    "decimal": (para_decimal, "Float64"),
    "inteiro": (para_inteiro, "Int64"),
    "data": (para_data, "datetime64[us]"),
}


def converter(serie: pd.Series, tipo: str) -> tuple[pd.Series, int, list[str]]:
    funcao, dtype = CONVERSORES[tipo]
    valores, exemplos, invalidos = [], [], 0
    for bruto in serie.tolist():
        v = funcao(bruto)
        if v is INVALIDO:
            invalidos += 1
            if len(exemplos) < _MAX_EXEMPLOS:
                exemplos.append(str(bruto)[:40])
            v = None
        valores.append(v)
    if tipo == "data":
        convertida = pd.Series(pd.to_datetime(pd.Series(valores, dtype=object)), index=serie.index).astype(dtype)
    else:
        convertida = pd.Series(valores, index=serie.index, dtype=object).astype(dtype)
    return convertida, invalidos, exemplos
