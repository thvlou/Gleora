# 가게별 물건 추가 키트 `props_<가게>_b` (3단계, 2026-11-12)

## 왜 만드나

- 레퍼런스(사이트) 하나 = 가게 안 물건 하나. 그런데 물건 모양(변형)이 모자라 같은 물건이 여러 번 나온다.
  - TYPE: 레퍼런스 112개에 변형 18종. 한 변형이 6~7번 반복된다.
  - GRAPHIC: 71개 / 14종 (5~6번)
  - UI: 47 / 11 (4~5번)
  - WEB: 43 / 11 (약 4번)
- 변형을 더해 한 변형이 3~4번 이하로만 나오게 한다. PHOTO·CODE·MOTION·COLOR·ICON 은 이미 3번 이하라 이번에는 다루지 않는다.
- 기존 `props_<가게>.glb` 는 그대로 두고, 새 변형만 담은 보조 키트 `props_<가게>_b` 를 만든다. 런타임이 두 키트를 함께 읽는다.

## 공통 규칙 (CONTRACT.md 를 따른다)

- 실행: `"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/props_<가게>_b.py`
- `market_core.py` 와 다른 키트 스크립트는 **고치지 않는다**. 기존 `props_<가게>.py` 의 도우미를 import 해서 쓰는 것은 괜찮다(읽기만).
- 변형 루트 이름: 기존과 같은 접두사 `TYPE.` / `GRAPHIC.` / `UI.` / `WEB.` + 아래 표의 이름. 기존 변형 이름과 겹치지 않는다.
- 재질 이름은 `<가게> b ` 로 시작한다 (예: `type b brass`). 텍스처 파일 이름이 다른 키트와 겹치지 않게 한다.
- `export("props_<가게>_b", roots, manifest)` → `src/assets/market/props_<가게>_b.glb` / `.json`.
- **물건은 검사 화면에서 가까이(화면 가득) 본다.** 레퍼런스 물건은 배경 재고와 달리 낱개 하나로 또렷하게, 실물 비례와 재질감을 살린다. 기존 `props_<가게>.py` 의 물건과 같은 세계(재질·색·마모 정도)로 보이게 한다.
- manifest:
  - `"role"`: `"item"` (기본) 또는 `"hero"`. hero 는 클립(움직이는 부품)이 있는 고디테일 물건이다.
  - `"label"`: 한국어 일반 명사 (검사 화면 제목으로 나온다).
  - `"display"`: `shelf` / `counter` / `table` / `floor` 중 놓일 수 있는 자리.
  - hero 의 클립은 `market_core.anim(...)` 으로 만들고, manifest 에 `{"name", "trigger": "click"|"toggle", "label"}` 을 쓴다. label 은 한국어 동작 이름(예: "손잡이 당기기").
- 예산: item ≤ 12k 삼각형, hero ≤ 40k. 키트 GLB ≤ 6 MB. 텍스처 256~1024.
- **상표·문자 금지**: 실존 제조사·제품명·로고 금지. 글자가 필요하면 무의미한 숫자나 일반 기호만. 단어 금지.
  - TYPE 의 활자 면: 기존 `props_type.py` 의 활자(나무 활자 A·G·R·&)와 **같은 방향 규칙**을 따른다(사용자 지시: 활자 방향은 그대로 둔다). 단일 글자·숫자·장식 기호만, 단어 금지.
- 크기와 진열 자리 (런타임 진열면):

  | 자리 | 높이 여유 | 깊이(통로→벽) |
  |---|---|---|
  | `shelf` 선반 | ≤ 0.36 | ≤ 0.36 |
  | `counter`/`table` 카운터·작업대 위 | ≤ 0.6 | ≤ 0.6 |
  | `floor` 선반 앞 바닥 | ≤ 0.32 | ≤ 0.42 |

  - 선반에 놓일 물건은 깊이 0.36 이하로 만든다. 그보다 깊으면 카운터 전용이 되어 자리가 모자랄 수 있다.
- 확인: `preview(...)` 전체 렌더와 hero 의 `closeup(...)` 렌더를 직접 열어 보고 다듬는다.

## 가게별 새 변형

### TYPE — 활판 공방·문구 (`props_type_b`, 14종)

| 노드 | 대략 크기 W×H×D | 내용 | role |
|---|---|---|---|
| `TYPE.platen_press_small` | 0.34×0.32×0.30 | 탁상 활판 인쇄기 (손잡이·원판·롤러) | hero (손잡이 당기기) |
| `TYPE.embossing_seal` | 0.12×0.16×0.20 | 엠보싱 도장기 (무쇠 몸체·레버) | hero (레버 누르기) |
| `TYPE.numbering_machine` | 0.08×0.14×0.08 | 번호 찍는 기계 (숫자 바퀴·누름 손잡이) | hero (누르기) |
| `TYPE.chase_lockup` | 0.28×0.03×0.22 | 쇠 판틀에 조판된 활자와 나무 공목·쐐기 | item |
| `TYPE.galley_tray` | 0.30×0.03×0.18 | 놋쇠 조판 트레이 위 활자 몇 줄 (끈으로 묶음) | item |
| `TYPE.lead_type_bundle` | 0.10×0.04×0.06 | 끈으로 묶은 금속 활자 한 덩이 | item |
| `TYPE.quoin_key_set` | 0.14×0.03×0.08 | 쇠 쐐기(쿼인) 몇 개와 열쇠 | item |
| `TYPE.ribbon_tins` | 0.14×0.05×0.07 | 타자기 리본 깡통 3개 (숫자만) | item |
| `TYPE.calligraphy_set` | 0.26×0.06×0.16 | 벼루·먹·붓 두 자루 (나무 받침) | item |
| `TYPE.nib_holder_tray` | 0.18×0.03×0.08 | 펜대 3개와 펜촉이 든 얕은 트레이 | item |
| `TYPE.ornament_card_stack` | 0.12×0.03×0.17 | 장식 무늬만 찍힌 활판 카드 묶음 | item |
| `TYPE.drafting_set_case` | 0.24×0.04×0.12 | 열린 제도기 케이스 (컴퍼스·먹줄펜, 벨벳 안감) | item |
| `TYPE.linen_tester` | 0.05×0.06×0.05 | 접이식 확대경 | item |
| `TYPE.wood_type_numeral_7` | 0.08×0.10×0.02 | 나무 활자 숫자 7 | item |

### GRAPHIC — 인쇄소·화방 (`props_graphic_b`, 8종)

| 노드 | 대략 크기 | 내용 | role |
|---|---|---|---|
| `GRAPHIC.paper_cutter` | 0.42×0.10×0.34 | 탁상 종이 재단기 (칼날 팔·자 눈금) | hero (칼날 내리기) |
| `GRAPHIC.light_box` | 0.40×0.06×0.30 | 소형 라이트 박스 (반투명 판, 위에 필름 한 장) | hero (불 켜기, toggle) |
| `GRAPHIC.cutting_mat_set` | 0.34×0.02×0.24 | 격자 커팅 매트 위 칼·쇠자 | item |
| `GRAPHIC.curve_ruler_set` | 0.26×0.02×0.16 | 운형자·삼각자 묶음 (반투명 색 플라스틱) | item |
| `GRAPHIC.squeegee_pair` | 0.34×0.06×0.10 | 실크스크린 스퀴지 두 자루 | item |
| `GRAPHIC.riso_drum` | 0.32×0.16×0.18 | 공판 인쇄기 색 드럼 (손잡이 달린 원통, 잉크 색 띠) | item |
| `GRAPHIC.spray_cans` | 0.16×0.20×0.08 | 라벨 없는 스프레이 캔 3개 | item |
| `GRAPHIC.halftone_film_stack` | 0.24×0.02×0.30 | 망점 필름 몇 장과 집게 | item |

### UI — 계기·스위치 부품상 (`props_ui_b`, 4종)

| 노드 | 대략 크기 | 내용 | role |
|---|---|---|---|
| `UI.oscilloscope_small` | 0.26×0.18×0.30 | 소형 오실로스코프 (둥근 화면·노브) | hero (켜기: 화면에 파형, toggle) |
| `UI.patch_bay` | 0.34×0.06×0.10 | 잭 줄과 패치 케이블 몇 가닥 | item |
| `UI.thumbwheel_set` | 0.12×0.06×0.08 | 숫자 썸휠 스위치 묶음 | item |
| `UI.round_gauge_cluster` | 0.24×0.14×0.08 | 판에 박힌 둥근 계기 3개 | item |

### WEB — 90년대 컴퓨터 가게 (`props_web_b`, 3종)

| 노드 | 대략 크기 | 내용 | role |
|---|---|---|---|
| `WEB.cd_drive_external` | 0.18×0.06×0.26 | 베이지 외장 CD 드라이브 | hero (트레이 열기, toggle) |
| `WEB.tractor_paper_stack` | 0.30×0.06×0.24 | 구멍 뚫린 연속 용지 접힌 더미 | item |
| `WEB.joystick_beige` | 0.16×0.20×0.16 | 베이지 조이스틱 (버튼 2개) | item |

## 런타임 쪽 (3단계 코드)

- 가게에 들어갈 때 `props_<가게>` 와 `props_<가게>_b` 를 함께 읽는다. 변형 이름으로 어느 키트인지 찾는다.
- `tools/build-market-map.mjs --rebalance=<가게>`: 한 변형에 몰린 레퍼런스 일부만 새 변형으로 옮긴다. 나머지 레퍼런스의 물건은 바뀌지 않는다.
