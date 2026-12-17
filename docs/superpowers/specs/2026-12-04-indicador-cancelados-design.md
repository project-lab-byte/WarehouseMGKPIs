# Desenho — Backend do Indicador de Cancelados (WarehouseMGKPIs / Indicators)

**Data:** 04/12/2026 · **Status:** aguardando aprovação

## 1. Por que existe

A gerência e a diretoria da Midea Carrier precisam ver o ritmo operacional do CD operado pela Buiatte com números concretos e sem distorções. O cancelamento de pedidos só existe no Sênior WMS: o SAP não guarda essa transação nem o histórico. Este é o primeiro indicador de um painel que vai crescer, e a estrutura criada aqui é a base dos próximos.

**Divisão do trabalho:** o backend (dados, tratamento, cálculo e arquivos de saída) fica com este projeto. O frontend fica com o Rafael, em Nuxt + Chart.js (pasta `frontend/`). A prévia aprovada está em `prototipo/dashboard-cancelados.html`.

## 2. O KPI (definição da gestão)

| Campo | Valor |
|---|---|
| Área | Cancelamentos no WMS |
| KPI | Total de pedidos cancelados |
| Descrição | Tempo entre a integração do pedido (Data de Cadastro) e a solicitação do cancelamento (Data de Cancelamento): D0, D1, D2… |
| Como medir | Faixa de tempo × quantidade |
| Frequência | Mensal, com visões diária e semanal de apoio |
| SLA | Menos de 2% de pedidos cancelados |

## 3. Objetivos, fora de escopo e o que seria um fracasso

**Objetivos**
- Um comando que lê a exportação do WMS e gera todos os arquivos que o frontend consome.
- Números conferíveis: um relatório de qualidade a cada execução e testes automáticos para as regras.
- Estrutura que aceita novas fontes (SAP, planilhas do SharePoint) sem refazer o que já existe.

**Fora de escopo agora**
- O frontend (é do Rafael).
- Banco de dados, servidor ou API: ainda não existe infraestrutura própria.
- Leitura automática do WMS: por enquanto a exportação é manual.

**Seria um fracasso, mesmo funcionando**
- Os dados brutos, que têm nomes de clientes, irem para o GitHub.
- Um número do painel que não bate com a exportação, ou que não dá para explicar.
- Um outlier escondido sem aviso.

## 4. Regras de negócio aprovadas

| # | Regra |
|---|---|
| R1 | **Fonte:** exportação completa do Controle de Nota Fiscal (Sênior WMS), em CSV UTF-8 com as 60 colunas atuais |
| R2 | **Escopo:** só o depositante `SPRINGER CARRIER LTDA` |
| R3 | **Pedido** = registro de `Tipo = SAIDA` com `Classificação Tipo Pedido` preenchida. Saídas sem canal (retorno simbólico, outras saídas) e entradas ficam fora ("Vazios: remover") |
| R4 | **Cancelado** = `Status = CANCELADO`. **Não** se usa o filtro de Série `%X%`, que perde cerca de 2% dos cancelamentos |
| R5 | **Dias** = dias corridos entre a data (sem hora) do cadastro e a do cancelamento. D0 = mesmo dia. Faixas: D0, D1, D2, D3, D4 e D5+ |
| R6 | **Taxa do mês** = cancelados ÷ pedidos, os dois agrupados pelo **mês da Data de Cadastro** |
| R7 | **Início do KPI:** mar/26. Jan e fev são o arranque do CD, com volume irrelevante |
| R8 | **Mês provisório:** fim do mês + 14 dias depois da data da extração, porque 99% dos cancelamentos acontecem em até 14 dias |
| R9 | **Canal** = o nome depois de " - " em `Classificação Tipo Pedido` (MIDEA, LOJAS PA RAC…), com o código completo guardado para detalhar |
| R10 | **Motivo:** o texto livre é agrupado em categorias por uma tabela de regras editável: Solicitação Comercial, Solicitação Midea, Erro comercial/outros, Falta/avaria Buiatte, Erro de faturamento, Erro de importação/integração, Cliente/Marketplace, Não informado, Outros |
| R11 | **Motivo "teste"** sai do numerador e do denominador |
| R12 | **Cancelamento em massa** (20 e 21/05/2026) fica na taxa oficial e é marcado como evento |
| R13 | **Outliers:** são sinalizados no relatório de qualidade e nunca apagados sem aviso. Um dia com volume muito acima do normal vira um "evento" |

## 5. Caminhos considerados

| Caminho | Prós | Contras | Decisão |
|---|---|---|---|
| **A. Pandas gera arquivos JSON versionados no repositório** | Simples, sem servidor, fácil de conferir, o frontend só lê arquivos | Atualização manual (rodar um comando) | **Escolhido** |
| B. API (FastAPI) servindo os dados | Dados sempre "ao vivo" | Precisa de hospedagem e banco, que ainda não existem | Fica para depois |
| C. PySpark | Escala para volumes enormes | Pesado demais para cerca de 300 mil linhas | Código organizado para migrar se precisar |

## 6. Como funciona

```
data/raw/  (fora do Git)  →  leitura e validação  →  tratamento  →  cálculo dos KPIs  →  outputs/cancelados/*.json
  Exportacao_*.csv           (colunas, tipos)        (regras R2–R13)   (diário/semanal/mensal)   + relatorio_qualidade.md
```

**Estrutura de pastas proposta**
```
Indicators/
├─ README.md                      tecnologias, como rodar, como atualizar
├─ pyproject.toml                 dependências (pandas, pandera, pytest, ruff)
├─ .gitignore                     bloqueia data/raw e arquivos .csv/.xlsx
├─ config/
│  └─ motivos_cancelamento.yaml   regras de categoria de motivo (editável)
├─ src/indicators/
│  ├─ sources/wms_controle_nf.py  leitura e validação da exportação do WMS
│  ├─ kpis/cancelados.py          regras e cálculos do indicador
│  ├─ export/json_dashboard.py    gravação dos JSON
│  └─ cli.py                      comando: python -m indicators cancelados
├─ tests/                         testes das regras com dados sintéticos (sem dados reais)
├─ outputs/cancelados/            JSON agregados (sem dados pessoais), versionados
├─ prototipo/                     prévia visual aprovada
└─ docs/                          desenho, plano, dicionário de dados dos JSON
```

**Saídas para o frontend** (`outputs/cancelados/`): os campos de cada arquivo ficam documentados em `docs/contrato-dados-cancelados.md`.

| Arquivo | Conteúdo |
|---|---|
| `kpi_resumo.json` | taxa acumulada, totais, % até D1, mediana e P90 de dias, meses fora do SLA, data da extração |
| `taxa_mensal.json` | mês, pedidos, cancelados, taxa, acima do SLA, provisório |
| `faixas_mensal.json` | mês × D0…D5+, em quantidade e % |
| `faixas_semanal.json` / `faixas_diario.json` | as mesmas faixas por semana ISO e por dia |
| `canal.json` | canal, pedidos, cancelados, taxa (acumulado e por mês) |
| `motivos.json` | categoria, quantidade, % (acumulado e por mês) |
| `diario.json` | dia do cancelamento, quantidade, se é evento |
| `relatorio_qualidade.md` | linhas lidas, filtradas por regra, colunas faltando, datas inválidas, outliers e eventos |

Cada JSON leva um bloco `meta` com a data da extração, a data de geração, a versão das regras e o nome do arquivo de origem.

## 7. Qualidade e segurança

- **Validação na leitura** (pandera): se uma coluna sumir ou mudar de formato, o processo para com uma mensagem clara.
- **Testes** (pytest) para cada regra R2–R13, com pequenos dados de exemplo inventados.
- **Conferência:** o total de cancelados do JSON tem de bater com a contagem direta na exportação.
- **Privacidade:** o `.gitignore` bloqueia `data/raw/`, `*.csv` e `*.xlsx`. Os JSON têm só agregados, sem nomes, CNPJ ou NF.

## 8. Git e GitHub

- Trabalho no fork do usuário, a partir do repositório `WarehouseMGKPIs/Indicators`, numa branch `feature/indicador-cancelados`, com commits pequenos e descritos.
- Pull request para o repositório do Rafael **somente com OK do usuário**.
- O README é atualizado a cada tecnologia nova.

## 9. Decidido pelo construtor (pode ser revisto)

- Bibliotecas: pandas 3.x, pandera, pytest e ruff, em Python 3.12 (já instalado).
- Semana = semana ISO, de segunda a domingo.
- A tabela de motivos fica num arquivo YAML para a gestão ajustar sem mexer no código.
- Regra de evento: um dia acima de mediana + 15 × MAD dos cancelamentos diários (com 5 × MAD, 22 dias viravam evento na base real; com 15, ficam os 4 picos reais: 24/04, 20/05, 21/05 e 12/11).

## 10. Próximas fontes (fora deste ciclo)

Novas bases (SAP, SharePoint) entram como novos módulos em `sources/`, e novos KPIs em `kpis/`, reaproveitando a validação, a exportação e o relatório de qualidade.
