"""Perfil compacto de uma extração nova: uma linha por coluna (preenchimento, valores únicos, exemplos).

py -m indicators perfil <arquivo>

Serve para analisar uma base nova sem abrir (nem colar) a base inteira.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from indicators.sources.leitor import MAX_LINHAS_ANTES_CABECALHO, ler_tabela_bruta


def _linha_cabecalho(bruto: pd.DataFrame) -> int:
    """A primeira linha com pelo menos 60% das colunas preenchidas, nas primeiras linhas do arquivo."""
    largura = bruto.shape[1]
    for i in range(min(MAX_LINHAS_ANTES_CABECALHO, len(bruto))):
        if bruto.iloc[i].notna().sum() >= max(3, 0.6 * largura):
            return i
    return 0


def perfil(caminho: Path, exemplos: int = 4, largura_exemplo: int = 90) -> str:
    bruto = ler_tabela_bruta(Path(caminho))
    h = _linha_cabecalho(bruto)
    cab = [str(v).strip() if pd.notna(v) else f"(coluna {i + 1})" for i, v in enumerate(bruto.iloc[h])]
    dados = bruto.iloc[h + 1:]
    dados = dados[dados.apply(lambda r: r.notna().any() and any(str(v).strip() for v in r if pd.notna(v)), axis=1)]
    L = [f"{Path(caminho).name} · cabeçalho na linha {h + 1} · {len(dados)} linhas · {len(cab)} colunas"]
    if h:
        antes = [" ".join(str(v) for v in r if pd.notna(v)) for r in bruto.iloc[:h].itertuples(index=False)]
        L.append("  antes do cabeçalho: " + " / ".join(a for a in antes if a)[:200])
    for i, nome in enumerate(cab):
        serie = dados.iloc[:, i].map(lambda v: None if pd.isna(v) or str(v).strip() == "" else str(v).strip())
        cheios = serie.dropna()
        ex = ", ".join(cheios.drop_duplicates().head(exemplos).tolist())[:largura_exemplo]
        L.append(f"  [{i:>2}] {nome[:34]:34} cheios={len(cheios):>7} únicos={cheios.nunique():>7}  ex: {ex}")
    return "\n".join(L)
