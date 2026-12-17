import pandas as pd
import pytest

from indicators.sources.wms_controle_nf import ColunasFaltandoError, ler_controle_nf


def test_le_csv_padrao(linha_wms, csv_wms):
    caminho = csv_wms([linha_wms(), linha_wms()])
    leitura = ler_controle_nf(caminho)
    assert leitura.linhas_lidas == 2
    assert leitura.arquivo == caminho.name
    assert leitura.df["cadastro_dt"].iloc[0] == pd.Timestamp("2026-03-13 08:10:57")
    assert leitura.df["cancelamento_dt"].isna().all()


def test_le_csv_ponto_e_virgula_cp1252(linha_wms, csv_wms):
    linhas = [linha_wms(idNotaFiscal="1"), linha_wms(idNotaFiscal="2", Status="CANCELADO")]
    a = ler_controle_nf(csv_wms(linhas, nome="a.csv")).df
    b = ler_controle_nf(csv_wms(linhas, sep=";", encoding="cp1252", nome="b.csv")).df
    pd.testing.assert_frame_equal(a, b)
    assert b["Cadastrado pelo Usuário"].iloc[0] == "INTEGRAÇÃO"


def test_coluna_faltando(linha_wms, csv_wms, tmp_path):
    caminho = csv_wms([linha_wms()])
    df = pd.read_csv(caminho, dtype=str, encoding="utf-8-sig").drop(columns=["Data de Cancelamento"])
    sem = tmp_path / "sem.csv"
    df.to_csv(sem, index=False, encoding="utf-8-sig")
    with pytest.raises(ColunasFaltandoError) as exc:
        ler_controle_nf(sem)
    assert "Data de Cancelamento" in str(exc.value)


def test_data_invalida_vira_nat(linha_wms, csv_wms):
    leitura = ler_controle_nf(csv_wms([linha_wms(**{"Data de Cadastro": "31/02/2026 10:00:00"})]))
    assert pd.isna(leitura.df["cadastro_dt"].iloc[0])


def test_dedup_idnotafiscal(linha_wms, csv_wms):
    linhas = [linha_wms(idNotaFiscal="77"), linha_wms(idNotaFiscal="77", Status="CANCELADO")]
    leitura = ler_controle_nf(csv_wms(linhas))
    assert len(leitura.df) == 1
    assert leitura.df["Status"].iloc[0] == "CANCELADO"
    assert leitura.duplicadas_removidas == 1
    assert leitura.linhas_lidas == 2


def test_le_data_sem_segundos(linha_wms, csv_wms):
    """Excel pt-BR regrava as datas sem os segundos: 'dd/mm/aaaa hh:mm'."""
    leitura = ler_controle_nf(csv_wms([linha_wms(**{"Data de Cadastro": "13/03/2026 08:10",
                                                    "Data de Cancelamento": "14/03/2026 09:00"})]))
    assert leitura.df["cadastro_dt"].iloc[0] == pd.Timestamp("2026-03-13 08:10:00")
    assert leitura.df["cancelamento_dt"].iloc[0] == pd.Timestamp("2026-03-14 09:00:00")
