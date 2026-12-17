<script setup lang="ts">
defineProps<{ title: string, subtitle?: string }>()
</script>

<template>
  <section class="panel-card">
    <header>
      <h3>{{ title }}</h3>
      <p v-if="subtitle">{{ subtitle }}</p>
    </header>
    <slot />
  </section>
</template>

<style scoped>
.panel-card {
  min-width: 0;
  padding: 16px 18px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface-1);
  box-shadow: var(--shadow);
}
header { margin-bottom: 10px; }
h3 { margin: 0; font-size: 15px; font-weight: 650; }
p { margin: 3px 0 0; color: var(--text-muted); font-size: 12.5px; }
</style>
