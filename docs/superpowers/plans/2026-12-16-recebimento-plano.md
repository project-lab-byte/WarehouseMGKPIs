# Recebimento (Inbound) — Análise das bases e plano de desenvolvimento

> Data: 16/12/2026 · Status: **Fase 0 concluída** (leitor genérico, histórico, relatório de qualidade, comandos `recebimento` e `perfil`). Fases 1+ aguardam as respostas da seção 5.
> Bases analisadas: `Indicador_Recebimento/` (ZMM336, ZMM213 ×2, ZMM067, WMS Embalagem.csv)

---

## 1. O que cada base é (e o que ela NÃO é)

| Base | Grão (1 linha =) | Linhas | Período | Papel no recebimento |
|---|---|---|---|---|
| **ZMM336** | item de NF lançada (mov. **101**) | 53 (30 NFs, 35 materiais) | 19/10 a 14/12/26 — 51 linhas só de 14/12 | **Realizado**: o que entrou no SAP (centros B123, B158, B179, depósito TEMP) |
| **ZMM213** | NF de transferência em trânsito (mov. **958**, tipo ZNBB) | 136 e 135 | NFs de 18/04 a 11/12/26 | **Planejado** nacional: o que saiu da fábrica e ainda não chegou. Só cabeçalho: **sem material e sem quantidade**, só valor |
| **ZMM067** | item de PO de importação (PO + item, sem duplicidade) | 3.176 (373 POs, 1.930 materiais) | Prev. entrega 07/12/26 a 31/12/27 | **Planejado** importação (centros B124, B159, B180), com toda a linha do tempo do embarque |
| **WMS Embalagem** | embalagem de produto (Sênior WMS) | 4.675 (4.306 produtos) | cadastro | **Mestre de cubagem**: altura, largura e comprimento em **mm** (bate com a regra de cubagem) |

### Cruzamentos testados

| Cruzamento | Resultado | Leitura |
|---|---|---|
| ZMM213 × ZMM336 pela chave de acesso (44 dígitos) | **1 de 30** NFs | Esperado: a ZMM213 é uma **foto do que está em trânsito agora**. Quando a NF é recebida, ela sai da ZMM213. Para ter "planejado x realizado" é preciso **guardar o histórico das extrações** (ver seção 4). |
| ZMM336 × WMS Embalagem (material) | **35 de 35** | Cubagem viável para o recebido |
| ZMM067 × WMS Embalagem (material) | 758 de 1.930 | 61% dos materiais de importação não existem no WMS (ex.: compressores GMCC). Indica itens que **não passam pelo CD** ou ainda sem cadastro. Validar. |
| Centros | B123↔B124, B158↔B159, B179↔B180 | Hipótese: o centro de importação é o "par" do centro nacional do CD. Validar. |

### Pontos de atenção encontrados nos dados

1. **Os dois arquivos ZMM213 são praticamente o mesmo**: as 135 NFs do "LSOTT-MG" estão todas no "LSOTT-MG AM" (que tem 1 NF a mais). **Todas as chaves começam com 13 (AM = Manaus)**. Nenhuma NF de Canoas (RS começa com 43). O arquivo de Canoas parece não ter vindo, ou a variante está errada.
2. **8 NFs em trânsito há mais de 90 dias** (Aging da ZMM213; máximo 160 dias). Cabotagem Manaus → Extrema leva semanas, não meses: possível NF chegada e não lançada, ou extravio. Vale um alerta no painel.
3. **ZMM336 veio só com um dia útil** (51 das 53 linhas são de 14/12). Para validar os números é preciso um mês inteiro.
4. **ZMM336 tem colunas de integração** (`Qtde.Enviar`, `Qtde.Enviada`, `Qtde.Pendente`, `OS/Arquivo`, `Destino B130;B145`, números de série). Ex.: Quantidade 130, Enviada 150, Pendente −20. Precisa confirmar com o time o que é "Enviada": envio ao WMS? É o que define se a ZMM336 serve para **acurácia**.
5. **WMS Embalagem com qualidade fraca para cubagem**:
   - 1.522 de 4.653 embalagens (33%) com medida **1 × 1 × 1** (placeholder): dariam custo quase zero.
   - Valores impossíveis (9.999.999 e 99.999.999 mm).
   - 369 produtos com mais de uma embalagem: precisa de regra para escolher a embalagem que vale.
   - 22 linhas quebram a leitura porque o nome do produto tem aspas (ex.: `1/4"`).
   - Há produtos de outro depositante (café/chá Marata) misturados.
6. **Formatos SAP variados**: datas em número serial do Excel (ZMM213, ZMM067) e em texto `dd.mm.aaaa` (ZMM067 `Lib.Final`); quantidade com 3 casas decimais (`160.000` = 160); ZMM067 tem 3 linhas de cabeçalho antes dos títulos; códigos com zero à esquerda (`05502054`).
7. **Ambiente**: o Python não estava instalado. Foi instalado o 3.13, com o ambiente em `.venv` (Fase 0).

---

## 2. Os 5 KPIs × bases: o que dá para fazer hoje

| KPI | Fórmula proposta | Bases | Dá hoje? | Falta |
|---|---|---|---|---|
| **Recebimento Realizado x Planejado** | realizado ÷ planejado do período, em **NFs**, **unidades** e **m³**, por origem (Manaus, Canoas, Importação, Fornecedor nacional) | Realizado: ZMM336. Planejado: ZMM213 + ZMM067 | **Parcial**: em NFs para o nacional; em unidades só importação | (a) **Data prevista de chegada** das NFs da ZMM213 (não existe na base: vem da agenda ou de um lead time padrão por origem); (b) quantidade por item das NFs em trânsito; (c) histórico diário da ZMM213 |
| **Acurácia de Recebimento** | itens recebidos sem divergência ÷ itens da NF (e % de quantidade) | ZMM336 (se `Enviada` = conferido) ou conferência do WMS | **Não** | Confirmar a ZMM336 ou exportar a **conferência de recebimento do WMS** (quantidade NF × quantidade conferida) |
| **Qualidade de Recebimento** | volumes avariados ÷ volumes recebidos | — | **Não** | Base de **avarias/ocorrências** (WMS) ou movimento SAP para depósito de avaria/bloqueado |
| **Custo por Unidade Recebida** | Σ(cubagem unitária × qtde) × R$ 14,68/m³ ÷ unidades recebidas | ZMM336 + WMS Embalagem | **Sim** (com ressalvas de cubagem) | Confirmar a regra do ISS, qual embalagem usar e se o mestre deve vir do SAP (MARA/MARM) |
| **Cumprimento de Agendas** | veículos que chegaram dentro da janela ÷ veículos agendados (+ no-show) | — | **Não** | **Base de agendas** (data/hora agendada) + **chegada real** (portaria ou WMS). Manaus vem da plataforma da transportadora, Canoas e importação por e-mail. Proposta: uma planilha padrão de agenda |

**Cubagem (regra validada):** `cubagem_unit (m³) = A × L × C (mm) ÷ 1.000.000.000`. `cubagem_total = Σ cubagem_unit × quantidade`.
Ex.: 500 × 400 × 600 mm = 0,12 m³. 10 unidades = 1,20 m³. Ao custo de R$ 14,68/m³ = R$ 17,62.

### Indicadores extras que as bases já entregam (sugestão de especialista)

- **Pipeline de importação por estágio** (ZMM067): pré-embarque 1.167 · embarcado 1.100 · no porto 458 · DI registrada 425 · liberado 23 · retirado 3 itens de PO. Mostra o que vai chegar ao CD nas próximas semanas: é o melhor "planejado" de médio prazo.
- **Aging de NFs em trânsito** (ZMM213): 0–7 dias 26 · 8–30 dias 97 · 31–90 dias 5 · >90 dias 8.
- **Dock-to-stock** (lançamento SAP → endereçamento no WMS), quando a base do WMS existir.

---

## 3. Arquitetura proposta (robusta para muitas bases)

Segue o padrão que já existe no projeto (`sources/ → kpis/ → export/ → outputs/<kpi>/*.json → frontend`). A mudança é tornar a **leitura de bases genérica e guiada por configuração**, porque cada KPI novo vai trazer bases novas.

```
config/fontes/                 1 YAML por transação: colunas obrigatórias, apelidos, tipos, chave
  sap_zmm336.yaml  sap_zmm213.yaml  sap_zmm067.yaml  wms_embalagem.yaml
config/recebimento.yaml        tarifa R$/m³, ISS, mapa de centros, lead time por origem, metas
data/raw/<fonte>/              onde o analista solta as extrações (qualquer nº de linhas)
data/historico/<fonte>.parquet histórico acumulado (snapshots) com data da extração
src/indicators/sources/leitor.py   leitor único: acha a linha de cabeçalho, normaliza nomes
                                   (acentos e entidades), datas Excel/dd.mm.aaaa, decimais,
                                   zeros à esquerda, valida com pandera, gera relatório de qualidade
src/indicators/kpis/recebimento/   1 módulo por KPI (regra pura, testável)
src/indicators/export/             JSON por KPI (contrato documentado)
```

Decisões:

- **Snapshots com deduplicação**: cada extração é guardada com a data em que foi tirada. A chave é `chave NF + item` (ZMM336), `chave NF` (ZMM213) e `PO + item` (ZMM067). Reprocessar a mesma base não duplica nada. É isso que permite medir "planejado x realizado" com uma ZMM213 que só mostra o que está em trânsito agora.
- **Nº de linhas variável**: o leitor não supõe tamanho nem posição de cabeçalho. Exige só as colunas que o KPI usa e avisa com clareza o que falta.
- **Comando único**: `py -m indicators recebimento` lê tudo o que estiver em `data/raw/`, atualiza o histórico e gera todos os JSON e o relatório de qualidade.
- **Cubagem com prioridade de fonte**: SAP (se vier) → WMS Embalagem → "sem cubagem". Medida 1×1×1 ou acima de 5 m por lado conta como inválida, e o painel mostra a **% do volume sem cubagem confiável**, em vez de esconder o problema.
- **Frontend**: área **Inbound** (já existe no `indicator-catalog.ts`), uma aba por KPI, com o visual do Cockpit Marketplace (sidebar escura `#0d2b4e`, cards leves, mesmas variáveis de cor).

---

## 4. Plano de desenvolvimento (fases)

| Fase | Entrega | Depende de |
|---|---|---|
| **0. Fundação** | Instalar Python 3.12+ · leitor genérico + YAML das 4 fontes · histórico em parquet · relatório de qualidade por fonte · comando `recebimento` · testes com dados sintéticos | — |
| **1. KPIs com base disponível** | **Custo por unidade recebida** (ZMM336 + Embalagem) · **Realizado** (NFs, unidades, m³ por dia/semana/mês, origem, centro) · **Pipeline de importação** e **aging em trânsito** | Fase 0 + ZMM336 de um mês inteiro |
| **2. Realizado x Planejado** | Planejado em NFs (ZMM213 + lead time por origem ou agenda) e em unidades (ZMM067). Cobertura e aderência | Histórico diário da ZMM213 (Manaus **e Canoas**) + regra da data prevista |
| **3. KPIs que dependem de base nova** | Acurácia · Qualidade · Cumprimento de agendas | Bases de conferência WMS, avarias e agendas |
| **4. Frontend + validação** | Abas Inbound no painel, prévia HTML para o time conferir, contrato JSON por KPI | Fases 1–3, cada KPI entra quando for validado |

Cada KPI segue o ciclo que o projeto já usa: **regra escrita → teste → cálculo → conferência com amostra real → painel**.

---

## 5. Perguntas para validar com o time (antes de codar a fase 1)

1. **ZMM213**: o arquivo de **Canoas** veio? Os dois enviados são de Manaus (diferem em 1 NF). Qual variante puxar para cada origem?
2. **ZMM213**: qual é a **data prevista de chegada** de cada NF? Usar a agenda da transportadora ou um lead time padrão por origem (quantos dias Manaus e Canoas)?
3. **ZMM213 sem itens**: dá para puxar a NF em trânsito **com material e quantidade** (outra variante, ou J1BNFE)? Sem isso, o planejado nacional fica só em NFs e valor.
4. **ZMM336**: o que significam `Qtde.Enviada` e `Qtde.Pendente`? A quantidade lançada é a da NF ou a conferida?
5. **Importação**: os centros B124/B159/B180 entregam no CD Extrema (pares de B123/B158/B179)? Os itens que não existem no WMS (ex.: compressores GMCC) devem sair do indicador?
6. **Custo**: os R$ 14,68/m³ valem para o recebido (entrada)? Somar ISS (qual %)? Unidade é a UMB do SAP (PC/AP/CJ) ou o volume físico?
7. **Cubagem**: existe extração das dimensões do SAP (MM03/MARM)? No WMS, 33% das embalagens estão 1×1×1. Com mais de uma embalagem por produto, qual vale?
8. **Qualidade e Agendas**: de onde sai a avaria (WMS, SAP, planilha)? A agenda da plataforma da transportadora exporta para Excel? A chegada real fica registrada onde (portaria, WMS)?
9. **Metas** de cada KPI (ex.: acurácia ≥ 99,5%, agendas ≥ 95%)?

---

## 6. Economia de tokens no projeto (como vamos trabalhar)

- **CLAUDE.md na raiz** com as convenções (estrutura, comandos, padrão de fonte/KPI). Cada sessão nova não precisa redescobrir o projeto.
- **Comando de perfil** (`py -m indicators perfil <arquivo>`): devolve um resumo curto de cada coluna (preenchimento, valores únicos, exemplos). O Claude lê o resumo, nunca a base bruta.
- **Fonte nova = YAML + função pequena**, sem reescrever leitor. Mudanças pontuais por `Edit`, sem regenerar arquivos inteiros.
- **Skills por etapa**: `brainstorming` só para KPI com regra nova e ambígua. `writing-plans` para o plano detalhado de cada fase. Execução inline (subagentes só para tarefas grandes e independentes). `verification-before-completion` antes de declarar um número validado.
- **Um KPI por sessão/branch**, com spec curta em `docs/superpowers/specs/`. O histórico fica no repositório, não na conversa.
