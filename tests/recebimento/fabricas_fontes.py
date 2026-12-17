"""Gera extrações SINTÉTICAS no layout das fontes de config/fontes (nunca usar dados reais nos testes)."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook

from indicators.sources.fontes import Fonte, carregar_fontes

FONTES = {f.id: f for f in carregar_fontes()}
VALOR_PADRAO = {"texto": "TEXTO FICTICIO", "codigo": "B999", "inteiro": 10, "decimal": 1.5,
                "data": datetime(2026, 12, 10)}


def linha(fonte: Fonte, i: int, **over) -> dict:
    base = {c.nome: VALOR_PADRAO[c.tipo] for c in fonte.colunas}
    for k in fonte.chave:  # chave única por linha
        c = fonte.coluna(k)
        base[k] = i if c.tipo == "inteiro" else f"{k.upper()}{i:06d}"
    for k, v in over.items():
        assert k in base, f"coluna desconhecida: {k}"
        base[k] = v
    return base


def cabecalho(fonte: Fonte) -> list[str]:
    return [c.nomes[0] for c in fonte.colunas]


def salvar_xlsx(caminho: Path, fonte: Fonte, linhas: list[dict], antes: list[list] | None = None,
                remover: tuple[str, ...] = ()) -> Path:
    wb = Workbook()
    ws = wb.active
    for r in antes or []:
        ws.append(r)
    cols = [c for c in fonte.colunas if c.nome not in remover]
    ws.append([c.nomes[0] for c in cols])
    for d in linhas:
        ws.append([d[c.nome] for c in cols])
    wb.save(caminho)
    return caminho


def salvar_csv(caminho: Path, fonte: Fonte, linhas: list[dict], sep: str = ",") -> Path:
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=sep)
        w.writerow(cabecalho(fonte))
        for d in linhas:
            w.writerow([d[c.nome] for c in fonte.colunas])
    return caminho
