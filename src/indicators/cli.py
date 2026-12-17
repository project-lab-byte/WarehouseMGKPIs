"""Comandos de atualização.

py -m indicators cancelados <exportacao.csv> [--saida DIR]
py -m indicators recebimento [pastas ou arquivos...] [--saida DIR] [--historico DIR]
py -m indicators perfil <arquivo>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from indicators.export.json_dashboard import SAIDA_PADRAO, BaseInvalidaError, gerar_cancelados
from indicators.sources.wms_controle_nf import ColunasFaltandoError


def main(argv: list[str] | None = None) -> int:
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(prog="indicators", description="Gera os indicadores logísticos.")
    sub = parser.add_subparsers(dest="indicador", required=True)
    canc = sub.add_parser("cancelados", help="Indicador de cancelados (exportação Controle de NF do Sênior WMS)")
    canc.add_argument("csv", type=Path, help="Caminho da exportação completa do WMS (CSV)")
    canc.add_argument("--saida", type=Path, default=SAIDA_PADRAO, help="Pasta dos JSON (padrão: outputs/cancelados)")
    rec = sub.add_parser("recebimento", help="Bases de recebimento (ZMM336, ZMM213, ZMM067, WMS Embalagem)")
    rec.add_argument("entradas", type=Path, nargs="*", help="Pastas ou arquivos (padrão: data/raw/recebimento)")
    rec.add_argument("--saida", type=Path, default=None, help="Pasta de saída (padrão: outputs/recebimento)")
    rec.add_argument("--historico", type=Path, default=None, help="Pasta do histórico (padrão: data/historico)")
    perf = sub.add_parser("perfil", help="Resumo compacto das colunas de uma extração nova")
    perf.add_argument("arquivo", type=Path)
    args = parser.parse_args(argv)

    if args.indicador == "recebimento":
        return _recebimento(args)
    if args.indicador == "perfil":
        return _perfil(args)

    if not args.csv.exists():
        print(f"Arquivo não encontrado: {args.csv}", file=sys.stderr)
        return 1
    try:
        gerados = gerar_cancelados(args.csv, args.saida)
    except ColunasFaltandoError as e:
        print(str(e), file=sys.stderr)
        return 2
    except BaseInvalidaError as e:
        print(str(e), file=sys.stderr)
        return 3

    r = json.loads(gerados["kpi_resumo"].read_text(encoding="utf-8"))["dados"]
    print(f"Cancelados: {r['cancelados']} de {r['pedidos']} pedidos ({r['taxa']}%) · "
          f"referência {r['data_ref']} · {len(gerados)} arquivos em {args.saida.resolve()}")
    return 0


def _perfil(args) -> int:
    from indicators.perfil import perfil
    from indicators.sources.leitor import LeituraError

    try:
        print(perfil(args.arquivo))
    except (LeituraError, FileNotFoundError) as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


def _recebimento(args) -> int:
    from indicators.historico import PASTA_HISTORICO
    from indicators.recebimento import ENTRADA_PADRAO, SAIDA_PADRAO, processar_recebimento

    entradas = args.entradas or [ENTRADA_PADRAO]
    inexistentes = [str(e) for e in entradas if not e.exists()]
    if inexistentes:
        print("Não encontrado: " + ", ".join(inexistentes), file=sys.stderr)
        return 1
    r = processar_recebimento(entradas, args.saida or SAIDA_PADRAO, args.historico or PASTA_HISTORICO)
    for lt in r.leituras:
        print(f"OK  {lt.arquivo} → {lt.fonte.id}: {len(lt.df)} linhas · extraído em {lt.extraido_em:%d/%m/%Y %H:%M}")
    for e in r.erros:
        print(f"ERRO  {e}", file=sys.stderr)
    for h in r.historicos:
        print(f"Histórico {h.fonte.id}: {h.linhas_depois} linhas ({h.novas} novas) · {h.extracoes} dia(s) de extração")
    print(f"Relatório: {r.arquivos_gerados[0]}")
    if not r.leituras:
        print("Nenhuma base reconhecida.", file=sys.stderr)
        return 2
    return 0
