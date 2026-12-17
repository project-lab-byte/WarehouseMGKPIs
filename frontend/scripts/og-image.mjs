// Gera a imagem de prévia (Open Graph, 1200×630) com a tela da visão geral e o apple-touch-icon.
// Uso: com o site rodando (build local servido em http://localhost:4173/WarehouseMGKPIs/):
//   node scripts/og-image.mjs [url]
// Usa o Edge ou o Chrome instalados, em modo headless.
import { execFileSync } from 'node:child_process'
import { existsSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { tmpdir } from 'node:os'
import { fileURLToPath, pathToFileURL } from 'node:url'

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..')
const url = process.argv[2] || 'http://localhost:4173/WarehouseMGKPIs/'
const navegador = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/usr/bin/google-chrome', '/usr/bin/chromium',
].find(existsSync)
if (!navegador) throw new Error('Edge/Chrome não encontrado')

function foto(alvo, saida, largura, altura) {
  execFileSync(navegador, [
    '--headless=new', '--disable-gpu', `--user-data-dir=${join(tmpdir(), `wmk-edge-${Date.now()}`)}`, '--no-first-run', '--hide-scrollbars', '--force-device-scale-factor=1',
    `--window-size=${largura},${altura}`, '--virtual-time-budget=8000', `--screenshot=${saida}`, alvo,
  ], { stdio: 'ignore' })
  console.log(`ok: ${saida}`)
}

foto(url, join(raiz, 'public', 'og-image.png'), 1200, 630)

const html = join(tmpdir(), 'wmk-icon.html')
writeFileSync(html, `<html><body style="margin:0;background:#fff"><img src="${pathToFileURL(join(raiz, 'public', 'favicon.svg'))}" width="180" height="180"></body></html>`)
foto(pathToFileURL(html).href, join(raiz, 'public', 'apple-touch-icon.png'), 180, 180)
