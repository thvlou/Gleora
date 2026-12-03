// 같은 자리·같은 방향에서 찍는 비교용 스냅샷 (0단계 선명도 before/after)
//   node snap.cjs <outDir> <prefix> [W] [H]
//   (Gleora 에 playwright 가 없으면 NODE_PATH=<playwright 가 설치된 node_modules> 로 실행. dev 서버는 127.0.0.1:4318)
// prefers-reduced-motion 이라 그레인이 고정되어 두 번 찍어도 같은 무늬가 나온다.
const { chromium } = require('playwright')
const out = process.argv[2], tag = process.argv[3], W = +(process.argv[4] || 1440), H = +(process.argv[5] || 900)
;(async () => {
  const b = await chromium.launch({ channel: 'chrome', headless: false, args: ['--window-position=0,0'] })
  const ctx = await b.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1, reducedMotion: 'reduce' })
  const p = await ctx.newPage()
  const errs = []
  p.on('pageerror', (e) => errs.push(e.message))
  const fps = (ms = 3000) => p.evaluate((ms) => new Promise((res) => { const ts = []; const f = (t) => { ts.push(t); if (t - ts[0] < ms) requestAnimationFrame(f); else { const d = ts.slice(1).map((v, i) => v - ts[i]).sort((a, b) => a - b); res({ fps: +(ts.length / (ms / 1000)).toFixed(1), p50: +d[d.length >> 1].toFixed(1), p95: +d[Math.floor(d.length * 0.95)].toFixed(1) }) } }; requestAnimationFrame(f) }), ms)
  const stats = () => p.evaluate(() => window.__market.stats())
  const shot = async (name) => { await p.waitForTimeout(900); await p.screenshot({ path: `${out}/${tag}-${name}.png` }) }
  const pose = (x, z, yaw, pitch) => p.evaluate(([x, z, yaw, pitch]) => window.__market.player.set(x, z, yaw, pitch), [x, z, yaw, pitch])
  await p.goto('http://127.0.0.1:4318/?debug')
  await p.waitForFunction(() => window.__market?.state.phase === 'cover', null, { timeout: 120000 })
  await p.waitForTimeout(2500)
  await shot('01-cover')
  await p.evaluate(() => window.__market.enterMarket())
  await p.waitForFunction(() => window.__market.state.phase === 'alley', null, { timeout: 20000 })
  await p.waitForTimeout(2500) // decorate 로딩
  await pose(0, -1.5, 0, -0.02)
  await shot('02-alley')
  console.log(tag, 'alley', JSON.stringify(await fps()), JSON.stringify(await stats()))
  await pose(0.7, -4.4, Math.PI / 2 - 0.55, -0.06)
  await shot('03-stall')
  await p.evaluate(() => window.__market.enterShop('photo'))
  await p.waitForFunction(() => window.__market.state.phase === 'shop' && !window.__market.state.loading, null, { timeout: 90000 })
  await p.waitForTimeout(1500)
  await pose(0, -0.6, 0, -0.05)
  await shot('04-shop')
  console.log(tag, 'shop', JSON.stringify(await fps()), JSON.stringify(await stats()))
  await pose(-0.2, -2.0, Math.PI / 2 - 0.35, -0.15)
  await shot('05-shelf')
  const name = await p.evaluate(() => {
    const m = window.__market
    const v = m.shop.items.map((it) => ({ it, s: it.center.clone().project(m.camera), d: it.center.distanceTo(m.camera.position) }))
      .filter((o) => o.s.z < 1 && Math.abs(o.s.x) < 0.6 && Math.abs(o.s.y) < 0.6 && o.d < 3.5 && o.it.size.y > 0.08).sort((a, b) => Math.abs(a.s.x) - Math.abs(b.s.x))[0]
    if (!v) return null
    m.openInspect(v.it)
    return v.it.ref.name
  })
  await p.waitForTimeout(1500)
  await shot('06-inspect')
  console.log(tag, 'inspect', name, 'errors', JSON.stringify(errs))
  await b.close()
})().catch((e) => { console.error(tag, 'FAIL', e.message); process.exit(1) })
