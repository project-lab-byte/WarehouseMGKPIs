<script setup lang="ts">
import type { IndicatorStatus } from '~/data/indicator-catalog'

defineProps<{ status: IndicatorStatus, title?: string }>()

const labels: Record<IndicatorStatus, string> = {
  live: 'Validated',
  partial: 'Provisional · under validation',
  awaiting: 'Awaiting data source',
}
</script>

<template>
  <aside class="status-note" :data-status="status">
    <strong>{{ title ?? labels[status] }}</strong>
    <div class="status-body"><slot /></div>
  </aside>
</template>

<style scoped>
.status-note {
  margin: 0 0 18px;
  padding: 12px 14px;
  border: 1px solid #f3d27a;
  border-left-width: 4px;
  border-radius: 10px;
  background: #fffaf0;
  font-size: 13.5px;
  line-height: 1.5;
}
.status-note[data-status='live'] { border-color: #a8dcb2; background: #f3fbf4; }
.status-note[data-status='awaiting'] { border-color: #c6d0db; background: #f7f8fa; }
.status-note strong { display: block; margin-bottom: 4px; font-size: 13px; }
.status-body :deep(ul) { margin: 4px 0 0; padding-left: 18px; }
.status-body :deep(p) { margin: 0; }
</style>
