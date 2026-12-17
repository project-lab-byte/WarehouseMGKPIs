# Relatório de Análise — Base Completa "Controle de Nota Fiscal" (Sênior WMS)

**Data da análise:** 04/12/2026
**Arquivos analisados:**

| Arquivo | O que é | Linhas | Colunas |
|---|---|---|---|
| `Exportacao_1796324215099.csv` | Extração filtrada (Série `%X%`) — só cancelados | 3.043 | 60 |
| `Exportacao_1796405760576.csv` | Extração completa — todas as NFs/remessas | 285.135 | 60 |

---

## 1. Conclusão principal

**Sim, é a mesma extração (Controle de Nota Fiscal) e os dados fazem sentido.**

- As duas bases têm **as mesmas 60 colunas, na mesma ordem**.
- **Todas as 3.043 notas** da extração de cancelados existem na base completa, com **status CANCELADO** e **todos os campos idênticos**.
- A extração de cancelados é exatamente a base completa filtrada por Série `X`.

**Mas há um ponto de atenção importante:** filtrar por Série `%X%` **perde cancelamentos**. Ver item 3.

---

## 2. Visão geral da base completa

| Item | Valor |
|---|---|
| Registros (1 linha = 1 NF / pré-nota) | 285.135 |
| Chave única | `idNotaFiscal` (sem duplicidade) |
| Período (Data de Cadastro) | 14/01/2026 a 03/12/2026 |
| Saídas / Entradas | 271.748 / 13.387 |
| Depositantes | Springer Carrier (265.224) · (AG)Midea Ind. e Com. (17.801) · Midea Ind. e Com. do Brasil (2.110) |

**Status:**

| Status | Qtde |
|---|---|
| PROCESSADA | 278.508 |
| CANCELADO | 3.112 |
| IMPORTADA | 1.687 |
| EM CARGA/OR | 1.599 |
| DIGITADA | 229 |

**Consistência verificada (sem problemas):**
- Todo CANCELADO tem Data de Cancelamento; nenhum outro status tem.
- Nenhuma Data de Cancelamento anterior à Data de Cadastro.
- Todas as datas são lidas sem erro (formato `dd/mm/aaaa hh:mm:ss`).
- Na prática, 1 registro de saída com canal = 1 pedido (pedidos repetidos: apenas 2).

**Colunas sempre vazias (podem ser descartadas):** Data Esperada para Embarque, Agendamento, Código Rastreio, Cod. Tracking Pedidos. A coluna "Cancelado Pelo ERP" é sempre `0`, o que confirma que o cancelamento não vem do SAP.

---

## 3. A Série "X" não é um filtro confiável para cancelados

A Série `X-<idNotaFiscal>` é gerada pelo WMS ao cancelar uma nota, mas **nem todo cancelamento recebe essa série**:

| | Série X | Outra série |
|---|---|---|
| **CANCELADO** | 3.050 | **62** |
| Não cancelado | 0 | 282.023 |

- **62 cancelamentos (2%) ficam de fora** quando o filtro é pela Série. Desses, 46 vêm da integração e 10 são do depositante (AG)Midea. Os motivos incluem "ERRO DE IMPORTAÇÃO" (9), "CANCELAMENTO MIDEA" (14) e "teste" (5).
- Outros **7 cancelamentos com Série X** não aparecem na primeira extração só porque foram feitos depois dela (03/12 após 15h30 e 04/12). É apenas diferença de horário.

**Recomendação:** o pipeline deve usar **Status = CANCELADO** sobre a base completa, e não o filtro de Série. Assim, um único arquivo serve para o numerador e o denominador do KPI.

---

## 4. "Vazios (remover)": as saídas sem canal

A coluna **Classificação Tipo Pedido (canal)** está vazia em 32.046 registros:
- 12.530 são **ENTRADAS** (fora do escopo).
- 19.516 são **SAÍDAS que não são pedidos de venda**: "Outras saídas / retorno simbólico de mercadoria depositada" (10.115) e "Outra saída não especificada" (9.168).

Essas saídas sem canal não devem entrar no denominador, porque não são pedidos. **Só 16 cancelamentos não têm canal.**

---

## 5. KPI: Tempo entre Cadastro e Cancelamento (D0/D1/D2…)

Considerando todos os 3.112 cancelamentos, contados em dias corridos:

| Faixa | Qtde | % |
|---|---|---|
| D0 (mesmo dia) | 690 | 22,2% |
| D1 | 963 | 30,9% |
| D2 | 485 | 15,6% |
| D3 | 355 | 11,4% |
| D4 | 202 | 6,5% |
| D5+ | 417 | 13,4% |

- Mediana de **1 dia**; 90% dos cancelamentos acontecem em até 6 dias; 99% em até 14 dias.
- **Outlier identificado:** 5 notas com 42 dias, todas com motivo **"teste"**, canceladas juntas em 06/11/2026. São testes, não operação, e devem ser excluídos do KPI.

**Por mês de cadastro:**

| Mês | D0 | D1 | D2 | D3 | D4 | D5+ |
|---|---|---|---|---|---|---|
| mar/26 | 0 | 2 | 11 | 5 | 6 | 53 |
| abr/26 | 21 | 113 | 30 | 22 | 17 | 65 |
| mai/26 | 506 | 231 | 96 | 58 | 25 | 58 |
| jun/26 | 15 | 37 | 36 | 18 | 22 | 24 |
| jul/26 | 17 | 14 | 30 | 14 | 8 | 13 |
| ago/26 | 12 | 27 | 16 | 13 | 5 | 5 |
| set/26 | 35 | 83 | 37 | 36 | 20 | 28 |
| out/26 | 32 | 185 | 117 | 112 | 64 | 59 |
| nov/26 | 41 | 248 | 105 | 76 | 35 | 112 |
| dez/26* | 11 | 23 | 7 | 1 | 0 | 0 |

\* mês parcial

---

## 6. KPI: Taxa de cancelamento vs SLA < 2%

Taxa = cancelados com canal ÷ saídas com canal, ambos agrupados pelo mês da **Data de Cadastro**.

| Mês | Pedidos | Cancelados | Taxa | SLA < 2% |
|---|---|---|---|---|
| jan/26 | 32 | 0 | 0,00% | (início da operação) |
| fev/26 | 506 | 0 | 0,00% | (início da operação) |
| mar/26 | 11.873 | 77 | 0,65% | ✅ |
| abr/26 | 12.888 | 268 | **2,08%** | ❌ |
| mai/26 | 22.007 | 974 | **4,43%** | ❌ |
| jun/26 | 22.350 | 151 | 0,68% | ✅ |
| jul/26 | 28.946 | 95 | 0,33% | ✅ |
| ago/26 | 32.263 | 77 | 0,24% | ✅ |
| set/26 | 28.199 | 234 | 0,83% | ✅ |
| out/26 | 27.540 | 568 | **2,06%** | ❌ |
| nov/26 | 62.934 | 617 | 0,98% | ✅ (ainda pode subir) |
| dez/26* | 2.694 | 34 | 1,26% | parcial |
| **Total** | **252.232** | **3.095** | **1,23%** | ✅ |

**Leituras importantes:**
- **Maio estourou o SLA por um evento pontual:** em **20/05/2026** foram cancelados 517 pedidos num só dia (mais 194 em 21/05). Quase todos são do canal MIDEA, com motivo "comercial" e feitos pelo mesmo usuário. Foi um cancelamento em massa a pedido do comercial, e explica os 506 D0 de maio. O dashboard deve mostrar isso como evento, não escondê-lo.
- **Os meses recentes ainda estão "amadurecendo":** como 99% dos cancelamentos ocorrem em até 14 dias, a taxa de novembro e dezembro ainda pode subir. Recomendação: marcar como "provisório" todo mês com menos de 15 dias de fechamento.
- **Jan e fev** quase não têm volume (início das atividades do CD). Recomendação: o KPI começa em **mar/26**.

**Por canal (acumulado):**

| Canal | Pedidos | Cancelados | Taxa |
|---|---|---|---|
| MIDEA | 218.147 | 2.666 | 1,22% |
| GARANTIA PEÇAS | 17.545 | 83 | 0,47% |
| LOJAS PA RAC | 6.032 | 178 | **2,95%** |
| PEÇAS LOJAS | 4.654 | 93 | 2,00% |
| GARANTIA PRODUTO | 2.699 | 18 | 0,67% |
| EMB. ALT. LIVRE | 2.411 | 57 | **2,36%** |
| BLUE SERVICE / outros | 47 | 0 | 0,00% |

Há também o canal `MIDB` (697 saídas, depositante Midea Ind. e Com. do Brasil), que tem código diferente do padrão `Bxxx_Bxxx - NOME`.

---

## 7. Motivos de cancelamento: precisam ser padronizados

Há **289 textos diferentes** de motivo (199 depois de ignorar maiúsculas e espaços). A mesma causa aparece escrita de várias formas: "comercial", "SOLICITADO PELO TIME DO COMERCIAL", "foi solicitado pelo time do Comercial", "com", "a", "as"…

Proposta de categorias (a validar com a gestão):

| Categoria | Exemplos |
|---|---|
| Solicitação Comercial | comercial, solicitado pelo time do comercial, solicitação time e-com |
| Solicitação Midea | cancelamento midea, a pedido midea, solicitação midea |
| Erro de faturamento / comercial | erro de faturamento midea, erro comercial midea |
| Falta de estoque / saldo Buiatte | falta de estoque buiatte, sem saldo, falta de saldo buiatte |
| Erro de importação / integração | erro de importação, erro |
| Cliente / Marketplace | cancelamento cliente, cancelamento marketplace |
| Teste (excluir do KPI) | teste |
| Não informado | a, as, com, "." |

---

## 8. Decisões para validar com a gestão

1. **Escopo de depositante:** incluir as três (Springer Carrier, (AG)Midea, Midea Brasil) ou só Springer Carrier? A (AG)Midea começou em set/26.
2. **Contagem dos dias:** corridos (como neste relatório) ou úteis?
3. **Mês de referência da taxa:** mês do cadastro do pedido (recomendado, porque compara a mesma população) ou mês em que o cancelamento ocorreu?
4. **Cancelamento em massa (20–21/05):** manter na taxa oficial ou mostrar separado como evento?
5. **Categorias de motivo** da tabela do item 7.

---

## 9. Próximos passos técnicos

- O pipeline vai ler a **base completa** e usar **Status = CANCELADO**, não a Série X.
- Remover: entradas, saídas sem canal, motivo "teste" e as 4 colunas sempre vazias.
- Gerar os JSONs para os gráficos do dashboard: faixas D0–D5+ por mês, taxa mensal vs SLA, visão por canal e por motivo.
- Os dados brutos (que têm nomes de clientes) **não vão para o GitHub**.
