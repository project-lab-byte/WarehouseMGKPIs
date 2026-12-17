<div align="center">

<h1><img src="./warehouse-mg-kpis-logo.png" alt="Warehouse MG KPIs" width="640"></h1>

<p><strong>Operational performance dashboard for the Extrema Distribution Center</strong></p>

<a href="#scope">Scope</a> ·
<a href="#technologies-used">Technologies Used</a> ·
<a href="#how-it-works">How it works</a> ·
<a href="#backend-data-pipeline">Backend</a> ·
<a href="#delivery-plan">Delivery plan</a> ·
<a href="#team">Team</a>

</div>

---

## Overview

Warehouse MG KPIs will bring the Extrema operation's performance indicators into one dashboard. The project will validate how each KPI is calculated and use the existing BI dashboard as the reference for indicator names, abbreviations, and labels.

## Scope

- The initial release covers the Extrema Distribution Center in Minas Gerais, Brazil.
- Development follows the complexity levels in the operational KPI workbook, starting with the simplest indicators.
- Returns is the first group at complexity level 0, followed by Order Cancellations at 0.5 and Receiving at 1. These group names are provisional until checked against the existing BI.
- The dashboard will be in English. Site settings will be in Brazilian Portuguese.

## Technologies Used

| Technology | Role |
| --- | --- |
| <img src="https://cdn.jsdelivr.net/npm/devicon@2.18.0/icons/nuxtjs/nuxtjs-original.svg" alt="" width="24" height="24"> **Nuxt.js** | Frontend, dashboards, and charts |
| <img src="https://cdn.jsdelivr.net/npm/devicon@2.18.0/icons/python/python-original.svg" alt="" width="24" height="24"> **Python** | Backend and KPI calculation logic |
| <img src="https://cdn.jsdelivr.net/npm/devicon@2.18.0/icons/pandas/pandas-original.svg" alt="" width="24" height="24"> **pandas** | Data preparation and KPI calculations |
| **pandera** | Validation of the WMS export columns before any calculation |
| **PyYAML** | Editable business rules (cancellation reason categories) |
| <img src="https://cdn.jsdelivr.net/npm/devicon@2.18.0/icons/pytest/pytest-original.svg" alt="" width="24" height="24"> **pytest** | Automated tests for every KPI rule, using synthetic data only |
| **ruff** | Python linting and code style |
| <img src="https://cdn.jsdelivr.net/npm/devicon@2.18.0/icons/vscode/vscode-original.svg" alt="" width="24" height="24"> **VS Code** | Development editor |

## How it works

For each KPI, the team will confirm the source, calculation, and exceptions. A sample result will be checked against the source data and reviewed before the KPI is added to the dashboard.

## Backend data pipeline

The Python backend reads raw exports (Sênior WMS today; SAP and SharePoint sheets later), applies each KPI's business rules, and writes aggregated JSON files that the dashboard reads. Raw exports stay out of Git because they contain customer data.

| KPI | Source | Output | Status |
| --- | --- | --- | --- |
| Total Canceled Orders (time from order integration to cancellation, D0/D1/D2…; SLA < 2%) | Sênior WMS · Controle de Nota Fiscal export | `outputs/cancelados/*.json` | Calculated and checked against the source export |
| Inbound: actual vs. planned, cost per unit received, import pipeline, in-transit aging | SAP ZMM336, ZMM213, ZMM067 · WMS packaging master | `outputs/recebimento/*.json` | Provisional, under validation with the team |
| Inbound: accuracy, quality, schedule compliance | (data source pending) | — | Awaiting data |

**Dashboard:** https://project-lab-byte.github.io/WarehouseMGKPIs/ (GitHub Pages, rebuilt at every push to `main` by `.github/workflows/pages.yml`).

```powershell
py -m pip install -e ".[dev]"                                   # once
py -m indicators cancelados data/raw/Exportacao_XXXX.csv        # each update
py -m indicators recebimento                                   # receiving bases in data/raw/recebimento
py -m pytest                                                    # tests
```

- Business rules: [`docs/superpowers/specs/2026-12-04-indicador-cancelados-design.md`](docs/superpowers/specs/2026-12-04-indicador-cancelados-design.md)
- JSON fields for the charts: [`docs/contrato-dados-cancelados.md`](docs/contrato-dados-cancelados.md)
- Step-by-step guide (pt-BR): [`docs/backend.md`](docs/backend.md)
- Visual preview with real aggregated data: `prototipo/dashboard-cancelados.html`

```
config/               editable rules (cancellation reasons)
data/raw/             raw exports (git-ignored)
outputs/<kpi>/        JSON consumed by the frontend + data quality report
src/indicators/       sources/ (readers) · kpis/ (rules and calculations) · export/ (JSON) · cli.py
tests/                automated tests (synthetic data)
frontend/             Nuxt dashboard
```

## Delivery plan

| Step | Deliverable |
| --- | --- |
| **Define** | Confirm the KPI scope, data sources, and business rules. |
| **Validate** | Check sample calculations with the operations team, starting with Returns. |
| **Integrate** | Connect validated results to the dashboards and verify the display. |

**Target delivery** · December 20, 2026

## Team

| Owner | Responsibility |
| --- | --- |
| [**Rafa**](https://github.com/rafaslivka) | Frontend, dashboards, and charts |
| [**Fran**](https://github.com/ninowwwup) | Backend and frontend integration |
