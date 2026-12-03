# GRAPHIC · TYPE 소품 키트 노트

인쇄소(GRAPHIC)와 활자·문방구(TYPE) 가게용 물건 키트다. 계약은 `CONTRACT.md` 를 따른다.

## 재생성

```
"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/props_graphic.py -- [sheet] [close] [open] [preview]
"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/props_type.py    -- [sheet] [close] [open] [preview]
```

인수를 주지 않으면 GLB·JSON·blend 만 만든다(약 40초). 확인 렌더 옵션은 아래와 같다.

| 인수 | 렌더 |
|---|---|
| `sheet` | 변형별 단독 썸네일을 이어 붙인 `previews/<kit>__sheet.png` |
| `close` | hero 클로즈업 |
| `open` | 클립 도중 자세(열린 포트폴리오·서랍 등) |
| `preview` | `market_core.preview` 전체 렌더 |

## 파일

| 파일 | 내용 |
|---|---|
| `print_common.py` | 두 키트가 함께 쓰는 헬퍼. market_core 는 수정하지 않고, 프리셋만 등록해 추가한다. |
| `props_graphic.py` → `src/assets/market/props_graphic.glb/.json` | 17개 변형, 약 3.3 MB |
| `props_type.py` → `src/assets/market/props_type.glb/.json` | 21개 변형, 약 4.1 MB |

`print_common.py` 가 market_core 에 등록하는 프리셋은 두 가지다.

- `print_paint`: 기계 에나멜
- `brushed`: 연마 강철

`print_common.py` 의 내용은 다음과 같다.

- **글자 래스터라이저** `put_text`: Blender FONT 곡선 → 삼각형 → numpy 로 그린다.
  - 내장 폰트 외에 Windows 시스템 폰트를 쓴다(Georgia·Garamond·Courier·Arial). 없으면 내장 폰트로 대체한다.
- **아틀라스**: 2048×1280 텍스처 한 장에 모든 인쇄면을 모은다.
- **형상**: `text_relief`(압출 양각 글자, 좌우 반전), `stencil_plate`(boolean 으로 글자를 뚫음 + 브리지), `relief_grid`(높이맵 판), `prism`, `lathe`, `boxes`(수백 개 상자를 메시 하나로), `band`(납작한 끈).
- **마무리**: `finalize` 가 모디파이어를 적용하고, 변환을 정점에 굽고(`bake_local`), (부모, 재질)별로 병합한다.
- `snapshot_parts` / `restore_parts`: 내보내기 뒤 렌더가 GLB 와 같은 쉬는 자세가 되도록 부품 자세를 되돌린다.

## 규칙

- **fps**: 30. `market_core.reset()` 뒤 `scene.render.fps = 30` 로 맞춘다.
- **좌표**: 원점은 바닥 중앙이고 정면은 -Y 다.
- **인쇄물 내용**: 모두 절차 생성한다. 문구는 일반 단어·팬그램·무의미 문구만 쓰고, 실존 서체명·상표·로고는 넣지 않는다.
  - 예: "Feuilleton", "Form und Raum", "PROCESS CYAN", "ANTIQUA"
- **텍스처**: 대부분 256 px 다. 큰 면(목재, 기계 몸체)만 512 이고, 노멀맵도 JPEG 로 저장한다.

## GRAPHIC (props_graphic)

| 변형 | 역할 | 크기 W×H×D (m) | 삼각형 | 부품 · 클립 |
|---|---|---|---|---|
| proof_press | hero | .56×.26×.30 | 7.2k | carriage, cylinder · `roll` 클릭(캐리지가 오가고 실린더가 굴러감) |
| ink_roller_tray | hero | .32×.13×.20 | 2.3k | brayer, roller · `roll` 클릭 |
| portfolio_case | hero | .51×.03×.32 | 0.8k | cover · `open` 토글(0 s 닫힘) |
| screen_frame | hero | .46×.11×.36 | 2.0k | frame(고정 경첩), squeegee · `pull` 클릭 |
| poster_roll | item | .42×.06×.18 | 2.0k | 앞으로 반쯤 풀린 인쇄면 |
| poster_framed | item | .23×.31×.14 | 0.9k | 이젤 받침 |
| newspaper_stack | item | .32×.07×.23 | 1.1k | 노끈 십자 묶음 |
| postcard_rack_small | item | .20×.42×.20 | 2.8k | spinner · `spin` 클릭. 카운터 전용 |
| book_stack_design | item | .31×.11×.26 | 1.0k | 책등이 앞(-Y)을 향함 |
| zine_bundle | item | .21×.03×.25 | 1.0k | |
| printing_plate | item | .12×.09×.06 | 6.0k | 높이맵 양각 G + 망점, 기대어 세움 |
| paper_ream | item | .33×.11×.24 | 0.3k | |
| mockup_box | item | .13×.24×.10 | 0.2k | |
| sticker_sheet_tin | item | .12×.09×.14 | 0.4k | |
| paper_offcuts | prop | .25×.01×.21 | 0.2k | |
| ink_cans | prop | .24×.09×.15 | 2.2k | |
| poster_tube_bundle | prop | .57×.12×.18 | 1.2k | |

## TYPE (props_type)

### hero

| 변형 | 크기 W×H×D (m) | 삼각형 | 부품 · 클립 |
|---|---|---|---|
| typewriter_portable | .36×.28×.31 | 16k | 아래 참고 |
| type_case_drawer | .52×.14×.38 | 14k | drawer · `pull` 토글(0 s 닫힘, 끝 = 0.24 m 열림) |
| composing_stick | .23×.03×.07 | 3.6k | knee, clamp_lever · `adjust` 클릭 |
| label_maker | .23×.11×.07 | 2.5k | dial, trigger, tape · `squeeze` 클릭 |

`typewriter_portable` 의 부품과 클립:

- 부품: carriage, platen, return_lever, typebar, key_T / key_H / key_E
- `key_press` 클릭: 키 3개가 차례로 눌리고 활자대가 플래튼을 친다.
- `carriage_return` 클릭: 레버를 밀고, 캐리지가 오른쪽으로 갔다 돌아오며, 줄이 바뀐다.

`type_case_drawer` 서랍 안의 구성:

- 칸막이 111칸
- 실제 납 활자 상자 약 700개(윗면에 반전 글자)
- 칸마다 '활자 더미' 텍스처 바닥(높이는 무작위)

### item · prop

| 변형 | 역할 | 크기 W×H×D (m) | 삼각형 | 비고 |
|---|---|---|---|---|
| wood_type_letter_A | item | .10×.10×.02 | 0.2k | 내장 폰트를 압출한 반전 양각. 잉크 묻은 면 + 마구리면 |
| wood_type_letter_G | item | .10×.11×.02 | 0.2k | 〃 |
| wood_type_letter_R | item | .07×.09×.02 | 0.2k | 〃 |
| wood_type_ampersand | item | .10×.11×.02 | 0.3k | 〃 |
| metal_sort_tray | item | .20×.03×.13 | 1.2k | 끈으로 묶은 조판 + 흩어진 활자 |
| rubber_stamp_set | item | .20×.17×.17 | 3.1k | 뚜껑 안쪽에 찍힌 견본 |
| date_stamp | item | .06×.14×.05 | 1.0k | 숫자·월 밴드 |
| ink_pad_tin | item | .11×.08×.10 | 0.9k | |
| specimen_book | item | .30×.01×.24 | 0.3k | 펼친 견본집. 알파벳과 크기 표기 |
| stencil_letters | item | .27×.08×.05 | 1.6k | A R 5 G & 를 boolean 으로 실제로 뚫음 |
| fountain_pen_case | item | .19×.10×.10 | 1.7k | |
| pencil_cup | item | .10×.21×.10 | 1.0k | |
| letter_scale | item | .13×.15×.09 | 1.9k | needle, platform · `weigh` 클릭 |
| sealing_wax_set | item | .17×.03×.10 | 1.9k | |
| paper_stack_ruled | prop | .30×.01×.35 | 0.2k | |
| type_spacing_bits | prop | .14×.01×.10 | 0.2k | |
| string_ball | prop | .14×.08×.09 | 2.0k | |

- **진열 위치**: 모든 TYPE 변형의 `display` 는 shelf / counter / table 이다. 높이는 모두 0.34 m 이하다.
- **삼각형 예산**: 조정자 요청에 맞췄다. item 은 ≤ 4k, prop 은 ≤ 3k 다.

## 남은 한계

- **`market_core.preview`**: 전체 렌더는 카메라가 공용 함수 기준이라 일부 변형이 화면 밖으로 잘린다. 품질 확인은 `__sheet.png` 와 클로즈업으로 했다.
- **나무 활자 4종**: 모두 같은 직육면체 블록이다. 차이는 글자·나무색·크기뿐이라, 멀리서는 실루엣이 비슷하다.
- **조판 스틱**: 활자 면 글자가 작고 납색이라, 가까이 집어 돌려 봐야 읽힌다.
- **활자 케이스 서랍**:
  - 쉬는 자세(닫힘)에서는 서랍장 위 소품만 보인다.
  - 활자 더미는 텍스처 바닥 + 상자 700개로 밀도를 흉내 낸 것이다. 실제로 쌓인 더미 형상이 아니다.
- **실크스크린 망사**: 불투명 텍스처다. 투명 망사를 통해 아래 종이가 보이지는 않는다.
- **유리**: 액자 유리(alpha .12 blend)만 반투명이다.
- **브라우저 확인**: 브라우저 안에서 클립·투명·노멀을 직접 확인하지는 않았다. Blender Cycles 렌더와 GLB 구조(노드 이름, 30 fps 클립 길이)만 확인했다.
