# Backend de dados — guia de uso (pt-BR)

Indicadores logísticos do CD da **Midea Carrier** operado pela **Buiatte**, para a gerência e a diretoria acompanharem o ritmo operacional com números concretos.

- **Frontend** (Nuxt + Chart.js, pasta `frontend/`): Rafael.
- **Backend de dados** (este código): tratamento das bases do Sênior WMS, do SAP e das planilhas do SharePoint, e geração dos arquivos que alimentam os gráficos.

## Indicadores disponíveis

| Indicador | Fonte | Frequência | Meta | Saída |
|---|---|---|---|---|
| Cancelamentos no WMS: tempo entre integração e cancelamento (D0, D1, D2…) | Sênior WMS: Controle de Nota Fiscal | Mensal (com semanal e diária) | < 2% | `outputs/cancelados/` |

Regras completas: [desenho do indicador](superpowers/specs/2026-12-04-indicador-cancelados-design.md).
Campos dos arquivos: [contrato de dados](contrato-dados-cancelados.md).
Prévia visual: `../prototipo/dashboard-cancelados.html`.

## Tecnologias

| Tecnologia | Para quê |
|---|---|
| Python 3.12 | Linguagem do backend |
| pandas 3 | Leitura, tratamento e cruzamento das bases |
| pandera | Validação das colunas da exportação: o processo para com uma mensagem clara se o formato mudar |
| PyYAML | Regras editáveis (categorias de motivo de cancelamento) |
| pytest | Testes automáticos das regras de negócio, com dados fictícios |
| ruff | Padronização e checagem do código |
| Git / GitHub | Versionamento (repositório `WarehouseMGKPIs/Indicators`) |
| Nuxt + Chart.js | Frontend do dashboard e gráficos (e a prévia, com chartjs-plugin-datalabels) |

## Instalação (uma vez)

Precisa do Python 3.12 ou mais novo (`winget install Python.Python.3.13`). Depois, na pasta do projeto:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
```

Nos comandos abaixo, `py` pode ser trocado por `.venv\Scripts\python`.

## Bases de Recebimento (Fase 0: leitura e histórico)

1. Salve as extrações em `data/raw/recebimento/`, com qualquer nome e qualquer número de linhas. Se possível, ponha a data no nome (`ZMM213 Manaus 2026-12-16.xlsx`).
2. Rode:

```powershell
py -m indicators recebimento
```

- O comando reconhece sozinho cada arquivo (ZMM336, ZMM213, ZMM067, Embalagem do WMS) pelos nomes das colunas. A linha de cabeçalho pode estar em qualquer lugar nas primeiras 20 linhas.
- Cada base vai para o histórico em `data/historico/<fonte>.parquet` (fora do Git). A ZMM213 e a ZMM067 guardam **uma foto por dia de extração**. A ZMM336 e o cadastro guardam a versão mais recente de cada linha. Rodar de novo com os mesmos arquivos não duplica nada.
- Data da extração: a do cabeçalho do relatório SAP; se não houver, a do nome do arquivo; se não houver, a data de modificação do arquivo.
- Saídas: `outputs/recebimento/relatorio_qualidade_fontes.md` (o que foi lido e descartado, e por quê) e `outputs/recebimento/fontes.json`.
- Arquivo não reconhecido não interrompe os outros. O relatório diz quais colunas faltaram.

Para analisar uma base nova antes de configurá-la:

```powershell
py -m indicators perfil "caminho\da\base.xlsx"
```

Uma fonte nova é um YAML em `config/fontes/`, sem código novo de leitura: colunas, nomes na extração, tipo (`texto`, `codigo`, `inteiro`, `decimal`, `data`), obrigatórias, chave e modo de histórico.

## Atualização do indicador de Cancelados

1. No Sênior WMS, abra **Controle de Nota Fiscal** e exporte **todas as notas** em CSV, desde o início do CD. Não filtre por Série nem por Status.
2. Salve o arquivo em `data/raw/`. Essa pasta nunca vai para o GitHub, porque o arquivo tem nomes de clientes.
3. Rode o comando com o nome do arquivo exportado:

   ```powershell
   py -m indicators cancelados data/raw/Exportacao_XXXX.csv
   ```

   O comando pode ser rodado de qualquer pasta: os arquivos sempre vão para `outputs/cancelados/` do projeto. Se a exportação vier vazia, filtrada ou com datas que o comando não reconhece (por exemplo, depois de salvar pelo Excel), ele **para com uma mensagem explicando o problema e não altera nada**.

4. Confira `outputs/cancelados/relatorio_qualidade.md`, que mostra o que foi lido, filtrado e marcado como evento.
5. Faça o commit da pasta `outputs/cancelados/`.

Para ajustar as categorias de motivo, edite `config/motivos_cancelamento.yaml` e rode o comando de novo.

## Regras principais do indicador de Cancelados

- Só o depositante **SPRINGER CARRIER LTDA**.
- Pedido = nota de saída com canal (`Classificação Tipo Pedido`) preenchido.
- Cancelado = `Status = CANCELADO`. O filtro de Série X **não** é usado, porque perde cerca de 2% dos cancelamentos.
- D0, D1… = dias corridos entre a Data de Cadastro e a Data de Cancelamento.
- Taxa do mês = cancelados ÷ pedidos, pelo mês de cadastro, a partir de mar/2026.
- Um mês é **provisório** até 14 dias depois do seu fim.
- Motivo "teste" fica fora. O cancelamento em massa de 20 e 21/05/2026 fica na taxa e aparece como evento.

## Testes

```powershell
py -m pytest
py -m ruff check src tests
```

## Estrutura

```
config/                 regras editáveis (motivos de cancelamento)
config/fontes/          1 YAML por fonte: colunas, tipos, chave, modo de histórico
data/raw/               exportações brutas (fora do Git); recebimento/ é a pasta das bases de recebimento
data/historico/         histórico acumulado das extrações em parquet (fora do Git)
docs/                   desenho, plano e contrato de dados
outputs/cancelados/     JSON para o frontend e relatório de qualidade
prototipo/              prévia visual do dashboard (Chart.js) e o gerador dela
relatorios/             análises das bases
src/indicators/
  sources/              leitor genérico (leitor.py, tipos.py, fontes.py) e leitores antigos por fonte
  historico.py          histórico acumulado/snapshot das extrações
  recebimento.py        processamento das bases de recebimento
  perfil.py             resumo compacto de uma base nova
  kpis/                 regras e cálculos de cada indicador
  export/               gravação dos JSON e do relatório de qualidade
  cli.py                comando de atualização
tests/                  testes automáticos (dados fictícios)
```

Um indicador novo ganha um leitor em `sources/`, se a fonte for nova, e um módulo em `kpis/`, reaproveitando a exportação e o relatório de qualidade.
