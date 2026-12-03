import { useCallback, useEffect, useRef, useState, type CSSProperties, type RefObject } from 'react'

import { FeatureField } from '../components/FeatureField.tsx'
import { ReferenceList } from '../components/ReferenceList.tsx'
import { FEATURES } from '../features.ts'
import { LogoLetter } from '../components/LogoLetter.tsx'
import { BACK_GLYPHS, BACK_LABEL, BACK_LETTER_COUNT, BACK_STATIC_SCALE, useStatic } from '../components/staticEffect.ts'
import { ShaderCanvas } from '../components/ShaderCanvas.tsx'
import { Stage } from '../components/Stage.tsx'
import { LOGO_LETTERS, STATIC_LOGO_BOX } from '../logo.ts'
import { STATIC_FILL_CHAIN } from '../shaders.ts'
import styles from './StaticSection.module.css'

// 표지 사진 3장(선글라스·시계·레코드 라벨)은 출처를 확인할 수 없어 공개 버전에서 뺐다 (2026-12-03).

// 표지 ↔ 메인. 로고를 누르면 표지(로고·이미지)가 물러나고 같은 배경 위에 피쳐 9개가 화면 가득 펼쳐진다.
function useEntered(logo: RefObject<HTMLElement | null>, back: RefObject<HTMLButtonElement | null>) {
  const [entered, setEntered] = useState(false)
  const first = useRef(true)

  // 전환하면 포커스를 다음 화면의 첫 조작으로 옮긴다 (첫 렌더는 건드리지 않음)
  useEffect(() => {
    if (first.current) {
      first.current = false
      return
    }
    ;(entered ? back.current : logo.current)?.focus({ preventScroll: true })
  }, [entered, back, logo])

  return [entered, setEntered] as const
}

export function StaticSection() {
  const { root: logo, letters, yellows, reds, sparks, start, stop } = useStatic(LOGO_LETTERS.length)
  const back = useStatic(BACK_LETTER_COUNT, BACK_STATIC_SCALE)
  const slot = useRef<HTMLDivElement>(null)
  const [entered, setEntered] = useEntered(logo, back.root)
  // 피쳐 목록 — 필드에서 오브젝트를 누르면 그 피쳐의 레퍼런스 목록을 연다
  const [feature, setFeature] = useState(-1)
  const listing = entered && feature >= 0

  const enter = () => {
    stop()
    setEntered(true)
  }
  const goBack = useCallback(() => {
    if (feature >= 0) setFeature(-1)
    else setEntered(false)
  }, [feature, setEntered])

  // ← Gleora — 어느 화면에서든 바로 표지로
  const goHome = () => {
    back.stop()
    setFeature(-1)
    setEntered(false)
  }

  // Esc — 목록 → 필드 → 표지 순으로 한 단계씩 물러난다
  useEffect(() => {
    if (!entered) return
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && goBack()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [entered, goBack])

  return (
    <section className={styles.section} aria-label="Gleora">
      <ShaderCanvas className={styles.fill} shaders={STATIC_FILL_CHAIN} />
      <Stage>
        <div className={styles.cover} data-away={entered ? '' : undefined} inert={entered}>
          <button
            ref={logo}
            type="button"
            className={styles.logo}
            style={{ left: STATIC_LOGO_BOX.x, top: STATIC_LOGO_BOX.y, width: STATIC_LOGO_BOX.w, height: STATIC_LOGO_BOX.h }}
            onPointerEnter={start}
            onPointerLeave={stop}
            onClick={enter}
            aria-label="Gleora — 피쳐 보기"
          >
            {LOGO_LETTERS.map((l, i) => {
              const mask = { maskImage: `url("${l.src}")` } as CSSProperties
              return (
                <LogoLetter
                  key={l.name}
                  letter={l}
                  origin={STATIC_LOGO_BOX}
                  innerRef={(el) => {
                    letters.current[i] = el
                  }}
                >
                  <div
                    ref={(el) => {
                      yellows.current[i] = el
                    }}
                    className={`${styles.ghost} ${styles.ghostYellow}`}
                    style={mask}
                  />
                  <div
                    ref={(el) => {
                      reds.current[i] = el
                    }}
                    className={`${styles.ghost} ${styles.ghostRed}`}
                    style={mask}
                  />
                </LogoLetter>
              )
            })}
            <svg ref={sparks} className={styles.sparks} aria-hidden="true" />
          </button>
        </div>
      </Stage>
      <FeatureField open={entered} focus={listing ? feature : -1} onSelect={setFeature} slot={slot} />
      <ReferenceList feature={listing ? FEATURES[feature] : null} slotRef={slot} />
      <button
        ref={back.root}
        type="button"
        className={styles.back}
        data-show={entered ? '' : undefined}
        tabIndex={entered ? 0 : -1}
        aria-hidden={!entered}
        aria-label={BACK_LABEL}
        onPointerEnter={back.start}
        onPointerLeave={back.stop}
        onClick={goHome}
      >
        {BACK_GLYPHS.map(({ ch, i }, k) =>
          i < 0 ? (
            ch
          ) : (
            <span
              key={k}
              ref={(el) => {
                back.letters.current[i] = el
              }}
              className={styles.backLetter}
            >
              <span
                ref={(el) => {
                  back.yellows.current[i] = el
                }}
                className={`${styles.ghost} ${styles.ghostText} ${styles.ghostYellow}`}
                aria-hidden="true"
              >
                {ch}
              </span>
              <span
                ref={(el) => {
                  back.reds.current[i] = el
                }}
                className={`${styles.ghost} ${styles.ghostText} ${styles.ghostRed}`}
                aria-hidden="true"
              >
                {ch}
              </span>
              <span className={styles.backGlyph}>{ch}</span>
            </span>
          ),
        )}
        <svg ref={back.sparks} className={styles.sparks} aria-hidden="true" />
      </button>
    </section>
  )
}
