import { useCallback, useEffect, useRef, useState, useSyncExternalStore, type CSSProperties, type MouseEvent as RMouseEvent, type PointerEvent as RPointerEvent } from 'react'

import { ReferenceList } from '../components/ReferenceList.tsx'
import { LogoMark, StaticBackButton, StaticLogo } from '../components/StaticLogo.tsx'
import { FEATURES } from '../features.ts'
import { REFERENCES } from '../references.ts'
import { MarketEngine, type EngineState } from './engine.ts'
import styles from './MarketApp.module.css'

// 1인칭 레퍼런스 마켓 — 표지 → 골목 → 가게 → 물건 → 사이트.
// 3D 는 MarketEngine 이 그리고, 여기서는 표지·HUD·검사 패널·대체 탐색(가게 바로 가기, 텍스트 목록)만 맡는다.

const EMPTY: EngineState = { phase: 'boot', shop: null, loading: null, focus: null, inspect: null, door: null, moved: false }
const label = (key: string | null) => FEATURES.find((f) => f.key === key)?.label ?? key ?? ''
const domain = (url: string) => {
  try {
    return new URL(url).host.replace(/^www\./, '')
  } catch {
    return url
  }
}

export function MarketApp() {
  const host = useRef<HTMLDivElement>(null)
  const stage = useRef<HTMLDivElement>(null)
  const labelEl = useRef<HTMLDivElement>(null)
  const logo = useRef<HTMLButtonElement>(null)
  const back = useRef<HTMLButtonElement>(null)
  const slot = useRef<HTMLDivElement>(null)
  const [engine, setEngine] = useState<MarketEngine | null>(null)
  const [menu, setMenu] = useState(false)
  const [list, setList] = useState<string | null>(null)
  const [touch] = useState(() => window.matchMedia('(pointer: coarse)').matches)
  // 사이트로 빨려 들어가는 전환 — 화면 한 점에서 크림색 원이 퍼져 화면을 덮는다
  const [portal, setPortal] = useState<{ x: number; y: number; on: boolean } | null>(null)
  const going = useRef(false)
  // 방문 스위치 밀기 — 손잡이를 오른쪽으로 끌면 따라오고, 끝 가까이에서 놓으면 열린다
  const drag = useRef<{ id: number; x0: number; max: number; dx: number; moved: boolean } | null>(null)
  const swiped = useRef(false)

  useEffect(() => {
    const el = host.current
    if (!el) return
    let e: MarketEngine | null = null
    try {
      e = new MarketEngine(el)
      setEngine(e)
    } catch (err) {
      console.warn('WebGL unavailable', err)
    }
    return () => e?.dispose()
  }, [])
  useEffect(() => engine?.setLabelElement(labelEl.current), [engine])

  const subscribe = useCallback((fn: () => void) => engine?.subscribe(fn) ?? (() => {}), [engine])
  const s = useSyncExternalStore(subscribe, () => engine?.getState() ?? EMPTY)
  const walking = s.phase === 'alley' || s.phase === 'shop' || s.phase === 'entering'

  // 화면이 바뀌면 다음 조작으로 포커스를 옮긴다
  const prevPhase = useRef(s.phase)
  useEffect(() => {
    const was = prevPhase.current
    prevPhase.current = s.phase
    if (s.phase === 'cover' && was !== 'boot') logo.current?.focus({ preventScroll: true })
    if ((s.phase === 'alley' && was !== 'entering') || s.phase === 'shop') stage.current?.focus({ preventScroll: true })
  }, [s.phase])
  const prevInspect = useRef(s.inspect)
  useEffect(() => {
    if (prevInspect.current && !s.inspect) stage.current?.focus({ preventScroll: true })
    prevInspect.current = s.inspect
  }, [s.inspect])

  // Esc — 메뉴·목록 닫기 → 검사 닫기 → 골목으로 → 표지로
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return
      if (menu) return setMenu(false)
      if (list) return setList(null)
      engine?.back()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [engine, menu, list])

  // 검사 중 키보드: 방향키 회전, +/- 확대
  useEffect(() => {
    if (!s.inspect || !engine) return
    const onKey = (e: KeyboardEvent) => {
      const r: Record<string, [number, number]> = { ArrowLeft: [-30, 0], ArrowRight: [30, 0], ArrowUp: [0, -30], ArrowDown: [0, 30] }
      if (r[e.key]) {
        e.preventDefault()
        engine.rotateInspect(...r[e.key])
      }
      // Enter — 어디에 포커스가 있든(다른 버튼 위가 아니면) 사이트로
      if (e.key === 'Enter' && !(e.target instanceof HTMLButtonElement) && !(e.target instanceof HTMLAnchorElement)) {
        e.preventDefault()
        visit(null, s.inspect!.url, 'object')
      }
      if (e.key === '+' || e.key === '=') engine.zoomInspect(1.15)
      if (e.key === '-') engine.zoomInspect(1 / 1.15)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [engine, s.inspect]) // eslint-disable-line react-hooks/exhaustive-deps

  const stageKey = (e: React.KeyboardEvent) => {
    if (!engine || e.target !== stage.current) return
    if (e.key === 'Tab' && engine.cycleFocus(e.shiftKey ? -1 : 1)) e.preventDefault()
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      engine.activateFocus()
    }
  }

  const goHome = () => {
    setMenu(false)
    setList(null)
    void engine?.toCover()
  }
  const openShop = (key: string) => {
    setMenu(false)
    setList(null)
    void engine?.enterShop(key)
  }
  const stop = (e: RPointerEvent) => e.stopPropagation()

  // 방문 — 스위치가 켜지고(검사 패널) 화면이 한 점으로 빨려 든 뒤 새 탭을 연다.
  // 새 탭은 누른 뒤 0.6초 안에 연다 (브라우저가 사용자 동작으로 인정하는 시간 안). 막히면 이 탭에서 이동한다.
  const visit = useCallback(
    (e: RMouseEvent<HTMLElement> | null, url: string, from: 'object' | 'pointer') => {
      // 새 창·새 탭 단축키(가운데 버튼, Ctrl/⌘ 클릭)는 브라우저에 맡긴다
      if (e && (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) return
      e?.preventDefault()
      if (going.current) return
      const open = () => {
        const w = window.open(url, '_blank')
        if (w) w.opener = null
        else window.location.assign(url)
      }
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return open()
      going.current = true
      const pt = from === 'object' && engine ? engine.warpPoint() : e ? { x: e.clientX, y: e.clientY } : { x: innerWidth / 2, y: innerHeight / 2 }
      setPortal({ ...pt, on: false })
      requestAnimationFrame(() => requestAnimationFrame(() => setPortal({ ...pt, on: true })))
      engine?.warpTo(1)
      window.setTimeout(() => {
        open()
        // 돌아왔을 때 가게가 그대로 보이게 되돌린다
        window.setTimeout(() => {
          engine?.warpTo(0)
          setPortal((p) => (p ? { ...p, on: false } : p))
          window.setTimeout(() => {
            setPortal(null)
            going.current = false
          }, 520)
        }, 380)
      }, 600)
    },
    [engine],
  )

  return (
    <div className={styles.app} data-phase={s.phase}>
      <div
        ref={host}
        className={styles.host}
        data-inspect={s.inspect ? '' : undefined}
      >
        <div
          ref={stage}
          className={styles.stage}
          tabIndex={walking ? 0 : -1}
          role="application"
          aria-label={s.shop ? `${label(s.shop)} shop — W A S D to walk, arrow keys or mouse to look, Tab to pick an object, Enter to inspect` : 'Market alley — W A S D to walk, arrow keys or mouse to look around'}
          onKeyDown={stageKey}
        />
      </div>

      {/* 선택 대상 이름표 — 위치는 엔진이 프레임마다 옮긴다 */}
      <div ref={labelEl} className={styles.tagAnchor} aria-hidden="true">
        <span className={styles.tag}>
          {s.focus?.name}
          <i className={styles.tagSwitch} aria-hidden="true" />
        </span>
      </div>
      <p className={styles.sr} aria-live="polite">
        {s.focus ? `${s.focus.name} — press Enter to inspect` : s.door ? `${label(s.door)} shop door — press Enter to go in` : ''}
      </p>

      {/* 표지 — 01-cover: 입구를 사물이 감싸고 가운데 로고 */}
      <div className={styles.cover} data-show={s.phase === 'cover' ? '' : undefined} inert={s.phase !== 'cover'}>
        <StaticLogo ref={logo} scale={1.6} label="Gleora — enter the market" onActivate={() => engine?.enterMarket()} />
        <button type="button" className={styles.enter} onClick={() => engine?.enterMarket()}>
          <span>Enter the market</span>
          <i aria-hidden="true">
            <Arrow />
          </i>
        </button>
      </div>

      {/* 로딩 — 안개 속에서 다음 장면을 준비 */}
      <div className={styles.loading} data-show={s.loading ? '' : undefined} role="status" aria-live="polite">
        {s.loading && (
          <>
            {s.loading.label === 'Gleora' ? <LogoMark scale={1.1} /> : <span className={styles.loadingWord}>{label(s.loading.label)}</span>}
            <span className={styles.bar}>
              <span style={{ transform: `scaleX(${Math.max(0.04, s.loading.progress)})` }} />
            </span>
          </>
        )}
      </div>

      {/* HUD */}
      <div className={styles.hud} data-show={walking ? '' : undefined} data-list={list ? '' : undefined} inert={!walking}>
        <StaticBackButton ref={back} className={styles.back} onActivate={goHome} hidden={!walking} />
        {s.shop && <h1 className={styles.shopTitle}>{label(s.shop)}</h1>}
        <div className={styles.tools} onPointerDown={stop}>
          {s.shop && (
            <>
              <button type="button" className={styles.tool} onClick={() => (setList(null), void engine?.leaveShop())}>
                Alley
              </button>
              {/* 가게 ↔ 목록 전환 스위치 */}
              <button
                type="button"
                role="switch"
                aria-checked={list === s.shop}
                aria-label="List view"
                className={styles.view}
                data-on={list === s.shop ? '' : undefined}
                onClick={() => setList((v) => (v === s.shop ? null : s.shop))}
              >
                <span>Shop</span>
                <span>List</span>
                <i aria-hidden="true" />
              </button>
            </>
          )}
          {/* 골목에서 연 목록 — 닫기도 같은 도구 줄 안에 둔다 (따로 띄우면 Shops 와 겹친다) */}
          {list && list !== s.shop && (
            <button type="button" className={styles.tool} onClick={() => setList(null)}>
              Close <span className={styles.key}>Esc</span>
            </button>
          )}
          <button type="button" className={styles.tool} aria-expanded={menu} onClick={() => setMenu((v) => !v)}>
            Shops
          </button>
        </div>
        {s.door && !s.shop && (
          <button type="button" className={styles.door} onClick={() => engine && void engine.enterShop(s.door!)} onPointerDown={stop}>
            <span>Enter {label(s.door)}</span>
            <i aria-hidden="true">
              <Arrow />
            </i>
          </button>
        )}
        <p className={styles.hint} data-hide={s.moved && !s.shop ? '' : undefined}>
          {touch ? (
            <>MOVE <b>STICK</b> · LOOK <b>DRAG</b>{s.shop && <> · SELECT <b>TAP</b></>}</>
          ) : (
            <>MOVE <b>W A S D</b> · LOOK <b>↑ ↓ ← →</b> / <b>MOUSE</b>{s.shop && <> · SELECT <b>CLICK</b></>}</>
          )}
        </p>
      </div>

      {touch && walking && !s.inspect && engine && <Joystick engine={engine} />}

      {/* 물건 검사 — 이름·주소·방문. 설명 데이터가 없으면 지어내지 않는다 */}
      {s.inspect && engine && (
        <aside className={styles.inspect} aria-label={`Inspecting ${s.inspect.name}`} onPointerDown={stop} onWheel={(e) => e.stopPropagation()}>
         <div className={styles.inspectCore}>
          <p className={styles.kicker}>
            <span className={styles.eyebrow}>
              {label(s.inspect.feature)}
              {s.inspect.also && <> · {label(s.inspect.also)}</>}
            </span>
            {s.inspect.label && <span className={styles.object}>{s.inspect.label}</span>}
          </p>
          <h2 className={styles.siteName}>{s.inspect.name}</h2>
          <p className={styles.url}>{domain(s.inspect.url)}</p>
          {s.inspect.clips.length > 0 && (
            <div className={styles.clips} role="group" aria-label="Moving parts">
              {s.inspect.clips.map((c) => (
                <button key={c.name} type="button" className={styles.clip} onClick={() => engine.playClip(c.name)}>
                  {c.label}
                </button>
              ))}
            </div>
          )}
          {/* 방문 스위치 — 손을 올리면 손잡이가 움찔하고 화면이 살짝 당겨진다. 누르면 켜지며 사이트로 빨려 든다 */}
          <a
            className={styles.visit}
            href={s.inspect.url}
            target="_blank"
            rel="noopener noreferrer"
            data-on={portal ? '' : undefined}
            autoFocus
            onClick={(e) => {
              // 끌다가 놓은 뒤 따라오는 클릭은 무시한다 (연 것은 pointerup 이 이미 처리)
              if (swiped.current) {
                swiped.current = false
                return e.preventDefault()
              }
              visit(e, s.inspect!.url, 'object')
            }}
            onDragStart={(e) => e.preventDefault()}
            onPointerDown={(e) => {
              if (going.current || e.button !== 0) return
              const el = e.currentTarget
              const knob = el.querySelector('i')!.getBoundingClientRect().width
              drag.current = { id: e.pointerId, x0: e.clientX, max: el.getBoundingClientRect().width - knob - 8, dx: 0, moved: false }
              el.setPointerCapture(e.pointerId)
            }}
            onPointerMove={(e) => {
              const d = drag.current
              if (!d || d.id !== e.pointerId) return
              d.dx = Math.max(0, Math.min(d.max, e.clientX - d.x0))
              if (d.dx > 6) d.moved = true
              if (!d.moved) return
              const el = e.currentTarget
              el.dataset.drag = ''
              el.style.setProperty('--drag', `${d.dx}px`)
              engine.warpTo(0.14 + 0.3 * (d.dx / d.max)) // 밀수록 화면이 더 당겨진다
            }}
            onPointerUp={(e) => {
              const d = drag.current
              drag.current = null
              if (!d || d.id !== e.pointerId) return
              const el = e.currentTarget
              delete el.dataset.drag
              el.style.removeProperty('--drag')
              if (!d.moved) return // 그냥 누른 것 — click 이 처리
              swiped.current = true
              if (d.dx > d.max * 0.6) visit(null, s.inspect!.url, 'object')
              else engine.warpTo(0)
            }}
            onPointerCancel={(e) => {
              drag.current = null
              delete e.currentTarget.dataset.drag
              e.currentTarget.style.removeProperty('--drag')
              engine.warpTo(0)
            }}
            onPointerEnter={() => !going.current && engine.warpTo(0.14)}
            onPointerLeave={() => !going.current && engine.warpTo(0)}
            onFocus={() => !going.current && engine.warpTo(0.14)}
            onBlur={() => !going.current && engine.warpTo(0)}
          >
            <span className={styles.visitText}>Slide or press Enter</span>
            <i className={styles.knob} aria-hidden="true">
              <Arrow />
            </i>
          </a>
          <div className={styles.actions}>
            <button type="button" className={styles.ghostBtn} onClick={() => engine.resetInspect()}>
              Reset
            </button>
            <button type="button" className={styles.ghostBtn} onClick={() => engine.closeInspect()}>
              Close <span className={styles.key}>Esc</span>
            </button>
            <span className={styles.help}>{touch ? 'Drag · Pinch' : 'Drag · Scroll'}</span>
          </div>
         </div>
        </aside>
      )}

      {/* 가게 바로 가기 — 조작을 몰라도 레퍼런스에 닿게 */}
      {menu && (
        <nav className={styles.menu} aria-label="Shops" onPointerDown={stop}>
          <ul>
            {FEATURES.map((f) => (
              <li key={f.key}>
                <button type="button" className={styles.menuShop} onClick={() => openShop(f.key)}>
                  {f.label}
                </button>
                <button type="button" className={styles.menuList} aria-label={`${f.label} list`} onClick={() => ((setMenu(false), setList(f.key)))}>
                  List <b>{REFERENCES[f.key]?.length ?? 0}</b>
                </button>
              </li>
            ))}
          </ul>
        </nav>
      )}

      {/* 텍스트 목록 (기존 Frame 6) — 대체 탐색 */}
      <div className={styles.list} data-show={list ? '' : undefined} onPointerDown={stop}>
        <ReferenceList feature={list ? (FEATURES.find((f) => f.key === list) ?? null) : null} slotRef={slot} onVisit={(e, url) => visit(e, url, 'pointer')} />
      </div>

      {/* 사이트로 빨려 드는 전환의 마지막 — 한 점에서 퍼지는 원 */}
      {portal && <div className={styles.portal} data-on={portal.on ? '' : undefined} style={{ '--px': `${portal.x}px`, '--py': `${portal.y}px` } as CSSProperties} aria-hidden="true" />}
    </div>
  )
}

// 가는 선 화살표 (↗) — 글꼴에 기대지 않게 SVG 로
function Arrow() {
  return (
    <svg viewBox="0 0 16 16" width="1em" height="1em" fill="none" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4.5 11.5 11.5 4.5M5.5 4.5h6v6" />
    </svg>
  )
}

// 터치 이동 스틱 (왼쪽 아래). 오른쪽 화면 드래그는 시점, 탭은 선택.
function Joystick({ engine }: { engine: MarketEngine }) {
  const base = useRef<HTMLDivElement>(null)
  const [knob, setKnob] = useState({ x: 0, y: 0 })
  const id = useRef<number | null>(null)
  const move = (e: RPointerEvent) => {
    const r = base.current!.getBoundingClientRect()
    const R = r.width / 2
    let x = (e.clientX - (r.left + R)) / R
    let y = (e.clientY - (r.top + R)) / R
    const l = Math.hypot(x, y)
    if (l > 1) {
      x /= l
      y /= l
    }
    setKnob({ x, y })
    engine.input.joy.x = x
    engine.input.joy.y = -y
  }
  const end = () => {
    id.current = null
    setKnob({ x: 0, y: 0 })
    engine.input.joy.x = engine.input.joy.y = 0
  }
  useEffect(() => end, []) // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div
      ref={base}
      className={styles.joy}
      onPointerDown={(e) => {
        e.stopPropagation()
        id.current = e.pointerId
        base.current?.setPointerCapture(e.pointerId)
        move(e)
      }}
      onPointerMove={(e) => e.pointerId === id.current && move(e)}
      onPointerUp={end}
      onPointerCancel={end}
      aria-hidden="true"
    >
      <span style={{ '--x': knob.x, '--y': knob.y } as CSSProperties} />
    </div>
  )
}
