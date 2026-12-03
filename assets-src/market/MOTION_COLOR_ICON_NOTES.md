# MOTION · COLOR · ICON 소품 키트 메모

세 가게(영사·영상 장비 / 색 견본·안료·광학 / 표지판·기호·배지)의 진열 물건 키트다. 계약은 `CONTRACT.md` 를 따른다.

## 실행

```
"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/props_motion.py
"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/props_color.py
"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/props_icon.py
```

- 빠른 확인(내보내기 없음): `... --python assets-src/market/props_color.py -- dev swatch_fan prism_box f=30`
  - 이름을 빼면 전체 변형, `f=N` 은 그 프레임(토글이 열린 상태)도 함께 렌더한다. 결과는 `previews/<kit>__<variant>_dev*.png`.
- 출력: `src/assets/market/props_{motion,color,icon}.glb/.json`, `assets-src/market/blend/props_*.blend`, `previews/props_*.png`(+ `_overview`, 히어로 클로즈업, `_open`).
- 한 번에 Blender 하나만 띄운다(렌더 스레드 6).

## 공용 도구 `mci_common.py`

`market_core` 위에 얹은 이 세 키트 전용 도구다. `market_core` 의 기존 함수 동작은 바꾸지 않았다.
- 프리셋 `mci_worn_paint` 를 `market_core.PRESETS` 에 **추가**했다(새 이름, 기존 프리셋 불변). 작은 기계의 해머톤 도장, 작은 칩, 손때.
- 재질
  - `pmat`: market_core 프리셋 + 모든 맵 JPEG.
  - `arr_mat` / `canvas_mat`: 생성 배열(라벨·간판·아틀라스·알파 컷아웃).
  - `tint`: 공용 회색 디테일 텍스처 × baseColorFactor. 안료 가루, 물감 케이크, 파스텔, 젤 필터처럼 색만 다른 재질 수십 개가 텍스처 한 벌을 나눠 쓴다.
- 거칠기·금속도는 한 장의 RGB JPEG(G=거칠기, B=금속도)로 묶는다. 회색조 거칠기 이미지를 따로 연결하면 glTF 내보내기가 PNG 로 다시 패킹해 용량이 커지기 때문이다(실측 확인).
- 2D 캔버스: 원·고리·캡슐·다각형(안티에일리어싱), Blender 기본 폰트를 삼각형으로 래스터화한 글자, 에나멜 마모(`enamel_wear`).
- 형상
  - `prism`: 외곽선 압출, 앞뒤 면 UV 를 아틀라스 칸에 맞춘다.
  - `polar_disc`: 필름 릴 창, 반듯한 부채꼴 구멍.
  - 그 밖에 `lathe`, `ribbon`(필름 스트립), `grid_surface`(엠보싱 판·천), `rim`.
- `finalize`: 모디파이어를 적용하고 (부모, 재질)별로 메시를 합친다. 드로콜을 줄이기 위해서다.
- `snapshot`/`restore`: NLA glTF 내보내기 뒤 중첩 애니메이션 빈 객체가 어긋나는 문제를 막는다. 아래 "알려진 점" 참고.
- `overview`: 실제 경계에 맞춘 전체 샷.

## 공통 규칙

- 단위는 m, Blender 에서 정면은 −Y(glTF 에서 +Z) 이고 루트 원점은 바닥 중앙이다.
- 애니메이션
  - 30 fps 이고, 각 키트 `build()` 에서 `scene.render.fps = 30` 을 지정한다.
  - 클립 이름은 `<KIT>.<variant>:<action>` 이다. 여러 부품이 같은 트랙 이름을 쓰면 glTF 에서 클립 하나로 합쳐진다(확인함).
  - 회전 클립은 내보낼 때 프레임마다 샘플링되므로 2~3바퀴 회전도 안전하다.
- 클릭 클립은 시작 자세로 돌아온다. 토글은 0초 = 닫힘, 끝 = 열림이다.
- 문자는 무의미한 숫자나 일반 단어만 쓴다: `REEL 2`, `SCENE`, `TAKE`, `No 12`, `COLOURS 12`, `PASTELS 12`, `FILTERS 6`, `DYES 4`, `T-120`. 상표·제품명은 없다.
- 표지판과 픽토그램은 직접 그린 일반 기호다(화살표, 원, 막대 인물, 숫자, 별, 번개, 물결).
  - 경고판은 크림 바탕 + 빨간 테 + 느낌표, 비상구 판은 자체 인물 + 문 + 화살표다.
  - 실제 국가 규격 도안과 ISO 인물 도안을 복제하지 않았다.

## 결과 (마지막 빌드)

| 키트 | GLB | 변형 | 삼각형 범위 |
|---|---|---|---|
| props_motion | 3.20 MB | 13 (hero 4 · item 7 · prop 2) | hero 0.8k~18k, item ≤6.5k, prop ≤2.8k |
| props_color | 2.38 MB | 12 (hero 3 · item 7 · prop 2) | hero 2.1k~11k, item ≤6.8k, prop ≤2.3k |
| props_icon | 3.08 MB | 12 (hero 3 · item 7 · prop 2) | hero 2.5k~4.3k, item ≤9.3k, prop ≤2.5k |

- 모든 prop 는 ≤3k(선반 채우기용으로 수십 번 반복되기 때문)이다.
- 모든 클립은 30 fps 로 GLB 안에 있다. 검증한 항목: 노드 이름, 클립 이름·길이, 예산.
- `size` 는 휴지(닫힘) 자세 기준이다.
  - swatch_fan 은 닫힌 폭이 0.09 m 이지만, 펼치면 약 0.40 m 가 된다.
  - 뚜껑 토글이 있는 상자는 열면 뒤쪽으로 높이가 늘어난다.

## 변형 목록 (요약)

크기·삼각형 수는 manifest(`src/assets/market/props_*.json`)의 `size`, `tris` 를 기준으로 한다.

### MOTION (props_motion)

| 변형 | 역할 | 클립 |
|---|---|---|
| projector_8mm | hero | `:run` 클릭 — 두 릴 2바퀴 회전 |
| zoetrope | hero | `:spin` 클릭 — 홈 뚫린 드럼 3바퀴 회전. 안쪽 띠에 달리는 사람 13프레임 |
| film_viewer | hero | `:crank` 클릭 — 크랭크와 오른쪽 릴 3바퀴, 왼쪽 릴 2바퀴. 화면은 약한 발광 |
| clapperboard | hero | `:clap` 클릭 — 위 막대가 열렸다 탁 닫힘 |
| film_reel_large | item | — 35mm 대형 릴, 필름 감김 |
| film_can_stack | item | — 녹슨 캔·주석 캔·초록 캔 3단, 테이프 라벨 |
| camcorder_compact | item | `:screen` 토글 — LCD 열림. 은색 소형, CODE 캠코더와 다름 |
| flipbook | item | `:flip` 클릭 — 표지와 낱장 8장을 순서대로 넘김(공 튀는 그림) |
| splicer | item | `:press` 클릭 — 칼날 레버 누름 |
| lens_turret | item | `:turn` 클릭 — 120°씩 3번 돌아 원위치 |
| video_tape | item | — 빈 라벨, 창으로 보이는 테이프 감김 |
| film_strip_loop | prop | — 말린 35mm 필름 조각(퍼포레이션 알파 컷아웃) |
| reel_spokes_empty | prop | — 파란 플라스틱 빈 릴 |

### COLOR (props_color)

| 변형 | 역할 | 클립 |
|---|---|---|
| swatch_fan | hero | `:fan` 토글 — 24장 색 견본이 156° 부채꼴로 펼쳐짐 |
| pigment_jar_set | hero | `:lids` 클릭 — 앞줄 코르크 마개 두 개가 차례로 들림. 2단 나무 랙, 안료 8색 |
| prism_box | hero | `:lid` 토글 — 유리창 뚜껑 열림. 황동 받침 위 프리즘, 스펙트럼 카드, 볼록렌즈 |
| colour_cube_small | item | — RGB 색 입체 모형(4×4×4 큐블릿), 검정 꼭짓점이 아래인 황동 받침. 퍼즐 큐브와 다름 |
| filter_wallet | item | — 펼친 젤 필터 지갑, 반투명 젤 6색 |
| paint_tube_tin | item | — 뚜껑 열린 물감 깡통, 금속 튜브 8개, 뚜껑 안쪽 색표 |
| colour_wheel_card | item | `:turn` 클릭 — 색상환 원판 1바퀴. 황동 이젤 |
| dye_bottles | item | — 스포이트 병 4개(호박색·투명 유리) + 판지 캐리어 |
| watercolour_box | item | `:lid` 토글 — 흑색 에나멜 상자, 12색 하프팬, 뚜껑 안쪽 팔레트 |
| chalk_box | item | — 파스텔 상자, 원형·각형 파스텔, 부러진 조각 |
| rag_stained | prop | — 물감 묻은 구겨진 천 |
| brush_jar | prop | — 탁한 물이 든 유리병과 붓 5자루 |

### ICON (props_icon)

| 변형 | 역할 | 클립 |
|---|---|---|
| direction_sign_post | hero | `:swivel` 클릭 — 화살표 날개 3장이 차례로 45° 돌았다 복귀. 높이 약 0.49 m 라 `counter·floor·table` |
| badge_board | hero | `:flip` 토글 — 가운데 줄 배지 4개가 앞으로 나와 180° 뒤집힘(황동 뒷면·핀). 벨벳 판에 배지 12개 |
| stencil_kit | hero | `:lid` 토글 — 올리브 철제 상자, 컷아웃 스텐실 판 4장(알파 마스크·브리지 포함), 스텐실 붓, 페인트 통 |
| enamel_badge_round | item | — 돔형 에나멜 배지(Ø 0.11), 나무 받침 |
| metal_arrow | item | — 주물 화살표, 노란 도장 잔여, 받침 브래킷 |
| pictogram_plate_exit | item | — 초록 에나멜 비상구 픽토그램 판 |
| warning_triangle | item | — 크림/빨강 경고 삼각판, 철사 받침 |
| number_plate_tin | item | — 양철 번지판 "27". 실제 엠보싱 형상(높이맵 → 격자 메시) |
| symbol_tiles_box | item | — 기호 타일(16종 아틀라스) 나무 쟁반, 낱개 타일 3개 |
| cast_iron_hand | item | — 주철 손가락 표지(커프 도장), 받침 |
| sign_blank_stack | prop | — 빈 간판 판 4장 더미 |
| screw_jar | prop | — 나사·너트·와셔가 든 유리병 |

## 알려진 점 / 한계

- **유리**는 알파 블렌드(투과·굴절 없음)라 three.js 에서 겹친 투명 면의 정렬 순서에 따라 약간 달라 보일 수 있다.
  - 프리즘은 분산 무늬를 텍스처로 구워 "프리즘"처럼 읽히게 했다(실제 분광 아님).
- **알파 마스크**(필름 퍼포레이션, 스텐실 컷아웃)는 glTF `MASK` 다.
- **NLA 내보내기 부작용**: 이어지는 내보내기에서 중첩 애니메이션 빈 객체(배지판의 `badgeN` / `badgeN.turn`)의 장면 쪽 위치가 어긋났다.
  - GLB 는 정상이었다(노드 변환 확인).
  - 내보내기 직후 `restore()` 로 원래 자세를 되돌리고 `.blend` 를 다시 저장한다.
- `market_core.preview` 의 고정 카메라는 변형 12개 격자에서 가장자리가 잘린다. 그래서 `<kit>_overview.png` 를 함께 남긴다.
- 프리뷰는 Cycles·AgX 스튜디오 조명이다. 웹의 톤매핑·안개에서는 채도가 다르게 보일 수 있으니 브라우저에서 확인이 필요하다(이 작업에서는 브라우저 확인을 하지 않았다).
