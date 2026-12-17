"""Gera prototipo/dashboard-cancelados.html a partir dos JSON em outputs/cancelados/.

Uso (depois de rodar `py -m indicators cancelados ...`):
    py prototipo/gerar_prototipo.py
"""
import json
from pathlib import Path

PASTA = Path(__file__).resolve().parent
SAIDAS = PASTA.parent / "outputs" / "cancelados"


def ler(nome: str) -> dict:
    return json.loads((SAIDAS / f"{nome}.json").read_text(encoding="utf-8"))


def main() -> None:
    resumo = ler("kpi_resumo")
    dados = {
        "sla": resumo["meta"]["sla"],
        "resumo": resumo["dados"],
        "taxa": ler("taxa_mensal")["dados"],
        "faixas": ler("faixas_mensal")["dados"],
        "canal": [{k: v for k, v in c.items() if k != "mensal"} for c in ler("canal")["dados"]],
        "motivos": [{k: v for k, v in m.items() if k != "mensal"} for m in ler("motivos")["dados"]],
        "diario": ler("diario")["dados"],
    }
    js = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    modelo = (PASTA / "modelo.html").read_text(encoding="utf-8")
    destino = PASTA / "dashboard-cancelados.html"
    destino.write_text(modelo.replace("__DATA__", js), encoding="utf-8")
    print(f"Prévia gerada: {destino}")


if __name__ == "__main__":
    main()
