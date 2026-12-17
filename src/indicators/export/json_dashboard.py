"""Grava os JSON agregados que o dashboard (frontend Nuxt + Chart.js) consome. Só agregados: nenhum dado pessoal."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from indicators.export.qualidade import relatorio_qualidade
from indicators.kpis import cancelados as k
from indicators.kpis.motivos import carregar_regras
from indicators.paths import RAIZ_PROJETO
from indicators.sources.wms_controle_nf import ler_controle_nf

VERSAO_REGRAS = "1.0"
SAIDA_PADRAO = RAIZ_PROJETO / "outputs" / "cancelados"
LIMITE_DATAS_ILEGIVEIS = 0.05  # acima de 5% de Data de Cadastro ilegível, a exportação está com problema


class BaseInvalidaError(Exception):
    """A exportação não serve para gerar o indicador; nada é gravado."""


def _checar_base(leitura, base) -> None:
    preenchidas = leitura.df["Data de Cadastro"].str.strip().ne("")
    if preenchidas.any():
        ilegiveis = float((leitura.df["cadastro_dt"].isna() & preenchidas).sum() / preenchidas.sum())
        if ilegiveis > LIMITE_DATAS_ILEGIVEIS:
            raise BaseInvalidaError(
                f"{ilegiveis:.0%} das datas em 'Data de Cadastro' não foram reconhecidas (esperado dd/mm/aaaa hh:mm:ss). "
                "Exporte de novo pelo WMS sem abrir/salvar o arquivo no Excel. Nenhum arquivo foi alterado.")
    if base.pedidos.empty:
        raise BaseInvalidaError(
            "Nenhum pedido válido encontrado na exportação (Springer Carrier, saída com canal, a partir de 03/2026). "
            "Confira se a exportação é a completa, sem filtros. Nenhum arquivo foi alterado.")


def _gravar_json(caminho: Path, meta: dict, dados) -> Path:
    caminho.write_text(json.dumps({"meta": meta, "dados": dados}, ensure_ascii=False, indent=2), encoding="utf-8")
    return caminho


def gerar_cancelados(csv: Path, saida: Path = SAIDA_PADRAO) -> dict[str, Path]:
    csv, saida = Path(csv), Path(saida)
    leitura = ler_controle_nf(csv)
    base = k.montar_base(leitura, carregar_regras())
    _checar_base(leitura, base)
    saida.mkdir(parents=True, exist_ok=True)

    resumo = k.resumo(base)
    diario = k.diario(base)
    meta = {
        "data_ref": resumo["data_ref"],
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "arquivo_origem": leitura.arquivo,
        "versao_regras": VERSAO_REGRAS,
        "sla": k.SLA,
    }
    conteudos = {
        "kpi_resumo": resumo,
        "taxa_mensal": k.taxa_mensal(base),
        "faixas_mensal": k.faixas_por_periodo(base, "mes"),
        "faixas_semanal": k.faixas_por_periodo(base, "semana"),
        "faixas_diario": k.faixas_por_periodo(base, "dia"),
        "canal": k.por_canal(base),
        "motivos": k.por_motivo(base),
        "diario": diario,
    }
    gerados = {nome: _gravar_json(saida / f"{nome}.json", meta, dados) for nome, dados in conteudos.items()}
    rel = saida / "relatorio_qualidade.md"
    rel.write_text(relatorio_qualidade(leitura, base, resumo, diario), encoding="utf-8")
    gerados["relatorio_qualidade"] = rel
    return gerados
