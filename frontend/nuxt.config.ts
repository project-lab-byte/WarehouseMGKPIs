// Site estático (GitHub Pages). O caminho base vem de NUXT_APP_BASE_URL no deploy (ex.: /WarehouseMGKPIs/).
const baseURL = process.env.NUXT_APP_BASE_URL || '/'
// Endereço público do site: o Open Graph exige URL absoluta para a imagem de prévia.
const siteURL = process.env.NUXT_SITE_URL || 'https://project-lab-byte.github.io/WarehouseMGKPIs/'
const title = 'WarehouseMGKPIs · Extrema DC'
const description = 'Operational KPIs of the Extrema Distribution Center: cancellations, inbound receiving, import pipeline and more.'

export default defineNuxtConfig({
  compatibilityDate: '2026-11-30',
  ssr: false,
  experimental: {
    payloadExtraction: false,
  },
  app: {
    baseURL,
    head: {
      htmlAttrs: { lang: 'en' },
      title,
      link: [
        { rel: 'icon', type: 'image/svg+xml', href: `${baseURL}favicon.svg` },
        { rel: 'apple-touch-icon', href: `${baseURL}apple-touch-icon.png` },
      ],
      meta: [
        { name: 'description', content: description },
        { name: 'theme-color', content: '#0d2b4e' },
        { name: 'robots', content: 'noindex, nofollow' },
        { property: 'og:type', content: 'website' },
        { property: 'og:site_name', content: 'WarehouseMGKPIs' },
        { property: 'og:title', content: title },
        { property: 'og:description', content: description },
        { property: 'og:url', content: siteURL },
        { property: 'og:image', content: `${siteURL}og-image.png` },
        { property: 'og:image:width', content: '1200' },
        { property: 'og:image:height', content: '630' },
        { property: 'og:image:alt', content: 'WarehouseMGKPIs operations overview' },
        { name: 'twitter:card', content: 'summary_large_image' },
        { name: 'twitter:title', content: title },
        { name: 'twitter:description', content: description },
        { name: 'twitter:image', content: `${siteURL}og-image.png` },
      ],
    },
  },
})
