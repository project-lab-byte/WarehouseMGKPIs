# Indicador de Cancelados (backend) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Um comando (`py -m indicators cancelados <csv>`) que lê a exportação completa do Controle de Nota Fiscal do Sênior WMS e gera os JSON agregados que o frontend ECharts consome, mais um relatório de qualidade.

**Architecture:** Pipeline em camadas dentro do pacote `indicators`: `sources/` (leitura e validação), `kpis/` (regras e cálculos), `export/` (JSON e relatório) e `cli.py`. Funções puras sobre DataFrames, testadas com dados sintéticos. Os dados reais ficam fora do Git.

**Tech Stack:** Python 3.12, pandas 3.x, pandera, PyYAML, pytest, ruff.

**Spec:** `docs/superpowers/specs/2026-12-04-indicador-cancelados-design.md`

## Global Constraints

- Python 3.12 (`py` no Windows); pandas >= 3.0; sem PySpark e sem servidor.
- Escopo: `Depositante == "SPRINGER CARRIER LTDA"` (R2).
- Pedido = `Tipo == "SAIDA"` e `Classificação Tipo Pedido` não vazia (R3).
- Cancelado = `Status == "CANCELADO"`; nunca filtrar por Série (R4).
- Dias = (data do cancelamento − data do cadastro) em dias corridos, sem hora; faixas `["D0","D1","D2","D3","D4","D5+"]` (R5).
- Taxa = cancelados ÷ pedidos pelo mês da Data de Cadastro; início em `2026-03-01` (R6, R7).
- Provisório quando `fim_do_mes + 14 dias > data_ref` (R8).
- Motivo contendo "teste" sai do numerador e do denominador (R11).
- SLA = 2.0 (%); cancelamento em massa permanece na taxa (R12).
- Formato de data do WMS: `%d/%m/%Y %H:%M:%S`; CSV UTF-8 com BOM, separador vírgula, decimal com vírgula.
- Nada de `data/raw/`, `*.csv` ou `*.xlsx` no Git; os JSON nunca levam nome, CNPJ, NF ou pedido.
- Branch `feature/indicador-cancelados` no fork do usuário. Push e PR só com OK explícito do usuário.
- Textos de interface e documentação em português.

## Review Focus

1. **Exportação salva de novo pelo Excel** (separador `;`, encoding cp1252): o leitor deve detectar e ler, ou falhar com mensagem clara. Nunca carregar tudo numa coluna só. → Task 2, `test_le_csv_ponto_e_virgula_cp1252`
2. **Mês com zero pedidos** (ex.: filtro de canal vazio): a taxa deve sair 0.0, nunca dividir por zero ou gerar NaN no JSON. → Task 5, `test_taxa_mes_sem_pedidos`
3. **Cancelado com Data de Cancelamento vazia ou anterior ao cadastro**: excluir do cálculo de dias e contar no relatório de qualidade, sem quebrar. → Task 4, `test_cancelado_data_invalida_vai_para_qualidade`
4. **Duas exportações com período sobreposto** (o mesmo `idNotaFiscal` duas vezes): deduplicar por `idNotaFiscal` mantendo a última linha, e registrar no relatório. → Task 2, `test_dedup_idnotafiscal`
5. **Canal novo que não estava nas amostras** (ex.: `MIDB` sem " - "): o canal vira o próprio código, sem erro. → Task 4, `test_canal_sem_hifen`

---

### Task 1: Repositório, estrutura do projeto e proteção dos dados

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `src/indicators/__init__.py`, `src/indicators/__main__.py` (vazio por enquanto), `tests/conftest.py`, `tests/test_gitignore.py`, `data/raw/.gitkeep`
- Modify: `README.md` (se o fork já tiver um, acrescentar uma seção "Backend de dados")

**Interfaces:**
- Produces: pacote instalável `indicators` (`py -m pip install -e .[dev]`); fixture `tests/conftest.py::linha_wms(**over) -> dict` que devolve uma linha com as 60 colunas da exportação (valores padrão de um pedido Springer PROCESSADA), e `csv_wms(tmp_path, linhas: list[dict], sep=",", encoding="utf-8-sig") -> Path`.

- [ ] **Step 1:** Ligar a pasta ao fork: `git init`, `git remote add origin <url do fork>`, `git fetch origin`, `git checkout -b feature/indicador-cancelados origin/main`. Antes, mover `Indicador_Cancelados/*.csv` para `data/raw/`. Verificação: `git status` mostra a branch nova e nenhum CSV listado.
- [ ] **Step 2:** Escrever `tests/test_gitignore.py::test_dados_brutos_ignorados`: roda `git check-ignore data/raw/x.csv Indicador_Cancelados/y.csv relatorio.xlsx` e verifica retorno 0 para os três.
- [ ] **Step 3:** Rodar `py -m pytest tests/test_gitignore.py -v`. Esperado: FAIL.
- [ ] **Step 4:** Criar o `.gitignore` (`data/raw/`, `*.csv`, `*.xlsx`, `.venv/`, `__pycache__/`, `.pytest_cache/`) e o `pyproject.toml` (layout `src`, dependências `pandas>=3,<4`, `pandera`, `pyyaml`; extra `dev`: `pytest`, `ruff`). Escrever a fixture `linha_wms`, usando os cabeçalhos exatos da exportação (copiar a 1ª linha de `data/raw/Exportacao_1796405760576.csv`).
- [ ] **Step 5:** `py -m pip install -e .[dev]` e `py -m pytest -v`. Esperado: PASS.
- [ ] **Step 6:** Commit: `chore: estrutura do projeto, gitignore de dados brutos e documentos de desenho`. Incluir `docs/`, `relatorios/` e `prototipo/`.

### Task 2: Leitura e validação da exportação do WMS

**Files:**
- Create: `src/indicators/sources/__init__.py`, `src/indicators/sources/wms_controle_nf.py`
- Test: `tests/sources/test_wms_controle_nf.py`

**Interfaces:**
- Consumes: fixtures `linha_wms`, `csv_wms` (Task 1)
- Produces: `ler_controle_nf(caminho: Path) -> LeituraWMS`, onde `LeituraWMS` é uma dataclass com `df: pd.DataFrame`, `linhas_lidas: int`, `duplicadas_removidas: int` e `arquivo: str`. O `df` traz todas as colunas originais como texto, mais `cadastro_dt` e `cancelamento_dt` (datetime64, NaT se vazio). `ColunasFaltandoError(Exception)` com a lista das colunas ausentes.

- [ ] **Step 1:** Escrever os testes:
  - `test_le_csv_padrao`: 2 linhas → `linhas_lidas == 2`; `cadastro_dt` igual a `Timestamp("2026-03-13 08:10:57")` para `"13/03/2026 08:10:57"`.
  - `test_le_csv_ponto_e_virgula_cp1252`: o mesmo conteúdo com `sep=";"` e `encoding="cp1252"` dá o mesmo `df`.
  - `test_coluna_faltando`: sem `Data de Cancelamento` → `ColunasFaltandoError`, com `"Data de Cancelamento"` em `str(exc)`.
  - `test_data_invalida_vira_nat`: `"31/02/2026 10:00:00"` → `NaT`, sem exceção.
  - `test_dedup_idnotafiscal`: duas linhas com o mesmo `idNotaFiscal`, a segunda com Status CANCELADO → 1 linha, Status CANCELADO, `duplicadas_removidas == 1`.
- [ ] **Step 2:** `py -m pytest tests/sources -v`. Esperado: FAIL (módulo inexistente).
- [ ] **Step 3:** Implementar `ler_controle_nf`. Detectar o encoding tentando `utf-8-sig` e depois `cp1252`. Detectar o separador pela 1ª linha (`;` se aparecer mais que `,`). Ler com `dtype=str` e `keep_default_na=False`. Validar as colunas obrigatórias com um schema pandera: `idNotaFiscal, Tipo, Status, Depositante, Classificação Tipo Pedido, Data de Cadastro, Data de Cancelamento, Motivo de Cancelamento`.
- [ ] **Step 4:** `py -m pytest tests/sources -v`. Esperado: PASS.
- [ ] **Step 5:** Commit: `feat: leitura validada da exportação Controle de NF do WMS`.

### Task 3: Categorias de motivo de cancelamento

**Files:**
- Create: `config/motivos_cancelamento.yaml`, `src/indicators/kpis/__init__.py`, `src/indicators/kpis/motivos.py`
- Test: `tests/kpis/test_motivos.py`

**Interfaces:**
- Produces: `carregar_regras(caminho: Path | None = None) -> list[Regra]` (padrão: `config/motivos_cancelamento.yaml`); `categorizar_motivo(texto: str, regras: list[Regra]) -> str`. A comparação é feita sem acento, em minúsculas e sem espaços nas pontas. A 1ª regra que casar vence. Retorna `"Não informado"` para texto vazio, texto de até 3 caracteres ou só "cancelado/pedido cancelado/remessa cancelada/números", e `"Outros"` se nada casar.

- [ ] **Step 1:** Escrever `test_categorias` parametrizado com os pares exatos:
  `"comercial"→"Solicitação Comercial"`, `"foi solicitado pelo time do Comercial"→"Solicitação Comercial"`, `"comrcial"→"Solicitação Comercial"`, `"solicitação time e-com"→"Solicitação Comercial"`, `"CANCELAMENTO MIDEA"→"Solicitação Midea"`, `"a pedido mdiea"→"Solicitação Midea"`, `"falta de estoqeu buiatte"→"Falta/avaria Buiatte"`, `"avaria por parte buiatte"→"Falta/avaria Buiatte"`, `"ERRO DE IMPORTAÇÃO"→"Erro de importação/integração"`, `"erro de faturamento midea"→"Erro de faturamento"`, `"erro comercial midea"→"Erro comercial/outros"`, `"Cancelamento cliente"→"Cliente/Marketplace"`, `"teste"→"Teste"`, `"as"→"Não informado"`, `"pedido cancelado"→"Não informado"`, `"8006918985"→"Não informado"`, `"troca de lista"→"Outros"`.
- [ ] **Step 2:** `py -m pytest tests/kpis/test_motivos.py -v`. Esperado: FAIL.
- [ ] **Step 3:** Escrever o YAML, uma lista ordenada de `{categoria, padroes: [regex...]}` nesta ordem: Teste `teste`; Falta/avaria Buiatte `estoq|saldo|falta|avaria|nao tem produto`; Erro de importação/integração `import|integra`; Erro de faturamento `fatur`; Erro comercial/outros `\berr?o+`; Cliente/Marketplace `cliente|marketplace`; Solicitação Comercial `com(er|r|m)|comerical|cfomercial|e-com|ecom|canal|^com$`; Solicitação Midea `midea|mideia|mdiea|mikdea|midia`. Depois, implementar `motivos.py`.
- [ ] **Step 4:** Rodar os testes. Esperado: PASS.
- [ ] **Step 5:** Commit: `feat: categorização dos motivos de cancelamento por regras editáveis`.

### Task 4: Base tratada de pedidos (regras R2–R11)

**Files:**
- Create: `src/indicators/kpis/cancelados.py`
- Test: `tests/kpis/test_base_pedidos.py`

**Interfaces:**
- Consumes: `LeituraWMS` (Task 2), `carregar_regras`/`categorizar_motivo` (Task 3)
- Produces: constantes `FAIXAS = ["D0","D1","D2","D3","D4","D5+"]`, `SLA = 2.0`, `INICIO = pd.Timestamp("2026-03-01")`, `DEPOSITANTE = "SPRINGER CARRIER LTDA"`; e `montar_base(leitura: LeituraWMS, regras) -> BasePedidos`. `BasePedidos` é uma dataclass com:
  - `pedidos: pd.DataFrame`, com as colunas `id, canal, canal_codigo, cadastro_dt, cancelamento_dt, cancelado (bool), dias (Int64), faixa (str|None), motivo_cat (str|None), mes ("YYYY-MM"), semana ("YYYY-Www"), dia_cancelamento (date|None)`;
  - `data_ref: pd.Timestamp`, a maior `cancelamento_dt` normalizada ou, se não houver nenhuma, a maior `cadastro_dt`;
  - `exclusoes: dict[str, int]`, com as chaves `outro_depositante, entrada, sem_canal, antes_inicio, teste, cancelado_data_invalida`.

- [ ] **Step 1:** Escrever os testes com `linha_wms`:
  - `test_filtra_depositante`: uma linha `(AG)MIDEA…` → fora; `exclusoes["outro_depositante"] == 1`.
  - `test_filtra_entrada_e_sem_canal`: `Tipo=ENTRADA` e `SAIDA` sem classificação → fora, contados em `entrada` e `sem_canal`.
  - `test_cancelado_por_status_nao_serie`: CANCELADO com `Série="03"` → `cancelado=True`; PROCESSADA com `Série="X-1"` → `False`.
  - `test_dias_corridos`: cadastro `13/03/2026 23:50:00` e cancelamento `14/03/2026 00:10:00` → `dias=1`, `faixa="D1"`; diferença de 9 dias → `"D5+"`; mesmo dia → `"D0"`.
  - `test_teste_excluido`: motivo "teste" → fora de `pedidos`; `exclusoes["teste"] == 1`.
  - `test_antes_inicio`: cadastro em 10/02/2026 → fora; `antes_inicio == 1`.
  - `test_cancelado_data_invalida_vai_para_qualidade`: CANCELADO sem data, ou com cancelamento antes do cadastro → fica em `pedidos` com `cancelado=True`, `dias=<NA>`, `faixa=None`; `cancelado_data_invalida == 2`.
  - `test_canal_sem_hifen`: `"MIDB"` → `canal="MIDB"`; `"B124_B110 - MIDEA"` → `canal="MIDEA"`, `canal_codigo="B124_B110"`.
- [ ] **Step 2:** Rodar. Esperado: FAIL.
- [ ] **Step 3:** Implementar `montar_base`. A semana usa o padrão ISO: `cadastro_dt.dt.isocalendar()` formatado como `f"{ano}-W{semana:02d}"`.
- [ ] **Step 4:** Rodar. Esperado: PASS.
- [ ] **Step 5:** Commit: `feat: base tratada de pedidos com regras de negócio do indicador`.

### Task 5: Cálculo dos indicadores

**Files:**
- Modify: `src/indicators/kpis/cancelados.py`
- Test: `tests/kpis/test_calculos.py`

**Interfaces:**
- Consumes: `BasePedidos`, `FAIXAS`, `SLA` (Task 4)
- Produces: todas as funções abaixo devolvem `list[dict]` (ou `dict`) prontos para JSON, só com tipos nativos (int, float arredondado em 2 casas, str, bool):
  - `taxa_mensal(b) -> list[{mes, pedidos, cancelados, taxa, acima_sla, provisorio}]`
  - `faixas_por_periodo(b, periodo: Literal["mes","semana","dia"]) -> list[{periodo, total, D0..D5+, pct: {D0..D5+}}]`. O período é o do **cadastro**.
  - `por_canal(b) -> list[{canal, pedidos, cancelados, taxa, mensal: [{mes, pedidos, cancelados, taxa}]}]`, ordenado por pedidos, do maior para o menor.
  - `por_motivo(b) -> list[{motivo, qtd, pct, mensal: [{mes, qtd}]}]`, ordenado por qtd, do maior para o menor.
  - `diario(b) -> list[{dia, qtd, evento}]`, contínuo do 1º ao último dia de cancelamento, com zeros nos dias sem cancelamento. `evento = qtd > mediana + 5 × MAD` dos dias com qtd > 0.
  - `resumo(b) -> {pedidos, cancelados, taxa, ate_d1_pct, mediana_dias, p90_dias, meses_fora_sla, meses_fechados, data_ref}`

- [ ] **Step 1:** Escrever os testes sobre uma base sintética com 2 meses. Março: 100 pedidos e 3 cancelados (D0, D1, D7). Abril: 50 pedidos e 2 cancelados (D2, D2). `data_ref = 2026-04-20`. Asserções:
  - `test_taxa_mensal`: mar `taxa=3.0`, `acima_sla=True`, `provisorio=False`; abr `taxa=4.0`, `provisorio=True`.
  - `test_taxa_mes_sem_pedidos`: base vazia → `[]` e `resumo(b)["taxa"] == 0.0`, sem NaN.
  - `test_faixas_mes`: mar `D0=1, D1=1, D5+=1`, `pct["D0"]=33.33`; abr `D2=2`.
  - `test_faixas_semana_e_dia`: o total somado bate com `cancelados` (5).
  - `test_resumo`: `pedidos=150`, `cancelados=5`, `taxa=3.33`, `ate_d1_pct=40.0`, `meses_fora_sla=1` (só os fechados), `meses_fechados=1`.
  - `test_diario_evento`: 30 dias com 2 cancelamentos e 1 dia com 100 → só esse dia tem `evento=True`; os dias sem cancelamento aparecem com `qtd=0`.
  - `test_canal_e_motivo_somam_total`: a soma de `cancelados` por canal e a de `qtd` por motivo dão 5 cada.
- [ ] **Step 2:** Rodar. Esperado: FAIL.
- [ ] **Step 3:** Implementar. MAD = mediana de |x − mediana|. Se MAD = 0, usar a regra `qtd > 5 × mediana`.
- [ ] **Step 4:** Rodar. Esperado: PASS.
- [ ] **Step 5:** Commit: `feat: cálculos do indicador de cancelados (mensal, semanal, diário, canal, motivo)`.

### Task 6: Exportação JSON, relatório de qualidade e comando

**Files:**
- Create: `src/indicators/export/__init__.py`, `src/indicators/export/json_echarts.py`, `src/indicators/export/qualidade.py`, `src/indicators/cli.py`
- Modify: `src/indicators/__main__.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: Tasks 2–5
- Produces: `gerar_cancelados(csv: Path, saida: Path = Path("outputs/cancelados")) -> dict[str, Path]`, que grava `kpi_resumo.json, taxa_mensal.json, faixas_mensal.json, faixas_semanal.json, faixas_diario.json, canal.json, motivos.json, diario.json, relatorio_qualidade.md`. Cada JSON tem a forma `{"meta": {data_ref, gerado_em, arquivo_origem, versao_regras: "1.0", sla: 2.0}, "dados": ...}`, com `ensure_ascii=False` e indentação 2. Comando de terminal: `py -m indicators cancelados <csv> [--saida DIR]`, que encerra com código 0 e mostra o resumo em uma linha.

- [ ] **Step 1:** Escrever os testes, com um CSV sintético de 6 linhas via `csv_wms`:
  - `test_gera_todos_os_arquivos`: os 9 arquivos existem.
  - `test_json_sem_dados_pessoais`: nenhum JSON contém os textos `"Destinatário"`, `"CNPJ"`, `"Nota Fiscal"`, nem o nome do destinatário da fixture.
  - `test_total_reconcilia`: `kpi_resumo.dados.cancelados` é igual ao número de linhas CANCELADO, Springer, com canal, sem "teste" e com cadastro a partir de mar/26 no CSV.
  - `test_relatorio_qualidade_lista_exclusoes`: o `.md` mostra cada chave de `exclusoes` com seu número e `duplicadas_removidas`.
  - `test_cli`: `subprocess.run([sys.executable,"-m","indicators","cancelados",csv,"--saida",tmp])` retorna 0.
- [ ] **Step 2:** Rodar. Esperado: FAIL.
- [ ] **Step 3:** Implementar, usando `argparse` no CLI e só a biblioteca padrão para JSON e Markdown.
- [ ] **Step 4:** Rodar `py -m pytest -v` e `py -m ruff check src tests`. Esperado: tudo PASS e sem avisos.
- [ ] **Step 5:** Commit: `feat: exportação JSON para ECharts, relatório de qualidade e comando`.

### Task 7: Execução com dados reais, documentação e entrega

**Files:**
- Create: `docs/contrato-dados-cancelados.md`, `outputs/cancelados/*` (gerados)
- Modify: `README.md`, `prototipo/dashboard-cancelados.html` (passar a ler a mesma forma `dados` dos JSON é opcional; não é obrigatório)

- [ ] **Step 1:** Rodar `py -m indicators cancelados data/raw/Exportacao_1796405760576.csv`. Esperado (números da prévia aprovada): `pedidos=250996`, `cancelados=3094`, `taxa=1.23`; mai/26 `taxa=4.43`; out/26 `taxa=2.08`; LOJAS PA RAC `taxa=2.99`; 20/05/2026 marcado como `evento`. Se algo divergir, parar e investigar antes de seguir (superpowers:systematic-debugging).
- [ ] **Step 2:** Escrever `docs/contrato-dados-cancelados.md`: um quadro por arquivo JSON com campo, tipo, descrição e exemplo, e qual gráfico da prévia usa cada arquivo.
- [ ] **Step 3:** README: o que é o projeto, as tecnologias (Python 3.12, pandas, pandera, PyYAML, pytest, ruff, ECharts no frontend), como instalar, como atualizar mês a mês (exportar do WMS → salvar em `data/raw/` → rodar o comando → commit dos `outputs/`), as regras do indicador (link para o desenho) e a estrutura de pastas.
- [ ] **Step 4:** `git status`: confirmar que nenhum `.csv`/`.xlsx` está listado. Rodar `py -m pytest -v`. Esperado: PASS.
- [ ] **Step 5:** Commit: `docs: README, contrato de dados e primeira geração dos indicadores`.
- [ ] **Step 6:** **Pedir o OK do usuário** e então fazer `git push -u origin feature/indicador-cancelados`. O PR para `WarehouseMGKPIs/Indicators` só com um novo OK.
