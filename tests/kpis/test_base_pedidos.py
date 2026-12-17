import pandas as pd

from indicators.kpis.cancelados import montar_base
from indicators.kpis.motivos import carregar_regras
from indicators.sources.wms_controle_nf import ler_controle_nf

REGRAS = carregar_regras()


def _base(linha_wms, csv_wms, *overs):
    leitura = ler_controle_nf(csv_wms([linha_wms(**o) for o in overs]))
    return montar_base(leitura, REGRAS)


def _canc(cad, can, motivo="comercial", **extra):
    return {"Status": "CANCELADO", "Data de Cadastro": cad, "Data de Cancelamento": can,
            "Motivo de Cancelamento": motivo, **extra}


def test_filtra_depositante(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms, {}, {"Depositante": "(AG)MIDEA INDUSTRIA E COMERCIO"})
    assert len(b.pedidos) == 1
    assert b.exclusoes["outro_depositante"] == 1


def test_filtra_entrada_e_sem_canal(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms, {}, {"Tipo": "ENTRADA"}, {"Classificação Tipo Pedido": ""})
    assert len(b.pedidos) == 1
    assert b.exclusoes["entrada"] == 1
    assert b.exclusoes["sem_canal"] == 1


def test_cancelado_por_status_nao_serie(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms,
              {"idNotaFiscal": "1", **_canc("13/03/2026 08:00:00", "14/03/2026 08:00:00"), "Série": "03"},
              {"idNotaFiscal": "2", "Série": "X-1"})
    p = b.pedidos.set_index("id")
    assert bool(p.loc["1", "cancelado"]) is True
    assert bool(p.loc["2", "cancelado"]) is False


def test_dias_corridos(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms,
              {"idNotaFiscal": "1", **_canc("13/03/2026 23:50:00", "14/03/2026 00:10:00")},
              {"idNotaFiscal": "2", **_canc("13/03/2026 08:00:00", "22/03/2026 08:00:00")},
              {"idNotaFiscal": "3", **_canc("13/03/2026 08:00:00", "13/03/2026 18:00:00")})
    p = b.pedidos.set_index("id")
    assert (p.loc["1", "dias"], p.loc["1", "faixa"]) == (1, "D1")
    assert (p.loc["2", "dias"], p.loc["2", "faixa"]) == (9, "D5+")
    assert (p.loc["3", "dias"], p.loc["3", "faixa"]) == (0, "D0")
    assert p.loc["1", "mes"] == "2026-03"
    assert p.loc["1", "semana"] == "2026-W11"
    assert p.loc["1", "motivo_cat"] == "Solicitação Comercial"


def test_teste_excluido(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms, {}, _canc("13/03/2026 08:00:00", "14/03/2026 08:00:00", motivo="teste"))
    assert len(b.pedidos) == 1
    assert b.exclusoes["teste"] == 1


def test_antes_inicio(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms, {}, {"Data de Cadastro": "10/02/2026 10:00:00"})
    assert len(b.pedidos) == 1
    assert b.exclusoes["antes_inicio"] == 1


def test_cancelado_data_invalida_vai_para_qualidade(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms,
              {"idNotaFiscal": "1", **_canc("13/03/2026 08:00:00", "")},
              {"idNotaFiscal": "2", **_canc("13/03/2026 08:00:00", "12/03/2026 08:00:00")})
    p = b.pedidos.set_index("id")
    assert p["cancelado"].all()
    assert p["dias"].isna().all()
    assert p["faixa"].isna().all()
    assert b.exclusoes["cancelado_data_invalida"] == 2


def test_canal_sem_hifen(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms,
              {"idNotaFiscal": "1", "Classificação Tipo Pedido": "MIDB"},
              {"idNotaFiscal": "2"})
    p = b.pedidos.set_index("id")
    assert p.loc["1", "canal"] == "MIDB"
    assert (p.loc["2", "canal"], p.loc["2", "canal_codigo"]) == ("MIDEA", "B124_B110")


def test_data_ref(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms, {}, _canc("13/03/2026 08:00:00", "20/04/2026 15:00:00"))
    assert b.data_ref == pd.Timestamp("2026-04-20")
    b2 = _base(linha_wms, csv_wms, {"Data de Cadastro": "05/04/2026 10:00:00"})
    assert b2.data_ref == pd.Timestamp("2026-04-05")


def test_data_ref_ignora_data_futura_de_outro_depositante(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms,
              _canc("13/03/2026 08:00:00", "20/04/2026 15:00:00"),
              {"Depositante": "OUTRO", **_canc("13/03/2026 08:00:00", "20/04/2062 15:00:00")})
    assert b.data_ref == pd.Timestamp("2026-04-20")


def test_data_ref_nunca_no_futuro(linha_wms, csv_wms):
    b = _base(linha_wms, csv_wms, _canc("13/03/2026 08:00:00", "20/04/2062 15:00:00"))
    assert b.data_ref <= pd.Timestamp.today().normalize()
