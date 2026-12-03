# Gleora 아카이빙 보고서

- **작성:** 2026-11-04, 프로젝트 아카이빙 리서처 역할.
- **근거 자료:**
  - Claude Code 대화 기록 14개 세션 (사용자 발화 248개, 2026-08-06 ~ 11-04)
  - git (ref_prototype, Gleora)
  - `devlog.md`, `HANDOFF.md`, `curation-report.md`
- **날짜별 상세:** [production-log.md](production-log.md). 이 문서의 날짜도 한국 시간 기준이다.
- **태그:**
  - [직접 제작] 사용자가 만들었거나 외부에서 가져온 것
  - [지시·판단] AI 가 실행하되 방향·기준은 사용자가 정한 것
  - [AI 생성 수용] AI 제안을 큰 수정 없이 받아들인 것
  - 애매하면 낮은 쪽으로 붙였다.

---

## A. 프로젝트 개요

- **프로젝트명:** Gleora. 2026-10-19 까지는 Reference Vault (`refvault`) 였다.
  - 근거: 커밋 `49456e6` "레포 구조 정리 및 이름을 Gleora 로 통일"
- **유형:** 웹. 디자인 레퍼런스 사이트를 9개 피쳐로 나눠 손으로 고른 디렉토리다. 비상업 개인 사이드 프로젝트다.
  - 근거: `ref_prototype/docs/prd-v2.md` 0장
- **기간:** 2026-08-06 ~ 2026-11-04 (진행 중). 대화 기록이 남은 작업일은 24일이다.
- **규모 (세 시기):**
  - 1기 Reference Vault (08-06 ~ 08-19): 호버 리스트 1화면 + 링크 제안 흐름 4단계(입력 · 로딩 · 완료 · 모바일). 레퍼런스 26개.
  - 2기 폴더 UI (08-27 ~ 10-06): 코버플로 카드 9장 + 카드마다 인터랙션. 근거: 커밋 `c73904f`
  - 3기 Gleora v2 (10-19 ~): 표지 · 3D 필드 · 피쳐 목록 3화면, 피쳐 9개, 레퍼런스 417개(보류 17, 제외 99). 근거: `src/data/references.json`, `curation-report.md`
- **지금 보여줄 수 있는 산출물:**
  - 배포: `refvault-app.vercel.app` (1기 Reference Vault). Gleora v2 는 배포 기록이 없다.
  - 레포:
    - `github.com/thvlou/Gleora` (v2, public)
    - `github.com/thvlou/Gleora-legacy` (1·2기)
    - 로컬 태그 `reference-vault`, `gleora-v1`, `gleora-v2`
  - 문서: `docs/BRIEF.md` (현재 컨셉·화면 브리핑), `prd-v2.md`, `curation-report.md`
  - 미커밋 상태: Frame 6 목록 화면, `references.json`, Thunder 글꼴, `← Gleora` 버튼 복원, 이 기록 폴더. 사용자 결정 "아직 로컬에만"(11-03).

## B. 작업 환경 & 툴체인

| 구분 | 도구 | 쓴 곳 | 선택 주체 / 이유 | 근거 |
|---|---|---|---|---|
| AI | Claude Code (데스크톱 앱 Code 탭) | 전 기간 구현·조사·문서 | 사용자 | 세션 14개 |
| 디자인 | Figma (디자인·프로토타입·셰이더 효과) | 로고, Hit me·입력·로딩·완료 화면, 커버 2종, Frame 6 | 사용자. 디자인 원본은 사용자가 Figma 에서 만들었다 | Figma 노드 10120:254, 10182-692, 10699:1574, Frame 6 CSS |
| 3D | Blender 5.2 | Archive Objects 9종 (GLB) | 기록 없음 (Q3) | `gleora-archive-3d/README.md` |
| 배포·알림 | Vercel (Edge Function), Slack Incoming Webhook | 링크 제안 알림 | 사용자 지정: "슬랙도 알림 기능 정도만, 배포는 버셀로" | 세션 728037f9 |
| 검증 | Playwright + Chrome 헤디드 (`--enable-unsafe-webgpu`) | 3기 화면 검증 | AI. 숨은 미리보기 창이 렌더링을 멈춰서 | HANDOFF §4 |
| 데이터 | Python 스크립트, 분류·검수 서브 에이전트 | 533 → 417 큐레이션 | AI 설계, 기준과 결정은 사용자 | `data-curation/work/` |
| **MCP** | Figma MCP (claude.ai 커넥터, 이후 Figma 플러그인) | 노드 분석, SVG 내보내기, 로고 컴포넌트·프로토타입 작성 | 디자인 원본이 Figma 에 있어서 | 08-12 ~ 10-20 |
| MCP | Claude in Chrome | Freesources 분석, Slack 웹훅 생성 | 로그인된 실제 브라우저가 필요해서 | 08-14, 08-27 |
| MCP | Claude 내장 브라우저 (preview) | 개발 서버 화면 확인 | 기본 도구 | 전 기간 |
| MCP | REA (reverse engineering) | motion.dev/ui Sphere 동작 관찰 | 사용자가 `/reverse-engineer-anything` 스킬 호출 | 10-20 |
| MCP | Notion | 모은 레퍼런스 목록 띄우기 | 사용자 요청 | 세션 ecab3349 (09-01) |
| MCP | Mermaid 검증기, visualize | PRD 다이어그램, Hit me 데모 3안 | AI | 10-19 ~ 20, 08-14 |
| MCP | ThinkCode (pull_files) | 초기 코드 가져오기 → 08-12 폐기 | 사용자: "thinkcode는 이제 고려 하지마" | 08-06 ~ 12 |
| 스택 (사용자 지정) | Vite + TypeScript | 전 기간 | "ThinkCode 컨테이너에서 그대로 실행되는 Vite + TypeScript 스택만 사용해줘" | 세션 2307f67e |
| 스택 (사용자 제공) | Figma 셰이더 런타임 (WebGPU), 셰이더 파라미터 | 표지 배경·렌즈·로고 색 | Figma 에서 저작한 값을 그대로 썼다 | `src/lib/`, `src/shaders.ts` |
| 스택 (AI 선택) | React 19, CSS Modules, three.js 0.180 (GLTFLoader 등) | 3기 UI·3D 필드 | AI. 사용자는 "3d로"까지만 지정 | `package.json`, 커밋 `5c547e3` |
| 글꼴 (사용자 보유) | PP Palma Fizzy, Thunder LC | 1기 텍스트, 3기 라벨·목록 | 사용자 지정 / 사용자 폰트 폴더 원본 | 08-12, 11-02 |

## C. 기획·설계 터치

- **문제 정의:** 첫 프롬프트는 ThinkCode 코드를 가져오라는 요청이었다(08-06). 제품 문제를 정의한 것은 08-27 이다.
  - 근거: "카테고리화, … 장바구니에 담듯, 로그인 기능은 없지만 … 자기만의 즐겨찾기를 만들 수 있는 개인화 기능" (08-27)
  - 그 결과 PRD v1 이 나왔다. 10-20 에 PRD v2 의 명제("규모가 아니라 찾아지는 것과 설명이 있는 것")로 정리됐다. PRD 본문은 AI 가 썼다 [AI 생성 수용].
- **기능 범위를 좁히거나 바꾼 결정:**
  - 링크 자동 등록 → "내가 검토 후 … 슬랙도 알림 기능 정도만" (08-13) [지시·판단]
  - 로고 API · Three.js 거절 → 텍스트 3D 압출 (08-12) [지시·판단]
  - PRD v2 에서 AI 가 제안한 화면·미리보기·제안 진입점: "제안한 부분은 일단 제외하고"로 미정 처리 (10-20) [지시·판단]
  - Hit me 버튼 전체 삭제 (10-06), 실크 커버 삭제 (10-20) [지시·판단]
  - 레퍼런스 목록 공개 보류: "아직 로컬에만" (11-03) [지시·판단]
- **구조 결정:**
  - 항상 10칸이 보이는 무한 루프 목록 (08-13)
  - 분류 축 이름 "Features" (08-27, AI 제안은 Topic)
  - 중앙 카드는 클릭해도 이동하지 않고 측면 카드만 이동 (09-01)
  - Esc 로 한 단계씩 물러나는 흐름은 AI 설계 [AI 생성 수용]
  - 모바일 링크 추가: 바텀시트 대신 "화면 중앙 심플 카드" (08-18) [지시·판단]
- **데이터 결정 (10-27):**
  - 사용자가 직접 정한 기준은 "이미지 최적화·변환 도구는 photo로 되돌려줘"와 "하나씩 물어봐줘"라는 진행 방식이다 [지시·판단].
  - 나머지 8건은 AI 권고안을 골랐다 [AI 생성 수용].

## D. 디자인 터치

| 항목 | 내용 | 태그 | 근거 |
|---|---|---|---|
| 로고 "Gleora" | Figma 에서 만든 Neo Zine 서체 로고. 코드에는 SVG 패스로 옮겼다 | [직접 제작] | 노드 10699:1574, `design/assets/gleora-logo-figma-export.svg` |
| 표지 2종 (실크·정전기) | Figma 셰이더 효과(Moving gradient · Lens distortion · Channel mixer)와 파라미터 | [직접 제작] | `src/shaders.ts` (Figma 저작 값) |
| 로고 호버 정전기 | Figma 프로토타입 상태 3개 → 웹에서는 글자 떨림 · 노랑/빨강 잔상 · 스파크 | [지시·판단] | HANDOFF §5, `StaticSection.tsx` |
| 커버 사진 3장 | 선글라스 · 크로노그래프 시계 · 레코드 라벨 | 기록 없음 (Q5) | `src/assets/images/image-1~3.png` |
| Archive Objects 9종 | CRT 터미널 · 배전반 · 롤러 · 타자기 · 영화 카메라 · 접이식 카메라 · 색상 큐브 · STOP 표지판 · CPU 기판 | [직접 제작] (가져온 에셋, 제작 주체는 Q3) | `gleora-archive-3d/README.md` |
| Frame 6 목록 화면 | 제목 96/88, 행 42/39, 69px 간격, 릴 아이콘, 붉은 선 | [직접 제작] 디자인 / [지시·판단] 구현 | Frame 6 CSS (11-02 발화) |
| 1기 Hit me · 입력 · 로딩 · 완료 화면 | Figma 디자인을 SVG 로 직접 내보내 재현 | [직접 제작] 디자인 / [지시·판단] 구현 | 노드 10182-692, 10175-496, 10181:618 |
| GRAPHIC 손, COLOR 꽃 | `hand.png` 는 사용자 제공, 꽃은 사용자 레퍼런스 이미지 기준 | [직접 제작] 에셋 / [지시·판단] 구현 | devlog T24~T28 |
| 외부 인터랙션 코드 | Electric Border, PaintText, Floating Icons, 코버플로 (Originkit 등) | [직접 제작] (외부에서 가져옴) | 08-14, 08-27 발화 (출처 표기는 Q6) |
| 색 기준 | 1기: 배경 #B2B2B2, 글자 #FFE345 (사용자 지정). 3기: 로고 빨강 #FF181C, 노랑 #FFD044 | [지시·판단] / [직접 제작] (Figma) | 08-12 발화, `index.css` |
| 글꼴 기준 | "폰트 스타일은 로고 폰트 스타일로 통일" → League Gothic(AI 근사) → Thunder 원본(11-02) | [지시·판단] | 커밋 `132b4ce`, HANDOFF |

**초안 → 수정 사례**

1. **3D 로고 재질 (08-12):**
   - AI 가 화이트 → 크롬 → 글로우 → 하이퍼 크롬을 차례로 시도했다.
   - 사용자: "ㅋㅋㅋㅋ이건 아니지 3d도 아니고 이미지 처럼 제대로된 크롬도 아니고" → "제일 처음에 만들었던 옐로 3d 텍스트 … 그게 제일 괜찮았어"
   - 결과: 앞면 #FFE345 / 뒷면 #6B5A12 의 14겹 압출로 돌아갔다.
2. **메인 3D 화면 (10-20 ~ 21):**
   - 구 갤러리(`9e608c7`) → 사용자: "구 모양이 너무 작으니까 … 웹 전체에 퍼져있는 식으로" → 화면 전체 필드(`5c547e3`)
   - → "작아보이거나 동떨어져보이지 않도록" → 한 덩어리 배치(`dd56419`)
   - AI 가 붙인 "01 WEB" 번호는 "숫자 없애줘"로 뺐다(`132b4ce`).

## E. 제작 과정

- **타임라인:**
  - **기획:**
    - 1기는 기획 문서 없이 바로 화면을 반복하며 만들었다.
    - 08-27 Freesources 565개 조사 → PRD v1 → 10-20 PRD v2.
  - **뼈대:**
    - 08-10 ~ 13 호버 리스트와 무한 루프
    - 08-27 폴더 UI 미리보기 HTML → 코버플로
    - 10-20 Figma 셰이더 커버
  - **반복:**
    - 08-14 ~ 19 링크 제안 흐름·배포·모바일
    - 08-28 ~ 10-06 카드 fx·손·꽃
    - 10-20 ~ 11-02 메인 3D 3회 교체와 목록 화면
    - 10-27 데이터 큐레이션
  - **마감:** 아직 없다. 공개 전 남은 일은 한 줄 설명 작성, 검색·보관함, 배포다(PRD v2 6장).
- **갈아엎은 지점:**

  | 대상 | 횟수 | 이유 |
  |---|---|---|
  | Hit me 버튼 외형 (08-14) | 약 5회 | "웹 컨셉이랑 동떨어진것 같기도", "때려보고 싶은" |
  | 3D 로고 재질 (08-12) | 약 5회 | CSS 로 크롬을 낼 수 없었다 |
  | 휠 스크롤 (08-13, 08-28) | 3회 + 5회 | 노치당 이벤트 수 차이, 한 칸 이동 |
  | GRAPHIC 손 (09-01 ~ 10-06) | 6회 이상 | 이미지 한 장의 한계, 미해결 |
  | 메인 화면 (10-20 ~ 21) | 3회 | 크기·분산, 에셋 교체 |
  | `← Gleora` 버튼 | 3회 | 효과 강도, 미커밋 코드 소실 |

- **AI 운용 방식 (사용자가 반복한 패턴):**
  - **원본 고정 지시:** "너가 절대로 임의로 수정하지마", "핵심 인터랙션 … 임의로 수정하지 말고 그대로", "컴포넌트 세부 설정 값을 정확하게 유지한채로"
  - **코드·디자인을 직접 붙여 넣어 전달:** 외부 효과 코드, Figma 노드 링크, Frame 6 CSS
  - **수정 전 판단부터 받기:** "가능한지부터 알려줘", "너도 같이 판단해줄래 뭐 수정은 하지 말고", "제약조건이 생기는 부분은 진행하지 말고 나에게 먼저 얘기해"
  - **비용·범위 통제:** "추가 웹 탐색 하지말고, 토큰 아끼려고", "요청과 다른 푸시는 진행하지 마"
  - **수치로 미세 조정:** "20% 줄여줘", "4px 더", "0.3s"
  - **스킬 호출로 품질 기준 지정:** `/motion-design`, `/high-end-visual-design`, `/reverse-engineer-anything`
  - **결정을 하나씩 받기:** "하나씩 물어봐줘"
  - **AI 쪽 검증:** 브라우저 DOM·스크린샷 대조, Playwright, 빌드 해시 확인. 기록은 devlog·HANDOFF 로 인계했다.

## F. 기여 구분표

| # | 작업 | 영역 | 기여 태그 | 근거 |
|---|---|---|---|---|
| 1 | Vite+TS 로컬 전환, ThinkCode 폐기 | 기획 | [지시·판단] | "thinkcode는 이제 고려 하지마" (08-12) |
| 2 | 1기 색·폰트 지정 | UI | [지시·판단] | "BG - #B2B2B2 / Text - #FFE345" (08-12) |
| 3 | 텍스트 3D 압출 호버 (API 거절) | UI | [지시·판단] | 08-12 발화, `HoverImageReveal.tsx` |
| 4 | 배경 텍스처 블롭 | 그래픽 | [지시·판단] | `TexturedBackground.tsx` |
| 5 | 10칸 무한 루프 휠 리스트 | 기능 | [지시·판단] | 08-13 발화 |
| 6 | 레퍼런스 URL·키워드 목록 (1기) | 데이터 | [직접 제작] | "지금은 이걸로만 사용해" (08-13), `refs.ts` |
| 7 | Hit me · 입력 · 로딩 · 완료 디자인 | UI | [직접 제작] | Figma 노드 10182-692 · 10175-496 · 10181:618 |
| 8 | 위 화면들 구현, 도망 · 타격 인터랙션 | 기능 | [지시·판단] | `AddFlow.tsx`, `SubmitButton.tsx` |
| 9 | 외부 효과 코드 (블롭, 전기 보더, 브러시, 이모지, 코버플로) | UI | [직접 제작] (가져옴) | 08-14, 08-27 발화 |
| 10 | Slack 알림 + Vercel Edge Function | MCP | [지시·판단] | `api/notify.ts` |
| 11 | Vercel 배포·도메인 | 기능 | [지시·판단] | `refvault-app.vercel.app` |
| 12 | 모바일 롱프레스·무한 벨트·중앙 카드 | UI | [지시·판단] | 08-16 ~ 18 발화 |
| 13 | Freesources 분석, 저작권 조사 | 기획 | [지시·판단] | devlog T14 · T15 |
| 14 | PRD v1 · v2 본문 | 기획 | [AI 생성 수용] (방향은 사용자) | `prd-v1.md`, `prd-v2.md` |
| 15 | 축 이름 Features | 기획 | [지시·판단] | "A로 Features로 바꿔주고" |
| 16 | 로고 Gleora | 그래픽 | [직접 제작] | Figma 10699:1574 |
| 17 | 코버플로 카드 · 그라디언트 · 유광 배경 | UI | [지시·판단] | devlog T19 ~ T22 |
| 18 | 카드 fx 9장 (전달 문서 기반) | UI | [AI 생성 수용] | devlog T23 |
| 19 | 손 · 꽃 애니메이션 | 그래픽 | [지시·판단] (에셋은 직접 제작) | devlog T24 ~ T28 |
| 20 | 커버 셰이더 디자인·파라미터 | 그래픽 | [직접 제작] | `src/shaders.ts` |
| 21 | 셰이더 Figma 차이 수정 (알파 합성 등) | 그래픽 | [AI 생성 수용] | `effects/matte.ts` |
| 22 | Figma 로고 호버 프로토타입 | 그래픽·MCP | [지시·판단] | HANDOFF §5 |
| 23 | 레포 분리 · 공개 · 커버 1종 | 기획 | [지시·판단] | 커밋 `2d8aee0`, `9ad1680` |
| 24 | 구 → 3D 필드 → 트랙볼 | UI | [지시·판단] | 커밋 `9e608c7`, `5c547e3`, `b406c17` |
| 25 | Archive Objects 3D 에셋 | 그래픽 | [직접 제작] (가져옴, Q3) | `gleora-archive-3d/` |
| 26 | 덩어리 배치 · 클립 연결 · 확대 | 기능 | [지시·판단] | 커밋 `dd56419`, `132b4ce` |
| 27 | 레퍼런스 시드 533 수집 | 데이터 | [지시·판단] | `data-seed-metadata.tsv` (08-27) |
| 28 | 분류 · 검수 파이프라인 | 데이터 | [AI 생성 수용] | `curation-report.md` |
| 29 | 이미지 도구 photo 복귀 | 데이터 | [지시·판단] | 10-27 발화 |
| 30 | 나머지 정책 8건 | 데이터 | [AI 생성 수용] | AskUserQuestion 응답 기록 |
| 31 | Frame 6 디자인 | UI | [직접 제작] | Frame 6 CSS |
| 32 | Frame 6 구현, 오르골 3D | UI | [지시·판단] | `ReferenceList.tsx`, `FieldScene.ts` |
| 33 | 레퍼런스 이름 정리 417 | 데이터 | [AI 생성 수용] | `name_overrides.json` |
| 34 | `← Gleora` 정전기 버튼 · 복원 | UI | [지시·판단] | 10-21, 11-04 발화 |
| 35 | BRIEF · 제작 기록 · 자동 기록 훅 | MCP | [지시·판단] | `docs/BRIEF.md`, `tools/archive-hook.py` |

## G. 포트폴리오 재료

**한 줄 요약**

> 레퍼런스 목록이 "많기만 하고 찾을 수 없다"는 문제 때문에 사용자가 분류 축·디자인·데이터 기준을 정하고 AI 의 구현을 여러 번 되돌렸다. 그 결과 9개 피쳐를 옛 사물 3D 로 고르는 디렉토리와, 533개에서 417개로 검증한 데이터가 나왔다.

**스토리 포인트**

1. **로고 API 대신 텍스트 압출 (08-12)**
   - 상황: 호버하면 사이트 로고를 보여주고 싶었고, AI 는 로고 API 방식이 가능하다고 답했다.
   - 판단: 사용자는 API 와 Three.js 를 빼고 "로고 텍스트를 3D로 압출"하기로 했다. 크롬 재질을 다섯 번 시도한 뒤에는 첫 버전으로 돌아갔다.
   - 결과: 외부 의존 없이 CSS 만으로 도는 노란 압출 로고가 1기의 시그니처가 됐다.
2. **"구가 너무 작다" (10-20 ~ 21)**
   - 상황: motion.dev Sphere 를 참고한 구 갤러리가 하루 만에 완성됐다.
   - 판단: 사용자는 "구에 한정짓지 말고 웹 전체에", "작아보이거나 동떨어져보이지 않도록"을 기준으로 두 번 갈아엎게 했다.
   - 결과: 화면을 채우는 한 덩어리 3D 필드가 됐다. 목록 화면에서는 고른 오브젝트가 오르골처럼 돈다.
3. **데이터를 하나씩 결정 (10-27)**
   - 상황: AI 분류·검수 뒤 정책 판단이 필요한 항목이 남았다.
   - 판단: 사용자는 일괄 승인하지 않고 "하나씩 물어봐줘"로 결정했다. 이미지 도구는 photo 로 되돌렸다.
   - 결과: 417개, 보류 17, 제외 99. 제외 사유가 파일로 남았다.

**증거물 목록 (지금 캡처 가능한 위치)**

| 증거 | 위치 |
|---|---|
| 1기 · 2기 화면 캡처 | `ref_prototype/design/captures/reference-vault/` (6장), `gleora-v1/` (20장) |
| 3기 캡처 | `ref_prototype/design/captures/gleora-v2/` (6장). 목록 화면은 새로 찍어야 한다 |
| README 이미지 | `ref_prototype/docs/images/` (hero, cards, color-bloom, graphic-grab) |
| 3D 에셋 개요 | `Gleora/gleora-archive-3d/overview.png`, `renders/` |
| 로고 원본 | `ref_prototype/design/assets/gleora-logo-figma-export.svg` |
| 데이터 근거 | `ref_prototype/data-curation/curation-report.md`, `references-excluded.tsv` |
| 발화 원문 | 이 문서 C · D 와 `production-log.md` 의 인용, 이후는 `docs/archive/raw/` |
| 실행 화면 | `npm run dev` (Gleora) — 표지 정전기 호버, 3D 필드 회전·확대, 목록 오르골. 배포본 `refvault-app.vercel.app` (1기) |
| Hit me 데모 3안 | `public/hit-me-demo.html` 은 지금 폴더에 없다. git 기록에서 찾아야 한다 |

**설계 의도가 드러난 사용자 발화 (원문)**

1. "차라리 로고 이미지를 API로 뽑아주는게 아니라 로고 텍스트를 3D로 압출해서 배경 로고가 360도 좌우로 도는 애니메이션이 되게끔만 적용해보고" (08-12)
2. "레퍼런스가 추가된다고 웹에 텍스트 섹션이 수직으로 더 길어지는게 아니라 … 항상 10개의 레퍼런스가 고정으로 섹션에 유지되도록" (08-13)
3. "버튼이 진짜 좀 눌러보고 싶은, 떄려보고 싶은 디자인이나 효과면 좋겠는데" (08-14)
4. "지금은 구 모양이 너무 작으니까 구에 한정짓지 말고 웹 전체에 퍼져있는 식으로 변경해볼래" (10-20)
5. "기존 피쳐 3d 요소들과 이어지도록 우측 빈 공간에 피쳐 3d 에셋이 자체적으로 오르골처럼 돌아가고 둥둥 떠있도록 표현해줘" (11-02)

## H-3. MCP · 자동화

**연결 구성도**

```
[방문자] ─URL 입력─▶ AddFlow(React) ─POST─▶ Vercel Edge Function api/notify.ts ─▶ Slack Incoming Webhook ─▶ 사용자 DM
                                                    (웹훅 값: .env.local / Vercel env, 비공개)
[사용자 Figma] ─Figma MCP─▶ Claude Code ─▶ SVG·노드 값·프로토타입 (로고, 버튼, 화면)
[Figma 셰이더] ─코드 복사─▶ src/lib 런타임(WebGPU) + src/shaders.ts 파라미터
[motion.dev/ui] ─REA MCP 관찰─▶ 구 갤러리 원리 → three.js 필드 (코드 미사용)
[Freesources·웹] ─Claude in Chrome / WebFetch─▶ 시드 533 ─Python·서브 에이전트─▶ references.json 417
[Claude Code 훅] UserPromptSubmit · Stop ─▶ tools/archive-hook.py ─▶ docs/archive/raw + production-log 강제
```

**선정 비교 · 버린 대안**

- **ThinkCode 컨테이너 연동** (pull_files): 08-12 폐기, 로컬 Vite 로 전환.
- **Clearbit 로고 API, Three.js / React Three Fiber:** 1기에서 거절.
- **링크 자동 등록:** 정적 사이트라 불가. Slack 알림 + 채팅 검토로 축소.
- **Figma `get_design_context`:** Tailwind 변환이 손그림 외곽선을 `border` 로 뭉갰다. 노드를 SVG 로 직접 내보내는 방식으로 바꿨다(08-13).
- **Motion+ Sphere 코드:** 쓰지 않고 REA 로 원리만 관찰했다.
- **이미지 생성 도구:** 이 환경에 없었다. 손 에셋은 기존 `hand.png` 를 둘로 잘랐다(10-02).

**실패 · 우회 기록**

- **Slack 웹훅 생성 (Claude in Chrome):** 크롬에 다른 워크스페이스 세션만 있었다. 사용자가 직접 로그인하고 새 워크스페이스를 만들었다. 비밀번호 입력은 AI 가 하지 않았다.
- **Vercel:**
  - 엉뚱한 폴더에서 `reference` 프로젝트를 만들었다(08-16).
  - `vercel link` 가 빈 `ref_prototype` 프로젝트를 만들었다(08-19).
  - alias 가 SSO 보호에 걸린 문제는 `vercel domains add` 로 풀었다.
  - 환경변수 미등록은 `vercel env add` 로 3개 환경에 넣었다.
- **미리보기 브라우저:**
  - 창이 숨겨지면 rAF 가 멈췄다. 1·2기에는 DOM·computed style 로 검증했다.
  - 3기에는 Playwright 헤디드 Chrome 으로 옮겼다.
  - 레퍼런스 mp4 는 디코딩되지 않아 ffmpeg 로 프레임을 추출했다.
- **실행 환경:**
  - `tc-dev` 가 이 PC 에 없어 `npm run dev` 로 실행했다.
  - git "Author identity unknown" 은 저장소 로컬 사용자 설정으로 풀었다.
  - Windows cp949 콘솔은 UTF-8 파일 출력으로 우회했다.
  - 메모리 부족으로 세션과 dev 서버가 중단된 일이 있었다(10-29).
- **기록 자동화:**
  - 서브 에이전트 메시지가 사용자 발화로 저장됐다. 접두어 필터를 추가하고 잘못 들어간 항목은 지웠다(11-04).
  - 대화 기록 시각이 UTC 라서 소급 기록의 날짜를 KST 로 바꿨다.

---

## Q. 확인 필요

1. 2026-08-06 ThinkCode 방 2wm8tj 에서 가져온 첫 프로젝트(항목 10개, framer-motion 호버)는 누가 어떻게 만들었나요?
2. 다음 붙여넣은 문서는 직접 쓰셨나요, 다른 AI 도구의 출력인가요?
   - 08-13 Typography Hierarchy 설명문과 URL 키워드 정리 문서
   - 08-28 카드 fx 전달 문서
3. Archive Objects 9종과 그 이전 sphere-3d 에셋은 누가 만들었나요? Blender 를 직접 다루셨는지, 다른 AI 세션(Blender MCP 등)에 맡기셨는지 궁금합니다. Wiki Spy 실물 선택은 직접 하셨나요?
4. Figma 의 커버 2종(실크·정전기), 셰이더 파라미터, Frame 6, 로고(Neo Zine)는 모두 직접 디자인하셨나요?
5. 표지 사진 3장(선글라스·시계·레코드)의 출처는 어디인가요? 직접 촬영인지, 스톡이면 라이선스가 무엇인지 궁금합니다.
6. 외부에서 가져온 인터랙션 코드(Originkit 등)의 출처를 포트폴리오에 어떻게 표기할까요?
7. 10-06 손 방향 1·2·3안 중 무엇을 고르셨나요? 10-07 ~ 10-18 작업 기록이 없는데, 작업이 없었던 건가요?
8. 10-21 worktree 의 로고 'o' 색 보정은 폐기인가요, 나중에 적용인가요?
9. 10-29 에 만든 "프로젝트 밖 편집 차단" mod 는 지금도 쓰고 있나요?
10. Vercel 사고로 생긴 `reference`, `ref_prototype` 프로젝트는 삭제하셨나요?
11. `references.json` 은 언제 공개하실 계획인가요? 한 줄 설명은 직접 쓰실 건가요?
12. PRD v1 에 적힌 외부 큐레이터 사용 고지는 보내셨나요?
