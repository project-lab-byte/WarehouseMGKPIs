/** Lê um JSON do backend (public/data/<area>/<arquivo>.json). Todos têm a casca { meta, dados }. */
export interface KpiFile<T> {
  meta: Record<string, unknown> & { data_ref?: string | null, gerado_em?: string }
  dados: T
}

export function useKpiData<T>(path: string) {
  const base = useRuntimeConfig().app.baseURL
  return useFetch<KpiFile<T>>(`${base}data/${path}`, { key: `kpi:${path}`, server: false })
}
