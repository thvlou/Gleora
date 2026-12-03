import { useEffect, useRef, useState, type CSSProperties, type MouseEvent, type RefObject } from 'react'

import type { Feature } from '../features.ts'
import { REFERENCES } from '../references.ts'
import styles from './ReferenceList.module.css'

// 피쳐 레퍼런스 목록 — Figma Frame 6. 왼쪽에 피쳐 이름·릴 아이콘·붉은 선·사이트 목록,
// 오른쪽 빈자리(slot)는 3D 필드가 고른 오브젝트를 옮겨 와 오르골처럼 돌리는 자리다.
//
// 모션 (signature easing = MD3 emphasized-decelerate, 길이 240 / 520 / 760ms):
// 들어올 때 3D 오브젝트가 먼저 건너가고(필드 쪽 스프링) → 제목이 아래에서 올라오고 → 선이 왼쪽부터 그어지며
// 릴이 굴러 들어오고 → 목록이 위에서부터 28ms 간격으로 내려앉는다. 나갈 때는 같은 순서를 짧고 빠르게 거꾸로.
export function ReferenceList({
  feature,
  slotRef,
  onVisit,
}: {
  feature: Feature | null
  slotRef: RefObject<HTMLDivElement | null>
  // 줄을 눌렀을 때 (시장 화면은 빨려 들어가는 전환을 재생한 뒤 연다). 없으면 그냥 새 탭 링크
  onVisit?: (e: MouseEvent<HTMLAnchorElement>, url: string) => void
}) {
  // 닫히는 동안에도 마지막 피쳐 내용을 그대로 보여 준다
  const last = useRef(feature)
  if (feature) last.current = feature
  const shown = feature ?? last.current
  const list = shown ? (REFERENCES[shown.key] ?? []) : []

  // 처음 그려진 다음 프레임에 열린 상태로 — 그래야 들어오는 전환이 재생된다
  const [live, setLive] = useState(false)
  const title = useRef<HTMLHeadingElement>(null)
  useEffect(() => {
    if (!feature) {
      setLive(false)
      return
    }
    let id = requestAnimationFrame(() => {
      id = requestAnimationFrame(() => {
        setLive(true)
        title.current?.focus({ preventScroll: true })
      })
    })
    return () => cancelAnimationFrame(id)
  }, [feature])

  const scroller = useRef<HTMLOListElement>(null)
  useEffect(() => {
    if (feature) scroller.current?.scrollTo({ top: 0 })
  }, [feature])

  return (
    <section
      className={styles.screen}
      data-open={live ? '' : undefined}
      aria-hidden={!feature}
      inert={!feature}
      aria-label={shown ? `${shown.label} — ${list.length} references` : undefined}
    >
      <h2 ref={title} className={styles.title} tabIndex={-1}>
        <span className={styles.titleText}>{shown?.label}</span>
      </h2>

      <div className={styles.rule} aria-hidden="true">
        <span className={styles.reelIn}>
          <Reel className={styles.reel} />
        </span>
        <span className={styles.line} />
      </div>

      <ol ref={scroller} className={styles.list}>
        {list.map((r, i) => (
          <li key={r.id} className={styles.row} style={{ '--i': Math.min(i, 14) } as CSSProperties}>
            <a className={styles.link} href={r.url} target="_blank" rel="noopener noreferrer" onClick={onVisit && ((e) => onVisit(e, r.url))}>
              {r.name}
              <span className={styles.arrow} aria-hidden="true">
                <i />
              </span>
            </a>
          </li>
        ))}
      </ol>

      <div ref={slotRef} className={styles.slot} aria-hidden="true" />
    </section>
  )
}

// 필름 릴처럼 구멍 여섯 개가 난 작은 원판 (Figma 의 Subtract + 원 반복 그룹)
function Reel({ className }: { className?: string }) {
  const holes = [0, 60, 120, 180, 240, 300].map((a) => {
    const r = (a * Math.PI) / 180
    return { cx: 8 + 4.55 * Math.cos(r), cy: 8 + 4.55 * Math.sin(r) }
  })
  return (
    <svg className={className} viewBox="0 0 16 16" width="16" height="16">
      <defs>
        <mask id="gleora-reel-holes">
          <rect width="16" height="16" fill="#fff" />
          {holes.map((h) => (
            <circle key={`${h.cx}-${h.cy}`} cx={h.cx} cy={h.cy} r="2.1" fill="#000" />
          ))}
          <circle cx="8" cy="8" r="1" fill="#000" />
        </mask>
      </defs>
      <circle cx="8" cy="8" r="8" fill="currentColor" mask="url(#gleora-reel-holes)" />
    </svg>
  )
}
