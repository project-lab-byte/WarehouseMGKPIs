"""Agrupa o motivo de cancelamento (texto livre) em categorias padrão, por regras em YAML."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import yaml

from indicators.paths import RAIZ_PROJETO

REGRAS_PADRAO = RAIZ_PROJETO / "config" / "motivos_cancelamento.yaml"
NAO_INFORMADO = "Não informado"
OUTROS = "Outros"
_SEM_CONTEUDO = re.compile(r"(pedido )?cancela\w*|remessa cancelada|\d+")


@dataclass(frozen=True)
class Regra:
    categoria: str
    padroes: tuple[re.Pattern, ...]


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", (texto or "").strip().lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def carregar_regras(caminho: Path | None = None) -> list[Regra]:
    with open(caminho or REGRAS_PADRAO, encoding="utf-8") as f:
        bruto = yaml.safe_load(f)
    return [Regra(r["categoria"], tuple(re.compile(p) for p in r["padroes"])) for r in bruto]


def categorizar_motivo(texto: str, regras: list[Regra]) -> str:
    t = normalizar(texto)
    for regra in regras:
        if any(p.search(t) for p in regra.padroes):
            return regra.categoria
    if len(t) <= 3 or _SEM_CONTEUDO.fullmatch(t):
        return NAO_INFORMADO
    return OUTROS
