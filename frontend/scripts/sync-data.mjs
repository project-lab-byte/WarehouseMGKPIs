// Copia os JSON gerados pelo backend (../outputs/<área>/*.json) para public/data/<área>/.
// Roda sozinho antes de dev, build e generate (scripts "pre*" do package.json).
import { cpSync, existsSync, mkdirSync, readdirSync, rmSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..')
const origem = join(raiz, '..', 'outputs')
const destino = join(raiz, 'public', 'data')

rmSync(destino, { recursive: true, force: true })
let total = 0
for (const area of existsSync(origem) ? readdirSync(origem) : []) {
  const pasta = join(origem, area)
  const jsons = readdirSync(pasta).filter(f => f.endsWith('.json'))
  if (!jsons.length) continue
  mkdirSync(join(destino, area), { recursive: true })
  for (const f of jsons) cpSync(join(pasta, f), join(destino, area, f))
  total += jsons.length
}
console.log(`sync-data: ${total} JSON copiados para public/data`)
