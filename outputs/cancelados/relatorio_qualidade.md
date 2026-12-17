# Relatório de qualidade — Indicador de Cancelados

- Arquivo de origem: `Exportacao_1796405760576.csv`
- Data de referência (última data na extração): 2026-12-04

## Leitura

| Item | Quantidade |
|---|---|
| Linhas lidas | 285135 |
| duplicadas_removidas | 0 |

## Filtros aplicados (na ordem)

| Regra | Removidas | O que é |
|---|---|---|
| outro_depositante | 19911 | Depositante diferente de SPRINGER CARRIER LTDA |
| entrada | 12625 | Notas de entrada (Tipo = ENTRADA) |
| sem_canal | 1064 | Saídas sem Classificação Tipo Pedido (não são pedidos de venda) |
| cadastro_invalido | 0 | Data de Cadastro vazia ou ilegível |
| antes_inicio | 538 | Cadastro antes de 01/03/2026 (início do KPI) |
| teste | 1 | Cancelamentos com motivo 'teste' |
| cancelado_data_invalida | 0 | Cancelados sem Data de Cancelamento válida (contam na taxa, fora das faixas D0…D5+) |

## Resultado

- Pedidos considerados: 250996
- Cancelados: 3094 (1.23%)
- Mediana de dias até o cancelamento: 1.0 · P90: 6.0

## Eventos (dias com cancelamentos muito acima do normal)

- 2026-04-24: 113 cancelamentos
- 2026-05-20: 517 cancelamentos
- 2026-05-21: 194 cancelamentos
- 2026-11-12: 86 cancelamentos

## Cancelamentos com mais de 30 dias (verificar)

- Nenhum
