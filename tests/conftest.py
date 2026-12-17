"""Fixtures com dados sintéticos no formato da exportação Controle de Nota Fiscal (Sênior WMS).

Nunca usar dados reais nos testes: a exportação real contém nomes de clientes.
"""
import csv
from pathlib import Path

import pytest

COLUNAS_WMS = [
    "idNotaFiscal", "idPrenf", "Tipo", "Nota Fiscal", "Série", "Chave Acesso NF-e", "Pedido de Venda",
    "Data Esperada para Embarque", "Classificação Tipo Pedido", "Código da Classificação",
    "CNPJ do Depositante", "Depositante", "CNPJ do Emitente", "Emitente", "CNPJ do Destinatário",
    "Destinatário", "CNPJ da Entrega", "Entrega", "Estado", "Data de Emissão", "Status",
    "Cancelado Pelo ERP", "Ordem de Recebimento", "Onda", "Valor dos Produtos", "Valor Total",
    "Digitada", "Movimenta Estoque", "Estoque Verificado", "Pick to Light", "Data de Cadastro",
    "Cadastrado pelo Usuário", "Transportadora", "Imprime Etiqueta Transportador",
    "Data de Processamento", "Peso Bruto (Kg)", "Peso Líquido (Kg)", "Operação", "CFOP", "Reentrega",
    "Usuário Cancelamento", "Motivo de Cancelamento", "Data de Cancelamento", "Observação",
    "idDepositante", "idRemetente", "idDestinatário", "idTransportadora", "idEntidadeEntrega",
    "Ordem de Transferência", "Forma de Pagamento", "Presença do Comprador", "Tipo Entrada",
    "Código Rastreio", "Exp. ASN após Cancelamento", "Data Planejamento", "Agendamento",
    "Validação de Estoque enviada", "Cod. Tracking Pedidos", "Tipo Finalidade da NF-e",
]

NOME_CLIENTE_FICTICIO = "FULANO DE TAL FICTICIO"

_contador = {"id": 1000}


def _linha_padrao() -> dict:
    _contador["id"] += 1
    i = str(_contador["id"])
    base = {c: "" for c in COLUNAS_WMS}
    base.update({
        "idNotaFiscal": i, "idPrenf": i, "Tipo": "SAIDA", "Nota Fiscal": "80" + i, "Série": "03",
        "Pedido de Venda": "80" + i, "Classificação Tipo Pedido": "B124_B110 - MIDEA",
        "Código da Classificação": "B124_B110", "CNPJ do Depositante": "00.000.000/0001-00",
        "Depositante": "SPRINGER CARRIER LTDA", "Destinatário": NOME_CLIENTE_FICTICIO,
        "CNPJ do Destinatário": "11.111.111/0001-11", "Estado": "NORMAL", "Status": "PROCESSADA",
        "Cancelado Pelo ERP": "0", "Data de Cadastro": "13/03/2026 08:10:57",
        "Cadastrado pelo Usuário": "INTEGRAÇÃO", "Peso Bruto (Kg)": "0,068",
        "Operação": "VENDA DE MERCADORIA ADQUIRIDA OU RECEBIDA DE TERCEIROS", "CFOP": "5102",
        "Tipo Finalidade da NF-e": "NORMAL",
    })
    return base


@pytest.fixture
def linha_wms():
    """Fábrica de linhas: linha_wms(Status="CANCELADO", ...) devolve um dict com as 60 colunas."""
    def fabrica(**over) -> dict:
        linha = _linha_padrao()
        for k, v in over.items():
            assert k in linha, f"coluna desconhecida: {k}"
            linha[k] = v
        return linha
    return fabrica


@pytest.fixture
def csv_wms(tmp_path):
    """Grava linhas num CSV como a exportação do WMS e devolve o caminho."""
    def gravar(linhas: list[dict], sep: str = ",", encoding: str = "utf-8-sig", nome: str = "export.csv") -> Path:
        caminho = tmp_path / nome
        with open(caminho, "w", newline="", encoding=encoding) as f:
            w = csv.DictWriter(f, fieldnames=COLUNAS_WMS, delimiter=sep)
            w.writeheader()
            w.writerows(linhas)
        return caminho
    return gravar
