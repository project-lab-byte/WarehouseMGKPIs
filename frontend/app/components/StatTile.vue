<script setup lang="ts">
defineProps<{
  label: string
  value: string
  sub?: string
  tone?: 'good' | 'bad' | 'warn' | 'neutral'
}>()
</script>

<template>
  <div class="stat-tile" :data-tone="tone ?? 'neutral'">
    <span class="stat-label">{{ label }}</span>
    <strong class="stat-value">{{ value }}</strong>
    <span v-if="sub" class="stat-sub">{{ sub }}</span>
  </div>
</template>

<style scoped>
.stat-tile {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 14px 16px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface-1);
  box-shadow: var(--shadow);
}
.stat-label { color: var(--text-secondary); font-size: 12.5px; font-weight: 500; }
.stat-value { white-space: nowrap; font-size: clamp(19px, 1.7vw, 24px); font-weight: 650; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
.stat-sub { color: var(--text-muted); font-size: 12px; }
.stat-tile[data-tone='good'] .stat-value { color: var(--good-text); }
.stat-tile[data-tone='bad'] .stat-value { color: var(--bad-text); }
.stat-tile[data-tone='warn'] .stat-value { color: #9a6500; }
</style>
