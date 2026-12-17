const int = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 })
const dec2 = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const dec1 = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
const compact = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 })

export const fmtInt = (v?: number | null) => (v == null ? '–' : int.format(v))
export const fmtDec = (v?: number | null) => (v == null ? '–' : dec2.format(v))
export const fmtPct = (v?: number | null) => (v == null ? '–' : `${dec1.format(v)}%`)
export const fmtBRL = (v?: number | null) => (v == null ? '–' : `R$ ${dec2.format(v)}`)
export const fmtCompact = (v?: number | null) => (v == null ? '–' : compact.format(v))
export const fmtBRLCompact = (v?: number | null) => (v == null ? '–' : `R$ ${compact.format(v)}`)

export function fmtDate(iso?: string | null) {
  if (!iso) return '–'
  const [y, m, d] = iso.slice(0, 10).split('-')
  return `${d}/${m}/${y}`
}

/** "2026-W51" → "W51 · 14 Dec" (segunda-feira da semana ISO) */
export function fmtWeek(isoWeek: string) {
  const [y, w] = isoWeek.split('-W').map(Number)
  const jan4 = new Date(Date.UTC(y!, 0, 4))
  const monday = new Date(jan4)
  monday.setUTCDate(jan4.getUTCDate() - ((jan4.getUTCDay() + 6) % 7) + (w! - 1) * 7)
  return `W${String(w).padStart(2, '0')} · ${monday.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', timeZone: 'UTC' })}`
}

export function fmtMonth(ym: string) {
  const [y, m] = ym.split('-').map(Number)
  return new Date(Date.UTC(y!, m! - 1, 1)).toLocaleDateString('en-US', { month: 'short', year: '2-digit', timeZone: 'UTC' })
}

/** Paleta do Cockpit Marketplace (css/styles.css) */
export const palette = {
  s1: '#257de0', s2: '#f47230', s3: '#00b894', s4: '#f2a600', s5: '#6a4ce2', s6: '#9aa3ad',
  good: '#0aac23', warning: '#fbb315', critical: '#dc3c3d', neutral: '#9dc8f7', grid: '#e9ebef', text: '#5f6670',
}
