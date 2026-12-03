# 가게별 배경 재고 키트 `stock_<가게>` (2단계, 2026-11-12)

## 왜 만드나

- 지금 가게 선반은 레퍼런스 물건 몇 개 사이를 **민무늬 종이 상자**(런타임이 그리는 직육면체)와 납작한 소품 2~3종이 채운다.
- 그래서 선반이 비어 보이고, 가게마다 같은 상자가 반복된다. 콘셉트 이미지 03~05(동묘 시장 가게)는 선반이 그 가게 물건으로 빽빽하다.
- 재고 키트는 **그 가게에서 팔 법한 물건을 묶음·더미·여러 개 단위로** 만든다. 런타임이 레퍼런스 물건을 먼저 놓고, 남은 자리를 이 모듈로 빽빽하게 채운다.
- 재고는 선택할 수 없는 배경이다. 레퍼런스 물건(통로 쪽 가장자리, 낱개, 고디테일)보다 한 단계 덜 튀어야 한다:
  - 낱개 하나가 아니라 **여러 개가 모인 덩어리**(쌓음·줄지음·묶음·상자에 담김)로 만든다.
  - 디테일은 실루엣과 반복으로 낸다. 작은 부품을 공들여 만들지 않는다.
  - 색은 그 물건의 실제 색. 갈색 필터를 씌우지 않는다. 채도는 레퍼런스 물건보다 조금 낮게.

## 공통 규칙 (CONTRACT.md 를 따른다)

- 실행: `"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/stock_<가게>.py`
- `market_core.py` 의 `reset / empty / box / cyl / cone / sphere / torus / plane / tube / mesh_from / pbr / flat / image_mat / export / preview` 를 쓴다.
  - **`market_core.py` 와 다른 키트 스크립트는 고치지 않는다.** 도우미가 필요하면 자기 파일(`stock_<가게>.py` 또는 `stock_common_<묶음>.py`) 안에 둔다. 다른 에이전트가 동시에 다른 가게를 만든다.
- 변형 루트: 빈 오브젝트 `STOCK.<가게>.<이름>` (예: `STOCK.photo.film_box_stack`). 원점 = 바닥 중앙, 정면 -Y (웹 +Z).
- 재질 이름은 `stock <가게> <이름>` 으로 시작한다 (텍스처 파일 이름이 다른 키트와 겹치지 않게).
- **상표·문자 금지**: 실존 제조사·제품명·로고 금지. 글자가 필요하면 무의미한 숫자(예: "135", "36", "12")나 짧은 일반 기호만. 단어 금지.
  - TYPE 의 활자 면: 실제 활자처럼 **좌우가 뒤집힌 단일 글자·기호**만, 단어 금지. 면을 비워 둬도 된다.
- 예산 (런타임이 같은 모듈을 가게당 20~80번 인스턴싱한다):

  | 종류 | 삼각형 |
  |---|---|
  | 선반 앞줄·안쪽 줄 모듈 | ≤ 800 (작은 것은 300 이하 권장) |
  | 선반 꼭대기 더미 | ≤ 1,500 |
  | 바닥 더미 | ≤ 2,500 |

  - 키트 GLB 하나 ≤ 1.5 MB. 텍스처는 256~512, 재질은 키트당 `pbr` 6개 이하로 모듈끼리 나눠 쓴다. 작은 부품은 `flat`.
  - 원기둥은 `verts` 를 12~16 으로 낮춘다. `bevel` 은 큰 모서리만.
- manifest (`export(kit, roots, manifest_variants)`):
  - 모든 모듈 `"role": "prop"`, `"label"` 은 한국어 일반 명사.
  - `"display"` 는 아래 자리 이름 중 맞는 것: `"shelf"` (선반 앞줄), `"back"` (선반 안쪽 줄), `"top"` (선반 꼭대기), `"counter"`, `"floor"`.
- 확인: `preview(...)` 렌더(`assets-src/market/previews/stock_<가게>.png`)를 **직접 열어 보고** 덩어리감·색·크기가 맞는지 다듬는다.

## 자리 치수 (런타임 진열면 — 모듈 크기는 이 안에 들어가야 놓인다)

크기 표기는 **폭(X) × 높이 × 깊이(통로→벽 방향)** m, 웹 축 기준 (`export` 가 manifest `size` 에 같은 순서로 쓴다).

| 자리 | 높이 여유 | 깊이 | 폭 | 비고 |
|---|---|---|---|---|
| `shelf` 선반 앞줄 (단 0.35/0.75/1.15/1.55) | ≤ 0.34 | ≤ 0.26 | 0.10~0.45 | 레퍼런스 물건 뒤·사이를 채운다 |
| `back` 선반 안쪽 줄 | ≤ 0.34 | ≤ 0.18 | 0.10~0.40 | 앞줄 물건 뒤로 보인다. 세로로 높은 것이 좋다 |
| `top` 선반 꼭대기 (단 1.95) | 0.35~0.85 | ≤ 0.30 | 0.25~0.60 | 천장 쪽으로 쌓아 올린 더미 |
| `counter` 카운터·서랍장 위 | ≤ 0.55 | ≤ 0.50 | 0.15~0.60 | |
| `floor` 바닥 (벽 쪽 구석·끝) | ≤ 0.95 | ≤ 0.55 | 0.35~0.70 | 상자·궤짝 더미 |

## 가게별 모듈 (가게당 7개, 최소 6개)

각 가게의 분위기·재질은 `THEMES.md` 와 해당 소품 스크립트(`props_<가게>.py`)를 참고해 같은 세계의 물건으로 보이게 한다.

### PHOTO — 사진관 겸 중고 카메라점 (`stock_photo`)

| 노드 | 크기 W×H×D | 내용 | 자리 |
|---|---|---|---|
| `STOCK.photo.film_box_stack` | 0.20×0.12×0.10 | 작은 필름 종이상자 8~10개를 엇갈려 쌓음. 색 띠 2~3종, 숫자 "135"/"120"/"36" 정도만 | shelf, back |
| `STOCK.photo.lens_row` | 0.26×0.10×0.10 | 캡을 씌운 렌즈 4개가 한 줄 (검은 원통 + 은색 링) | shelf, counter |
| `STOCK.photo.album_stack` | 0.30×0.12×0.24 | 낡은 사진 앨범·두꺼운 책 4권을 비뚤게 눕혀 쌓음 (천·인조가죽) | shelf, counter |
| `STOCK.photo.frame_lean` | 0.30×0.30×0.12 | 빈 액자 3~4개를 벽 쪽으로 기대어 세움 (나무·금박) | back, shelf |
| `STOCK.photo.camera_box_tall` | 0.22×0.32×0.16 | 카메라 종이상자 3개 세로로 쌓음 (두 톤 상자, 숫자만) | back, shelf |
| `STOCK.photo.top_boxes` | 0.50×0.70×0.28 | 선반 위 상자·가방·삼각대 다리 더미 | top |
| `STOCK.photo.floor_crate` | 0.55×0.70×0.45 | 나무 궤짝 위에 상자 2개, 옆에 기댄 반사판 | floor |

### CODE — 전자상가 (`stock_code`)

| 노드 | 크기 | 내용 | 자리 |
|---|---|---|---|
| `STOCK.code.cable_spools` | 0.24×0.14×0.14 | 색 전선이 감긴 작은 릴 3개 | shelf, counter |
| `STOCK.code.board_stack` | 0.25×0.08×0.20 | 녹색 기판 5~6장 쌓음 + 은색 정전기 봉투 2장 | shelf, counter |
| `STOCK.code.parts_cassette` | 0.24×0.22×0.16 | 반투명 부품 서랍 카세트 (작은 서랍 3×4, 앞면 라벨 칸은 비움) | back, shelf |
| `STOCK.code.psu_bricks` | 0.22×0.10×0.18 | 검은 어댑터 벽돌 4개 + 감은 전선 | shelf |
| `STOCK.code.tube_boxes` | 0.26×0.28×0.14 | 부품 작은 종이상자 2단 줄 (흰·주황 톤, 숫자만) | back, shelf |
| `STOCK.code.top_crates` | 0.55×0.60×0.30 | 플라스틱 운반 상자 2단에 케이블·기판이 삐져나옴 | top |
| `STOCK.code.floor_crate` | 0.55×0.45×0.40 | 바닥 플라스틱 상자에 고물 기판·케이블 더미 | floor |

### WEB — 90년대 컴퓨터 가게 (`stock_web`)

| 노드 | 크기 | 내용 | 자리 |
|---|---|---|---|
| `STOCK.web.floppy_boxes` | 0.20×0.10×0.10 | 플로피 디스크 플라스틱 상자 4개 (반투명 색) | shelf, counter |
| `STOCK.web.keyboard_stack` | 0.45×0.10×0.18 | 베이지 키보드 3개를 엇갈려 쌓음 | shelf, counter |
| `STOCK.web.mouse_tray` | 0.30×0.06×0.20 | 얕은 트레이에 공 마우스 5~6개 (선 감김) | shelf, counter |
| `STOCK.web.binder_row` | 0.26×0.30×0.18 | 세워 꽂은 매뉴얼 바인더 6권 (흰·회·파랑, 등에 숫자만) | back, shelf |
| `STOCK.web.cd_spindle` | 0.14×0.12×0.13 | 공 CD 원통 케이스 2개 | shelf |
| `STOCK.web.top_boxes` | 0.55×0.75×0.30 | 컴퓨터 부품 상자 더미 (흰 상자에 단순 그림 띠, 글자 없음) | top |
| `STOCK.web.floor_monitor` | 0.45×0.80×0.45 | 모니터 상자 위에 베이지 CRT 모니터 | floor |

### UI — 계기·스위치 부품상 (`stock_ui`)

| 노드 | 크기 | 내용 | 자리 |
|---|---|---|---|
| `STOCK.ui.knob_tray` | 0.25×0.05×0.16 | 얕은 트레이에 노브 20~30개 (검정·크림·빨강) | shelf, counter |
| `STOCK.ui.switch_boxes` | 0.22×0.12×0.15 | 뚜껑 열린 작은 부품상자 3개, 토글 스위치·버튼이 비죽 | shelf, counter |
| `STOCK.ui.meter_stack` | 0.16×0.20×0.10 | 아날로그 패널 미터 4개 쌓음 (바늘·눈금만) | shelf, back |
| `STOCK.ui.bin_row` | 0.40×0.13×0.16 | 앞이 트인 플라스틱 부품 통 4개 줄 (부품 덩어리 들어 있음) | shelf |
| `STOCK.ui.wire_coils` | 0.25×0.10×0.15 | 빨강·검정·노랑 전선 코일 3개 | shelf, counter |
| `STOCK.ui.top_cases` | 0.50×0.65×0.30 | 철제 부품함·공구함 쌓은 더미 | top |
| `STOCK.ui.floor_crate` | 0.50×0.55×0.35 | 바닥 철제 공구 상자 2개 + 부품 통 | floor |

### GRAPHIC — 인쇄소·화방 (`stock_graphic`)

| 노드 | 크기 | 내용 | 자리 |
|---|---|---|---|
| `STOCK.graphic.ream_stack` | 0.30×0.20×0.21 | 포장지에 싼 종이 연 4개 쌓음 (크래프트·흰 포장, 색 띠) | shelf, counter |
| `STOCK.graphic.roll_bundle` | 0.20×0.34×0.16 | 세워 묶은 종이 두루마리 6~8개 | back, shelf |
| `STOCK.graphic.ink_tins` | 0.24×0.10×0.12 | 뚜껑 색이 다른 잉크 깡통 4개 | shelf, counter |
| `STOCK.graphic.folder_lean` | 0.30×0.32×0.06 | 기대어 세운 화첩·판지 3장 | back |
| `STOCK.graphic.print_pile` | 0.30×0.10×0.22 | 비뚤게 쌓인 인쇄물 묶음 (가장자리 색이 보임) | shelf, counter |
| `STOCK.graphic.top_paper` | 0.60×0.55×0.30 | 큰 종이 꾸러미·롤 더미 | top |
| `STOCK.graphic.floor_paper` | 0.60×0.50×0.45 | 바닥 종이 팔레트 더미 + 끈 | floor |

### TYPE — 활판 공방 (`stock_type`)

| 노드 | 크기 | 내용 | 자리 |
|---|---|---|---|
| `STOCK.type.case_stack` | 0.35×0.12×0.22 | 얕은 활자 케이스 서랍 3개 쌓음 (칸막이 보임) | shelf, counter |
| `STOCK.type.slug_bundles` | 0.20×0.06×0.12 | 끈으로 묶은 납 활자 덩어리 5개 | shelf, counter |
| `STOCK.type.wood_type_tray` | 0.25×0.08×0.18 | 나무 쟁반에 나무 활자 블록 (면은 비우거나 뒤집힌 단일 글자) | shelf, counter |
| `STOCK.type.ink_kit` | 0.22×0.10×0.14 | 잉크 롤러·깡통·헝겊 | shelf, counter |
| `STOCK.type.paper_bundle` | 0.28×0.14×0.20 | 노끈 묶은 종이 다발 2개 | shelf, back |
| `STOCK.type.top_cases` | 0.50×0.60×0.30 | 활자 케이스·나무 상자 쌓은 더미 | top |
| `STOCK.type.floor_crate` | 0.50×0.50×0.40 | 바닥 나무 상자에 케이스·종이 | floor |

### MOTION — 영사실·필름 가게 (`stock_motion`)

| 노드 | 크기 | 내용 | 자리 |
|---|---|---|---|
| `STOCK.motion.film_cans` | 0.20×0.12×0.20 | 둥근 필름 깡통 5개 쌓음 (은·청회색, 라벨지에 숫자만) | shelf, counter |
| `STOCK.motion.reel_row` | 0.22×0.30×0.18 | 세워 놓은 릴 3개 (살 있는 금속·검은 플라스틱) | back, shelf |
| `STOCK.motion.tape_stack` | 0.25×0.20×0.12 | 세워 꽂은 비디오테이프형 카세트 8개 (민무늬, 흰 라벨지) | back, shelf |
| `STOCK.motion.lens_cases` | 0.20×0.10×0.12 | 렌즈 케이스·필터 통 4개 | shelf |
| `STOCK.motion.cable_coil` | 0.25×0.08×0.20 | 굵은 케이블 코일 + 커넥터 | shelf, counter |
| `STOCK.motion.top_cases` | 0.55×0.60×0.30 | 장비 케이스·필름 깡통 더미 | top |
| `STOCK.motion.floor_case` | 0.60×0.60×0.40 | 바닥 금속 모서리 하드 케이스 2개 쌓음 | floor |

### COLOR — 페인트·안료 가게 (`stock_color`)

| 노드 | 크기 | 내용 | 자리 |
|---|---|---|---|
| `STOCK.color.can_trio` | 0.26×0.12×0.10 | 작은 페인트 깡통 3개 (몸통 색 다름, 흘러내린 자국) | shelf, counter |
| `STOCK.color.pigment_jars` | 0.30×0.12×0.10 | 색 가루가 든 유리병 6개 한 줄 | shelf, back |
| `STOCK.color.tube_box` | 0.22×0.06×0.15 | 물감 튜브가 담긴 열린 상자 | shelf, counter |
| `STOCK.color.big_cans` | 0.30×0.26×0.18 | 큰 페인트 통 2개 (뚜껑 자국) | back, shelf |
| `STOCK.color.chip_fans` | 0.25×0.04×0.12 | 펼친 색상 견본 부채 3개 | shelf, counter |
| `STOCK.color.top_buckets` | 0.55×0.60×0.30 | 쌓은 들통·깡통 더미 | top |
| `STOCK.color.floor_buckets` | 0.55×0.60×0.40 | 바닥 큰 들통 더미 + 붓 꽂힌 통 | floor |

### ICON — 간판·표지 공방 (`stock_icon`)

| 노드 | 크기 | 내용 | 자리 |
|---|---|---|---|
| `STOCK.icon.sign_lean` | 0.30×0.30×0.08 | 기대어 세운 작은 에나멜 표지판 4장 (도형만, 글자 없음) | back, shelf |
| `STOCK.icon.vinyl_rolls` | 0.30×0.12×0.15 | 눕혀 쌓은 색 시트지 두루마리 5개 | shelf, counter |
| `STOCK.icon.stencil_stack` | 0.28×0.04×0.20 | 도형 구멍이 뚫린 스텐실 판 묶음 | shelf, counter |
| `STOCK.icon.badge_tray` | 0.24×0.04×0.16 | 트레이에 담긴 배지·핀 (단순 도형) | shelf, counter |
| `STOCK.icon.paint_tins` | 0.20×0.08×0.10 | 에나멜 페인트 작은 깡통 4개 | shelf |
| `STOCK.icon.top_signs` | 0.60×0.60×0.20 | 꼭대기에 기대어 쌓은 큰 표지판 더미 | top |
| `STOCK.icon.floor_signs` | 0.60×0.80×0.25 | 바닥에 기댄 큰 표지판·철판 더미 | floor |

## 런타임 쪽 (2단계 코드, `src/market/shop.ts`)

- 가게에 들어갈 때 `stock_<가게>` 를 불러온다. 없으면 예전처럼 민무늬 상자로 채운다.
- 순서: 레퍼런스 물건(통로 쪽) → 재고 모듈로 앞줄 남은 자리 → 안쪽 줄(`back`) → 꼭대기(`top`) → 바닥(`floor`) → 그래도 남은 틈은 상자.
