# Gleora — 에이전트 브리핑

Gleora 작업을 처음 맡는 에이전트가 이 문서 하나로 컨셉, 화면, 디자인 규칙, 데이터, 금지 사항을 파악하게 하는 문서다.
기준 시점은 2026-11-04 작업 폴더 상태다. 커밋되지 않은 변경도 포함한다.
코드와 이 문서가 다르면 코드가 맞다. 수치는 모두 코드에서 옮겼다.


> **2026-11-05 갱신 — 메인이 1인칭 시장으로 바뀌었다.** 아래 3~8장의 정전기 표지·3D 필드·Frame 6 설명은 `?v=field` 로 남겨 둔 이전 화면이다.
> - 지금 흐름: 표지(시장 입구, 정식 로고) → 골목(↑↓←→·WASD 보행, 드래그 시점) → 가게 9곳(문으로 걸어 들어감) → 물건(선반의 물건 하나 = 레퍼런스 하나) → 검사 패널(이름·도메인·사이트 방문).
> - 코드: `src/market/` (engine·alley·shop·inspect·input·player·layout·kits·post·MarketApp). 매핑: `tools/build-market-map.mjs` → `src/data/market-map.json`.
> - 에셋: Blender 키트 스크립트 `assets-src/market/*.py` → `src/assets/market/*.glb/.json`. 약속은 `assets-src/market/CONTRACT.md`, 키트별 메모는 `*_NOTES.md`.
> - 2026-11-12: 가게 9곳이 각자 다른 가게로 보이게 테마를 나눴다 (사진관·세운상가·90년대 컴퓨터 가게·을지로 부품상·인쇄소·활판 공방·영사실·페인트 가게·간판 공방). 표와 이유는 `assets-src/market/THEMES.md`, 값은 `src/market/themes.ts`, 진열 단위 배치는 `layout.ts` 의 `roomLayout`, 장식은 `decor.ts`. 공용 키트 `env_fixtures`·`env_decor`·`env_surfaces` 가 더해졌다.
> - 2026-11-12 (2단계): 가게 길이를 레퍼런스 수에 맞췄다 (3~7칸, 8~16 m — `themes.ts` plan 길이, `layout.ts` `roomDepth`). 선반 빈자리는 가게별 배경 재고 키트 `stock_<가게>` 로 채운다 (명세 `assets-src/market/STOCK.md`, 채우는 순서 `shop.ts`).
> - 2026-11-12 (3단계): 물건 보조 키트 `props_<가게>_b`(TYPE·GRAPHIC·UI·WEB, 명세 `ITEMS_B.md`), 매핑 `--rebalance`. 진열 가구·벽·천장에 구운 AO(명세 `BAKE.md`, `bake_ao.py`), 가게 입장 때 방에서 찍는 환경 맵(`engine.ts` `bakeShopEnv`), 테마 `bounce`·`fill`. 이미지 레퍼런스 프롬프트는 `assets-src/market/IMAGE_PROMPTS.md`.
> - 2026-11-16 (마감): 이미지 레퍼런스 키트 `props_<가게>_c`·`stock_<가게>_b` (명세 `IMAGE_ASSETS.md`), 재고 색·크기 변형과 15% 상한(`shop.ts`). 화면 글자는 영어만. 방문 스위치와 빨려 드는 전환(`MarketApp.tsx` `visit`, `engine.warpTo`, `post.ts` warp), 가게 ↔ 목록 스위치. 글꼴은 Anton + Geist Mono (OFL, `src/index.css`), Thunder 는 참조 끊고 `.gitignore`. 가게 안 GTAO(`post.ts`).

---

## 1. 한 줄 정의

**Gleora 는 디자인 레퍼런스 사이트를 9개 피쳐로 나눠 손으로 고른 레퍼런스 디렉토리다.**
웹의 각 피쳐는 오래된 사물로 표현한다. 예를 들어 WEB 은 CRT 터미널, TYPE 은 타자기다. 사용자는 이 사물들을 3D 로 돌려 보며 피쳐를 고른다.

- 성격: 비상업 개인 사이드 프로젝트. 1인 큐레이션, 로그인 없음, 정적 데이터.
- 핵심 명제(PRD v2): 좋은 아카이브의 조건은 규모가 아니다. **찾아지는 것**과 **설명이 있는 것**이다. 목표는 300~500개를 고르게 모아 모든 항목에 직접 쓴 한 줄 설명을 붙이는 것이다.
- 레포: `thvlou/Gleora` (public). 이전 폴더 UI 프로토타입은 `thvlou/Gleora-legacy` 에 있다.
- 기획 원문: `ref_prototype/docs/prd-v2.md`. PRD 의 홈은 "카드 커버플로"로 적혀 있지만, 지금 구현은 **3D 오브젝트 필드**로 바뀌었다. 자세한 차이는 10장에 있다.

## 2. 컨셉과 톤

| 축 | 내용 |
|---|---|
| 은유 | **아카이브 속 사물.** 웹의 피쳐를 그 일을 하던 옛 도구·기계·표지물로 다시 해석한다 ("Archive Objects / 09"). |
| 질감 | 흰 연기 같은 배경, 빛이 번지는 **광학적 거칠기**(렌즈 왜곡·색수차), 로고의 **정전기**(지지직). 깨끗한 SaaS 톤이 아니다. |
| 색 | 바탕은 흰색과 노란 기가 도는 크림색이다. 강조색은 **로고 빨강 하나**다. 노랑(#ffd044)은 잔상과 연기 가장자리에만 쓴다. |
| 글자 | 로고와 같은 계열의 아주 좁고 굵은 그로테스크(Thunder)를 크게, 대소문자 그대로 쓴다. 본문용 세리프·산세리프를 섞지 않는다. |
| 움직임 | **사물처럼** 움직인다. 무게와 스프링이 있고, 활성 오브젝트 하나만 크게 움직인다. 나머지는 조용히 자전하거나 떠 있는다. |
| 원칙 | 폴더(오브젝트)가 곧 설명이다. 기능은 숨겼다가 부른다. 모든 연출에는 동작 줄이기 대체가 있다. |

## 3. 화면 흐름

```
표지(스플래시) ──로고 클릭──▶ 메인: 3D 오브젝트 필드 ──오브젝트 클릭·이름표 Enter──▶ 피쳐 목록 (Frame 6)
      ▲                         │  Esc / ← Gleora                         │  Esc → 필드
      └─────────────────────────┴──────────────── ← Gleora (어디서든 바로 표지) ┘
```

- 세 화면 모두 **같은 배경 셰이더 위**에 있다. 배경은 화면이 바뀌어도 끊기지 않는다.
- Esc 는 한 단계씩 물러난다(목록 → 필드 → 표지). `← Gleora` 버튼은 어느 화면에서든 바로 표지로 간다.
- 주소(해시) 라우팅은 아직 없다. 모든 상태는 React state 다.

## 4. 표지 (스플래시) — Figma Frame 2 "정전기" 커버

1920×1080 Figma 프레임을 `Stage` 가 화면에 cover 로 맞춘다. 좌표는 모두 프레임 기준이다.

### 4-1. 구성

| 요소 | 내용 | 코드 |
|---|---|---|
| 배경 | Moving gradient 셰이더. 흰 연기에 가장자리가 노랗게 비친다. 5장에서 자세히 설명한다 | `shaders.ts` `STATIC_FILL_CHAIN` |
| 이미지 3장 | 사물 사진 3장에 **Lens distortion(색수차)** 을 건다. 왼쪽 위는 선글라스(x −146, y −122, 1179×516). 오른쪽은 노란 다이얼의 크로노그래프 손목시계(1097, −224, 1041×1237). 왼쪽 아래는 노란 레코드 라벨(63, 583, 970×955). 모두 프레임 밖으로 잘려 나간다 | `StaticSection.tsx` `IMAGES`, `LENS_IMAGE_1~3` |
| 로고 | "Gleora" 6글자 SVG. 박스는 (808, 455, 302×160), 화면 정중앙이다. 글자마다 Figma Channel mixer(빨강 채널 섞기)를 SVG `feColorMatrix` 로 옮겨 건다. **'o' 만 Figma 에서도 효과가 없다** (`logo.ts` `shader:false`) | `logo.ts`, `LogoLetter.tsx` |

- Lens 파라미터는 distortion 0.3, aberration 0.1 이다. chromaticMode 는 이미지 1·2 가 1, 이미지 3 이 0 이다. 렌즈 중심은 각각 (28,50), (64,50), (50,0) 이다.
- 색수차는 HTML-in-Canvas 없이 이미지 비트맵을 셰이더 입력으로 넣어 만든다(`effects/imageSource.ts`). WebGPU 가 없으면 원본 이미지를 그린다.

### 4-2. 로고 정전기 호버 (시그니처 인터랙션)

로고에 포인터를 올리면 45ms(`TICK`)마다 아래 효과가 한 번씩 무작위로 일어난다.

- 로고 전체가 ±1.5px 떨린다.
- 글자마다 ±2px 이동하고 ±4° 기운다.
- **노랑(#ffd044)·빨강(#b8436a) 잔상**이 글자 좌우로 2~7px 밀려나고, 가끔 가로 띠 모양으로 잘린다(`clip-path inset`).
- 글자 가장자리에서 **지그재그 스파크**(#ffd044 · #ff2a1f · #ffb949, drop-shadow 발광)가 튄다.
- 18% 확률로 2.6배 크게 튄다(burst).
- 포인터가 떠나면 160ms 동안 제자리로 돌아온다. 동작 줄이기를 켜면 효과가 꺼진다.
- 색은 이미지 색수차 테두리 색에서 가져왔다.

같은 훅(`useStatic(count, scale)`)을 `← Gleora` 버튼도 **0.3배 세기**로 쓴다(`BACK_STATIC_SCALE`). 버튼 글자 높이가 로고 글자 높이의 약 0.3배이기 때문이다.

### 4-3. 표지 → 메인 전환

로고를 누르면 로고가 사라지며 0.6배로 줄고 blur 6px 이 된다(420~520ms). 이미지 3장은 0.9배, blur 12px 로 60ms 간격을 두고 물러난다. 배경은 그대로 남는다. 400ms 뒤 `← Gleora` 버튼이 위에서 내려오며 나타난다.

### 4-4. `← Gleora` 버튼 (표지로 돌아가기)

- 위치는 왼쪽 위 (32, 28)이고 padding 10px 14px 이다. **바탕·글래스·블러가 없다.** 빨간 글자만 있다.
- 글꼴은 `400 24px 'League Gothic', 'Arial Narrow'`, 색은 #f8181c 다. League Gothic 은 로드되지 않으므로 실제로는 Arial Narrow 로 그려진다. 이 모습은 사용자가 **이전 모습 그대로** 두라고 지정한 것이다. Thunder 로 통일하지 말 것.
- 호버하면 로고와 같은 정전기 효과가 0.3배 세기로 나온다. 누르면 효과를 멈춘 뒤 표지로 간다.
- 1440px 너비 목록 화면에서는 이 버튼이 피쳐 제목의 위쪽과 살짝 겹친다. 사용자 판단으로 그대로 두었다.

## 5. 배경 UI

| | |
|---|---|
| 셰이더 | Figma "Moving gradient" 원본(`lib/custom-effects/…_7037.ts`). 파라미터는 Figma 저작 값 그대로다 |
| 주요 값 | intensity 3.38, morphSpeed 3.74, detail 1.6, twist 0.95, zoom 21, warp 0.26, rotationSpeed 20 |
| 그라디언트 | 0% = 노랑(1, 0.817, 0.267) 알파 0.1 → 24% 흰색 → 100% 흰색. 흰 연기의 낮은 알파 가장자리에서만 노란 기가 돈다 |
| 합성 | `effects/matte.ts` 가 Figma 와 같은 방식으로 합성한다. 출력 = c·a² + (1−a), 흰 바탕 위 직선 알파다. 이 패스가 없으면 거의 흰색으로 날아간다 |
| 런타임 | Figma 셰이더 런타임(`src/lib/`, WebGPU)이다. **수정하지 않는다.** 필요하면 `src/effects/` 에 패스를 끼운다 |
| 지속 | 표지·필드·목록 내내 한 캔버스가 계속 돈다. 3D 필드와 목록은 그 위에 투명하게 얹힌다 |
| 3D 와의 연결 | three.js 장면의 fog 색을 배경 크림색 #f3f0e8 로 맞춰, 멀리 있는 오브젝트가 배경 연기 속으로 녹아들게 한다 |

## 6. 피쳐 9개

| key | 정의 (PRD) | Archive Object (해석) | 인터랙션 클립 | 레퍼런스 수 |
|---|---|---|---|---|
| web | 웹사이트 **전체**의 레이아웃·비주얼 | 베이지 CRT 터미널 + 키보드 (접속 장치) | 호버 중 반복 `WEB.scan` | 43 |
| ui | **화면 단위** 패턴·컴포넌트·디자인 시스템 | 배전반 + 도자기 퓨즈 + 구리 나이프 스위치 (입력과 상태 변화) | 클릭 토글 `UI.knife_toggle` (0 ↔ 0.5초 포즈) | 47 |
| graphic | 인쇄·편집·브랜딩·일러스트·목업 | 흑철 롤러 장치 + 포스터 (인쇄 공정) | 호버 반복 `GRAPHIC.roll`, 클릭 `GRAPHIC.feed`(종이 배출) | 71 |
| type | 서체·타이포그래피 | 원형 키 타자기 (문자와 조판) | 클릭 `TYPE.key_press` → `TYPE.carriage_return` | 112 |
| motion | 애니메이션·인터랙션·전환 | 스포크 릴 두 개 달린 영화 카메라 (프레임의 연속) | 호버 반복 `MOTION.project` | 33 |
| photo | 사진·이미지 소스 | 가죽 벨로즈 + 황동 렌즈 접이식 카메라 (빛과 초점) | 호버 1회 `PHOTO.focus`, 클릭 `PHOTO.shutter` | 46 |
| color | 색 팔레트·색 도구·색 이론 | 닳은 원색 스티커 색상 큐브 (색의 조합) | 클릭 `COLOR.quarter_turn` | 19 |
| icon | 아이콘·심볼 | 팔각 STOP 표지판 (한눈에 읽히는 기호) | 호버 1회 `ICON.wind` (미세 흔들림) | 21 |
| code | 프론트엔드 코드·개발 도구 | 올리브색 회로 기판 + 분리되는 CPU (연산 구조) | 클릭 `CODE.inspect` | 25 |

- 라벨은 `Web`, `UI`, `Graphic` … 형태다. 화면에 번호를 붙이지 않는다.
- 경계 규칙(PRD 5-3)은 다음과 같다. 사이트 한 장 **전체**를 보여주면 WEB, **부분**을 모으면 UI 다. 결과물이면 GRAPHIC, 사진 소재면 PHOTO 다. 보고 고르면 MOTION, 코드를 가져가면 CODE 다. 아이콘만 다루면 ICON, 아이콘을 포함한 UI 키트면 UI 다.
- 3D 원본은 `gleora-archive-3d/` 에 있다(git 제외). README, Blender 원본, 렌더, `overview.png` 가 들어 있다. 웹용 GLB 는 `src/assets/models/*.glb` 이고, 최장 변 2.4 로 정규화했으며 정면은 +Z 다. 실물 참고는 Wiki Spy → Wikipedia 다. 사진을 텍스처로 쓰지 않았다.

## 7. 메인 — 3D 오브젝트 필드 (`field/FieldScene.ts`)

- three.js 0.180 을 쓴다. 표지가 뜨고 1.2초 뒤에 미리 불러온다(표지 첫 로딩을 늦추지 않으려는 것이다).
- 렌더러는 RoomEnvironment 반사광, NeutralToneMapping(노출 1.08), 배경색 fog 를 쓴다.
- **배치:** 화면을 거의 채우는 납작한 타원체 위 피보나치 격자다. 오브젝트를 크게, 깊이는 얕게 두어 이웃끼리 붙어 보이는 "한 덩어리"를 만든다. 흩어져 작아 보이면 안 된다. 사용자가 여러 번 고친 부분이다.
- **시각 크기 보정:** 정면 면적이 같아 보이게 모델마다 배율을 보정한다.
- **자세:** 모두 같은 3/4 각도(x 0.2, y −0.42 rad)를 유지한다. 포인터 쪽으로 다 함께 살짝 기울고, 천천히 위아래로 떠다닌다.
- **회전:** 트랙볼 방식이라 상하좌우 제한이 없다. 놓으면 관성으로 감속하고, 가만히 두면 5°/s 로 자전한다. 오브젝트에 올라가면 자전을 멈추고 그 오브젝트의 클립만 움직인다.
- **확대:** 휠·트랙패드 핀치·`+` `−` `0` 키로 0.6~1.6배 확대한다.
- **등장:** 스프링(k 150, c 19)에 50ms 스태거를 준다. Z 비틀림이 풀리며 자리를 잡는다.
- **이름표:** 오브젝트 아래를 따라다니는 `<button>` 이다(Thunder 600 30px, 로고 빨강). 키보드 Tab·Enter 로 피쳐를 열 수 있다.

## 8. 피쳐 목록 — Figma Frame 6 (`components/ReferenceList.*`)

### 8-1. 레이아웃 (1920×1080 기준, `--u` = min(100vw/1920, 100svh/1080))

| 요소 | 값 |
|---|---|
| 제목 (피쳐 이름) | left 80, top 80, Thunder 700 96/88, #ff181c |
| 릴 아이콘 | (80, 181) 16px. 6개 구멍 + 가운데 구멍이 뚫린 빨간 원판(필름 릴) SVG |
| 붉은 선 | left 97, top 188, 끝은 오른쪽 80 여백, 두께 2 |
| 목록 | left 80, top 236부터. 행 높이 39, 간격 69. Thunder 600 42/39. 이름순, 새 탭(`noopener noreferrer`)으로 연다 |
| 오른쪽 빈자리(slot) | right 80, top 236~bottom 84, 폭 460. 3D 오브젝트가 오는 자리다 |
| 세로 화면 (≤ 4:5) | `--u` = 100vw/860. 목록은 전체 폭을 쓰고, slot 은 제목 오른쪽 위(360×320)로 간다 |

### 8-2. 모션 (signature easing = MD3)

- 이징은 들어올 때 `cubic-bezier(0.05,0.7,0.1,1)`, 화면 위 반응은 `(0.2,0,0,1)`, 나갈 때 `(0.3,0,1,1)` 이다.
- **들어올 때 순서:**
  1. 누른 오브젝트가 **호를 그리며** 오른쪽 slot 으로 건너간다(스프링 k 70, c 16, 약 0.9초). 나머지 8개는 제자리에서 작아지며 물러난다.
  2. 제목이 아래에서 올라온다(640ms, 지연 120ms).
  3. 릴 아이콘이 굴러 들어오고 선이 왼쪽부터 그어진다(760ms, 지연 200~220ms).
  4. 행이 28ms 간격으로 내려앉는다(최대 14번째까지 스태거).
- **오르골:** slot 의 오브젝트는 0.42 rad/s 로 일정하게 돈다. 살짝 위에서 내려다보는 각도(0.24 rad)로 위아래로 떠다니고, 클립 메커니즘도 계속 움직인다. 릴 아이콘도 같은 박자(15초에 한 바퀴)로 돈다.
- **호버:** 고른 행이 오른쪽으로 16 밀리고 ↗ 화살표가 나타난다. 나머지 행은 불투명도가 0.32 로 떨어진다.
- 목록은 스크롤바 없이 스크롤되고, 아래쪽은 마스크로 흐려진다. 목록을 보는 동안 3D 캔버스는 입력을 받지 않는다.
- 나갈 때는 같은 순서를 짧고 빠르게 거꾸로 재생한다.

## 9. 디자인 토큰

| 토큰 | 값 | 쓰임 |
|---|---|---|
| `--logo-red` | #ff181c | 이름표·목록·제목·선·릴 (Frame 6 텍스트 색 = 로고가 Channel mixer 를 거친 색) |
| 버튼 빨강 | #f8181c | `← Gleora` 만 (예전 값 유지) |
| 노랑 | #ffd044 | 배경 그라디언트 가장자리, 잔상, 스파크 |
| 잔상 빨강 | #b8436a | 정전기 잔상 |
| fog / 크림 | #f3f0e8 | 3D 원경 |
| 바탕 | #fff | `html`, `body`, 섹션 |
| `--font-logo` | `'Thunder', 'League Gothic', 'Arial Narrow', sans-serif` | 이름표·목록. Thunder SemiBold LC(600)·Bold LC(700)만 있다 |

Thunder 는 Rajesh Rajput 의 무료 서체다(개인·상업 사용 가능, **파일 수정 금지**). `src/assets/fonts/thunder/` 에 작가가 배포한 woff2 원본과 라이선스 PDF 가 있다. 서브셋, 변환, 이름 변경을 하지 않는다.

## 10. 데이터와 PRD 대비 현황

### 10-1. 레퍼런스 데이터

- 데이터는 `src/data/references.json` 에 있다. 형식은 `{ [featureKey]: { id, name, url, also }[] }` 이고 9개 피쳐에 **417개**가 있다. `also` 는 보조 피쳐로, 115개 항목에만 있다.
- 출처는 `ref_prototype/data-curation/` 이다.
  - 후보 533개를 링크 생존 확인, 1차 분류, 검수했다.
  - 사용자가 항목별로 정책을 결정했고, 같은 운영자의 사이트는 합쳤다.
  - 이름은 `name_overrides.json` 으로 정리했다.
  - 결과 파일은 `references-classified.tsv`(434행), 제외 목록은 `references-excluded.tsv`(99행)다.
- **아직 없는 것:**
  - 한 줄 설명(`note`). PRD 의 핵심 자산이다.
  - 목적(purpose 5종), 가격, 태그, 점검일.

### 10-2. PRD v2 대비

| PRD | 현재 |
|---|---|
| F1 홈 = 카드 커버플로 | **3D Archive Objects 필드로 대체.** 항목 수 표시 없음 |
| F2 피쳐 섹션 + 목적 필터 | 목록 화면(Frame 6)은 있다. 목적 필터와 설명은 없다 |
| F3 해시 주소 (`/#/web` 등) | 없음 |
| F4 검색 · F5 보관함 · F6 링크 제안 | 없음 (링크 제안 알림 서버 함수는 legacy 쪽에 있다) |
| F7 모바일 | 세로 화면 레이아웃은 있다. 터치 핀치 줌과 실기기 확인은 없다 |
| 접근성 | 이름표·목록은 키보드로 쓸 수 있다. Esc 단계 이동, focus-visible, `prefers-reduced-motion` 대체가 있다 |

## 11. 작업 규칙 (반드시 지킬 것)

1. **푸시는 사용자가 요청할 때만** 한다. 커밋도 요청이 있을 때만 한다. 지금 작업 폴더에는 커밋되지 않은 변경이 많다(목록 화면, Thunder, 데이터, 버튼, 이 문서).
2. **`references.json` 은 저장소에 올리지 않고 공개 배포본에만 넣는다** (2026-12-03 사용자 결정, `.gitignore`). 저장소에는 자리표시 `references.sample.json` 만 있고, `src/references.ts` 가 실제 파일이 없으면 샘플을 쓴다. 근거는 PRD 5-8 저작권 원칙이다. 다른 아카이브의 목록을 통째로 옮기지 않고, 설명은 직접 쓴다. 큐레이션 출처와 원칙은 README "레퍼런스 데이터와 저작권"에 있다.
3. `src/lib/` (Figma 셰이더 런타임·원본)은 수정하지 않는다. Thunder 폰트 파일도 수정하지 않는다.
4. Figma 저작 파라미터(`shaders.ts`, `logo.ts` 좌표)는 Figma 값 그대로 쓴다. 눈대중으로 바꾸지 않는다.
5. 사용자가 범위를 정하면 그 요소만 고친다. 예를 들어 "버튼 효과만"이라고 하면 버튼만 고친다.
6. `.env*` 는 커밋하지 않는다. 레거시 쪽 `.env.local` 에는 실제 Slack webhook 이 있다. `ref_prototype/docs/prd-v1.md` 에는 제3자의 이메일이 있으므로 승인 없이 건드리지 않는다.
7. 새 연출에는 `prefers-reduced-motion` 대체(반복 정지, 전환 단축)를 함께 만든다.
8. 3D 오브젝트가 작아 보이거나 동떨어져 보이면 안 된다. 사용자가 반복해서 지적한 부분이다.

## 12. 실행과 확인

```bash
npm install
npm run dev        # Gleora 폴더 기준. WebGPU 브라우저(Chrome 113+) 필요
npx tsc -b         # 타입 검사
npx vite build
```

- 앱 내장 미리보기 창이 숨겨져 있으면 WebGPU 와 rAF 가 돌지 않는다. 화면 확인은 Playwright + 창이 보이는 Chrome(`channel: 'chrome'`, `--enable-unsafe-webgpu`)으로 한다.
- 개발 모드에서는 `window.__gleoraField` 로 3D 장면을 점검할 수 있다.

## 13. 파일 지도

```
src/
  App.tsx                         표지 진입 (Frame 2 정전기 커버만. 실크 커버는 b370e54 히스토리)
  sections/StaticSection.*        표지 · 정전기 훅 useStatic · 화면 상태(entered, feature) · ← Gleora · Esc
  components/
    Stage                         1920×1080 프레임 cover 맞춤
    LogoLetter                    로고 글자 + Channel mixer SVG 필터
    ShaderCanvas                  셰이더 체인 캔버스 (WebGPU 없으면 fallback)
    FeatureField                  3D 필드 래퍼 · 이름표 버튼 · focus/slot 연결
    ReferenceList                 Frame 6 목록 · 릴 아이콘 · slot
  field/FieldScene.ts             three.js 장면 전부 (배치·트랙볼·줌·클립·포커스·오르골)
  features.ts                     피쳐 9개 · GLB · 클립 연결표
  references.ts, data/            레퍼런스 데이터
  shaders.ts                      Figma 저작 파라미터 (배경·렌즈·로고 틴트)
  effects/                        런타임에 끼우는 패스 (이미지 입력, Figma 알파 합성)
  logo.ts                         로고 글자 좌표·SVG
  lib/                            Figma 셰이더 런타임 (수정 금지)
gleora-archive-3d/                3D 원본 패키지 (git 제외)
```
