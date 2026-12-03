// 화질 단계 낮추기(degrade) 경로가 화면을 깨뜨리지 않는지 + 1.5배 화면에서 버퍼 크기가 맞는지
const { chromium } = require('playwright')
//   (Gleora 에 playwright 가 없으면 NODE_PATH=<playwright 가 설치된 node_modules> 로 실행. dev 서버는 127.0.0.1:4318)
const dsf = +(process.argv[2] || 1)
;(async () => {
  const b = await chromium.launch({ channel: 'chrome', headless: false })
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: dsf, reducedMotion: 'reduce' })
  const p = await ctx.newPage()
  const errs = []
  p.on('pageerror', (e) => errs.push(e.message))
  p.on('console', (m) => m.type() === 'error' && errs.push(m.text()))
  await p.goto('http://127.0.0.1:4318/?debug')
  await p.waitForFunction(() => window.__market?.state.phase === 'cover', null, { timeout: 120000 })
  await p.evaluate(() => window.__market.enterMarket())
  await p.waitForFunction(() => window.__market.state.phase === 'alley', null, { timeout: 20000 })
  await p.waitForTimeout(1500)
  const probe = () => p.evaluate(() => {
    const m = window.__market, c = m.post.composer, cv = m.renderer.domElement
    return { ...m.stats(), canvas: cv.width + 'x' + cv.height, rt: c.renderTarget1.width + 'x' + c.renderTarget1.height, rtSamples: c.renderTarget1.samples }
  })
  const lum = async () => { const buf = await p.screenshot(); let s = 0; for (let i = 0; i < buf.length; i += 997) s += buf[i]; return Math.round(s / (buf.length / 997)) }
  console.log('dsf', dsf, 'start', JSON.stringify(await probe()), 'lum', await lum())
  for (let k = 0; k < 6; k++) {
    const r = await p.evaluate(() => window.__market.degrade())
    await p.waitForTimeout(500)
    console.log('step', k, r, JSON.stringify(await probe()), 'lum', await lum())
    if (!r) break
  }
  console.log('errors', JSON.stringify(errs))
  await b.close()
})().catch((e) => { console.error('FAIL', e.message); process.exit(1) })
