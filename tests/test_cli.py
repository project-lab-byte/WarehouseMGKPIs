import json
import subprocess
import sys

import pytest
from tests_helpers import ARQUIVOS

from indicators.export.json_dashboard import gerar_cancelados

NOME_FICTICIO = "FULANO DE TAL FICTICIO"


@pytest.fixture
def csv_exemplo(linha_wms, csv_wms):
    c = {"Status": "CANCELADO", "Data de Cadastro": "05/03/2026 10:00:00",
         "Data de Cancelamento": "06/03/2026 10:00:00", "Motivo de Cancelamento": "comercial"}
    return csv_wms([
        linha_wms(), linha_wms(), linha_wms(**c),
        linha_wms(**{**c, "Motivo de Cancelamento": "teste"}),
        linha_wms(**{**c, "Depositante": "(AG)MIDEA INDUSTRIA E COMERCIO"}),
        linha_wms(**{**c, "Data de Cadastro": "05/02/2026 10:00:00"}),
    ])


def test_gera_todos_os_arquivos(csv_exemplo, tmp_path):
    gerados = gerar_cancelados(csv_exemplo, tmp_path / "out")
    assert sorted(p.name for p in gerados.values()) == sorted(ARQUIVOS)
    assert all((tmp_path / "out" / a).exists() for a in ARQUIVOS)
    meta = json.loads((tmp_path / "out" / "taxa_mensal.json").read_text(encoding="utf-8"))["meta"]
    assert meta["arquivo_origem"] == csv_exemplo.name
    assert meta["versao_regras"] == "1.0" and meta["sla"] == 2.0
    assert meta["data_ref"] == "2026-03-13"  # maior data (cadastro padrão da fixture)


def test_json_sem_dados_pessoais(csv_exemplo, tmp_path):
    gerar_cancelados(csv_exemplo, tmp_path / "out")
    for arq in (tmp_path / "out").glob("*.json"):
        texto = arq.read_text(encoding="utf-8")
        for proibido in ("Destinatário", "CNPJ", "Nota Fiscal", NOME_FICTICIO):
            assert proibido not in texto, f"{proibido} em {arq.name}"


def test_total_reconcilia(csv_exemplo, tmp_path):
    gerar_cancelados(csv_exemplo, tmp_path / "out")
    resumo = json.loads((tmp_path / "out" / "kpi_resumo.json").read_text(encoding="utf-8"))["dados"]
    # 1 cancelado válido (os outros: teste, outro depositante, antes do início)
    assert resumo["cancelados"] == 1
    assert resumo["pedidos"] == 3


def test_relatorio_qualidade_lista_exclusoes(csv_exemplo, tmp_path):
    gerar_cancelados(csv_exemplo, tmp_path / "out")
    md = (tmp_path / "out" / "relatorio_qualidade.md").read_text(encoding="utf-8")
    for trecho in ("outro_depositante | 1", "teste | 1", "antes_inicio | 1", "duplicadas_removidas | 0",
                   "Linhas lidas | 6"):
        assert trecho in md


def test_cli(csv_exemplo, tmp_path):
    r = subprocess.run(check=False, args=[sys.executable, "-m", "indicators", "cancelados", str(csv_exemplo), "--saida",
                        str(tmp_path / "cli")], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert "cancelados" in r.stdout.lower()
    assert (tmp_path / "cli" / "kpi_resumo.json").exists()


def test_cli_arquivo_inexistente(tmp_path):
    r = subprocess.run(check=False, args=[sys.executable, "-m", "indicators", "cancelados", str(tmp_path / "nao.csv")],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode != 0
    assert "não encontrado" in r.stderr.lower()


def test_base_vazia_falha_sem_gravar(linha_wms, csv_wms, tmp_path):
    from indicators.export.json_dashboard import BaseInvalidaError
    so_cabecalho = csv_wms([])
    with pytest.raises(BaseInvalidaError):
        gerar_cancelados(so_cabecalho, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_datas_ilegiveis_falha_sem_gravar(linha_wms, csv_wms, tmp_path):
    from indicators.export.json_dashboard import BaseInvalidaError
    linhas = [linha_wms(**{"Data de Cadastro": "2026-03-13T08:10"}) for _ in range(10)]
    with pytest.raises(BaseInvalidaError, match="Data de Cadastro"):
        gerar_cancelados(csv_wms(linhas), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_cli_base_invalida_codigo_3(csv_wms, tmp_path):
    r = subprocess.run(check=False, args=[sys.executable, "-m", "indicators", "cancelados", str(csv_wms([])),
                                          "--saida", str(tmp_path / "x")], capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 3
    assert "nenhum pedido" in r.stderr.lower()


def test_saida_padrao_ancorada_no_projeto():
    from pathlib import Path

    from indicators.export.json_dashboard import SAIDA_PADRAO
    from indicators.kpis.motivos import REGRAS_PADRAO
    raiz = Path(__file__).resolve().parents[1]
    assert SAIDA_PADRAO == raiz / "outputs" / "cancelados"
    assert REGRAS_PADRAO == raiz / "config" / "motivos_cancelamento.yaml"
