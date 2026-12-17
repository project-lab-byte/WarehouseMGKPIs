"""Leitor único das extrações (SAP em Excel, WMS em CSV), guiado pelos YAML de config/fontes.

O que ele resolve sozinho, para qualquer número de linhas:
- acha a linha de cabeçalho (a ZMM067, por exemplo, tem 3 linhas de título antes);
- reconhece de qual fonte é o arquivo pelos nomes das colunas obrigatórias;
- casa nomes com/sem acento, espaços e pontuação diferentes;
- converte datas (serial do Excel, dd/mm/aaaa, dd.mm.aaaa), decimais e códigos com zero à esquerda;
- descarta linhas vazias, linhas sem chave (ex.: totais do ALV) e duplicadas, contando tudo;
- descobre a data da extração (cabeçalho do SAP → nome do arquivo → data do arquivo).
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from indicators.sources.fontes import Fonte, normalizar_nome
from indicators.sources.tipos import converter, para_data

MAX_LINHAS_ANTES_CABECALHO = 20
EXTENSOES_EXCEL = {".xlsx", ".xlsm", ".xls"}
EXTENSOES_TEXTO = {".csv", ".txt"}
EXTENSOES_ACEITAS = EXTENSOES_EXCEL | EXTENSOES_TEXTO

_RE_DATA_HORA = re.compile(r"(\d{2}[./]\d{2}[./]\d{4})(?:\s+(\d{2}:\d{2}(?::\d{2})?))?")
_RE_DATA_ARQUIVO = [
    (re.compile(r"(\d{4})-(\d{2})-(\d{2})"), ("a", "m", "d")),
    (re.compile(r"(?<!\d)(\d{4})(\d{2})(\d{2})(?!\d)"), ("a", "m", "d")),
    (re.compile(r"(?<!\d)(\d{2})[.\-_](\d{2})[.\-_](\d{4})(?!\d)"), ("d", "m", "a")),
]


class LeituraError(Exception):
    """Arquivo que não pôde ser usado. A mensagem é para o analista, em português simples."""


class ArquivoIlegivelError(LeituraError):
    pass


class FonteNaoReconhecidaError(LeituraError):
    def __init__(self, arquivo: str, melhor: Fonte | None, faltando: list[str]):
        self.melhor, self.faltando = melhor, faltando
        if melhor is None:
            msg = f"{arquivo}: não parece com nenhuma fonte conhecida (config/fontes)."
        else:
            msg = (f"{arquivo}: parece {melhor.descricao}, mas faltam as colunas obrigatórias: "
                   + ", ".join(faltando) + ". Extraia de novo com o layout completo.")
        super().__init__(msg)


@dataclass
class LeituraFonte:
    fonte: Fonte
    arquivo: str
    df: pd.DataFrame
    linha_cabecalho: int  # 1 = primeira linha do arquivo
    linhas_lidas: int
    extraido_em: datetime
    origem_extracao: str
    descartes: dict[str, int] = field(default_factory=dict)
    invalidos: dict[str, tuple[int, list[str]]] = field(default_factory=dict)
    opcionais_ausentes: list[str] = field(default_factory=list)

    @property
    def periodo(self) -> tuple[datetime | None, datetime | None]:
        col = self.fonte.data_principal
        if not col or col not in self.df or self.df[col].dropna().empty:
            return None, None
        return self.df[col].min(), self.df[col].max()


# --------------------------------------------------------------------------- leitura bruta

def _detectar_encoding(bruto: bytes) -> str:
    try:
        bruto.decode("utf-8")
        return "utf-8-sig"
    except UnicodeDecodeError:
        return "cp1252"


def _ler_texto(caminho: Path) -> pd.DataFrame:
    bruto = caminho.read_bytes()
    texto = bruto.decode(_detectar_encoding(bruto))
    amostra = texto.splitlines()[:MAX_LINHAS_ANTES_CABECALHO]
    sep = max([";", ",", "\t", "|"], key=lambda s: max((linha.count(s) for linha in amostra), default=0))
    # csv do Python: aspas no meio do campo (ex.: CONEXAO 1/4" NPT) ficam como texto; campo entre aspas com
    # vírgula dentro ("CHA 24X10X1,6G") é respeitado.
    linhas = list(csv.reader(io.StringIO(texto, newline=""), delimiter=sep))
    largura = max((len(r) for r in linhas), default=0)
    return pd.DataFrame([r + [None] * (largura - len(r)) for r in linhas], dtype=object)


def ler_tabela_bruta(caminho: Path) -> pd.DataFrame:
    """Lê a primeira aba (ou o CSV) sem cabeçalho e sem converter nada."""
    caminho = Path(caminho)
    ext = caminho.suffix.lower()
    if ext not in EXTENSOES_ACEITAS:
        raise ArquivoIlegivelError(f"{caminho.name}: formato '{ext}' não suportado (use .xlsx ou .csv).")
    try:
        if ext in EXTENSOES_EXCEL:
            return pd.read_excel(caminho, header=None, dtype=object, sheet_name=0)
        return _ler_texto(caminho)
    except Exception as e:
        raise ArquivoIlegivelError(f"{caminho.name}: não consegui abrir o arquivo ({type(e).__name__}: {e}).") from e


# --------------------------------------------------------------------------- reconhecimento

def _mapear(cabecalho: list[object], fonte: Fonte) -> dict[str, int]:
    """nome canônico → índice da coluna no arquivo (primeira ocorrência)."""
    normalizados = [normalizar_nome(v) if v is not None and not pd.isna(v) else "" for v in cabecalho]
    mapa = {}
    for col in fonte.colunas:
        for i, nome in enumerate(normalizados):
            if nome and nome in col.nomes_normalizados:
                mapa[col.nome] = i
                break
    return mapa


def localizar(bruto: pd.DataFrame, fontes: list[Fonte]) -> tuple[Fonte | None, int, dict[str, int], list[str]]:
    """Devolve (fonte, índice da linha de cabeçalho, mapa de colunas, obrigatórias faltando)."""
    melhor = (None, -1, {}, [], -1.0, -1)  # fonte, linha, mapa, faltando, % obrigatórias, total casadas
    for i in range(min(MAX_LINHAS_ANTES_CABECALHO, len(bruto))):
        cabecalho = bruto.iloc[i].tolist()
        for fonte in fontes:
            mapa = _mapear(cabecalho, fonte)
            faltando = [c.nome for c in fonte.obrigatorias if c.nome not in mapa]
            pct = 1 - len(faltando) / len(fonte.obrigatorias)
            if (pct, len(mapa)) > (melhor[4], melhor[5]):
                melhor = (fonte, i, mapa, faltando, pct, len(mapa))
    fonte, linha, mapa, faltando, pct, _ = melhor
    if pct <= 0:
        return None, -1, {}, []
    return fonte, linha, mapa, faltando


# --------------------------------------------------------------------------- data da extração

def _data_no_texto(texto: str) -> datetime | None:
    m = _RE_DATA_HORA.search(texto)
    if not m:
        return None
    v = para_data(f"{m.group(1)} {m.group(2)}" if m.group(2) else m.group(1))
    if not isinstance(v, datetime) and m.group(2):
        v = para_data(m.group(1))
    return v if isinstance(v, datetime) else None


def data_extracao(caminho: Path, antes_cabecalho: pd.DataFrame) -> tuple[datetime, str]:
    for v in antes_cabecalho.to_numpy().ravel():
        if isinstance(v, datetime):
            return v, "cabeçalho do relatório"
        if isinstance(v, str) and (d := _data_no_texto(v)):
            return d, "cabeçalho do relatório"
    for regex, ordem in _RE_DATA_ARQUIVO:
        if m := regex.search(caminho.stem):
            partes = dict(zip(ordem, map(int, m.groups())))
            try:
                return datetime(partes["a"], partes["m"], partes["d"]), "nome do arquivo"
            except ValueError:
                continue
    return datetime.fromtimestamp(caminho.stat().st_mtime).replace(microsecond=0), "data de modificação do arquivo"


# --------------------------------------------------------------------------- leitura completa

def ler_arquivo(caminho: Path, fontes: list[Fonte]) -> LeituraFonte:
    caminho = Path(caminho)
    bruto = ler_tabela_bruta(caminho)
    fonte, linha, mapa, faltando = localizar(bruto, fontes)
    if fonte is None or faltando:
        raise FonteNaoReconhecidaError(caminho.name, fonte, faltando)

    largura_cabecalho = max(i for i, v in enumerate(bruto.iloc[linha].tolist()) if not pd.isna(v)) + 1
    dados = bruto.iloc[linha + 1:].reset_index(drop=True)
    descartes: dict[str, int] = {}

    vazias = dados.apply(lambda r: all(pd.isna(v) or str(v).strip() == "" for v in r), axis=1)
    descartes["linhas_vazias"] = int(vazias.sum())
    dados = dados[~vazias]
    linhas_lidas = len(dados)

    # Linhas com mais campos preenchidos do que o cabeçalho = linha quebrada (CSV mal formado)
    if dados.shape[1] > largura_cabecalho:
        extras = dados.iloc[:, largura_cabecalho:]
        quebradas = extras.apply(lambda r: any(not pd.isna(v) and str(v).strip() != "" for v in r), axis=1)
        descartes["linhas_mal_formadas"] = int(quebradas.sum())
        dados = dados[~quebradas]

    df = pd.DataFrame(index=dados.index)
    invalidos = {}
    for col in fonte.colunas:
        if col.nome not in mapa:
            continue
        serie, n_inv, exemplos = converter(dados.iloc[:, mapa[col.nome]], col.tipo)
        df[col.nome] = serie
        if n_inv:
            invalidos[col.nome] = (n_inv, exemplos)

    sem_chave = df[list(fonte.chave)].isna().any(axis=1)
    descartes["sem_chave"] = int(sem_chave.sum())
    df = df[~sem_chave]
    antes = len(df)
    df = df.drop_duplicates(subset=list(fonte.chave), keep="last")
    descartes["duplicadas"] = antes - len(df)

    extraido_em, origem = data_extracao(caminho, bruto.iloc[:linha])
    df = df.reset_index(drop=True)
    df["_arquivo"] = pd.Series([caminho.name] * len(df), dtype="string")
    df["_extraido_em"] = pd.Series([extraido_em] * len(df), dtype="datetime64[us]")

    return LeituraFonte(
        fonte=fonte, arquivo=caminho.name, df=df, linha_cabecalho=linha + 1, linhas_lidas=linhas_lidas,
        extraido_em=extraido_em, origem_extracao=origem,
        descartes={k: v for k, v in descartes.items() if v},
        invalidos=invalidos,
        opcionais_ausentes=[c.nome for c in fonte.colunas if c.nome not in mapa],
    )


def listar_arquivos(entradas: list[Path]) -> list[Path]:
    """Arquivos aceitos dentro das pastas/arquivos informados (ignora temporários do Excel '~$')."""
    achados = []
    for entrada in entradas:
        entrada = Path(entrada)
        candidatos = sorted(entrada.rglob("*")) if entrada.is_dir() else [entrada]
        achados += [p for p in candidatos if p.is_file() and p.suffix.lower() in EXTENSOES_ACEITAS
                    and not p.name.startswith("~$")]
    return achados
