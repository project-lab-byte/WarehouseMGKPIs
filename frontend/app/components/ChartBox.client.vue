<script setup lang="ts">
// Gráfico Chart.js genérico com o visual leve do Cockpit (grade discreta, barras arredondadas, tooltip em tudo).
import { Chart, type ChartConfiguration } from 'chart.js/auto'
import { useTemplateRef, watch } from 'vue'
import { palette } from '~/composables/format'

const props = withDefaults(defineProps<{
  config: ChartConfiguration
  height?: number
  label: string
}>(), { height: 320 })

Chart.defaults.font.family = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
Chart.defaults.font.size = 12
Chart.defaults.color = palette.text
Chart.defaults.borderColor = palette.grid
Chart.defaults.plugins.legend.position = 'bottom'
Chart.defaults.plugins.legend.labels.usePointStyle = true
Chart.defaults.plugins.legend.labels.boxWidth = 8
Chart.defaults.plugins.tooltip.backgroundColor = '#191919'
Chart.defaults.plugins.tooltip.padding = 10
Chart.defaults.plugins.tooltip.cornerRadius = 8
Chart.defaults.elements.bar.borderRadius = 4
Chart.defaults.elements.bar.borderSkipped = 'start'
Chart.defaults.elements.line.borderWidth = 2
Chart.defaults.elements.point.radius = 3
Chart.defaults.datasets.bar.maxBarThickness = 28

const canvas = useTemplateRef<HTMLCanvasElement>('canvas')

watch([canvas, () => props.config], ([el], _, onCleanup) => {
  if (!el) return
  const chart = new Chart(el, {
    ...props.config,
    options: { responsive: true, maintainAspectRatio: false, animation: false, ...props.config.options },
  })
  onCleanup(() => chart.destroy())
}, { flush: 'post', deep: false })
</script>

<template>
  <div class="chart-box" :style="{ height: `${height}px` }">
    <canvas ref="canvas" role="img" :aria-label="label" />
  </div>
</template>

<style scoped>
.chart-box { position: relative; width: 100%; }
</style>
