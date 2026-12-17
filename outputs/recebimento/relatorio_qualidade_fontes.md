# Relatório de qualidade — Bases de Recebimento

- Gerado em: 16/12/2026 20:27
- Arquivos lidos: 5 · com problema: 0

## Histórico por fonte

| Fonte | Modo | Linhas antes | Linhas agora | Novas | Dias de extração |
|---|---|---|---|---|---|
| SAP ZMM067 · Embarques de importação | snapshot | 3176 | 3176 | 0 | 1 |
| SAP ZMM213 · NFs em trânsito (Manaus/Canoas) | snapshot | 136 | 136 | 0 | 1 |
| SAP ZMM336 · NFs recebidas (mov. 101) | acumulado | 53 | 53 | 0 | 1 |
| Sênior WMS · Cadastro de embalagens | acumulado | 4675 | 4675 | 0 | 1 |

## WMS Embalagem.csv

- Fonte: **Sênior WMS · Cadastro de embalagens** (`wms_embalagem`) · cabeçalho na linha 1
- Extraído em: 14/12/2026 20:14 (origem: data de modificação do arquivo)
- Linhas lidas: 4675 · usadas: 4675
- Período (data_alteracao): 05/10/2025 a 14/12/2026

## ZMM067.xlsx

- Fonte: **SAP ZMM067 · Embarques de importação** (`sap_zmm067`) · cabeçalho na linha 5
- Extraído em: 14/12/2026 22:57 (origem: cabeçalho do relatório)
- Linhas lidas: 3176 · usadas: 3176
- Período (prev_entrega_fabrica): 07/12/2026 a 31/12/2027
- Obrigatórias com vazios: `prev_entrega_fabrica` 228

## ZMM213 - LSOTT - LSOTT-MG.xlsx

- Fonte: **SAP ZMM213 · NFs em trânsito (Manaus/Canoas)** (`sap_zmm213`) · cabeçalho na linha 1
- Extraído em: 14/12/2026 23:27 (origem: data de modificação do arquivo)
- Linhas lidas: 135 · usadas: 135
- Período (data_documento): 18/04/2026 a 11/12/2026

## ZMM213 - LSOTT-MG AM.xlsx

- Fonte: **SAP ZMM213 · NFs em trânsito (Manaus/Canoas)** (`sap_zmm213`) · cabeçalho na linha 1
- Extraído em: 14/12/2026 23:27 (origem: data de modificação do arquivo)
- Linhas lidas: 136 · usadas: 136
- Período (data_documento): 18/04/2026 a 11/12/2026

## ZMM336.xlsx

- Fonte: **SAP ZMM336 · NFs recebidas (mov. 101)** (`sap_zmm336`) · cabeçalho na linha 1
- Extraído em: 14/12/2026 20:14 (origem: data de modificação do arquivo)
- Linhas lidas: 53 · usadas: 53
- Período (data_lancamento): 19/10/2026 a 14/12/2026
