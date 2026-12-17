import json
from datetime import datetime

import pandas as pd
from fabricas_fontes import FONTES, linha, salvar_xlsx

from indicators.cli import main
from indicators.historico import atualizar_historico, carregar_historico


def _df(fonte, linhas, extraido_em):
    df = pd.DataFrame(linhas)[[c.nome for c in fonte.colunas]]
    df["_arquivo"] = "x.xlsx"
    df["_extraido_em"] = pd.Timestamp(extraido_em)
    return df


def test_acumulado_fica_com_a_versao_mais_recente(tmp_path):
    f = FONTES["sap_zmm336"]
    r1 = atualizar_historico(f, [_df(f, [linha(f, 1, quantidade=10.0), linha(f, 2)], datetime(2026, 12, 1))], tmp_path)
    r2 = atualizar_historico(f, [_df(f, [linha(f, 1, quantidade=12.0), linha(f, 3)], datetime(2026, 12, 2))], tmp_path)
    h = carregar_historico(f, tmp_path)
    assert (r1.novas, r2.novas, r2.linhas_depois) == (2, 1, 3)
    assert h.set_index("doc_material").loc["DOC_MATERIAL000001", "quantidade"] == 12.0


def test_extracao_antiga_nao_sobrescreve_a_nova(tmp_path):
    f = FONTES["sap_zmm336"]
    atualizar_historico(f, [_df(f, [linha(f, 1, quantidade=12.0)], datetime(2026, 12, 2))], tmp_path)
    atualizar_historico(f, [_df(f, [linha(f, 1, quantidade=10.0)], datetime(2026, 12, 1))], tmp_path)
    assert carregar_historico(f, tmp_path)["quantidade"].tolist() == [12.0]


def test_snapshot_guarda_uma_foto_por_dia(tmp_path):
    f = FONTES["sap_zmm213"]
    atualizar_historico(f, [_df(f, [linha(f, 1), linha(f, 2)], datetime(2026, 12, 1, 8))], tmp_path)
    atualizar_historico(f, [_df(f, [linha(f, 1), linha(f, 2)], datetime(2026, 12, 1, 17))], tmp_path)  # mesmo dia
    r = atualizar_historico(f, [_df(f, [linha(f, 2)], datetime(2026, 12, 2))], tmp_path)  # NF 1 foi recebida
    h = carregar_historico(f, tmp_path)
    assert r.linhas_depois == 3 and r.extracoes == 2
    assert h.groupby("_dia_extracao")["chave_acesso"].count().tolist() == [2, 1]


def test_reprocessar_o_mesmo_arquivo_nao_duplica(tmp_path):
    f = FONTES["sap_zmm067"]
    raw = tmp_path / "raw"
    raw.mkdir()
    salvar_xlsx(raw / "zmm067 2026-12-14.xlsx", f, [linha(f, i) for i in range(1, 4)])
    args = [str(raw), "--saida", str(tmp_path / "out"), "--historico", str(tmp_path / "hist")]
    assert main(["recebimento", *args]) == 0
    assert main(["recebimento", *args]) == 0
    assert len(carregar_historico(f, tmp_path / "hist")) == 3


def test_comando_gera_relatorio_e_json_e_lista_erros(tmp_path, capsys):
    raw = tmp_path / "raw"
    raw.mkdir()
    f = FONTES["sap_zmm336"]
    salvar_xlsx(raw / "zmm336.xlsx", f, [linha(f, 1), linha(f, 2)])
    (raw / "desconhecido.csv").write_text("a,b,c\n1,2,3\n", encoding="utf-8")
    out = tmp_path / "out"
    assert main(["recebimento", str(raw), "--saida", str(out), "--historico", str(tmp_path / "hist")]) == 0
    md = (out / "relatorio_qualidade_fontes.md").read_text(encoding="utf-8")
    js = json.loads((out / "fontes.json").read_text(encoding="utf-8"))
    assert "zmm336.xlsx" in md and "desconhecido.csv" in md
    assert js["fontes"]["sap_zmm336"]["linhas_ultima_extracao"] == 2
    assert js["fontes"]["sap_zmm213"]["ultima_extracao"] is None
    assert len(js["erros"]) == 1
    assert "ERRO" in capsys.readouterr().err


def test_comando_sem_nenhuma_base_reconhecida(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    assert main(["recebimento", str(raw), "--saida", str(tmp_path / "o"), "--historico", str(tmp_path / "h")]) == 2


def test_perfil(tmp_path, capsys):
    f = FONTES["sap_zmm213"]
    arq = salvar_xlsx(tmp_path / "z.xlsx", f, [linha(f, i) for i in range(5)], antes=[["Título"]])
    assert main(["perfil", str(arq)]) == 0
    saida = capsys.readouterr().out
    assert "cabeçalho na linha 2" in saida and "Chave de Acesso" in saida
