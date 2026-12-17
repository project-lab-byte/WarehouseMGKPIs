<script setup lang="ts">
import { Chart } from 'chart.js/auto'
import ChartDataLabels from 'chartjs-plugin-datalabels'
import { useTemplateRef, watch } from 'vue'

const preview = [
  { month: 'May', units: 210, sla: 0.024 },
  { month: 'Jun', units: 260, sla: 0.041 },
  { month: 'Jul', units: 230, sla: 0.032 },
  { month: 'Aug', units: 310, sla: 0.046 },
  { month: 'Sep', units: 280, sla: 0.037 },
]

const unitsColor = '#343D59'
const slaColor = '#4285F4'
const unitsFormat = new Intl.NumberFormat('en-US')
const slaFormat = new Intl.NumberFormat('en-US', {
  style: 'percent',
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})

const canvas = useTemplateRef<HTMLCanvasElement>('returnsCanvas')

watch(canvas, (element, _, onCleanup) => {
  if (!element) return

  const chart = new Chart<'bar' | 'line', number[], string>(element, {
    type: 'bar',
    data: {
      labels: preview.map(row => row.month),
      datasets: [
        {
          type: 'bar',
          label: 'Units',
          data: preview.map(row => row.units),
          yAxisID: 'units',
          backgroundColor: unitsColor,
          maxBarThickness: 64,
          order: 2,
          datalabels: {
            formatter: (value: number) => unitsFormat.format(value),
          },
        },
        {
          type: 'line',
          label: 'SLA Percentage',
          data: preview.map(row => row.sla),
          yAxisID: 'sla',
          borderColor: slaColor,
          backgroundColor: slaColor,
          borderWidth: 3,
          pointRadius: 4,
          tension: 0,
          order: 1,
          datalabels: {
            align: 'bottom',
            offset: 7,
            color: '#B7D5FF',
            font: { size: 11, weight: 'normal' },
            formatter: (value: number) => slaFormat.format(value),
          },
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: 'index', intersect: false },
      layout: { padding: { top: 16 } },
      scales: {
        x: {
          title: { display: true, text: 'Month' },
          grid: { display: false },
        },
        units: {
          axis: 'y',
          position: 'left',
          beginAtZero: true,
          grace: '12%',
          title: { display: true, text: 'Volume of Units' },
          ticks: {
            precision: 0,
            callback: value => unitsFormat.format(Number(value)),
          },
        },
        sla: {
          axis: 'y',
          position: 'right',
          beginAtZero: true,
          grace: '20%',
          title: { display: true, text: 'SLA Percentage' },
          grid: { drawOnChartArea: false },
          ticks: {
            callback: value => slaFormat.format(Number(value)),
          },
        },
      },
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            sort: (first, second) => (first.datasetIndex ?? 0) - (second.datasetIndex ?? 0),
          },
        },
        tooltip: {
          callbacks: {
            label: item => {
              const formatter = item.dataset.yAxisID === 'sla' ? slaFormat : unitsFormat
              const value = item.parsed.y

              return value == null
                ? item.dataset.label ?? ''
                : `${item.dataset.label}: ${formatter.format(value)}`
            },
          },
        },
        datalabels: {
          anchor: 'end',
          align: 'top',
          color: unitsColor,
          font: { size: 11, weight: 'bold' },
        },
      },
    },
    plugins: [ChartDataLabels],
  })

  onCleanup(() => chart.destroy())
}, { flush: 'post' })
</script>

<template>
  <figure class="returns-chart">
    <figcaption>Demonstration data</figcaption>

    <div class="chart-area">
      <canvas
        ref="returnsCanvas"
        role="img"
        aria-label="Monthly returned units and SLA percentage, May to September"
      ></canvas>
    </div>
  </figure>
</template>

<style scoped>
.returns-chart {
  margin: 12px 0 0;
}

.returns-chart figcaption {
  margin-bottom: 12px;
  color: #495875;
  font-size: 14px;
}

.chart-area {
  position: relative;
  height: clamp(320px, 48vw, 420px);
}
</style>