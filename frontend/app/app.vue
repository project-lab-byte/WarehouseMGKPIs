<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'
import { fmtBRL, fmtCompact, fmtDate, fmtInt, fmtPct } from '~/composables/format'
import { type IndicatorStatus, indicatorAreas } from './data/indicator-catalog'

useSeoMeta({ title: 'WarehouseMGKPIs · Extrema DC' })

const catalog = indicatorAreas.flatMap(area =>
  area.indicators.map(indicator => ({ ...indicator, status: (indicator.status ?? 'awaiting') as IndicatorStatus, areaId: area.id, areaTitle: area.title })),
)
const INBOUND = new Set(indicatorAreas.find(a => a.id === 'inbound')!.indicators.map(i => i.id))

const indicatorId = ref<string | null>(null)
const indicator = computed(() => catalog.find(item => item.id === indicatorId.value))
const openAreas = ref(new Set(['cancellations', 'inbound', 'data']))
const menuOpen = ref(false)
const pageHeading = useTemplateRef<HTMLElement>('pageHeading')

function fromHash() {
  const id = decodeURIComponent(location.hash.slice(1))
  indicatorId.value = catalog.some(i => i.id === id) ? id : null
  const area = indicator.value?.areaId
  if (area) openAreas.value.add(area)
}

async function select(id: string | null) {
  history.replaceState(null, '', id ? `#${id}` : location.pathname + location.search)
  indicatorId.value = id
  menuOpen.value = false
  window.scrollTo({ top: 0 })
  await nextTick()
  pageHeading.value?.focus()
}

function toggleArea(id: string) {
  const s = new Set(openAreas.value)
  if (s.has(id)) s.delete(id)
  else s.add(id)
  openAreas.value = s
}

onMounted(() => {
  fromHash()
  window.addEventListener('hashchange', fromHash)
})

const countByStatus = (status: IndicatorStatus) => catalog.filter(i => i.status === status && i.areaId !== 'data').length

// Home: números principais
interface CancResumo { taxa: number, cancelados: number, pedidos: number, data_ref: string }
interface RecResumo { realizado: { unidades: number, nfs: number, custo_por_unidade: number | null, cobertura_cubagem_pct: number | null }, transito: { nfs: number, acima_90: number }, importacao: { unidades: number, atrasados: { unidades: number } } }
const { data: canc } = useKpiData<CancResumo>('cancelados/kpi_resumo.json')
const { data: rec } = useKpiData<RecResumo>('recebimento/kpi_resumo.json')

const statusLabel: Record<IndicatorStatus, string> = { live: 'Validated', partial: 'Provisional', awaiting: 'Awaiting data' }
</script>

<template>
  <div class="workspace" :class="{ 'menu-open': menuOpen }">
    <aside class="sidebar" aria-label="Dashboard navigation">
      <div class="brand">
        <button class="brand-button" type="button" @click="select(null)">
          <span class="brand-mark" aria-hidden="true">W</span>
          <span><strong>WarehouseMGKPIs</strong><small>Extrema Distribution Center</small></span>
        </button>
        <button class="menu-toggle" type="button" :aria-expanded="menuOpen" aria-label="Menu" @click="menuOpen = !menuOpen">☰</button>
      </div>

      <nav class="nav">
        <button class="nav-item home" type="button" :aria-current="indicatorId === null ? 'page' : undefined" @click="select(null)">Overview</button>
        <div v-for="area in indicatorAreas" :key="area.id" class="nav-area">
          <button class="nav-area-title" type="button" :aria-expanded="openAreas.has(area.id)" @click="toggleArea(area.id)">
            {{ area.title }}<span aria-hidden="true">{{ openAreas.has(area.id) ? '−' : '+' }}</span>
          </button>
          <div v-show="openAreas.has(area.id)">
            <button
              v-for="item in area.indicators" :key="item.id" class="nav-item" type="button"
              :aria-current="indicatorId === item.id ? 'page' : undefined" @click="select(item.id)"
            >
              <span class="dot" :data-status="item.status ?? 'awaiting'" aria-hidden="true" />{{ item.title }}
            </button>
          </div>
        </div>
      </nav>
      <p class="legend"><span class="dot" data-status="live" /> validated <span class="dot" data-status="partial" /> provisional <span class="dot" data-status="awaiting" /> awaiting data</p>
    </aside>

    <main class="content">
      <header class="page-header">
        <p>{{ indicator ? indicator.areaTitle : 'Warehouse MG KPIs · Extrema Distribution Center' }}</p>
        <h1 ref="pageHeading" tabindex="-1">{{ indicator ? indicator.title : 'Operations overview' }}</h1>
        <span v-if="indicator" class="chip" :data-status="indicator.status">{{ statusLabel[indicator.status] }}</span>
      </header>

      <template v-if="indicator">
        <ViewsCanceledOrdersView v-if="indicator.id === 'canceled-orders'" />
        <ViewsInboundView v-else-if="INBOUND.has(indicator.id)" :indicator-id="indicator.id" />
        <ViewsDataSourcesView v-else-if="indicator.id === 'data-sources'" />
        <div v-else class="empty-state">
          <div><h3>Awaiting data source</h3><p>This indicator will show results once its source and calculation are confirmed with the operation.</p></div>
        </div>
      </template>

      <section v-else class="view">
        <StatusNote status="partial" title="Work in progress · shared for validation">
          <p>Indicators are added area by area as each data source and rule is confirmed with the operation. Provisional numbers may still change. {{ countByStatus('live') }} validated · {{ countByStatus('partial') }} provisional · {{ countByStatus('awaiting') }} awaiting data.</p>
        </StatusNote>

        <div class="tiles">
          <button v-if="canc" class="tile-link" type="button" @click="select('canceled-orders')">
            <StatTile label="Cancellation rate" :value="fmtPct(canc.dados.taxa)" :sub="`SLA < 2% · as of ${fmtDate(canc.dados.data_ref)}`" :tone="canc.dados.taxa > 2 ? 'bad' : 'good'" />
          </button>
          <template v-if="rec">
            <button class="tile-link" type="button" @click="select('actual-vs-planned-inbound')">
              <StatTile label="Received units" :value="fmtInt(rec.dados.realizado.unidades)" :sub="`${fmtInt(rec.dados.realizado.nfs)} invoices · provisional`" />
            </button>
            <button class="tile-link" type="button" @click="select('cost-per-unit-received')">
              <StatTile label="Cost per unit received" :value="fmtBRL(rec.dados.realizado.custo_por_unidade)" :sub="`cubage coverage ${fmtPct(rec.dados.realizado.cobertura_cubagem_pct)}`" />
            </button>
            <button class="tile-link" type="button" @click="select('in-transit-aging')">
              <StatTile label="Invoices in transit" :value="fmtInt(rec.dados.transito.nfs)" :sub="`${rec.dados.transito.acima_90} above 90 days`" :tone="rec.dados.transito.acima_90 ? 'warn' : 'neutral'" />
            </button>
            <button class="tile-link" type="button" @click="select('import-pipeline')">
              <StatTile label="Import pipeline" :value="`${fmtCompact(rec.dados.importacao.unidades)} units`" :sub="`${fmtInt(rec.dados.importacao.atrasados.unidades)} units overdue`" />
            </button>
          </template>
        </div>

        <div class="area-grid">
          <div v-for="area in indicatorAreas.filter(a => a.id !== 'data')" :key="area.id" class="area-card">
            <h2>{{ area.title }}</h2>
            <button v-for="item in area.indicators" :key="item.id" type="button" class="area-item" @click="select(item.id)">
              <span class="dot" :data-status="item.status ?? 'awaiting'" aria-hidden="true" />{{ item.title }}
            </button>
          </div>
        </div>
      </section>
    </main>
  </div>
</template>

<style>
:root {
  color-scheme: light;
  --font: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  --page: #f4f6f9;
  --surface-1: #ffffff;
  --text-primary: #191919;
  --text-secondary: #5f6670;
  --text-muted: #8a9099;
  --border: rgba(11, 11, 11, 0.09);
  --grid: #e9ebef;
  --side: #0d2b4e;
  --side-ink: #d7e3f2;
  --side-active: #1a4a80;
  --good-text: #006c10;
  --bad-text: #b42324;
  --shadow: 0 1px 2px rgba(16, 24, 40, 0.04), 0 1px 3px rgba(16, 24, 40, 0.06);
  --radius: 12px;
  font-family: var(--font);
  color: var(--text-primary);
  background: var(--page);
}
* { box-sizing: border-box; }
body { margin: 0; }
button, input { font: inherit; }
:focus-visible { outline: 2px solid #257de0; outline-offset: 2px; }

.workspace { display: grid; grid-template-columns: 264px minmax(0, 1fr); min-height: 100dvh; }

.sidebar {
  position: sticky; top: 0; display: flex; flex-direction: column; height: 100dvh; overflow-y: auto;
  padding: 16px 12px; background: var(--side); color: var(--side-ink);
}
.brand { display: flex; align-items: center; justify-content: space-between; margin-bottom: 18px; }
.brand-button { display: flex; align-items: center; gap: 10px; padding: 4px; border: 0; background: none; color: #fff; text-align: left; cursor: pointer; }
.brand-mark { display: grid; width: 34px; height: 34px; place-items: center; border-radius: 9px; background: #257de0; font-weight: 800; }
.brand-button strong { display: block; font-size: 15px; letter-spacing: -0.01em; }
.brand-button small { display: block; color: #9fb6d1; font-size: 11.5px; }
.menu-toggle { display: none; border: 0; background: none; color: #fff; font-size: 22px; cursor: pointer; }

.nav { display: flex; flex-direction: column; gap: 2px; }
.nav-area { margin-top: 10px; }
.nav-area-title {
  display: flex; width: 100%; justify-content: space-between; padding: 6px 10px; border: 0; background: none;
  color: #8fa9c7; font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; cursor: pointer;
}
.nav-item {
  display: flex; width: 100%; align-items: center; gap: 9px; padding: 7px 10px; border: 0; border-radius: 8px;
  background: none; color: var(--side-ink); font-size: 13.5px; text-align: left; cursor: pointer;
}
.nav-item:hover { background: #143a66; }
.nav-item[aria-current='page'] { background: var(--side-active); color: #fff; font-weight: 600; }
.nav-item.home { font-weight: 600; }
.legend { margin: auto 0 0; padding: 14px 8px 0; color: #8fa9c7; font-size: 11px; line-height: 1.8; }

.dot { display: inline-block; flex: none; width: 8px; height: 8px; border-radius: 50%; background: #6b7a8c; }
.dot[data-status='live'] { background: #0aac23; }
.dot[data-status='partial'] { background: #fbb315; }
.legend .dot { margin: 0 3px 0 6px; }

.content { width: 100%; min-width: 0; max-width: 1480px; margin-inline: auto; padding: clamp(18px, 2.6vw, 36px); }
.page-header { position: relative; margin-bottom: 18px; }
.page-header p { margin: 0 0 4px; color: var(--text-secondary); font-size: 13px; }
.page-header h1 { width: fit-content; margin: 0; font-size: clamp(22px, 2.6vw, 30px); letter-spacing: -0.03em; }
.chip { display: inline-block; margin-top: 8px; padding: 3px 10px; border-radius: 99px; background: #eef1f4; color: var(--text-secondary); font-size: 12px; font-weight: 600; }
.chip[data-status='live'] { background: #e5f6e8; color: var(--good-text); }
.chip[data-status='partial'] { background: #fff4d6; color: #8a5a00; }

.view { display: flex; flex-direction: column; gap: 16px; }
.view > .status-note { margin: 0; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; }
.tile-link { padding: 0; border: 0; background: none; text-align: left; cursor: pointer; }
.tile-link:hover .stat-tile { border-color: #9dc8f7; }
.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.grid-2.wide-left { grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); }

.area-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 12px; }
.area-card { padding: 14px 16px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-1); box-shadow: var(--shadow); }
.area-card h2 { margin: 0 0 8px; font-size: 14px; }
.area-item { display: flex; width: 100%; align-items: center; gap: 8px; padding: 5px 2px; border: 0; background: none; color: var(--text-primary); font-size: 13.5px; text-align: left; cursor: pointer; }
.area-item:hover { color: #0b5cad; }

.empty-state { display: grid; min-height: 220px; place-items: center; padding: 20px; border: 1px dashed #c6d0db; border-radius: var(--radius); background: #fafbfc; text-align: center; }
.empty-state h3 { margin: 0; font-size: 16px; }
.empty-state p { max-width: 360px; margin: 8px auto 0; color: var(--text-secondary); }
.loading { color: var(--text-muted); }

@media (max-width: 1000px) {
  .grid-2, .grid-2.wide-left { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 760px) {
  .workspace { grid-template-columns: minmax(0, 1fr); }
  .sidebar { position: sticky; z-index: 5; height: auto; max-height: 100dvh; padding: 10px 12px; }
  .brand { margin: 0; }
  .menu-toggle { display: block; }
  .sidebar .nav, .sidebar .legend { display: none; }
  .menu-open .sidebar .nav, .menu-open .sidebar .legend { display: flex; }
  .menu-open .sidebar .legend { display: block; }
}
</style>
