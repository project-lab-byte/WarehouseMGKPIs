<script setup lang="ts">
import type { ChartConfiguration } from 'chart.js'
import { computed } from 'vue'
import { fmtDate, fmtDec, fmtInt, fmtMonth, fmtPct, palette } from '~/composables/format'

interface Resumo { pedidos: number, cancelados: number, taxa: number, ate_d1_pct: number, mediana_dias: number, p90_dias: number, meses_fora_sla: number, meses_fechados: number, data_ref: string }
interface Mes { mes: string, pedidos: number, cancelados: number, taxa: number, acima_sla: boolean, provisorio: boolean }
interface Faixa { periodo: string, total: number, pct: Record<string, number> }
interface Motivo { motivo: string, qtd: number, pct: number }
interface Canal { canal: string, pedidos: number, cancelados: number, taxa: number }

const { data: resumo } = useKpiData<Resumo>('cancelados/kpi_resumo.json')
const { data: mensal } = useKpiData<Mes[]>('cancelados/taxa_mensal.json')
const { data: faixas } = useKpiData<Faixa[]>('cancelados/faixas_mensal.json')
const { data: motivos } = useKpiData<Motivo[]>('cancelados/motivos.json')
const { data: canais } = useKpiData<Canal[]>('cancelados/canal.json')

const sla = computed(() => Number(resumo.value?.meta.sla ?? 2))
const r = computed(() => resumo.value?.dados)
const FAIXAS = ['D0', 'D1', 'D2', 'D3', 'D4', 'D5+']
const coresFaixa = [palette.s1, '#5a9ff0', palette.s3, palette.s4, palette.s2, palette.critical]

const taxaConfig = computed<ChartConfiguration | null>(() => {
  const m = mensal.value?.dados
  if (!m) return null
  return {
    type: 'bar',
    data: {
      labels: m.map(x => fmtMonth(x.mes)),
      datasets: [
        { type: 'bar', label: 'Cancellation rate', data: m.map(x => x.taxa), yAxisID: 'y',
          backgroundColor: m.map(x => (x.provisorio ? palette.neutral : x.acima_sla ? palette.critical : palette.s1)) },
        { type: 'line', label: `SLA ${sla.value}%`, data: m.map(() => sla.value), yAxisID: 'y',
          borderColor: palette.s4, borderDash: [6, 4], pointRadius: 0 },
      ],
    },
    options: {
      scales: { y: { beginAtZero: true, ticks: { callback: v => `${v}%` } }, x: { grid: { display: false } } },
      plugins: { tooltip: { callbacks: { afterBody: items => {
        const x = m[items[0]!.dataIndex]!
        return [`Orders: ${fmtInt(x.pedidos)}`, `Canceled: ${fmtInt(x.cancelados)}`, x.provisorio ? 'Open month (provisional)' : '']
      } } } },
    },
  }
})

const faixasConfig = computed<ChartConfiguration | null>(() => {
  const f = faixas.value?.dados
  if (!f) return null
  return {
    type: 'bar',
    data: {
      labels: f.map(x => fmtMonth(x.periodo)),
      datasets: FAIXAS.map((k, i) => ({ label: k, data: f.map(x => x.pct[k] ?? 0), backgroundColor: coresFaixa[i] })),
    },
    options: {
      scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, max: 100, ticks: { callback: v => `${v}%` } } },
      plugins: { tooltip: { callbacks: { label: i => `${i.dataset.label}: ${fmtPct(i.parsed.y)}` } } },
    },
  }
})

const motivosConfig = computed<ChartConfiguration | null>(() => {
  const m = motivos.value?.dados
  if (!m) return null
  return {
    type: 'bar',
    data: { labels: m.map(x => x.motivo), datasets: [{ label: 'Cancellations', data: m.map(x => x.qtd), backgroundColor: palette.s1 }] },
    options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: i => `${fmtInt(i.parsed.x)} (${fmtPct(m[i.dataIndex]!.pct)})` } } },
      scales: { y: { grid: { display: false } } } },
  }
})

const canaisConfig = computed<ChartConfiguration | null>(() => {
  const c = canais.value?.dados.filter(x => x.pedidos >= 50)
  if (!c) return null
  return {
    type: 'bar',
    data: { labels: c.map(x => x.canal), datasets: [{ label: 'Cancellation rate', data: c.map(x => x.taxa),
      backgroundColor: c.map(x => (x.taxa > sla.value ? palette.critical : palette.s3)) }] },
    options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: i => {
      const x = c[i.dataIndex]!
      return `${fmtPct(x.taxa)} · ${fmtInt(x.cancelados)} of ${fmtInt(x.pedidos)} orders`
    } } } }, scales: { x: { ticks: { callback: v => `${v}%` } }, y: { grid: { display: false } } } },
  }
})
</script>

<template>
  <div v-if="r" class="view">
    <StatusNote status="live">
      <p>Source: Sênior WMS · Invoice Control export, depositor SPRINGER CARRIER LTDA, from Mar/2026. Rate = canceled ÷ orders by registration month; a month stays provisional for 14 days after it ends. Data as of {{ fmtDate(r.data_ref) }}.</p>
    </StatusNote>

    <div class="tiles">
      <StatTile label="Cancellation rate" :value="fmtPct(r.taxa)" :sub="`SLA below ${sla}%`" :tone="r.taxa > sla ? 'bad' : 'good'" />
      <StatTile label="Canceled orders" :value="fmtInt(r.cancelados)" :sub="`of ${fmtInt(r.pedidos)} orders`" />
      <StatTile label="Canceled by D1" :value="fmtPct(r.ate_d1_pct)" sub="same or next day" />
      <StatTile label="Median days to cancel" :value="fmtDec(r.mediana_dias)" :sub="`P90: ${fmtDec(r.p90_dias)} days`" />
      <StatTile label="Months above SLA" :value="`${r.meses_fora_sla} / ${r.meses_fechados}`" sub="closed months" :tone="r.meses_fora_sla ? 'warn' : 'good'" />
    </div>

    <div class="grid-2">
      <PanelCard title="Monthly cancellation rate" subtitle="Red = above SLA · light blue = open month">
        <ChartBox v-if="taxaConfig" :config="taxaConfig" label="Monthly cancellation rate versus SLA" />
      </PanelCard>
      <PanelCard title="Days from registration to cancellation" subtitle="Share of cancellations by day band">
        <ChartBox v-if="faixasConfig" :config="faixasConfig" label="Cancellations by day band per month" />
      </PanelCard>
      <PanelCard title="Cancellation reasons">
        <ChartBox v-if="motivosConfig" :config="motivosConfig" label="Cancellations by reason" />
      </PanelCard>
      <PanelCard title="Rate by sales channel" subtitle="Channels with 50+ orders">
        <ChartBox v-if="canaisConfig" :config="canaisConfig" label="Cancellation rate by channel" />
      </PanelCard>
    </div>
  </div>
  <p v-else class="loading">Loading…</p>
</template>
