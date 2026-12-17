import pytest

from indicators.kpis.motivos import carregar_regras, categorizar_motivo

REGRAS = carregar_regras()


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("comercial", "Solicitação Comercial"),
        ("foi solicitado pelo time do Comercial", "Solicitação Comercial"),
        ("comrcial", "Solicitação Comercial"),
        ("solicitação time e-com", "Solicitação Comercial"),
        ("CANCELAMENTO MIDEA", "Solicitação Midea"),
        ("a pedido mdiea", "Solicitação Midea"),
        ("falta de estoqeu buiatte", "Falta/avaria Buiatte"),
        ("avaria por parte buiatte", "Falta/avaria Buiatte"),
        ("ERRO DE IMPORTAÇÃO", "Erro de importação/integração"),
        ("erro de faturamento midea", "Erro de faturamento"),
        ("erro comercial midea", "Erro comercial/outros"),
        ("Cancelamento cliente", "Cliente/Marketplace"),
        ("teste", "Teste"),
        ("as", "Não informado"),
        ("", "Não informado"),
        ("pedido cancelado", "Não informado"),
        ("8006918985", "Não informado"),
        ("troca de lista", "Outros"),
    ],
)
def test_categorias(texto, esperado):
    assert categorizar_motivo(texto, REGRAS) == esperado


def test_regras_de_arquivo_proprio(tmp_path):
    arq = tmp_path / "r.yaml"
    arq.write_text("- categoria: Lista\n  padroes: ['lista']\n", encoding="utf-8")
    regras = carregar_regras(arq)
    assert categorizar_motivo("troca de lista", regras) == "Lista"
