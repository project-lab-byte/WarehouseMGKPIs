# Warehouse MG KPIs — guia rápido para o Claude

Indicadores logísticos do CD Extrema (Midea Carrier / Buiatte). O backend em Python lê extrações SAP e WMS e grava JSON. O frontend (Nuxt + Chart.js) lê esses JSON.

## Comandos (Windows)

```powershell
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check src tests
.venv\Scripts\python -m indicators recebimento [pastas]   # padrão data/raw/recebimento
.venv\Scripts\python -m indicators perfil <arquivo>       # resumo das colunas de uma base nova
.venv\Scripts\python -m indicators cancelados <csv>
cd frontend; npm run dev                                   # painel local (copia ../outputs/*/*.json para public/data)
```

Repositório: `origin` = project-lab-byte/WarehouseMGKPIs (público, principal). Commits deste repo usam a identidade `project-lab-byte` (config local), nunca o e-mail pessoal. Push na `main` → `.github/workflows/pages.yml` gera o site estático (Nuxt, `ssr: false`) → https://project-lab-byte.github.io/WarehouseMGKPIs/. Os JSON de `outputs/` precisam estar commitados. No Git Bash, um build local com caminho base precisa de `MSYS_NO_PATHCONV=1 NUXT_APP_BASE_URL=/WarehouseMGKPIs/`. A branch local `historico-completo` guarda o histórico antigo (commits do Rafa) para uma integração futura com o repositório dele: não enviar ao público.

## Convenções

- Código, mensagens e docs em pt-BR. Rótulos do dashboard em inglês.
- **Nunca ler nem colar base bruta**: use `indicators perfil` (economiza tokens). Os dados reais (csv, xlsx, parquet) ficam fora do Git e nunca entram nos testes. Testes usam só dados sintéticos (`tests/recebimento/fabricas_fontes.py` gera arquivos a partir dos YAML).
- Fonte nova = YAML em `config/fontes/` (colunas, nomes, tipo, obrigatoria, chave, historico `acumulado` ou `snapshot`). O leitor genérico (`src/indicators/sources/leitor.py`) acha o cabeçalho, reconhece a fonte e converte os tipos.
- KPI novo = módulo de regra pura em `src/indicators/kpis/`, que lê o histórico (`historico.carregar_historico`). Depois vem o export JSON com contrato em `docs/`.
- Ciclo de cada KPI: spec curta em `docs/superpowers/specs/`, depois testes, cálculo, conferência com amostra real e, por último, o painel. O usuário valida fontes e regras com o time antes de construir.
- pandas 3 com pyarrow: texto é `str` do Arrow. Em série vazia, converta com `.astype(str)` antes de concatenar.

## Onde está o quê

- Plano e análise do Recebimento: `docs/superpowers/plans/2026-12-16-recebimento-plano.md`
- Guia de uso: `docs/backend.md` · Cancelados: `docs/superpowers/specs/2026-12-04-indicador-cancelados-design.md`
- Painel: `frontend/app/app.vue` (shell e home), `components/views/*View.vue` (uma por área), status de cada KPI em `app/data/indicator-catalog.ts` (`live`, `partial`, `awaiting`)
- Regras do Recebimento: `config/recebimento.yaml` · cálculo: `src/indicators/kpis/recebimento.py`
- Referência visual: projeto irmão `../Cockpit Marketplace` (`css/styles.css`, sidebar `#0d2b4e`)

## Economia de tokens (regras de trabalho)

- Uma sessão por tarefa (um KPI, um ajuste de tela). O contexto do projeto está aqui e na memória: não reexplore o repositório.
- Leia só o trecho necessário (`Grep`, `offset/limit`). Edite com `Edit`, sem reescrever arquivos inteiros. Bases brutas: só `indicators perfil`.
- Verificação visual só no fim, e só se pedida: prefira `get_page_text`/`read_page` a prints. Para checar o build, use `npm run generate` e `pytest -q` com a saída filtrada (`| tail`).
- Respostas curtas em pt-BR: o que mudou, o que falta, uma pergunta se houver decisão.
- Não carregue skills de processo longas (brainstorming, writing-plans, TDD do superpowers) para tarefas de rotina. O ciclo deste projeto já está acima.
