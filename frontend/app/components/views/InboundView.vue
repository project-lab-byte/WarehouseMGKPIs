<script setup lang="ts">
import type { ChartConfiguration } from 'chart.js'
import { computed } from 'vue'
import { fmtBRL, fmtBRLCompact, fmtCompact, fmtDate, fmtDec, fmtInt, fmtPct, fmtWeek, palette } from '~/composables/format'

const props = defineProps<{ indicatorId: string }>()

interface Agregado { nfs: number, itens: number, unidades: number, m3: number, custo: number, custo_por_unidade: number | null, cobertura_cubagem_pct: number | null, origem?: string, centro?: string, dia?: string, semana?: string }
interface Resumo { realizado: Agregado & { periodo: [string | null, string | null], dias_com_recebimento: number }, transito: { data_foto: string, nfs: number, valor: number, acima_90: number }, importacao: { data_foto: string, itens: number, pos: number, unidades: number, atrasados: { itens: number, unidades: number } } }
interface Realizado { diario: Agregado[], semanal: Agregado[], mensal: Agregado[], por_origem: Agregado[], por_centro: Agregado[] }
interface GrupoTransito { nfs: number, valor: number, faixas: Record<string, number>, origem?: string, centro?: string }
interface Transito { data_foto: string, nfs: number, valor: number, aging_mediano: number, acima_90: number, faixas: { faixa: string, nfs: number, valor: number }[], por_origem: GrupoTransito[], por_centro: GrupoTransito[] }
interface Importacao { data_foto: string, itens: number, pos: number, unidades: number, estagios: { estagio: string, itens: number, unidades: number, pos: number }[], previsao_semanal: { semana: string, itens: number, unidades: number, por_centro: Record<string, number> }[], atrasados: { itens: number, unidades: number }, sem_data: { itens: number, unidades: number }, modal: Record<string, number> }
interface Pvr { semanas: { semana: string, realizado_unidades: number | null, realizado_nfs: number | null, planejado_importacao_unidades: number | null }[], semanas_com_plano: number, fotos_zmm067: number }

const { data: resumo } = useKpiData<Resumo>('recebimento/kpi_resumo.json')
const { data: realizado } = useKpiData<Realizado>('recebimento/realizado.json')
const { data: transito } = useKpiData<Transito>('recebimento/transito.json')
const { data: importacao } = useKpiData<Importacao>('recebimento/importacao.json')
const { data: pvr } = useKpiData<Pvr>('recebimento/planejado_vs_realizado.json')

const r = computed(() => resumo.value?.dados)
const meta = computed(() => resumo.value?.meta as { data_ref: string, tarifa_m3: number, iss_pct: number } | undefined)
const coresCentro: Record<string, string> = { 'e-Commerce': palette.s1, 'Midea Carrier Stores': palette.s3, 'After-sales': palette.s2 }
const corOrigem: Record<string, string> = { Manaus: palette.s1, Canoas: palette.s5, Import: palette.s2, 'Domestic suppliers': palette.s3, 'Other transfers': palette.s6 }

const AWAITING: Record<string, { title: string, how: string, need: string[] }> = {
  'receiving-accuracy': {
    title: 'Receiving Accuracy',
    how: 'Items received with no quantity or quality difference ÷ items on the invoice (NF), plus % of quantity.',
    need: ['WMS receiving check export (invoice quantity × counted quantity per item), or', 'confirmation that SAP ZMM336 "Qty sent / pending" is the counted quantity'],
  },
  'receiving-quality': {
    title: 'Receiving Quality',
    how: 'Damaged volumes ÷ received volumes.',
    need: ['Damage / occurrence log at receiving (WMS, SAP blocked-stock movement or team spreadsheet)'],
  },
  'receiving-schedule-compliance': {
    title: 'Receiving Schedule Compliance',
    how: 'Vehicles that arrived within the booked window ÷ vehicles booked (plus no-shows).',
    need: ['Booking list with date/time (Manaus: carrier platform · Canoas and imports: e-mail)', 'Actual arrival time (gate or WMS check-in)'],
  },
}

// ------------------------------------------------------------------ actual vs planned
const pvrConfig = computed<ChartConfiguration | null>(() => {
  const s = pvr.value?.dados.semanas
  if (!s?.length) return null
  const comReal = s.filter(x => x.realizado_unidades != null).map(x => x.semana)
  const inicio = comReal[0] ?? s[0]!.semana
  const janela = s.filter(x => x.semana >= inicio).slice(0, 16)
  return {
    type: 'bar',
    data: {
      labels: janela.map(x => fmtWeek(x.semana)),
      datasets: [
        { label: 'Received units (ZMM336)', data: janela.map(x => x.realizado_unidades), backgroundColor: palette.s1 },
        { label: 'Planned import units (ZMM067)', data: janela.map(x => x.planejado_importacao_unidades), backgroundColor: palette.neutral },
      ],
    },
    options: { scales: { x: { grid: { display: false } }, y: { beginAtZero: true, ticks: { callback: v => fmtCompact(Number(v)) } } },
      plugins: { tooltip: { callbacks: { label: i => `${i.dataset.label}: ${fmtInt(i.parsed.y)}` } } } },
  }
})

const realizadoDiarioConfig = computed<ChartConfiguration | null>(() => {
  const d = realizado.value?.dados.diario
  if (!d?.length) return null
  return {
    type: 'bar',
    data: { labels: d.map(x => fmtDate(x.dia)), datasets: [
      { type: 'bar', label: 'Invoices (NF)', data: d.map(x => x.nfs), backgroundColor: palette.s1, yAxisID: 'y' },
      { type: 'line', label: 'Units', data: d.map(x => x.unidades), borderColor: palette.s2, backgroundColor: palette.s2, yAxisID: 'y1' },
    ] },
    options: { scales: { x: { grid: { display: false } }, y: { beginAtZero: true, title: { display: true, text: 'Invoices' } },
      y1: { position: 'right', beginAtZero: true, grid: { drawOnChartArea: false }, title: { display: true, text: 'Units' } } } },
  }
})

// ------------------------------------------------------------------ cost
const custoOrigemConfig = computed<ChartConfiguration | null>(() => {
  const o = realizado.value?.dados.por_origem
  if (!o?.length) return null
  return {
    type: 'bar',
    data: { labels: o.map(x => x.origem!), datasets: [
      { label: 'Cost per unit (R$)', data: o.map(x => x.custo_por_unidade), backgroundColor: o.map(x => corOrigem[x.origem!] ?? palette.s6) },
    ] },
    options: { plugins: { legend: { display: false }, tooltip: { callbacks: { afterLabel: i => {
      const x = o[i.dataIndex]!
      return [`Total cost: ${fmtBRL(x.custo)}`, `Volume: ${fmtDec(x.m3)} m³`, `Units: ${fmtInt(x.unidades)}`, `Units with valid cubage: ${fmtPct(x.cobertura_cubagem_pct)}`]
    } } } }, scales: { x: { grid: { display: false } }, y: { beginAtZero: true, ticks: { callback: v => `R$ ${v}` } } } },
  }
})

const coberturaConfig = computed<ChartConfiguration | null>(() => {
  const o = realizado.value?.dados.por_origem
  if (!o?.length) return null
  return {
    type: 'bar',
    data: { labels: o.map(x => x.origem!), datasets: [
      { label: 'With valid cubage', data: o.map(x => x.cobertura_cubagem_pct ?? 0), backgroundColor: palette.s3 },
      { label: 'Missing / placeholder dimensions', data: o.map(x => 100 - (x.cobertura_cubagem_pct ?? 0)), backgroundColor: '#e3e6ea' },
    ] },
    options: { indexAxis: 'y', scales: { x: { stacked: true, max: 100, ticks: { callback: v => `${v}%` } }, y: { stacked: true, grid: { display: false } } },
      plugins: { tooltip: { callbacks: { label: i => `${i.dataset.label}: ${fmtPct(i.parsed.x)}` } } } },
  }
})

// ------------------------------------------------------------------ in transit
const agingConfig = computed<ChartConfiguration | null>(() => {
  const t = transito.value?.dados
  if (!t?.por_centro.length) return null
  const faixas = t.faixas.map(f => f.faixa)
  return {
    type: 'bar',
    data: { labels: faixas.map(f => `${f} days`), datasets: t.por_centro.map(c => ({
      label: c.centro!, data: faixas.map(f => c.faixas[f] ?? 0), backgroundColor: coresCentro[c.centro!] ?? palette.s6,
    })) },
    options: { scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, beginAtZero: true, ticks: { precision: 0 }, title: { display: true, text: 'Invoices in transit' } } } },
  }
})

const agingValorConfig = computed<ChartConfiguration | null>(() => {
  const f = transito.value?.dados.faixas
  if (!f?.length) return null
  return {
    type: 'doughnut',
    data: { labels: f.map(x => `${x.faixa} days`), datasets: [{ data: f.map(x => x.valor),
      backgroundColor: [palette.s3, palette.s1, palette.s4, palette.critical], borderWidth: 2, borderColor: '#fff' }] },
    options: { cutout: '62%', plugins: { tooltip: { callbacks: { label: i => `${i.label}: ${fmtBRLCompact(Number(i.raw))}` } } } },
  }
})

// ------------------------------------------------------------------ imports
const estagiosConfig = computed<ChartConfiguration | null>(() => {
  const e = importacao.value?.dados.estagios
  if (!e?.length) return null
  return {
    type: 'bar',
    data: { labels: e.map(x => x.estagio), datasets: [{ label: 'Units', data: e.map(x => x.unidades),
      backgroundColor: [palette.s6, palette.s1, palette.s5, palette.s4, palette.s3, palette.good] }] },
    options: { plugins: { legend: { display: false }, tooltip: { callbacks: { label: i => {
      const x = e[i.dataIndex]!
      return [`Units: ${fmtInt(x.unidades)}`, `PO items: ${fmtInt(x.itens)}`, `POs: ${fmtInt(x.pos)}`]
    } } } }, scales: { x: { grid: { display: false } }, y: { beginAtZero: true, ticks: { callback: v => fmtCompact(Number(v)) } } } },
  }
})

const previsaoConfig = computed<ChartConfiguration | null>(() => {
  const p = importacao.value?.dados.previsao_semanal
  if (!p?.length) return null
  const centros = [...new Set(p.flatMap(x => Object.keys(x.por_centro)))].sort()
  return {
    type: 'bar',
    data: { labels: p.map(x => fmtWeek(x.semana)), datasets: centros.map(c => ({
      label: c, data: p.map(x => x.por_centro[c] ?? 0), backgroundColor: coresCentro[c] ?? palette.s6,
    })) },
    options: { scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, beginAtZero: true, ticks: { callback: v => fmtCompact(Number(v)) } } },
      plugins: { tooltip: { callbacks: { label: i => `${i.dataset.label}: ${fmtInt(i.parsed.y)} units` } } } },
  }
})

const proximas4 = computed(() => importacao.value?.dados.previsao_semanal.slice(0, 4).reduce((s, x) => s + x.unidades, 0) ?? null)
</script>

<template>
  <div v-if="AWAITING[props.indicatorId]" class="view">
    <StatusNote status="awaiting">
      <p>{{ AWAITING[props.indicatorId]!.how }}</p>
      <p style="margin-top: 6px">What the calculation still needs:</p>
      <ul><li v-for="n in AWAITING[props.indicatorId]!.need" :key="n">{{ n }}</li></ul>
    </StatusNote>
    <div class="empty-state"><div><h3>No data source yet</h3><p>This tab fills in as soon as the source above is shared and validated.</p></div></div>
  </div>

  <div v-else-if="r && meta" class="view">
    <!-- ============================== Actual vs planned -->
    <template v-if="indicatorId === 'actual-vs-planned-inbound'">
      <StatusNote status="partial">
        <ul>
          <li>Actual = SAP ZMM336 (goods receipt, mvt 101). The current extract covers {{ r.realizado.dias_com_recebimento }} posting days ({{ fmtDate(r.realizado.periodo[0]) }} to {{ fmtDate(r.realizado.periodo[1]) }}): a full month is needed to validate.</li>
          <li>Planned (imports) = ZMM067 expected factory delivery, frozen from the snapshot taken <em>before</em> each week. Real plan × actual comparison starts after the first full week of daily snapshots.</li>
          <li>Planned (Manaus/Canoas transfers, ZMM213) still needs the expected arrival date (booking or standard lead time). Canoas extract not received yet.</li>
        </ul>
      </StatusNote>
      <div class="tiles">
        <StatTile label="Received invoices (NF)" :value="fmtInt(r.realizado.nfs)" :sub="`${fmtInt(r.realizado.itens)} items`" />
        <StatTile label="Received units" :value="fmtInt(r.realizado.unidades)" :sub="`${fmtDec(r.realizado.m3)} m³ (valid cubage only)`" />
        <StatTile label="Import units due · next 4 weeks" :value="fmtInt(proximas4)" sub="ZMM067 expected delivery" />
        <StatTile label="Import units overdue" :value="fmtInt(r.importacao.atrasados.unidades)" :sub="`${fmtInt(r.importacao.atrasados.itens)} PO items past expected date`" tone="warn" />
        <StatTile label="Domestic invoices in transit" :value="fmtInt(r.transito.nfs)" :sub="`${fmtBRLCompact(r.transito.valor)} · snapshot ${fmtDate(r.transito.data_foto)}`" />
      </div>
      <div class="grid-2">
        <PanelCard title="Weekly received vs planned units" subtitle="Received (ZMM336) and import plan (ZMM067) by ISO week">
          <ChartBox v-if="pvrConfig" :config="pvrConfig" label="Weekly received units versus planned import units" />
        </PanelCard>
        <PanelCard title="Daily receiving" subtitle="Invoices and units posted per day">
          <ChartBox v-if="realizadoDiarioConfig" :config="realizadoDiarioConfig" label="Invoices and units received per day" />
        </PanelCard>
      </div>
    </template>

    <!-- ============================== Cost per unit -->
    <template v-else-if="indicatorId === 'cost-per-unit-received'">
      <StatusNote status="partial">
        <ul>
          <li>Cost = Σ (unit cubage × quantity) × R$ {{ fmtDec(meta.tarifa_m3) }}/m³ (no ISS{{ meta.iss_pct ? ` + ${meta.iss_pct}% ISS` : '' }}). Unit cubage = height × width × length (mm) ÷ 1,000,000,000.</li>
          <li>Dimensions come from the WMS packaging master. Items with placeholder dimensions (1 × 1 × 1 mm) or impossible values are left out, so cost per unit uses only units with valid cubage: <strong>{{ fmtPct(r.realizado.cobertura_cubagem_pct) }}</strong> of received units today.</li>
          <li>To validate: ISS rule, which packaging counts when a product has several, and whether SAP dimensions should replace the WMS master.</li>
        </ul>
      </StatusNote>
      <div class="tiles">
        <StatTile label="Cost per unit received" :value="fmtBRL(r.realizado.custo_por_unidade)" sub="units with valid cubage" />
        <StatTile label="Receiving cost" :value="fmtBRL(r.realizado.custo)" :sub="`${fmtDec(r.realizado.m3)} m³`" />
        <StatTile label="Units received" :value="fmtInt(r.realizado.unidades)" :sub="`${fmtInt(r.realizado.nfs)} invoices`" />
        <StatTile label="Cubage coverage" :value="fmtPct(r.realizado.cobertura_cubagem_pct)" sub="units with valid dimensions" :tone="(r.realizado.cobertura_cubagem_pct ?? 0) < 80 ? 'bad' : 'good'" />
      </div>
      <div class="grid-2">
        <PanelCard title="Cost per unit by origin" subtitle="Hover for total cost, m³ and coverage">
          <ChartBox v-if="custoOrigemConfig" :config="custoOrigemConfig" label="Cost per unit received by origin" />
        </PanelCard>
        <PanelCard title="Cubage coverage by origin" subtitle="Share of units with valid dimensions in the WMS master">
          <ChartBox v-if="coberturaConfig" :config="coberturaConfig" label="Cubage coverage by origin" :height="220" />
        </PanelCard>
      </div>
    </template>

    <!-- ============================== In-transit aging -->
    <template v-else-if="indicatorId === 'in-transit-aging' && transito">
      <StatusNote status="partial">
        <p>SAP ZMM213 · transfer invoices issued by the Manaus plants and not yet received at Extrema (snapshot {{ fmtDate(transito.dados.data_foto) }}). Aging = days since the invoice. Invoices above 90 days likely arrived without posting, or need follow-up. Canoas extract not received yet.</p>
      </StatusNote>
      <div class="tiles">
        <StatTile label="Invoices in transit" :value="fmtInt(transito.dados.nfs)" />
        <StatTile label="Value in transit" :value="fmtBRLCompact(transito.dados.valor)" />
        <StatTile label="Median aging" :value="`${fmtInt(transito.dados.aging_mediano)} days`" />
        <StatTile label="Above 90 days" :value="fmtInt(transito.dados.acima_90)" sub="check with the team" :tone="transito.dados.acima_90 ? 'bad' : 'good'" />
      </div>
      <div class="grid-2 wide-left">
        <PanelCard title="Invoices by aging band and receiving center">
          <ChartBox v-if="agingConfig" :config="agingConfig" label="Invoices in transit by aging band and center" />
        </PanelCard>
        <PanelCard title="Value by aging band">
          <ChartBox v-if="agingValorConfig" :config="agingValorConfig" label="Invoice value in transit by aging band" />
        </PanelCard>
      </div>
    </template>

    <!-- ============================== Import pipeline -->
    <template v-else-if="indicatorId === 'import-pipeline' && importacao">
      <StatusNote status="partial">
        <p>SAP ZMM067 (variant fsilva, import plants B124, B159 and B180), snapshot {{ fmtDate(importacao.dados.data_foto) }}. Stage = latest confirmed milestone (shipment, arrival, DI filed, release, pickup). Weekly forecast uses the expected factory delivery date. To validate: import plant → Extrema center mapping, and items not registered in the WMS.</p>
      </StatusNote>
      <div class="tiles">
        <StatTile label="Import units in pipeline" :value="fmtCompact(importacao.dados.unidades)" :sub="`${fmtInt(importacao.dados.itens)} PO items · ${fmtInt(importacao.dados.pos)} POs`" />
        <StatTile label="Due next 4 weeks" :value="fmtInt(proximas4)" sub="units" />
        <StatTile label="Overdue" :value="fmtInt(importacao.dados.atrasados.unidades)" :sub="`${fmtInt(importacao.dados.atrasados.itens)} items past expected date`" tone="warn" />
        <StatTile label="No expected date" :value="fmtInt(importacao.dados.sem_data.unidades)" :sub="`${fmtInt(importacao.dados.sem_data.itens)} items`" />
      </div>
      <div class="grid-2">
        <PanelCard title="Pipeline by stage" subtitle="Units per latest confirmed milestone">
          <ChartBox v-if="estagiosConfig" :config="estagiosConfig" label="Import units by stage" />
        </PanelCard>
        <PanelCard title="Expected deliveries by week" subtitle="Units by Extrema center, next 12 weeks">
          <ChartBox v-if="previsaoConfig" :config="previsaoConfig" label="Expected import deliveries by week and center" />
        </PanelCard>
      </div>
    </template>
  </div>
  <p v-else class="loading">Loading…</p>
</template>
