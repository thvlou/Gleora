import { useEffect, useRef } from 'react'

// 호버 동안 TICK 마다 지지직 — 글자 떨림, 노랑·빨강 잔상, 스파크.
// 색은 이미지 색수차 테두리에서 가져왔다.
const TICK = 45
const SPARK_COLORS = ['#ffd044', '#ff2a1f', '#ffb949']

const rand = (min: number, max: number) => min + Math.random() * (max - min)
const pick = <T,>(xs: T[]) => xs[Math.floor(Math.random() * xs.length)]

// 글자 테두리 근처 두 점을 지그재그로 잇는다 (루트 버튼 좌표, sparks 는 40px 여유, s: 강도 배율)
function sparkPath(l: HTMLElement, s: number) {
  const ox = l.offsetLeft + 40
  const oy = l.offsetTop + 40
  const side = Math.random() < 0.5 ? -1 : 1
  let x = ox + (side < 0 ? 0 : l.offsetWidth) + rand(-4, 4) * s
  let y = oy + rand(0, l.offsetHeight)
  const pts = [`${x.toFixed(1)},${y.toFixed(1)}`]
  const steps = 3 + Math.floor(Math.random() * 4)
  for (let i = 0; i < steps; i++) {
    x += side * rand(4, 12) * s
    y += rand(-10, 10) * s
    pts.push(`${x.toFixed(1)},${y.toFixed(1)}`)
  }
  return pts.join(' ')
}

// 로고와 뒤로 버튼이 같이 쓴다. 글자 count 개마다 letters·yellows·reds 를 채워 넣는다.
export function useStatic(count: number, scale = 1) {
  const root = useRef<HTMLButtonElement>(null)
  const letters = useRef<(HTMLElement | null)[]>([])
  const yellows = useRef<(HTMLElement | null)[]>([])
  const reds = useRef<(HTMLElement | null)[]>([])
  const sparks = useRef<SVGSVGElement>(null)
  const timer = useRef<number | null>(null)

  const zap = () => {
    const burst = Math.random() < 0.18 // 가끔 크게 튄다
    const amp = (burst ? 2.6 : 1) * scale
    root.current?.style.setProperty('--shake-x', `${rand(-1.5, 1.5) * amp}px`)
    root.current?.style.setProperty('--shake-y', `${rand(-1, 1) * amp}px`)

    for (let i = 0; i < count; i++) {
      const el = letters.current[i]
      const y = yellows.current[i]
      const r = reds.current[i]
      if (!el || !y || !r) continue
      el.style.transform = `translate(${rand(-2, 2) * amp}px, ${rand(-1.5, 1.5) * amp}px) skewX(${rand(-4, 4) * amp}deg)`
      // 잔상은 글자 밖으로 삐져나온 띠로 보이게 가끔 잘라낸다
      const band = () => (Math.random() < 0.45 ? `inset(${rand(0, 60)}% 0 ${rand(0, 40)}% 0)` : 'none')
      y.style.opacity = String(rand(0.55, 0.95))
      y.style.transform = `translate(${rand(-7, -2) * amp}px, ${rand(-2, 2) * scale}px)`
      y.style.clipPath = band()
      r.style.opacity = String(rand(0.35, 0.8))
      r.style.transform = `translate(${rand(2, 6) * amp}px, ${rand(-2, 2) * scale}px)`
      r.style.clipPath = band()
    }

    if (sparks.current) {
      const n = Math.random() < 0.35 ? 0 : 1 + Math.floor(Math.random() * (burst ? 4 : 2))
      sparks.current.innerHTML = Array.from({ length: n }, () => {
        const c = pick(SPARK_COLORS)
        const l = pick(letters.current.slice(0, count).filter((e): e is HTMLElement => e != null))
        return `<polyline points="${sparkPath(l, scale)}" fill="none" stroke="${c}" stroke-width="${Math.max(0.75, rand(1, 2.2) * scale).toFixed(2)}" stroke-linejoin="bevel" opacity="${rand(0.6, 1).toFixed(2)}" style="filter:drop-shadow(0 0 ${3 * scale}px ${c})"/>`
      }).join('')
    }
  }

  const start = () => {
    if (timer.current != null) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    letters.current.forEach((el) => el && (el.style.transition = 'none'))
    root.current?.setAttribute('data-charged', '')
    zap()
    timer.current = window.setInterval(zap, TICK)
  }

  const stop = () => {
    if (timer.current != null) window.clearInterval(timer.current)
    timer.current = null
    root.current?.removeAttribute('data-charged')
    letters.current.forEach((el) => {
      if (!el) return
      el.style.transition = 'transform 160ms ease-out'
      el.style.transform = ''
    })
    ;[...yellows.current, ...reds.current].forEach((g) => g && (g.style.opacity = '0'))
    if (sparks.current) sparks.current.innerHTML = ''
  }

  useEffect(() => () => {
    if (timer.current != null) window.clearInterval(timer.current)
  }, [])

  return { root, letters, yellows, reds, sparks, start, stop }
}

// 메인 → 표지 버튼 글자. 공백을 뺀 글자마다 로고처럼 떨림·잔상을 건다 (i: 글자 순번, 공백은 -1)
export const BACK_LABEL = '← Gleora'
export const BACK_GLYPHS = [...BACK_LABEL].map((ch, k, all) => ({
  ch,
  i: ch === ' ' ? -1 : all.slice(0, k).filter((c) => c !== ' ').length,
}))
export const BACK_LETTER_COUNT = BACK_GLYPHS.filter(({ i }) => i >= 0).length
// 글자 높이가 로고(약 67~100px)의 3할 남짓이라 떨림·잔상·스파크도 그만큼 줄인다
export const BACK_STATIC_SCALE = 0.3

