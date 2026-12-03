// 입력 — 키보드(WASD 이동, ↑↓←→ 시점), 마우스 드래그 시점, 클릭/탭 선택, 휠, 터치(왼쪽 조이스틱은 React 가 setJoystick 으로 넣는다).
// 클릭과 드래그를 구분한다: 6px(터치 10px) 넘게 움직이면 드래그, 아니면 클릭/탭.

const MOVE_KEYS: Record<string, [number, number]> = {
  KeyW: [1, 0],
  KeyS: [-1, 0],
  KeyA: [0, -1],
  KeyD: [0, 1],
}
// 방향키 = 시점 (오른쪽(+)/왼쪽, 아래(+)/위)
const LOOK_KEYS: Record<string, [number, number]> = {
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
}

type Ptr = { x: number; y: number; sx: number; sy: number; t: number; drag: boolean; touch: boolean }

export class Input {
  keys = new Set<string>()
  joy = { x: 0, y: 0 } // 터치 조이스틱 (-1..1, y = 앞)
  look = { x: 0, y: 0 } // 이번 프레임까지 쌓인 시점 이동 (px)
  enabled = true // 이동·시점
  hoverX = -1
  hoverY = -1
  onTap: (x: number, y: number) => void = () => {}
  onDrag: (dx: number, dy: number) => void = (dx, dy) => {
    this.look.x += dx
    this.look.y += dy
  }
  onWheel: (dy: number) => void = () => {}
  onPinch: (scale: number) => void = () => {}
  private ptrs = new Map<number, Ptr>()
  private pinch = 0
  private off: (() => void)[] = []

  constructor(el: HTMLElement) {
    const on = <K extends keyof WindowEventMap>(t: EventTarget, type: K | string, fn: (e: never) => void, opt?: AddEventListenerOptions) => {
      t.addEventListener(type, fn as EventListener, opt)
      this.off.push(() => t.removeEventListener(type, fn as EventListener, opt))
    }
    on(window, 'keydown', (e: KeyboardEvent) => {
      if (!this.enabled || isTyping(e.target)) return
      if (e.code in MOVE_KEYS) this.keys.add(e.code)
      if (e.key in LOOK_KEYS) {
        this.keys.add(e.key)
        e.preventDefault()
      }
    })
    on(window, 'keyup', (e: KeyboardEvent) => {
      this.keys.delete(e.code)
      this.keys.delete(e.key)
    })
    on(window, 'blur', () => this.clear())
    on(document, 'visibilitychange', () => document.hidden && this.clear())
    on(el, 'pointerdown', (e: PointerEvent) => {
      el.setPointerCapture?.(e.pointerId)
      this.ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, t: performance.now(), drag: false, touch: e.pointerType === 'touch' })
      if (this.ptrs.size === 2) this.pinch = this.spread()
    })
    on(el, 'pointermove', (e: PointerEvent) => {
      const p = this.ptrs.get(e.pointerId)
      if (e.pointerType === 'mouse') {
        this.hoverX = e.clientX
        this.hoverY = e.clientY
      }
      if (!p) return
      const dx = e.clientX - p.x
      const dy = e.clientY - p.y
      p.x = e.clientX
      p.y = e.clientY
      if (!p.drag && Math.hypot(p.x - p.sx, p.y - p.sy) > (p.touch ? 10 : 6)) p.drag = true
      if (this.ptrs.size === 2) {
        const s = this.spread()
        if (this.pinch > 0) this.onPinch(s / this.pinch)
        this.pinch = s
        return
      }
      if (p.drag) this.onDrag(dx, dy)
    })
    const up = (e: PointerEvent) => {
      const p = this.ptrs.get(e.pointerId)
      this.ptrs.delete(e.pointerId)
      if (this.ptrs.size < 2) this.pinch = 0
      if (p && !p.drag && e.type === 'pointerup' && performance.now() - p.t < 600) this.onTap(e.clientX, e.clientY)
    }
    on(el, 'pointerup', up)
    on(el, 'pointercancel', up)
    on(el, 'pointerleave', (e: PointerEvent) => {
      if (e.pointerType === 'mouse') this.hoverX = this.hoverY = -1
    })
    on(el, 'wheel', (e: WheelEvent) => {
      e.preventDefault()
      this.onWheel(e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY)
    }, { passive: false })
  }

  private spread() {
    const [a, b] = [...this.ptrs.values()]
    return a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0
  }

  // 앞(+)/뒤, 오른쪽(+)/왼쪽
  axis(): [number, number] {
    let f = 0
    let s = 0
    if (this.enabled) {
      this.keys.forEach((k) => {
        const m = MOVE_KEYS[k]
        if (m) {
          f += m[0]
          s += m[1]
        }
      })
      f += this.joy.y
      s += this.joy.x
    }
    const l = Math.hypot(f, s)
    return l > 1 ? [f / l, s / l] : [f, s]
  }

  // 방향키 시점 축 (-1..1)
  lookAxis(): [number, number] {
    let x = 0
    let y = 0
    if (this.enabled)
      this.keys.forEach((k) => {
        const m = LOOK_KEYS[k]
        if (m) {
          x += m[0]
          y += m[1]
        }
      })
    return [x, y]
  }

  takeLook() {
    const l = { ...this.look }
    this.look.x = this.look.y = 0
    return l
  }

  clear() {
    this.keys.clear()
    this.joy.x = this.joy.y = 0
    this.look.x = this.look.y = 0
    this.ptrs.clear()
  }

  dispose() {
    this.off.forEach((f) => f())
  }
}

function isTyping(t: EventTarget | null) {
  const el = t as HTMLElement | null
  return !!el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable)
}
