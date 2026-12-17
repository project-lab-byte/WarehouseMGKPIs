// Site estático (GitHub Pages). O caminho base vem de NUXT_APP_BASE_URL no deploy (ex.: /Indicators/).
export default defineNuxtConfig({
  compatibilityDate: '2026-11-30',
  ssr: false,
  experimental: {
    payloadExtraction: false,
  },
  app: {
    baseURL: process.env.NUXT_APP_BASE_URL || '/',
    head: {
      htmlAttrs: { lang: 'en' },
      title: 'WarehouseMGKPIs',
      meta: [{ name: 'robots', content: 'noindex, nofollow' }],
    },
  },
})
