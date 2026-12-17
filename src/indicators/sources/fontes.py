"""Catálogo de fontes (transações SAP e telas do WMS) descritas em config/fontes/*.yaml.

Cada YAML diz quais colunas o projeto usa, com que nome elas aparecem na extração, de que tipo são,
quais são obrigatórias e qual é a chave de uma linha. Fonte nova = YAML novo, sem código novo de leitura.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import yaml

from indicators.paths import RAIZ_PROJETO

PASTA_FONTES = RAIZ_PROJETO / "config" / "fontes"
TIPOS = {"texto", "codigo", "inteiro", "decimal", "data"}
MODOS_HISTORICO = {"acumulado", "snapshot"}


class ConfigFonteError(Exception):
    """YAML de fonte com erro de preenchimento."""


def normalizar_nome(texto: object) -> str:
    """'Nº NFe' → 'no nfe'; 'Data de lançamento' → 'data de lancamento'. Usado para casar cabeçalhos."""
    s = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


@dataclass(frozen=True)
class Coluna:
    nome: str
    nomes: tuple[str, ...]
    tipo: str
    obrigatoria: bool = False

    @property
    def nomes_normalizados(self) -> set[str]:
        return {normalizar_nome(n) for n in self.nomes}


@dataclass(frozen=True)
class Fonte:
    id: str
    descricao: str
    historico: str
    chave: tuple[str, ...]
    data_principal: str | None
    colunas: tuple[Coluna, ...]

    @property
    def obrigatorias(self) -> list[Coluna]:
        return [c for c in self.colunas if c.obrigatoria]

    def coluna(self, nome: str) -> Coluna:
        return next(c for c in self.colunas if c.nome == nome)


def _fonte_do_yaml(dados: dict, origem: str) -> Fonte:
    def erro(msg: str) -> ConfigFonteError:
        return ConfigFonteError(f"{origem}: {msg}")

    for campo in ("id", "historico", "chave", "colunas"):
        if not dados.get(campo):
            raise erro(f"campo '{campo}' obrigatório")
    if dados["historico"] not in MODOS_HISTORICO:
        raise erro(f"historico deve ser um de {sorted(MODOS_HISTORICO)}")

    colunas = []
    for nome, spec in dados["colunas"].items():
        tipo = spec.get("tipo", "texto")
        if tipo not in TIPOS:
            raise erro(f"coluna '{nome}' com tipo '{tipo}' desconhecido (use {sorted(TIPOS)})")
        nomes = spec.get("nomes") or []
        if not nomes:
            raise erro(f"coluna '{nome}' sem 'nomes'")
        colunas.append(Coluna(nome=nome, nomes=tuple(nomes), tipo=tipo, obrigatoria=bool(spec.get("obrigatoria"))))

    nomes_colunas = {c.nome for c in colunas}
    chave = tuple(dados["chave"])
    for k in chave:
        if k not in nomes_colunas:
            raise erro(f"chave '{k}' não está em colunas")
        if not next(c for c in colunas if c.nome == k).obrigatoria:
            raise erro(f"coluna de chave '{k}' precisa ser obrigatoria: true")
    data_principal = dados.get("data_principal")
    if data_principal and data_principal not in nomes_colunas:
        raise erro(f"data_principal '{data_principal}' não está em colunas")
    if not any(c.obrigatoria for c in colunas):
        raise erro("pelo menos uma coluna obrigatória é necessária para reconhecer a fonte")

    return Fonte(id=dados["id"], descricao=dados.get("descricao", dados["id"]), historico=dados["historico"],
                 chave=chave, data_principal=data_principal, colunas=tuple(colunas))


def carregar_fontes(pasta: Path = PASTA_FONTES) -> list[Fonte]:
    fontes = []
    for arquivo in sorted(Path(pasta).glob("*.yaml")):
        dados = yaml.safe_load(arquivo.read_text(encoding="utf-8")) or {}
        fontes.append(_fonte_do_yaml(dados, arquivo.name))
    ids = [f.id for f in fontes]
    repetidos = {i for i in ids if ids.count(i) > 1}
    if repetidos:
        raise ConfigFonteError(f"id de fonte repetido: {', '.join(sorted(repetidos))}")
    return fontes
