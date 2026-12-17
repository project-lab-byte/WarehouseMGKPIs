from datetime import datetime

import pytest
from fabricas_fontes import FONTES, linha, salvar_csv, salvar_xlsx

from indicators.sources.fontes import ConfigFonteError, _fonte_do_yaml, carregar_fontes, normalizar_nome
from indicators.sources.leitor import ArquivoIlegivelError, FonteNaoReconhecidaError, ler_arquivo, listar_arquivos

TODAS = list(FONTES.values())


def test_yamls_do_projeto_sao_validos():
    ids = {f.id for f in carregar_fontes()}
    assert {"sap_zmm336", "sap_zmm213", "sap_zmm067", "wms_embalagem"} <= ids


def test_yaml_com_chave_nao_obrigatoria_e_recusado():
    with pytest.raises(ConfigFonteError, match="chave"):
        _fonte_do_yaml({"id": "x", "historico": "acumulado", "chave": ["a"],
                        "colunas": {"a": {"nomes": ["A"]}, "b": {"nomes": ["B"], "obrigatoria": True}}}, "x.yaml")


def test_normalizar_nome():
    assert normalizar_nome("Nº NFe") == normalizar_nome("no nfe")
    assert normalizar_nome("Data de lançamento") == "data de lancamento"


@pytest.mark.parametrize("fonte_id", ["sap_zmm336", "sap_zmm213", "sap_zmm067"])
def test_reconhece_cada_fonte_sap(tmp_path, fonte_id):
    f = FONTES[fonte_id]
    arq = salvar_xlsx(tmp_path / "qualquer_nome.xlsx", f, [linha(f, i) for i in range(3)])
    lt = ler_arquivo(arq, TODAS)
    assert lt.fonte.id == fonte_id and len(lt.df) == 3


def test_cabecalho_depois_de_linhas_de_titulo_e_data_de_extracao_do_relatorio(tmp_path):
    f = FONTES["sap_zmm067"]
    antes = [["Springer Carrier - Relatório de Follow up"], ["Usuário:", "TESTE"], ["Data/Hora:", "14.12.2026  22:57:42"]]
    arq = salvar_xlsx(tmp_path / "zmm067.xlsx", f, [linha(f, 1, quantidade="160.000")], antes=antes)
    lt = ler_arquivo(arq, TODAS)
    assert lt.linha_cabecalho == 4
    assert lt.extraido_em == datetime(2026, 12, 14, 22, 57, 42)
    assert lt.origem_extracao == "cabeçalho do relatório"
    assert lt.df.loc[0, "quantidade"] == 160.0


def test_data_de_extracao_pelo_nome_do_arquivo(tmp_path):
    f = FONTES["sap_zmm213"]
    arq = salvar_xlsx(tmp_path / "ZMM213 Manaus 2026-12-15.xlsx", f, [linha(f, 1)])
    lt = ler_arquivo(arq, TODAS)
    assert lt.extraido_em == datetime(2026, 12, 15) and lt.origem_extracao == "nome do arquivo"


def test_coluna_obrigatoria_faltando_explica_o_que_falta(tmp_path):
    f = FONTES["sap_zmm336"]
    arq = salvar_xlsx(tmp_path / "zmm336.xlsx", f, [linha(f, 1)], remover=("quantidade",))
    with pytest.raises(FonteNaoReconhecidaError, match="quantidade") as e:
        ler_arquivo(arq, TODAS)
    assert e.value.melhor.id == "sap_zmm336"


def test_arquivo_desconhecido(tmp_path):
    arq = tmp_path / "outra.csv"
    arq.write_text("a,b,c\n1,2,3\n", encoding="utf-8")
    with pytest.raises(FonteNaoReconhecidaError, match="nenhuma fonte"):
        ler_arquivo(arq, TODAS)


def test_formato_nao_suportado(tmp_path):
    arq = tmp_path / "x.pdf"
    arq.write_bytes(b"%PDF")
    with pytest.raises(ArquivoIlegivelError):
        ler_arquivo(arq, TODAS)


def test_descarta_vazias_sem_chave_e_duplicadas(tmp_path):
    f = FONTES["sap_zmm336"]
    linhas = [linha(f, 1), linha(f, 2), linha(f, 2, quantidade=99),  # duplicada: fica a última
              {c.nome: None for c in f.colunas},                       # vazia
              linha(f, 3, doc_material=None, quantidade=500)]           # total do ALV (sem chave)
    lt = ler_arquivo(salvar_xlsx(tmp_path / "z.xlsx", f, linhas), TODAS)
    assert len(lt.df) == 2
    assert lt.descartes == {"linhas_vazias": 1, "sem_chave": 1, "duplicadas": 1}
    assert lt.df.set_index("doc_material").loc["DOC_MATERIAL000002", "quantidade"] == 99


def test_valor_invalido_e_contado_e_fica_vazio(tmp_path):
    f = FONTES["sap_zmm336"]
    lt = ler_arquivo(salvar_xlsx(tmp_path / "z.xlsx", f, [linha(f, 1, quantidade="abc")]), TODAS)
    assert lt.invalidos["quantidade"][0] == 1
    assert lt.df["quantidade"].isna().all()


def test_csv_com_aspas_de_polegada_e_campo_entre_aspas(tmp_path):
    f = FONTES["wms_embalagem"]
    arq = salvar_csv(tmp_path / "emb.csv", f, [linha(f, 1, produto="CHA 24X10X1,6G", altura_mm=170)])
    # linha escrita à mão como o WMS exporta: aspas de polegada no meio do campo, sem escapar
    cab = arq.read_text(encoding="utf-8").splitlines()[0]
    valores = {c.nome: "1" for c in f.colunas}
    valores.update(codigo_produto="07401101", barra="07401101", produto='CONEXAO MACHO 1/4" NPT', ativo="S")
    with open(arq, "a", encoding="utf-8", newline="") as fh:
        fh.write(",".join(valores[c.nome] for c in f.colunas) + "\n")
    lt = ler_arquivo(arq, TODAS)
    assert cab.startswith("Código do Produto")
    assert len(lt.df) == 2 and "linhas_mal_formadas" not in lt.descartes
    produtos = set(lt.df["produto"])
    assert {"CHA 24X10X1,6G", 'CONEXAO MACHO 1/4" NPT'} == produtos
    assert set(lt.df["codigo_produto"]) == {"CODIGO_PRODUTO000001", "7401101"}


def test_csv_ponto_e_virgula_e_cp1252(tmp_path):
    f = FONTES["wms_embalagem"]
    arq = tmp_path / "emb.csv"
    salvar_csv(arq, f, [linha(f, 1, produto="AÇÃO")], sep=";")
    arq.write_bytes(arq.read_text(encoding="utf-8").encode("cp1252"))
    lt = ler_arquivo(arq, TODAS)
    assert lt.df.loc[0, "produto"] == "AÇÃO"


def test_listar_arquivos_ignora_temporarios_e_outros_formatos(tmp_path):
    (tmp_path / "sub").mkdir()
    for nome in ["a.xlsx", "sub/b.csv", "~$a.xlsx", ".gitkeep", "c.pdf"]:
        (tmp_path / nome).write_text("x")
    assert sorted(p.name for p in listar_arquivos([tmp_path])) == ["a.xlsx", "b.csv"]
