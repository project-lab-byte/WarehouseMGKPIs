import math

import pytest

from indicators.kpis.cancelados import (
    diario,
    faixas_por_periodo,
    montar_base,
    por_canal,
    por_motivo,
    resumo,
    taxa_mensal,
)
from indicators.kpis.motivos import carregar_regras
from indicators.sources.wms_controle_nf import ler_controle_nf

REGRAS = carregar_regras()


def _canc(cad, can, motivo="comercial", **extra):
    return {"Status": "CANCELADO", "Data de Cadastro": cad, "Data de Cancelamento": can,
            "Motivo de Cancelamento": motivo, **extra}


@pytest.fixture
def base(linha_wms, csv_wms):
    linhas = [linha_wms(**{"Data de Cadastro": "05/03/2026 10:00:00"}) for _ in range(97)]
    linhas += [
        linha_wms(**_canc("05/03/2026 10:00:00", "05/03/2026 12:00:00")),  # D0
        linha_wms(**_canc("05/03/2026 10:00:00", "06/03/2026 12:00:00", motivo="cancelamento midea")),  # D1
        linha_wms(**_canc("05/03/2026 10:00:00", "12/03/2026 12:00:00",
                          **{"Classificação Tipo Pedido": "B158_B114 - LOJAS PA RAC"})),  # D7
    ]
    linhas += [linha_wms(**{"Data de Cadastro": "10/04/2026 10:00:00"}) for _ in range(47)]
    linhas += [linha_wms(**{"Data de Cadastro": "20/04/2026 09:00:00"})]
    linhas += [linha_wms(**_canc("10/04/2026 10:00:00", "12/04/2026 10:00:00")) for _ in range(2)]  # D2, D2
    return montar_base(ler_controle_nf(csv_wms(linhas)), REGRAS)


def test_taxa_mensal(base):
    mar, abr = taxa_mensal(base)
    assert mar == {"mes": "2026-03", "pedidos": 100, "cancelados": 3, "taxa": 3.0, "acima_sla": True,
                   "provisorio": False}
    assert abr["pedidos"] == 50 and abr["cancelados"] == 2 and abr["taxa"] == 4.0
    assert abr["provisorio"] is True


def test_taxa_mes_sem_pedidos(linha_wms, csv_wms):
    vazia = montar_base(ler_controle_nf(csv_wms([linha_wms(Depositante="OUTRO")])), REGRAS)
    assert taxa_mensal(vazia) == []
    r = resumo(vazia)
    assert r["taxa"] == 0.0
    assert not any(isinstance(v, float) and math.isnan(v) for v in r.values())


def test_faixas_mes(base):
    mar, abr = faixas_por_periodo(base, "mes")
    assert mar["periodo"] == "2026-03" and mar["total"] == 3
    assert (mar["D0"], mar["D1"], mar["D2"], mar["D5+"]) == (1, 1, 0, 1)
    assert mar["pct"]["D0"] == 33.33
    assert abr["D2"] == 2


def test_faixas_semana_e_dia(base):
    for periodo in ("semana", "dia"):
        linhas = faixas_por_periodo(base, periodo)
        assert sum(r["total"] for r in linhas) == 5
    assert faixas_por_periodo(base, "semana")[0]["periodo"] == "2026-W10"
    assert faixas_por_periodo(base, "dia")[0]["periodo"] == "2026-03-05"


def test_resumo(base):
    r = resumo(base)
    assert (r["pedidos"], r["cancelados"], r["taxa"]) == (150, 5, 3.33)
    assert r["ate_d1_pct"] == 40.0
    assert r["mediana_dias"] == 2.0
    assert (r["meses_fora_sla"], r["meses_fechados"]) == (1, 1)
    assert r["data_ref"] == "2026-04-20"


def test_diario_evento(linha_wms, csv_wms):
    linhas = []
    for d in range(1, 31):
        if d == 15:
            continue
        for _ in range(2):
            linhas.append(linha_wms(**_canc(f"{d:02d}/04/2026 08:00:00", f"{d:02d}/04/2026 09:00:00")))
    linhas += [linha_wms(**_canc("15/04/2026 08:00:00", "15/04/2026 09:00:00")) for _ in range(100)]
    linhas += [linha_wms(**_canc("01/05/2026 08:00:00", "03/05/2026 09:00:00"))]
    dias = diario(montar_base(ler_controle_nf(csv_wms(linhas)), REGRAS))
    eventos = [r["dia"] for r in dias if r["evento"]]
    assert eventos == ["2026-04-15"]
    assert {"dia": "2026-05-02", "qtd": 0, "evento": False} in dias
    assert dias[0]["dia"] == "2026-04-01" and dias[-1]["dia"] == "2026-05-03"


def test_canal_e_motivo_somam_total(base):
    canais = por_canal(base)
    assert sum(c["cancelados"] for c in canais) == 5
    assert canais[0]["canal"] == "MIDEA"
    lojas = next(c for c in canais if c["canal"] == "LOJAS PA RAC")
    assert lojas == {"canal": "LOJAS PA RAC", "pedidos": 1, "cancelados": 1, "taxa": 100.0,
                     "mensal": [{"mes": "2026-03", "pedidos": 1, "cancelados": 1, "taxa": 100.0}]}
    motivos = por_motivo(base)
    assert sum(m["qtd"] for m in motivos) == 5
    assert motivos[0] == {"motivo": "Solicitação Comercial", "qtd": 4, "pct": 80.0,
                          "mensal": [{"mes": "2026-03", "qtd": 2}, {"mes": "2026-04", "qtd": 2}]}


def test_diario_evento_so_picos_fortes(linha_wms, csv_wms):
    """Dias com 5 ou 10 cancelamentos são o normal; 40 é alto mas não é evento; 100 é evento (mediana + 15×MAD)."""
    linhas = []
    for d in range(1, 31):
        n = {15: 40, 20: 100}.get(d, 5 if d % 2 else 10)
        linhas += [linha_wms(**_canc(f"{d:02d}/04/2026 08:00:00", f"{d:02d}/04/2026 09:00:00")) for _ in range(n)]
    dias = diario(montar_base(ler_controle_nf(csv_wms(linhas)), REGRAS))
    assert [r["dia"] for r in dias if r["evento"]] == ["2026-04-20"]
