<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'
import { fmtBRL, fmtCompact, fmtDate, fmtInt, fmtPct } from '~/composables/format'
import { type IndicatorStatus, indicatorAreas } from './data/indicator-catalog'

useSeoMeta({ title: 'WarehouseMGKPIs · Extrema DC' })

const catalog = indicatorAreas.flatMap(area =>
  area.indicators.map(indicator => ({ ...indicator, status: (indicator.status ?? 'awaiting') as IndicatorStatus, areaId: area.id, areaTitle: area.title })),
)
const baseURL = useRuntimeConfig().app.baseURL
const INBOUND = new Set(indicatorAreas.find(a => a.id === 'inbound')!.indicators.map(i => i.id))

const indicatorId = ref<string | null>(null)
const indicator = computed(() => catalog.find(item => item.id === indicatorId.value))
const openAreas = ref(new Set(['cancellations', 'inbound', 'data']))
const menuOpen = ref(false) // gaveta no celular
const collapsed = ref(false) // trilho de ícones no desktop (fica salvo no navegador)
const flyout = ref<string | null>(null) // área aberta como menu suspenso no modo recolhido
const isMobile = () => window.matchMedia('(max-width: 760px)').matches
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
  flyout.value = null
  window.scrollTo({ top: 0 })
  await nextTick()
  pageHeading.value?.focus()
}

function toggleMenu() {
  if (isMobile()) {
    menuOpen.value = !menuOpen.value
    return
  }
  collapsed.value = !collapsed.value
  flyout.value = null
  localStorage.setItem('wmk-collapsed', collapsed.value ? '1' : '0')
}

function onAreaClick(id: string) {
  if (collapsed.value && !isMobile()) {
    flyout.value = flyout.value === id ? null : id
    return
  }
  toggleArea(id)
}

function closeFlyout(event: MouseEvent) {
  if (flyout.value && !(event.target as HTMLElement).closest('.nav-area')) flyout.value = null
}

function toggleArea(id: string) {
  const s = new Set(openAreas.value)
  if (s.has(id)) s.delete(id)
  else s.add(id)
  openAreas.value = s
}

onMounted(() => {
  collapsed.value = localStorage.getItem('wmk-collapsed') === '1'
  fromHash()
  window.addEventListener('hashchange', fromHash)
  document.addEventListener('click', closeFlyout)
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      flyout.value = null
      menuOpen.value = false
    }
  })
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
  <div class="workspace" :class="{ 'menu-open': menuOpen, collapsed }">
    <div v-if="menuOpen" class="scrim" aria-hidden="true" @click="menuOpen = false" />
    <aside id="sidebar" class="sidebar" aria-label="Dashboard navigation">
      <button class="brand" type="button" title="Overview" @click="select(null)">
        <img class="brand-mark" :src="`${baseURL}favicon.svg`" alt="" width="34" height="34">
        <span class="brand-text"><strong>WarehouseMGKPIs</strong><small>Extrema Distribution Center</small></span>
      </button>

      <nav class="nav">
        <button class="nav-row" type="button" title="Overview" :aria-current="indicatorId === null ? 'page' : undefined" @click="select(null)">
          <AreaIcon name="overview" /><span class="lbl">Overview</span>
        </button>
        <div v-for="area in indicatorAreas" :key="area.id" class="nav-area" :class="{ active: indicator?.areaId === area.id }">
          <button
            class="nav-row" type="button" :title="area.title"
            :aria-expanded="collapsed ? flyout === area.id : openAreas.has(area.id)"
            @click.stop="onAreaClick(area.id)"
          >
            <AreaIcon :name="area.id" /><span class="lbl">{{ area.title }}</span>
            <span class="count lbl">{{ area.indicators.length }}</span>
            <AreaIcon name="chevron" class="chev lbl" :class="{ open: openAreas.has(area.id) }" />
          </button>
          <div v-show="collapsed ? flyout === area.id : openAreas.has(area.id)" class="sub" :class="{ flyout: collapsed }">
            <p v-if="collapsed" class="flyout-title">{{ area.title }}</p>
            <button
              v-for="item in area.indicators" :key="item.id" class="nav-item" type="button"
              :aria-current="indicatorId === item.id ? 'page' : undefined" @click="select(item.id)"
            >
              <span class="dot" :data-status="item.status ?? 'awaiting'" aria-hidden="true" />{{ item.title }}
            </button>
          </div>
        </div>
      </nav>
      <p class="legend lbl"><span class="dot" data-status="live" /> validated <span class="dot" data-status="partial" /> provisional <span class="dot" data-status="awaiting" /> awaiting</p>
    </aside>

    <main class="content">
      <header class="page-header">
        <button class="hamburger" type="button" aria-controls="sidebar" :aria-expanded="!collapsed" title="Collapse / expand menu" @click.stop="toggleMenu">
          <AreaIcon name="menu" />
        </button>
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

.workspace { --side-w: 264px; display: grid; grid-template-columns: var(--side-w) minmax(0, 1fr); min-height: 100dvh; transition: grid-template-columns .2s ease; }
.workspace.collapsed { --side-w: 72px; }

.sidebar {
  position: sticky; top: 0; z-index: 30; display: flex; flex-direction: column; height: 100dvh;
  padding: 14px 12px; background: var(--side); color: var(--side-ink);
}
.workspace:not(.collapsed) .sidebar { overflow-y: auto; }
.brand { display: flex; align-items: center; gap: 10px; margin: 0 0 16px; padding: 4px; border: 0; background: none; color: #fff; text-align: left; cursor: pointer; }
.brand-mark { flex: none; border-radius: 9px; }
.brand-text strong { display: block; font-size: 15px; letter-spacing: -0.01em; white-space: nowrap; }
.brand-text small { display: block; color: #9fb6d1; font-size: 11.5px; white-space: nowrap; }

.nav { display: flex; flex-direction: column; gap: 2px; }
.nav-area { position: relative; }
.nav-row {
  display: flex; width: 100%; align-items: center; gap: 11px; padding: 9px 10px; border: 0; border-radius: 9px;
  background: none; color: var(--side-ink); font-size: 13.5px; font-weight: 550; text-align: left; cursor: pointer;
}
.nav-row:hover { background: #143a66; }
.nav-row[aria-current='page'], .nav-area.active > .nav-row { background: var(--side-active); color: #fff; }
.nav-row .lbl:first-of-type { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.count { padding: 0 7px; border-radius: 99px; background: #ffffff14; color: #9fb6d1; font-size: 11px; font-weight: 600; line-height: 18px; }
.chev { width: 15px !important; height: 15px !important; color: #8fa9c7; transition: transform .15s; }
.chev.open { transform: rotate(90deg); }

.sub { display: flex; flex-direction: column; gap: 1px; margin: 2px 0 6px 20px; padding-left: 10px; border-left: 1px solid #ffffff1f; }
.nav-item {
  display: flex; width: 100%; align-items: center; gap: 9px; padding: 6px 9px; border: 0; border-radius: 7px;
  background: none; color: #c3d3e6; font-size: 13px; text-align: left; cursor: pointer;
}
.nav-item:hover { background: #143a66; color: #fff; }
.nav-item[aria-current='page'] { background: #ffffff1a; color: #fff; font-weight: 600; }
.legend { margin: auto 0 0; padding: 14px 8px 0; color: #8fa9c7; font-size: 11px; line-height: 1.8; }

/* trilho recolhido: só ícones; a área abre como menu suspenso ao lado */
.collapsed .brand { justify-content: center; padding: 4px 0; }
.collapsed .lbl, .collapsed .brand-text { display: none; }
.collapsed .nav-row { justify-content: center; padding: 10px 0; }
.sub.flyout {
  position: absolute; top: 0; left: calc(100% + 10px); z-index: 40; min-width: 250px; margin: 0; padding: 8px;
  border: 1px solid #ffffff14; border-radius: 12px; background: #0f3359; box-shadow: 0 12px 32px rgba(0, 0, 0, .3);
}
.flyout-title { margin: 2px 6px 6px; color: #8fa9c7; font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }

.hamburger {
  display: grid; width: 38px; height: 38px; place-items: center; margin: 0 0 10px; border: 1px solid var(--border);
  border-radius: 10px; background: var(--surface-1); color: var(--text-secondary); cursor: pointer; box-shadow: var(--shadow);
}
.hamburger:hover { color: var(--text-primary); }
.scrim { display: none; }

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
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; }
.tile-link { display: flex; padding: 0; border: 0; background: none; text-align: left; cursor: pointer; }
.tile-link > .stat-tile { flex: 1; }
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
  .workspace, .workspace.collapsed { grid-template-columns: minmax(0, 1fr); }
  .sidebar {
    position: fixed; inset: 0 auto 0 0; width: 270px; overflow-y: auto; transform: translateX(-100%);
    visibility: hidden; transition: transform .2s ease;
  }
  .menu-open .sidebar { transform: none; visibility: visible; box-shadow: 0 0 40px rgba(0, 0, 0, .35); }
  .collapsed .lbl, .collapsed .brand-text { display: revert; }
  .collapsed .nav-row { justify-content: flex-start; padding: 9px 10px; }
  .collapsed .brand { justify-content: flex-start; }
  .scrim { position: fixed; inset: 0; z-index: 20; display: block; background: rgba(13, 43, 78, .35); }
  .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
}
</style>
