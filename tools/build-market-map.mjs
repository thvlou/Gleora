// 레퍼런스 id → 가게·물건 변형·진열 순번 매핑을 만든다 (src/data/market-map.json).
//   node tools/build-market-map.mjs
// 이미 있는 항목은 그대로 둔다 — 방문할 때마다(또는 데이터가 늘 때) 사이트와 물건의 대응이 바뀌지 않게.
// 새 항목만 그 가게에서 가장 덜 쓰인 변형에 배정하고 순번을 뒤에 붙인다.
// 변형이 사라졌거나(키트 수정) 대표 모델(@rep)로 임시 배정된 항목만 다시 배정한다.
// 변형은 props_<가게>.json, 보조 키트 props_<가게>_b.json (3단계), 이미지 레퍼런스 키트 props_<가게>_c.json 에서 함께 읽는다.
//   node tools/build-market-map.mjs --rebalance=type,graphic
// --rebalance: 많이 쓰인 변형과 적게 쓰인(새) 변형의 차이가 1 이하가 되도록 넘치는 몫만 옮긴다. 나머지는 그대로, 진열 순번도 그대로.
import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const refs = JSON.parse(readFileSync(join(root, 'src/data/references.json'), 'utf8'))
const mapPath = join(root, 'src/data/market-map.json')
const prev = existsSync(mapPath) ? JSON.parse(readFileSync(mapPath, 'utf8')) : { items: {} }
// --reset=code,photo : 그 가게만 처음부터 다시 배정 (키트를 새로 만든 직후, 공개 전에만 쓴다)
const reset = new Set((process.argv.find((a) => a.startsWith('--reset=')) ?? '').slice(8).split(',').filter(Boolean))
// --only=photo,code : 키트가 완성된 가게만 변형을 배정하고 나머지는 @rep 로 둔다
const only = new Set((process.argv.find((a) => a.startsWith('--only=')) ?? '').slice(7).split(',').filter(Boolean))
const rebalance = new Set((process.argv.find((a) => a.startsWith('--rebalance=')) ?? '').slice(12).split(',').filter(Boolean))

const hash = (s) => {
  let h = 2166136261
  for (const ch of s) h = Math.imul(h ^ ch.codePointAt(0), 16777619)
  return h >>> 0
}

const items = {}
const report = {}
for (const [shop, list] of Object.entries(refs)) {
  const manifestPath = join(root, `src/assets/market/props_${shop}.json`)
  const ready = !only.size || only.has(shop)
  const readVariants = (path) => (existsSync(path) ? JSON.parse(readFileSync(path, 'utf8')).variants.filter((v) => v.role === 'item' || v.role === 'hero').map((v) => v.node) : [])
  const variants = ready && existsSync(manifestPath) ? [...readVariants(manifestPath), ...readVariants(join(root, `src/assets/market/props_${shop}_b.json`)), ...readVariants(join(root, `src/assets/market/props_${shop}_c.json`))] : []
  const use = new Map(variants.map((v) => [v, 0]))
  let order = 0
  const keep = []
  const fresh = []
  for (const r of list) {
    const old = reset.has(shop) ? null : prev.items[r.id]
    if (old && old.shop === shop && (use.has(old.variant) || (old.variant === '@rep' && !variants.length))) keep.push([r, old])
    else fresh.push(r)
  }
  keep.sort((a, b) => a[1].order - b[1].order)
  for (const [r, old] of keep) {
    items[r.id] = { shop, variant: old.variant, order: order++ }
    if (use.has(old.variant)) use.set(old.variant, use.get(old.variant) + 1)
  }
  fresh.sort((a, b) => hash(a.id) - hash(b.id))
  for (const r of fresh) {
    let variant = '@rep'
    if (variants.length) {
      const min = Math.min(...use.values())
      const pool = variants.filter((v) => use.get(v) === min)
      variant = pool[hash(r.id + shop) % pool.length]
      use.set(variant, min + 1)
    }
    items[r.id] = { shop, variant, order: order++ }
  }
  let moved = 0
  if (rebalance.has(shop) && variants.length) {
    // 가장 많이 쓰인 변형과 가장 적게 쓰인 변형의 차이가 1 이하가 될 때까지, 많이 쓰인 쪽에서 하나씩 옮긴다
    const byVariant = new Map(variants.map((v) => [v, []]))
    for (const r of list) byVariant.get(items[r.id].variant)?.push(r.id)
    // 옮길 레퍼런스는 id 해시로 정한다 (다시 돌려도 같은 결과)
    for (const ids of byVariant.values()) ids.sort((a, b) => hash(b + 'move') - hash(a + 'move'))
    const pick = (best) => variants.reduce((a, v) => (best(use.get(v), use.get(a)) || (use.get(v) === use.get(a) && hash(v) < hash(a)) ? v : a))
    for (let guard = 0; guard < list.length; guard++) {
      const from = pick((x, y) => x > y)
      const to = pick((x, y) => x < y)
      if (use.get(from) - use.get(to) <= 1) break
      const id = byVariant.get(from).shift()
      byVariant.get(to).push(id)
      use.set(from, use.get(from) - 1)
      use.set(to, use.get(to) + 1)
      items[id] = { ...items[id], variant: to }
      moved++
    }
  }
  report[shop] = { items: list.length, variants: variants.length || '@rep', kept: keep.length, assigned: fresh.length, moved, max: variants.length ? Math.max(...use.values()) : '-' }
}

const out = {
  note: '레퍼런스 id → 시장 가게(shop)·물건 변형(variant, 키트 노드 이름)·진열 순번(order). tools/build-market-map.mjs 가 만든다. 기존 항목은 바꾸지 않는다.',
  items,
}
writeFileSync(mapPath, JSON.stringify(out, null, 1) + '\n')
console.table(report)
