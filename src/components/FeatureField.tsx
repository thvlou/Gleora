import { useEffect, useRef, type RefObject } from 'react'

import { FEATURES } from '../features.ts'
import type { FieldScene } from '../field/FieldScene.ts'
import styles from './FeatureField.module.css'

// 피쳐 9개 3D 필드 (three.js). 배경 셰이더 위에 투명 캔버스로 얹는다.
// three.js 와 모델은 표지가 뜬 뒤 잠시 있다가 미리 내려받아(표지 첫 로딩을 늦추지 않게),
// 로고를 눌렀을 때 바로 펼쳐지게 한다.
// focus 가 정해지면 그 오브젝트를 slot 자리로 옮겨 오르골처럼 돌린다 (피쳐 목록 화면).
export function FeatureField({
  open,
  focus,
  onSelect,
  slot,
}: {
  open: boolean
  focus: number // -1 = 없음
  onSelect: (index: number) => void
  slot: RefObject<HTMLDivElement | null>
}) {
  const root = useRef<HTMLDivElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const labels = useRef<(HTMLButtonElement | null)[]>([])
  const scene = useRef<FieldScene | null>(null)

  const openRef = useRef(open)
  const focusRef = useRef(focus)
  const selectRef = useRef(onSelect)
  const startRef = useRef<() => void>(() => {})
  useEffect(() => {
    selectRef.current = onSelect
  }, [onSelect])

  useEffect(() => {
    const el = root.current
    const cv = canvas.current
    if (!cv || !el) return
    let alive = true
    let field: FieldScene | null = null
    const start = () =>
      import('../field/FieldScene.ts')
        .then(({ FieldScene }) => {
          if (!alive || field) return
          field = new FieldScene(cv, FEATURES, labels.current as HTMLElement[])
          field.onVisibleChange = (visible) => {
            el.style.visibility = visible ? 'visible' : 'hidden'
          }
          field.onSelect = (i) => selectRef.current(i)
          field.getFocusSlot = () => slot.current?.getBoundingClientRect() ?? null
          scene.current = field
          if (import.meta.env.DEV) Object.assign(window, { __gleoraField: field }) // 개발 중 점검용
          field.load()
          field.setOpen(openRef.current)
          field.setFocus(focusRef.current)
        })
        .catch((e) => console.warn('Failed to start 3D field', e)) // WebGL 이 없는 환경 등
    const preload = window.setTimeout(start, 1200)
    startRef.current = start
    return () => {
      alive = false
      window.clearTimeout(preload)
      field?.dispose()
      scene.current = null
    }
  }, [slot])

  useEffect(() => {
    openRef.current = open
    if (open && !scene.current) startRef.current()
    scene.current?.setOpen(open)
  }, [open])

  useEffect(() => {
    focusRef.current = focus
    scene.current?.setFocus(focus)
  }, [focus])

  const browsing = open && focus < 0
  return (
    <div ref={root} className={styles.field} data-open={open ? '' : undefined} style={{ visibility: 'hidden' }}>
      <canvas ref={canvas} className={styles.canvas} />
      {/* 이름표 — 오브젝트를 따라다닌다. 키보드로도 피쳐를 열 수 있게 버튼으로 (마우스는 캔버스가 받는다) */}
      <ul className={styles.labels} aria-label="피쳐">
        {FEATURES.map((f, i) => (
          <li key={f.key}>
            <button
              ref={(node) => {
                labels.current[i] = node
              }}
              type="button"
              className={styles.label}
              tabIndex={browsing ? 0 : -1}
              onClick={() => onSelect(i)}
            >
              {f.label}
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
