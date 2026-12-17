"""Leitura e validação da exportação "Controle de Nota Fiscal" do Sênior WMS."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import pandera.pandas as pa

FORMATO_DATA = "%d/%m/%Y %H:%M:%S"
# Formatos aceitos quando o Excel regrava a exportação (sem segundos, ou só a data)
FORMATOS_ALTERNATIVOS = ["%d/%m/%Y %H:%M", "%d/%m/%Y"]

COLUNAS_OBRIGATORIAS = [
    "idNotaFiscal",
    "Tipo",
    "Status",
    "Depositante",
    "Classificação Tipo Pedido",
    "Data de Cadastro",
    "Data de Cancelamento",
    "Motivo de Cancelamento",
]

_SCHEMA = pa.DataFrameSchema({c: pa.Column(str) for c in COLUNAS_OBRIGATORIAS}, strict=False)


class ColunasFaltandoError(Exception):
    """A exportação não tem as colunas que o indicador precisa."""

    def __init__(self, faltando: list[str]):
        self.faltando = faltando
        super().__init__(
            "A exportação do WMS não tem as colunas obrigatórias: " + ", ".join(faltando)
            + ". Exporte de novo pela tela Controle de Nota Fiscal, com todas as colunas."
        )


@dataclass
class LeituraWMS:
    df: pd.DataFrame
    linhas_lidas: int
    duplicadas_removidas: int
    arquivo: str


def _detectar_encoding(caminho: Path) -> str:
    bruto = caminho.read_bytes()
    try:
        bruto.decode("utf-8")
        return "utf-8-sig"
    except UnicodeDecodeError:
        return "cp1252"


def _detectar_separador(caminho: Path, encoding: str) -> str:
    with open(caminho, encoding=encoding) as f:
        cabecalho = f.readline()
    return ";" if cabecalho.count(";") > cabecalho.count(",") else ","


def converter_datas(texto: pd.Series) -> pd.Series:
    """Converte 'dd/mm/aaaa hh:mm:ss' e as variações do Excel; o que não for data vira NaT."""
    texto = texto.str.strip()
    datas = pd.to_datetime(texto, format=FORMATO_DATA, errors="coerce")
    for fmt in FORMATOS_ALTERNATIVOS:
        faltam = datas.isna() & texto.ne("")
        if not faltam.any():
            break
        datas[faltam] = pd.to_datetime(texto[faltam], format=fmt, errors="coerce")
    return datas


def ler_controle_nf(caminho: Path) -> LeituraWMS:
    caminho = Path(caminho)
    encoding = _detectar_encoding(caminho)
    sep = _detectar_separador(caminho, encoding)
    df = pd.read_csv(caminho, sep=sep, dtype=str, encoding=encoding, keep_default_na=False)
    df.columns = [c.strip() for c in df.columns]

    faltando = [c for c in COLUNAS_OBRIGATORIAS if c not in df.columns]
    if faltando:
        raise ColunasFaltandoError(faltando)
    _SCHEMA.validate(df)

    linhas_lidas = len(df)
    df = df.drop_duplicates(subset="idNotaFiscal", keep="last").reset_index(drop=True)

    df["cadastro_dt"] = converter_datas(df["Data de Cadastro"])
    df["cancelamento_dt"] = converter_datas(df["Data de Cancelamento"])
    return LeituraWMS(df=df, linhas_lidas=linhas_lidas, duplicadas_removidas=linhas_lidas - len(df), arquivo=caminho.name)
