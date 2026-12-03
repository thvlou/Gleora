import { forwardRef, useImperativeHandle, type CSSProperties } from 'react'

import { LOGO_LETTERS, STATIC_LOGO_BOX } from '../logo.ts'
import { LogoLetter } from './LogoLetter.tsx'
import { BACK_GLYPHS, BACK_LABEL, BACK_LETTER_COUNT, BACK_STATIC_SCALE, useStatic } from './staticEffect.ts'
import styles from './Static.module.css'

// 정식 Gleora 로고(Figma 글자 SVG + Channel mixer) — 호버하면 정전기.
// 크기는 Figma 로고 박스(302×160) 기준, scale 로 키운다.
export const StaticLogo = forwardRef<HTMLButtonElement, {
  scale?: number
  label: string
  onActivate: () => void
}>(function StaticLogo({ scale = 1, label, onActivate }, ref) {
  const { root, letters, yellows, reds, sparks, start, stop } = useStatic(LOGO_LETTERS.length)
  useImperativeHandle(ref, () => root.current as HTMLButtonElement)
  const box = STATIC_LOGO_BOX
  return (
    <button
      ref={root}
      type="button"
      className={styles.logo}
      style={{ width: box.w * scale, height: box.h * scale } as CSSProperties}
      onPointerEnter={start}
      onPointerLeave={stop}
      onClick={() => {
        stop()
        onActivate()
      }}
      aria-label={label}
    >
      <span style={{ position: 'absolute', left: 0, top: 0, width: box.w, height: box.h, transform: `scale(${scale})`, transformOrigin: '0 0' }}>
        {LOGO_LETTERS.map((l, i) => {
          const mask = { maskImage: `url("${l.src}")` } as CSSProperties
          return (
            <LogoLetter
              key={l.name}
              letter={l}
              origin={box}
              innerRef={(el) => {
                letters.current[i] = el
              }}
            >
              <div ref={(el) => { yellows.current[i] = el }} className={`${styles.ghost} ${styles.ghostYellow}`} style={mask} />
              <div ref={(el) => { reds.current[i] = el }} className={`${styles.ghost} ${styles.ghostRed}`} style={mask} />
            </LogoLetter>
          )
        })}
        <svg ref={sparks} className={styles.sparks} aria-hidden="true" />
      </span>
    </button>
  )
})

// ← Gleora — 어디서든 표지로. 로고와 같은 정전기를 0.3배로.
export const StaticBackButton = forwardRef<HTMLButtonElement, {
  className?: string
  onActivate: () => void
  hidden?: boolean
}>(function StaticBackButton({ className, onActivate, hidden }, ref) {
  const back = useStatic(BACK_LETTER_COUNT, BACK_STATIC_SCALE)
  useImperativeHandle(ref, () => back.root.current as HTMLButtonElement)
  return (
    <button
      ref={back.root}
      type="button"
      className={`${styles.back} ${className ?? ''}`}
      tabIndex={hidden ? -1 : 0}
      aria-hidden={hidden}
      aria-label={BACK_LABEL}
      onPointerEnter={back.start}
      onPointerLeave={back.stop}
      onClick={() => {
        back.stop()
        onActivate()
      }}
    >
      {BACK_GLYPHS.map(({ ch, i }, k) =>
        i < 0 ? (
          ch
        ) : (
          <span key={k} ref={(el) => { back.letters.current[i] = el }} className={styles.backLetter}>
            <span ref={(el) => { back.yellows.current[i] = el }} className={`${styles.ghost} ${styles.ghostText} ${styles.ghostYellow}`} aria-hidden="true">{ch}</span>
            <span ref={(el) => { back.reds.current[i] = el }} className={`${styles.ghost} ${styles.ghostText} ${styles.ghostRed}`} aria-hidden="true">{ch}</span>
            <span className={styles.backGlyph}>{ch}</span>
          </span>
        ),
      )}
      <svg ref={back.sparks} className={styles.sparks} aria-hidden="true" />
    </button>
  )
})

// 효과 없는 정식 로고 (로딩 화면 등)
export function LogoMark({ scale = 1 }: { scale?: number }) {
  const box = STATIC_LOGO_BOX
  return (
    <span role="img" aria-label="Gleora" style={{ position: 'relative', display: 'block', width: box.w * scale, height: box.h * scale }}>
      <span style={{ position: 'absolute', left: 0, top: 0, width: box.w, height: box.h, transform: `scale(${scale})`, transformOrigin: '0 0' }}>
        {LOGO_LETTERS.map((l) => (
          <LogoLetter key={l.name} letter={l} origin={box} />
        ))}
      </span>
    </span>
  )
}
