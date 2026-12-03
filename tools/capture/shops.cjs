// 가게 9곳을 같은 자리·방향에서 찍는다 (단계별 before/after 비교용)
//   NODE_PATH=<playwright node_modules> node tools/capture/shops.cjs <outDir> <prefix> [shop,shop,...]
// 장면마다 세 컷: a = 입구에서 안쪽을 본 모습, b = 가운데에서 왼쪽 진열대를 비스듬히 본 모습,
// c = 입구 옆 왼쪽 첫 선반을 가까이 (진열 밀도 비교용, 2단계에 추가).
// 1440×900, 배율 1, 동작 줄이기(그레인 고정). dev 서버 127.0.0.1:4318.
const { chromium } = require('playwright')
const out = process.argv[2], tag = process.argv[3]
const SHOPS = (process.argv[4] || 'photo,code,web,ui,graphic,type,motion,color,icon').split(',')
;(async () => {
  const b = await chromium.launch({ channel: 'chrome', headless: false, args: ['--window-position=0,0'] })
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1, reducedMotion: 'reduce' })
  const p = await ctx.newPage()
  const errs = []
  p.on('pageerror', (e) => errs.push(e.message))
  p.on('console', (m) => m.type() === 'warning' && /no shelf spot/.test(m.text()) && errs.push(m.text()))
  const fps = (ms = 2500) => p.evaluate((ms) => new Promise((res) => { const ts = []; const f = (t) => { ts.push(t); if (t - ts[0] < ms) requestAnimationFrame(f); else { const d = ts.slice(1).map((v, i) => v - ts[i]).sort((a, b) => a - b); res({ fps: +(ts.length / (ms / 1000)).toFixed(1), p50: +d[d.length >> 1].toFixed(1), p95: +d[Math.floor(d.length * 0.95)].toFixed(1) }) } }; requestAnimationFrame(f) }), ms)
  const pose = (x, z, yaw, pitch) => p.evaluate(([x, z, yaw, pitch]) => window.__market.player.set(x, z, yaw, pitch), [x, z, yaw, pitch])
  await p.goto('http://127.0.0.1:4318/?debug')
  await p.waitForFunction(() => window.__market?.state.phase === 'cover', null, { timeout: 120000 })
  await p.evaluate(() => window.__market.enterMarket())
  await p.waitForFunction(() => window.__market.state.phase === 'alley', null, { timeout: 20000 })
  const rows = []
  for (const s of SHOPS) {
    await p.evaluate((s) => window.__market.enterShop(s), s)
    await p.waitForFunction((s) => window.__market.state.phase === 'shop' && window.__market.state.shop === s && !window.__market.state.loading, s, { timeout: 90000 })
    await p.waitForTimeout(1200)
    await pose(0.2, -0.4, 0.04, -0.06)
    await p.waitForTimeout(900)
    await p.screenshot({ path: `${out}/${tag}-${s}-a.png` })
    const f = await fps()
    const st = await p.evaluate(() => window.__market.stats())
    await pose(0.55, -4.2, Math.PI / 2 - 0.62, -0.1)
    await p.waitForTimeout(900)
    await p.screenshot({ path: `${out}/${tag}-${s}-b.png` })
    await pose(0.45, -2.1, Math.PI / 2 - 0.3, -0.14)
    await p.waitForTimeout(900)
    await p.screenshot({ path: `${out}/${tag}-${s}-c.png` })
    const info = await p.evaluate(() => ({ items: window.__market.shop.items.length, depth: window.__market.shop.depth ?? 12, stock: window.__market.shop.stockCount ?? null }))
    rows.push({ shop: s, ...f, calls: st.calls, tris: Math.round(st.triangles / 1000) + 'k', tex: st.textures, ...info })
  }
  console.table(rows)
  console.log(tag, 'errors', JSON.stringify(errs))
  await b.close()
})().catch((e) => { console.error(tag, 'FAIL', e.message); process.exit(1) })
