"""Relatório de qualidade em Markdown: o que foi lido, o que foi filtrado e por quê, e o que chama atenção."""
from __future__ import annotations

from indicators.kpis.cancelados import BasePedidos
from indicators.sources.wms_controle_nf import LeituraWMS

DESCRICAO_EXCLUSOES = {
    "outro_depositante": "Depositante diferente de SPRINGER CARRIER LTDA",
    "entrada": "Notas de entrada (Tipo = ENTRADA)",
    "sem_canal": "Saídas sem Classificação Tipo Pedido (não são pedidos de venda)",
    "cadastro_invalido": "Data de Cadastro vazia ou ilegível",
    "antes_inicio": "Cadastro antes de 01/03/2026 (início do KPI)",
    "teste": "Cancelamentos com motivo 'teste'",
    "cancelado_data_invalida": "Cancelados sem Data de Cancelamento válida (contam na taxa, fora das faixas D0…D5+)",
}


def relatorio_qualidade(leitura: LeituraWMS, b: BasePedidos, resumo: dict, diario: list[dict]) -> str:
    linhas = [
        "# Relatório de qualidade — Indicador de Cancelados",
        "",
        f"- Arquivo de origem: `{leitura.arquivo}`",
        f"- Data de referência (última data na extração): {resumo['data_ref']}",
        "",
        "## Leitura",
        "",
        "| Item | Quantidade |",
        "|---|---|",
        f"| Linhas lidas | {leitura.linhas_lidas} |",
        f"| duplicadas_removidas | {leitura.duplicadas_removidas} |",
        "",
        "## Filtros aplicados (na ordem)",
        "",
        "| Regra | Removidas | O que é |",
        "|---|---|---|",
    ]
    for chave, n in b.exclusoes.items():
        linhas.append(f"| {chave} | {n} | {DESCRICAO_EXCLUSOES.get(chave, '')} |")
    linhas += [
        "",
        "## Resultado",
        "",
        f"- Pedidos considerados: {resumo['pedidos']}",
        f"- Cancelados: {resumo['cancelados']} ({resumo['taxa']}%)",
        f"- Mediana de dias até o cancelamento: {resumo['mediana_dias']} · P90: {resumo['p90_dias']}",
        "",
        "## Eventos (dias com cancelamentos muito acima do normal)",
        "",
    ]
    eventos = [d for d in diario if d["evento"]]
    linhas += [f"- {d['dia']}: {d['qtd']} cancelamentos" for d in eventos] or ["- Nenhum"]
    longos = b.pedidos[b.pedidos["dias"].fillna(-1) > 30]
    linhas += ["", "## Cancelamentos com mais de 30 dias (verificar)", "",
               f"- {len(longos)} pedido(s)" if len(longos) else "- Nenhum", ""]
    return "\n".join(linhas)
