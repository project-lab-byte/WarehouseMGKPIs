# Contrato de dados — Indicador de Cancelados

Arquivos gerados em `outputs/cancelados/` pelo comando `py -m indicators cancelados <exportação.csv>`.
Estes arquivos são a "interface" entre o backend (Python) e o frontend (Nuxt + Chart.js). Se um campo mudar, este documento muda junto.

## Formato comum

Todo arquivo `.json` tem a mesma casca:

```json
{
  "meta": {
    "data_ref": "2026-12-04",          // última data presente na exportação (≈ data da extração)
    "gerado_em": "2026-12-04T15:40:12", // quando o comando rodou
    "arquivo_origem": "Exportacao_1796405760576.csv",
    "versao_regras": "1.0",             // muda quando uma regra de negócio mudar
    "sla": 2.0                          // meta: taxa de cancelamento abaixo de 2%
  },
  "dados": ...
}
```

- Percentuais vêm de **0 a 100**, com 2 casas (`4.43` = 4,43%). No frontend, com `Intl.NumberFormat(..., { style: 'percent' })` (como no gráfico de Returns), divida por 100 antes de formatar.
- Datas no padrão `AAAA-MM-DD`, meses `AAAA-MM`, semanas ISO `AAAA-Www` (segunda a domingo).
- Os arquivos não trazem dados pessoais: nada de nome, CNPJ, NF ou número de pedido.

## Arquivos

### `kpi_resumo.json` → cartões do topo
`dados` é um objeto:

| Campo | Tipo | Significado | Exemplo |
|---|---|---|---|
| pedidos | int | Pedidos considerados no período | 250996 |
| cancelados | int | Pedidos cancelados | 3094 |
| taxa | float | cancelados ÷ pedidos × 100 | 1.23 |
| ate_d1_pct | float | % dos cancelamentos feitos em D0 ou D1 | 53.04 |
| mediana_dias | float | Mediana de dias entre cadastro e cancelamento | 1.0 |
| p90_dias | float | 90% dos cancelamentos ocorrem em até N dias | 6.0 |
| meses_fora_sla | int | Meses **fechados** com taxa acima do SLA | 3 |
| meses_fechados | int | Meses que já não são provisórios | 8 |
| data_ref | str | Igual a `meta.data_ref` | "2026-12-04" |

### `taxa_mensal.json` → gráfico principal (barras + linha do SLA)
`dados` é uma lista, um item por mês de **cadastro**:

| Campo | Tipo | Significado |
|---|---|---|
| mes | str | "2026-05" |
| pedidos | int | Pedidos cadastrados no mês |
| cancelados | int | Desses, quantos foram cancelados |
| taxa | float | % de cancelamento do mês |
| acima_sla | bool | `taxa > 2.0` → pintar de vermelho |
| provisorio | bool | Mês ainda aberto: cancelamentos podem chegar até 14 dias depois → pintar de cinza |

### `faixas_mensal.json`, `faixas_semanal.json`, `faixas_diario.json` → barras empilhadas D0…D5+
Lista por período de **cadastro** (mês, semana ISO ou dia):

| Campo | Tipo | Significado |
|---|---|---|
| periodo | str | "2026-05", "2026-W21" ou "2026-05-20" |
| total | int | Cancelamentos com datas válidas no período |
| D0, D1, D2, D3, D4, D5+ | int | Quantidade em cada faixa de dias corridos |
| pct | objeto | `{ "D0": 51.95, ... }`: % de cada faixa no período |

Ordem dos datasets no Chart.js (barras empilhadas, `stacked: true` nos eixos x e y): `["D0","D1","D2","D3","D4","D5+"]`.

### `canal.json` → barras horizontais por canal
Lista ordenada pelo volume de pedidos (do maior para o menor):

| Campo | Tipo | Significado |
|---|---|---|
| canal | str | "MIDEA", "LOJAS PA RAC", "GARANTIA PEÇAS"… |
| pedidos, cancelados, taxa | int, int, float | Acumulado do período |
| mensal | lista | `[{mes, pedidos, cancelados, taxa}]` para filtrar por mês |

A prévia mostra só canais com 50 pedidos ou mais. Esse filtro é do frontend.

### `motivos.json` → barras por motivo
Lista ordenada por quantidade:

| Campo | Tipo | Significado |
|---|---|---|
| motivo | str | Categoria padrão (ver `config/motivos_cancelamento.yaml`) |
| qtd | int | Cancelamentos nessa categoria |
| pct | float | % do total de cancelamentos |
| mensal | lista | `[{mes, qtd}]` |

### `diario.json` → linha diária com marcação de eventos
Lista contínua (inclui dias com zero), pela **data do cancelamento**:

| Campo | Tipo | Significado |
|---|---|---|
| dia | str | "2026-05-20" |
| qtd | int | Cancelamentos feitos nesse dia |
| evento | bool | Pico muito acima do normal (mediana + 15 × MAD): destacar o ponto (ex.: `pointRadius`/`pointBackgroundColor` por ponto no Chart.js) |

### `relatorio_qualidade.md`
Para pessoas, não para o frontend: quantas linhas foram lidas, o que cada filtro removeu, os eventos e os casos para verificar.

## Mapa com a prévia (`prototipo/dashboard-cancelados.html`)

| Bloco da prévia | Arquivo |
|---|---|
| Número grande e cartões | `kpi_resumo.json` |
| Taxa mensal vs SLA | `taxa_mensal.json` |
| Tempo entre integração e cancelamento | `faixas_mensal.json` (+ semanal/diário para filtros) |
| Acumulado do período | `kpi_resumo.json` + soma de `faixas_mensal.json` |
| Taxa por canal | `canal.json` |
| Motivo do cancelamento | `motivos.json` |
| Cancelamentos por dia | `diario.json` |
| Tabela mensal | `taxa_mensal.json` + `faixas_mensal.json` |
