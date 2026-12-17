"""Histórico acumulado das extrações, um parquet por fonte em data/historico/.

- acumulado: uma linha por chave, sempre a versão da extração mais recente (ex.: ZMM336, cadastro WMS).
- snapshot: uma linha por chave POR DIA de extração (ex.: ZMM213, que só mostra o que está em trânsito
  no momento; guardando cada foto dá para saber quando cada NF entrou e saiu do trânsito).

Reprocessar o mesmo arquivo nunca duplica linhas.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from indicators.paths import RAIZ_PROJETO
from indicators.sources.fontes import Fonte

PASTA_HISTORICO = RAIZ_PROJETO / "data" / "historico"
COL_DIA = "_dia_extracao"


@dataclass
class ResultadoHistorico:
    fonte: Fonte
    caminho: Path
    linhas_antes: int
    linhas_depois: int
    novas: int
    extracoes: int  # dias de extração distintos no histórico


def chaves_historico(fonte: Fonte) -> list[str]:
    return list(fonte.chave) + ([COL_DIA] if fonte.historico == "snapshot" else [])


def carregar_historico(fonte: Fonte, pasta: Path = PASTA_HISTORICO) -> pd.DataFrame:
    caminho = Path(pasta) / f"{fonte.id}.parquet"
    return pd.read_parquet(caminho) if caminho.exists() else pd.DataFrame()


def atualizar_historico(fonte: Fonte, novos: list[pd.DataFrame], pasta: Path = PASTA_HISTORICO) -> ResultadoHistorico:
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / f"{fonte.id}.parquet"
    antigo = carregar_historico(fonte, pasta)

    novo = pd.concat([d for d in novos if len(d)], ignore_index=True) if any(len(d) for d in novos) else pd.DataFrame()
    if len(novo):
        novo[COL_DIA] = novo["_extraido_em"].dt.normalize()

    chaves = chaves_historico(fonte)
    partes = [d for d in (antigo, novo) if len(d)]
    if not partes:
        return ResultadoHistorico(fonte, caminho, 0, 0, 0, 0)
    tudo = pd.concat(partes, ignore_index=True)
    tudo = tudo.sort_values("_extraido_em", kind="stable").drop_duplicates(subset=chaves, keep="last")
    tudo = tudo.sort_values(chaves, kind="stable").reset_index(drop=True)

    if len(antigo):
        chaves_antigas = pd.MultiIndex.from_frame(antigo[chaves])
        novas = int((~pd.MultiIndex.from_frame(tudo[chaves]).isin(chaves_antigas)).sum())
    else:
        novas = len(tudo)

    tudo.to_parquet(caminho, index=False)
    return ResultadoHistorico(fonte, caminho, len(antigo), len(tudo), novas, int(tudo[COL_DIA].nunique()))
