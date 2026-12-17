<script setup lang="ts">
import { computed } from 'vue'
import { fmtDate, fmtInt } from '~/composables/format'

interface Fonte { descricao: string, modo_historico: string, ultima_extracao: string | null, linhas_ultima_extracao: number, periodo_ultima_extracao: [string | null, string | null], linhas_historico: number | null, dias_extracao_historico: number | null }
interface Fontes { gerado_em: string, fontes: Record<string, Fonte>, erros: string[] }

const base = useRuntimeConfig().app.baseURL
const { data } = useFetch<Fontes>(`${base}data/recebimento/fontes.json`, { key: 'fontes', server: false })
const { data: canc } = useKpiData<unknown>('cancelados/kpi_resumo.json')
const fontes = computed(() => Object.entries(data.value?.fontes ?? {}))
</script>

<template>
  <div class="view">
    <StatusNote status="live" title="How the numbers are built">
      <ul>
        <li>Analysts export SAP / WMS reports (any number of rows). A Python pipeline recognizes each file by its columns, checks types and keeps a dated history of every extract.</li>
        <li>Transit and import reports are stored as one snapshot per day, so the plan can be compared with what was actually received.</li>
        <li>Only aggregated numbers are published here: no invoice, customer or document numbers.</li>
        <li>Each indicator shows its status: <strong>Validated</strong>, <strong>Provisional</strong> (rules or data still being checked with the operation) or <strong>Awaiting data source</strong>.</li>
      </ul>
    </StatusNote>

    <PanelCard title="Receiving sources" :subtitle="data ? `Last processed ${fmtDate(data.gerado_em)}` : ''">
      <div class="table-wrap">
        <table>
          <thead><tr><th>Source</th><th>Last extract</th><th>Rows</th><th>Period covered</th><th>History</th></tr></thead>
          <tbody>
            <tr v-for="[id, f] in fontes" :key="id">
              <td>{{ f.descricao }}</td>
              <td>{{ fmtDate(f.ultima_extracao) }}</td>
              <td class="num">{{ fmtInt(f.linhas_ultima_extracao) }}</td>
              <td>{{ fmtDate(f.periodo_ultima_extracao[0]) }} – {{ fmtDate(f.periodo_ultima_extracao[1]) }}</td>
              <td>{{ f.modo_historico === 'snapshot' ? `${f.dias_extracao_historico ?? 0} daily snapshot(s)` : 'latest version per row' }}</td>
            </tr>
            <tr v-if="canc">
              <td>Sênior WMS · Invoice Control (cancellations)</td>
              <td>{{ fmtDate(String(canc.meta.data_ref)) }}</td>
              <td class="num">–</td><td>from 01/03/2026</td><td>full export each update</td>
            </tr>
          </tbody>
        </table>
      </div>
    </PanelCard>
  </div>
</template>

<style scoped>
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
th, td { padding: 9px 10px; border-bottom: 1px solid var(--grid); text-align: left; white-space: nowrap; }
th { color: var(--text-secondary); font-weight: 600; font-size: 12.5px; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
</style>
