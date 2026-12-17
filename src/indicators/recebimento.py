"""Processamento das bases de Recebimento: lê tudo, atualiza o histórico e gera o relatório de qualidade.

py -m indicators recebimento [pastas ou arquivos...]   (padrão: data/raw/recebimento)
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from indicators.historico import PASTA_HISTORICO, ResultadoHistorico, atualizar_historico, carregar_historico
from indicators.kpis import recebimento as kpi
from indicators.paths import RAIZ_PROJETO
from indicators.sources.fontes import Fonte, carregar_fontes
from indicators.sources.leitor import LeituraError, LeituraFonte, ler_arquivo, listar_arquivos

ENTRADA_PADRAO = RAIZ_PROJETO / "data" / "raw" / "recebimento"
SAIDA_PADRAO = RAIZ_PROJETO / "outputs" / "recebimento"

DESCRICAO_DESCARTES = {
    "linhas_vazias": "linhas totalmente vazias",
    "linhas_mal_formadas": "linhas com mais campos que o cabeçalho (CSV quebrado)",
    "sem_chave": "linhas sem a chave preenchida (ex.: totais do ALV)",
    "duplicadas": "linhas repetidas pela chave (ficou a última)",
}


@dataclass
class ResultadoRecebimento:
    leituras: list[LeituraFonte] = field(default_factory=list)
    erros: list[str] = field(default_factory=list)
    historicos: list[ResultadoHistorico] = field(default_factory=list)
    arquivos_gerados: list[Path] = field(default_factory=list)


def _fmt(d: datetime | None, hora: bool = False) -> str:
    if d is None:
        return "—"
    return d.strftime("%d/%m/%Y %H:%M" if hora else "%d/%m/%Y")


def relatorio_fontes(r: ResultadoRecebimento, gerado_em: datetime) -> str:
    L = ["# Relatório de qualidade — Bases de Recebimento", "", f"- Gerado em: {_fmt(gerado_em, True)}",
         f"- Arquivos lidos: {len(r.leituras)} · com problema: {len(r.erros)}", ""]
    if r.erros:
        L += ["## Arquivos não usados", ""] + [f"- {e}" for e in r.erros] + [""]

    L += ["## Histórico por fonte", "", "| Fonte | Modo | Linhas antes | Linhas agora | Novas | Dias de extração |",
          "|---|---|---|---|---|---|"]
    L += [f"| {h.fonte.descricao} | {h.fonte.historico} | {h.linhas_antes} | {h.linhas_depois} | {h.novas} | {h.extracoes} |"
          for h in r.historicos]
    L.append("")

    for lt in r.leituras:
        ini, fim = lt.periodo
        L += [f"## {lt.arquivo}", "",
              f"- Fonte: **{lt.fonte.descricao}** (`{lt.fonte.id}`) · cabeçalho na linha {lt.linha_cabecalho}",
              f"- Extraído em: {_fmt(lt.extraido_em, True)} (origem: {lt.origem_extracao})",
              f"- Linhas lidas: {lt.linhas_lidas} · usadas: {len(lt.df)}",
              f"- Período ({lt.fonte.data_principal}): {_fmt(ini)} a {_fmt(fim)}"]
        for k, n in lt.descartes.items():
            L.append(f"- Descartadas — {DESCRICAO_DESCARTES.get(k, k)}: {n}")
        if lt.invalidos:
            L.append("- Valores que não deu para converter (ficaram vazios):")
            L += [f"  - `{c}`: {n} (ex.: {', '.join(ex)})" for c, (n, ex) in lt.invalidos.items()]
        if lt.opcionais_ausentes:
            L.append(f"- Colunas opcionais ausentes: {', '.join(lt.opcionais_ausentes)}")
        vazias = {c.nome: int(lt.df[c.nome].isna().sum()) for c in lt.fonte.obrigatorias if c.nome in lt.df}
        vazias = {c: n for c, n in vazias.items() if n}
        if vazias:
            L.append("- Obrigatórias com vazios: " + ", ".join(f"`{c}` {n}" for c, n in vazias.items()))
        L.append("")
    return "\n".join(L)


def resumo_fontes(r: ResultadoRecebimento, fontes: list[Fonte], gerado_em: datetime) -> dict:
    """JSON para a aba 'Base & Metodologia': situação de cada fonte."""
    por_fonte = {}
    for f in fontes:
        lts = [lt for lt in r.leituras if lt.fonte.id == f.id]
        h = next((h for h in r.historicos if h.fonte.id == f.id), None)
        ultima = max(lts, key=lambda lt: lt.extraido_em) if lts else None
        ini, fim = ultima.periodo if ultima else (None, None)
        por_fonte[f.id] = {
            "descricao": f.descricao,
            "modo_historico": f.historico,
            "arquivos_nesta_carga": [lt.arquivo for lt in lts],
            "ultima_extracao": ultima.extraido_em.isoformat() if ultima else None,
            "linhas_ultima_extracao": len(ultima.df) if ultima else 0,
            "periodo_ultima_extracao": [ini.date().isoformat() if ini else None, fim.date().isoformat() if fim else None],
            "linhas_historico": h.linhas_depois if h else None,
            "dias_extracao_historico": h.extracoes if h else None,
        }
    return {"gerado_em": gerado_em.isoformat(timespec="seconds"), "fontes": por_fonte, "erros": r.erros}


def gerar_kpis(fontes: list[Fonte], pasta_historico: Path, saida: Path, gerado_em: datetime,
               regras: kpi.Regras | None = None) -> list[Path]:
    """Calcula os KPIs de Recebimento sobre TODO o histórico e grava os JSON do dashboard."""
    regras = regras or kpi.carregar_regras()
    h = {f.id: carregar_historico(f, pasta_historico) for f in fontes}
    vazio = pd.DataFrame()
    real = kpi.base_realizado(h.get("sap_zmm336", vazio), h.get("wms_embalagem", vazio), regras)
    transito = kpi.transito(h.get("sap_zmm213", vazio), regras)
    importacao = kpi.importacao(h.get("sap_zmm067", vazio), regras)
    extracoes = [df["_extraido_em"].max() for df in h.values() if len(df)]
    meta = {"data_ref": max(extracoes).date().isoformat() if extracoes else None,
            "gerado_em": gerado_em.isoformat(timespec="seconds"), "versao_regras": regras.versao,
            "tarifa_m3": regras.tarifa_m3, "iss_pct": regras.iss_pct}
    total = [{k: v for k, v in t.items() if k != "_todos"}
             for t in kpi.agregar_realizado(real.assign(_todos="all"), ["_todos"], regras)]
    periodo = [real["dia"].min(), real["dia"].max()] if len(real) else [None, None]
    arquivos = {
        "kpi_resumo": {"realizado": {**(total[0] if total else {}), "periodo": periodo,
                                     "dias_com_recebimento": int(real["dia"].nunique()) if len(real) else 0},
                       "transito": {k: transito[k] for k in ("data_foto", "nfs", "valor", "acima_90") if k in transito},
                       "importacao": {k: importacao.get(k) for k in ("data_foto", "itens", "pos", "unidades", "atrasados")}},
        "realizado": {"diario": kpi.agregar_realizado(real, ["dia"], regras),
                      "semanal": kpi.agregar_realizado(real, ["semana"], regras),
                      "mensal": kpi.agregar_realizado(real, ["mes"], regras),
                      "por_origem": kpi.agregar_realizado(real, ["origem"], regras),
                      "por_centro": kpi.agregar_realizado(real, ["centro"], regras)},
        "transito": transito,
        "importacao": importacao,
        "planejado_vs_realizado": kpi.planejado_vs_realizado(real, h.get("sap_zmm067", vazio)),
    }
    gerados = []
    for nome, dados in arquivos.items():
        caminho = saida / f"{nome}.json"
        caminho.write_text(json.dumps({"meta": meta, "dados": dados}, ensure_ascii=False, indent=2, default=str),
                           encoding="utf-8")
        gerados.append(caminho)
    return gerados


def processar_recebimento(entradas: list[Path], saida: Path = SAIDA_PADRAO, pasta_historico: Path = PASTA_HISTORICO,
                          pasta_fontes: Path | None = None) -> ResultadoRecebimento:
    fontes = carregar_fontes(pasta_fontes) if pasta_fontes else carregar_fontes()
    r = ResultadoRecebimento()
    for arquivo in listar_arquivos(entradas):
        try:
            r.leituras.append(ler_arquivo(arquivo, fontes))
        except LeituraError as e:
            r.erros.append(str(e))

    for f in fontes:
        dfs = [lt.df for lt in r.leituras if lt.fonte.id == f.id]
        if dfs:
            r.historicos.append(atualizar_historico(f, dfs, pasta_historico))

    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    agora = datetime.now().replace(microsecond=0)
    md = saida / "relatorio_qualidade_fontes.md"
    md.write_text(relatorio_fontes(r, agora), encoding="utf-8")
    js = saida / "fontes.json"
    js.write_text(json.dumps(resumo_fontes(r, fontes, agora), ensure_ascii=False, indent=2), encoding="utf-8")
    r.arquivos_gerados = [md, js, *gerar_kpis(fontes, Path(pasta_historico), saida, agora)]
    return r
