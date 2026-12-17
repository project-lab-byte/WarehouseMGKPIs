from datetime import datetime

import pandas as pd
import pytest

from indicators.kpis import recebimento as kpi

REGRAS = kpi.carregar_regras()


def _emb(**over):
    base = {"codigo_produto": "M1", "altura_mm": 500.0, "largura_mm": 400.0, "comprimento_mm": 600.0,
            "ativo": "S", "fator_conversao": 1.0}
    base.update(over)
    return base


def test_cubagem_regra_do_time():
    # 500 × 400 × 600 mm = 0,12 m³ por unidade
    cub = kpi.cubagem_por_material(pd.DataFrame([_emb()]), REGRAS)
    assert cub.loc[0, "m3_unit"] == pytest.approx(0.12)


def test_cubagem_ignora_placeholder_e_impossivel_e_prefere_ativa():
    emb = pd.DataFrame([
        _emb(codigo_produto="A", altura_mm=1.0, largura_mm=1.0, comprimento_mm=1.0),
        _emb(codigo_produto="B", altura_mm=9_999_999.0),
        _emb(codigo_produto="C", ativo="N", altura_mm=100.0),
        _emb(codigo_produto="C", ativo="S", altura_mm=200.0),
    ])
    cub = kpi.cubagem_por_material(emb, REGRAS).set_index("material")["m3_unit"]
    assert list(cub.index) == ["C"]
    assert cub["C"] == pytest.approx(200 * 400 * 600 / 1e9)


def _rec(**over):
    base = {"doc_material": "1", "item_doc_material": 1, "data_lancamento": pd.Timestamp("2026-12-14"),
            "material": "M1", "centro": "B158", "quantidade": 10.0, "fornecedor": "B217",
            "chave_acesso": "13" + "0" * 42}
    base.update(over)
    return base


def test_origem_e_custo_por_unidade_so_sobre_unidades_com_cubagem():
    rec = pd.DataFrame([_rec(), _rec(doc_material="2", material="SEM", fornecedor="62175", chave_acesso="35" + "0" * 42)])
    real = kpi.base_realizado(rec, pd.DataFrame([_emb()]), REGRAS)
    assert set(real["origem"]) == {"Manaus", kpi.ORIGEM_FORNECEDOR}
    total = kpi.agregar_realizado(real.assign(t=1), ["t"], REGRAS)[0]
    assert total["m3"] == pytest.approx(1.2)                        # 0,12 × 10
    assert total["custo"] == pytest.approx(1.2 * 14.68, abs=0.01)
    assert total["custo_por_unidade"] == pytest.approx(1.2 * 14.68 / 10, abs=0.01)
    assert total["cobertura_cubagem_pct"] == 50.0
    assert real["centro"].iloc[0] == "Midea Carrier Stores"


def test_aging_faixas():
    assert kpi.faixa_aging(pd.Series([0, 7, 8, 30, 31, 91]), [7, 30, 90]).tolist() == \
        ["0-7", "0-7", "8-30", "8-30", "31-90", ">90"]


def test_transito_usa_so_a_ultima_foto():
    linhas = []
    for dia, nfs in [(datetime(2026, 12, 1), 3), (datetime(2026, 12, 2), 1)]:
        for i in range(nfs):
            linhas.append({"chave_acesso": f"43{i:042d}", "centro_receptor": "B123", "aging": 95,
                           "valor_total_nf": 100.0, "_dia_extracao": pd.Timestamp(dia)})
    t = kpi.transito(pd.DataFrame(linhas), REGRAS)
    assert t["nfs"] == 1 and t["acima_90"] == 1 and t["data_foto"] == "2026-12-02"
    assert t["por_origem"][0]["origem"] == "Canoas"


def test_importacao_estagios_atrasados_e_plano_congelado():
    foto = pd.Timestamp("2026-12-14")
    vazio = {c: pd.NaT for c in ["conf_embarque", "conf_chegada", "conf_registro_di", "liberacao_final", "retirada_porto"]}
    z = pd.DataFrame([
        {**vazio, "po": "1", "centro": "B159", "quantidade": 5.0, "modal": "MA",
         "prev_entrega_fabrica": pd.Timestamp("2026-12-10"), "_dia_extracao": foto},          # atrasado
        {**vazio, "conf_chegada": foto, "po": "2", "centro": "B124", "quantidade": 7.0, "modal": "MA",
         "prev_entrega_fabrica": pd.Timestamp("2026-12-30"), "_dia_extracao": foto},          # futuro
    ])
    imp = kpi.importacao(z, REGRAS)
    assert imp["atrasados"] == {"itens": 1, "unidades": 5.0}
    assert {e["estagio"]: e["itens"] for e in imp["estagios"]}["At port"] == 1
    assert imp["previsao_semanal"][0]["por_centro"] == {"e-Commerce": 7.0}
    pvr = kpi.planejado_vs_realizado(pd.DataFrame(), z)
    assert pvr["semanas_com_plano"] == 1  # só a semana que começa depois da foto tem plano congelado
