# 물건·소품 이미지 레퍼런스 만들기 — 현황과 GPT 프롬프트 (2026-11-12)

사용자가 ChatGPT 이미지 생성으로 가게별 물건·소품 예시 이미지를 만든다. Claude 는 그 이미지의 모양·색·재질에 맞춰 Blender 에셋을 만든다. 이 문서는 그 순서를 정리한다:

1. 지금 무엇이 반복되는지 (집계)
2. 가게마다 무엇이 부족한지
3. 이미지를 어떻게 만들지 (공통 규칙과 가게별 프롬프트)

## 1. 지금 왜 '두세 개 반복'처럼 보이나

가게 9곳에 들어가 선반 위 물건을 셌다 (`window.__market` 디버그, 2단계 결과 기준).

| 가게 | 레퍼런스 물건 (종류, 한 모양 최대 반복) | 배경 재고 (종류) | 민무늬 상자 | 상위 재고 3종이 선반 물건 중 차지하는 비율 | 가장 많은 재고 |
|---|---|---|---|---|---|
| PHOTO | 46 (18종, 3번) | 350 (9종) | 33 | 43% | 카메라 상자 64, 렌즈 줄 63, 필름 상자 59 |
| CODE | 25 (16종, 2번) | 190 (10종) | 21 | 41% | 부품 서랍 36, 전선 릴 31, 부품 상자 29 |
| WEB | 43 (11종, 4번) | 345 (10종) | 61 | 48% | CD 통 90, 디스크 상자 63, 바인더 61 |
| UI | 47 (11종, 5번) | 172 (9종) | 29 | 35% | 스위치 상자 29, 전선 코일 29, 미터 28 |
| GRAPHIC | 71 (14종, 6번) | 263 (10종) | 59 | 36% | 두루마리 54, 인쇄물 46, 잉크 깡통 42 |
| TYPE | 112 (18종, 7번) | 388 (9종) | 59 | **53%** | 잉크 도구 146, 종이 다발 119 |
| MOTION | 33 (11종, 3번) | 274 (9종) | 55 | 40% | 필름 깡통 52, 렌즈 케이스 50, 카세트 44 |
| COLOR | 19 (10종, 2번) | 178 (9종) | 26 | 48% | 작은 깡통 39, 큰 통 34, 붓 통 34 |
| ICON | 21 (10종, 3번) | 175 (8종) | 33 | **54%** | 나사 병 45, 기댄 표지판 40, 시트지 40 |

### 원인

1. **선반 물건의 70~80% 가 배경 재고다.** 레퍼런스 물건은 전체의 9~24% 뿐이라, 눈에 들어오는 것은 대부분 재고다.
2. **선반에 오르는 재고가 가게당 5~7종이고, 그중 2~3종이 절반을 차지한다.** 채우는 규칙이 자리에 맞는 모듈을 고르게 뽑는데, 작은 모듈이 거의 모든 자리에 맞아 계속 뽑힌다. 예를 들어 TYPE 의 잉크 도구, WEB 의 CD 통이 그렇다.
3. **재고 모듈 하나가 이미 '배치가 정해진 더미'다.** 같은 모듈은 늘 같은 배치·같은 색이라, 복사본이 그대로 복사본처럼 보인다. 색이나 크기를 바꾸는 장치가 없다.
4. **실루엣이 비슷하다.** 상자형이 많다(카메라 상자, 부품 상자, 종이 다발, 바인더, 활자 케이스). 그래서 종류가 달라도 멀리서는 '상자 줄'로 읽힌다.
5. 레퍼런스 물건도 TYPE·GRAPHIC·UI·WEB 는 한 모양이 4~7번 나온다. 3단계 보조 키트(`ITEMS_B.md`, 29종)가 일부를 줄이는 중이다.

### 목표 (이미지 → 에셋 단계)

- **선반 재고: 가게마다 10~12종**, 실루엣이 서로 다르게. 상자형은 3종 이하로 하고, 원통·납작·세움·걸이·낱개 더미·병 줄을 섞는다.
- **각 재고에 색 2~3가지 × 크기 2가지 변형.** 모델링할 때 바꿀 색 부분을 별도 재질로 나눠 두면, 런타임이 인스턴스마다 색과 크기를 바꾼다. 이 작업은 이미지 단계 다음에 한다.
- **재고 한 종류가 선반 물건의 15% 를 넘지 않게** 채우는 규칙을 바꾼다 (지금은 최대 38%).
- **레퍼런스 물건은 한 모양이 3번 이하.** 가게마다 새 물건 6종씩을 이미지로 정한다.

## 2. 가게별로 부족한 것

'지금 있는 것'은 겹치지 않게 하려고 적었다. 3단계에서 글 명세로 만드는 중인 물건(`ITEMS_B.md`)도 포함한다. 이미지 단계에서 마음에 들지 않으면 그 물건을 바꿔도 된다.

| 가게 | 지금 있는 레퍼런스 물건 | 지금 있는 재고 | 부족한 것 |
|---|---|---|---|
| PHOTO | 레인지파인더·일안·이안·필드·즉석·박스 카메라, 노출계, 렌즈 2, 필름통·상자, 슬라이드, 밀착 인화지, 금박 액자, 루페, 필름 깡통, 삼각대, 플래시 | 카메라 상자 더미, 렌즈 줄, 필름 상자 더미, 앨범, 액자, 가죽 케이스, 필름 조각 | 암실 물건(현상 탱크·트레이·약품병), 환등기, 접이식 카메라, 원통형·세운 실루엣의 재고 |
| CODE | CRT 모니터, 본체, 키보드, 휴대용 게임기, 캠코더, 전자레인지, 카세트 데크, 기판, 메모리, 어댑터, AV 케이블, 카트리지, 카세트, 인두, 스위치 박스, 스피커 | 부품 서랍, 전선 릴, 부품 상자, 어댑터 더미, 부품 통, 기판 더미, 카트리지 케이스, 케이블 | 휴대용 TV·무전기·계산기·테스터 같은 손에 드는 기기, 매달거나 세우는 재고(IC 레일·부품 봉지) |
| WEB | 단말기, 음향 모뎀, 휴대용 컴퓨터, 텔레타입, 녹색 모니터, 공 마우스, 허브, 플로피 상자, 다이얼 전화기, PDA, 웹캠 (+ 만드는 중: 외장 CD 드라이브, 연속 용지, 조이스틱) | CD 통, 디스크 상자, 바인더, 키보드 더미, 디스크 상자통, 마우스 트레이, 케이블 | PC 스피커·스캐너·트랙볼·게임패드, 큰 소프트웨어 상자·CD 케이스 탑처럼 색이 강하고 서 있는 재고 |
| UI | 나이프 스위치판, 계기판, 로터리 스위치, 슬라이더 믹서, 토글판, 버튼함, 압력계, 표시등, 노브 세트, 조이스틱, 키패드 (+ 만드는 중: 오실로스코프, 패치베이, 썸휠, 원형 계기) | 스위치 상자, 전선 코일, 미터 더미, 부품 통 줄, 전선 릴, 퓨즈 상자, 노브 트레이, 라벨 테이프 | 비상정지 버튼, VU 미터, 7세그먼트 표시판, 타이머 다이얼, 걸어 두는 부품 봉지·단자대 |
| GRAPHIC | 교정 인쇄기, 잉크 롤러, 포트폴리오, 스크린 틀, 포스터 두루마리·액자, 신문 더미, 엽서 회전대, 화집, 진, 인쇄 동판, 종이 연, 패키지 목업, 스티커 깡통 (+ 만드는 중: 재단기, 라이트 박스, 커팅 매트, 운형자, 스퀴지, 공판 드럼, 스프레이 캔, 망점 필름) | 두루마리 묶음, 인쇄물 더미, 잉크 깡통, 종이 연 더미, 화첩, 포스터 통 | 제본기·장거리 스테이플러·뼈칼·펀치, 색지 묶음·봉투 상자·마스킹 테이프 탑 같은 색 있는 재고 |
| TYPE | 타자기, 활자 케이스 서랍, 식자 스틱, 라벨기, 나무 활자 A·G·R·&, 활자 판, 고무 도장, 날짜 도장, 잉크패드, 견본첩, 스텐실, 만년필 케이스, 연필꽂이, 우편 저울, 봉랍 (+ 만드는 중 14종) | 잉크 도구, 종이 다발, 납 활자 묶음, 나무 활자 쟁반, 활자 케이스, 노끈, 공목 | 실루엣이 다른 재고: 세운 공목 다발, 잉크 깡통 줄, 노끈 실패, 교정쇄 집게 묶음 |
| MOTION | 8mm 영사기, 조이트로프, 편집 뷰어, 슬레이트, 큰 릴, 필름 캔, 캠코더, 플립북, 스플라이서, 렌즈 터릿, 비디오테이프 | 필름 깡통, 렌즈 케이스, 카세트, 릴 줄, 케이블, 빈 릴, 필름 고리 | 손 크랭크 카메라·뷰파인더·되감기 장치·스포트라이트·붐 마이크, 전구 상자·필름 코어 바구니 |
| COLOR | 색 견본 부채, 안료병, 프리즘, 색 입체, 젤 필터, 튜브 깡통, 색상환, 염료 병, 수채화 상자, 파스텔 | 작은 깡통 셋, 큰 통, 붓 통, 안료병 줄, 튜브 상자, 견본 부채, 헝겊 | 조색 저울·붓 말이·롤러 트레이·팔레트 나이프, 스프레이 캔 줄·안료 자루·물감 스틱 다발 |
| ICON | 탁상 방향 표지, 배지판, 스텐실 상자, 원형 배지, 주물 화살표, 비상구 판, 경고 삼각판, 번지판, 기호 타일, 주철 손가락 | 나사 병, 기댄 표지판, 시트지, 배지 트레이, 스텐실, 에나멜 깡통, 빈 표지판 | 네온관 견본, 픽토그램 라이트박스, 간판 걸이 쇠, 반사판, 아크릴 판 더미, 리벳 상자, 체인 |

## 3. 이미지 만드는 법

### 준비

- ChatGPT 에서 이미지 생성(최신 이미지 모델)을 쓴다. 프롬프트는 영어가 가장 정확하다. 아래 블록을 그대로 붙여 넣는다.
- **이미지 두 장을 같이 첨부한다:**
  1. 그 가게의 현재 화면 `docs/archive/captures/2026-11-12/stage2/after-<가게>-c.jpg` (선반 가까이). 색·마모·분위기를 맞추는 데 쓴다. 물건을 베끼라는 뜻은 아니다.
  2. 사실감 기준으로 콘셉트 이미지 하나: `ref_prototype/design/gleora-market-handoff/images/04-photo-density-reference.png` 또는 `05-code-density-reference.png`
- 한 번에 시트 하나를 만든다:
  - **A 시트** = 레퍼런스 물건 6종 (3×2). 검사 화면에서 가까이 보는 물건이다.
  - **B 시트** = 선반 재고 12종 (4×3). 선반을 채우는 묶음·더미다.
  - **C 시트** = 마음에 드는 재고 하나의 색·크기 변형 (아래 템플릿).
- 가로 3:2 로 만든다.

### 공통 블록 (모든 프롬프트 맨 앞에 붙인다)

```
STYLE (applies to everything below)
Purpose: a reference sheet for 3D-modelling props for a realistic first-person game set inside a cramped second-hand shop in a 1980s–1990s Seoul market alley (Dongmyo / Sewoon / Euljiro). Match the colour palette, materials and wear of the shop in the first attached screenshot, and the realism level of the second attached image. Do not copy objects from the attached images.
Rendering: photoreal studio product photo. Soft, even daylight from the front-left, plain warm light-grey seamless background (#E7E3DB), only soft contact shadows under each object. No dramatic lighting, no coloured light, no depth-of-field blur. Slightly high three-quarter front view (camera about 25° above, 30° to the left), long lens with no wide-angle distortion. All objects at true relative scale to each other.
Condition: used second-hand goods — light scuffs, faded paint, dust in crevices, slightly yellowed plastic, worn edges. Not broken, not heavily rusted.
Hard rules: absolutely NO text, letters, words, logos, brand marks or readable labels anywhere — labels and stickers are blank or show only simple numbers or plain symbols. Every design is generic and unbranded and must not resemble any specific real product or brand. No people, no hands, no modern items (no smartphones, LED strips, USB).
Layout: a clean grid, one object (or one stack/bundle) per cell, each fully visible with generous empty space around it, nothing overlapping, nothing cropped, no captions, no numbers or labels drawn next to the objects.
```

### A 시트 블록 (레퍼런스 물건)

```
SHEET A — 6 single objects in a 3 × 2 grid.
These are individual items a visitor picks up and inspects closely, so each must have a distinctive silhouette, clear material detail (metal, bakelite, wood grain, leatherette, glass) and one or two small moving parts that are visible (lever, lid, dial, crank, tray).
Each object must look clearly different from the others in shape — vary height, width and proportion.
```

### B 시트 블록 (선반 재고)

```
SHEET B — 12 kinds of bulk shop stock in a 4 × 3 grid.
These fill shelves behind and between the featured items, so each cell shows a group of multiples as it would sit on a shelf: stacks, rows, bundles tied with string, open boxes full of small parts, loose piles, jars in a row, sheets leaning against each other.
Silhouette mix across the 12 cells: at most 3 box-shaped cells; include at least 2 tall upright groups, 2 cylindrical groups, 2 flat/low piles, 1 group that hangs from a hook or pegboard, 1 open tray or bin of many small parts, 1 row of jars or bottles, 1 leaning group of flat sheets.
Keep detail moderate (they are seen from 1–3 m away) but colours rich and varied within the shop palette. Each group fits on a shelf: at most 40 cm wide, 34 cm tall, 26 cm deep, unless noted.
```

### C 시트 템플릿 (색·크기 변형)

```
SHEET C — variations of ONE object: [사용자가 B 시트에서 고른 물건 설명, 예: "the stack of tin film cans from cell 3 of the previous sheet"].
Show it 6 times in a 3 × 2 grid: top row = the same shape in 3 different colourways that fit the shop palette; bottom row = small, medium and large size versions in the original colourway. Keep the shape, construction and wear identical; change only colour (top) or size (bottom).
```

### 다듬는 말 (같은 대화에서 이어서)

- 글자가 생겼을 때: `Remove every letter, word and logo from all labels and surfaces; keep everything else identical.`
- 실제 제품처럼 보일 때: `Make object N look less like any real product — change its proportions and details so it is clearly a generic design.`
- 서로 비슷할 때: `Objects N and M look too similar. Replace M with [다른 물건] with a clearly different silhouette.`
- 하나를 자세히 보고 싶을 때: `Show object N alone from front, side and back in a 3 × 1 grid, same style.`

### 저장

- `ref_prototype/design/asset-refs/<가게>/` 에 저장한다. 이름 예: `A1.png`, `B1.png`, `C-film-cans.png`.
- 마음에 드는 칸 번호를 메모해 두면 그 칸만 에셋으로 만든다. 예: `B1: 1,2,4,5,7,9,10,11,12`.
- 다 모이면 Claude 에게 넘긴다. 다음 순서로 진행한다:
  1. 이미지를 보고 모델링 명세를 쓴다(크기·재질·색 바꿀 부분).
  2. Blender 로 만든다.
  3. 미리보기를 이미지와 나란히 비교한다.
  4. 런타임 색·크기 변형과 15% 상한을 붙인다.

## 4. 가게별 블록 (공통 블록 + A 또는 B 블록 뒤에 붙인다)

### PHOTO — 사진관 겸 중고 카메라점

첨부: `docs/archive/captures/2026-11-12/stage2/after-photo-c.jpg`

```
SHOP: a photo studio and used-camera shop. Dark varnished wood shelves and glass display cases, warm tungsten light, a red darkroom safelight at the back. Palette: walnut brown, brass, black leatherette, chrome, cream paper, and faded film-box colours (yellow, red, green, blue).
```

A 시트 (레퍼런스 물건 6종):
```
OBJECTS:
1. A folding bellows camera, half-open, black leatherette and chrome struts (16 × 9 × 14 cm).
2. A slide projector with a straight slide tray on top, cream-grey metal body, lens at the front (30 × 14 × 22 cm).
3. A darkroom film developing tank with its spiral reel taken out beside it, black plastic (10 × 16 × 10 cm).
4. A mechanical darkroom timer with a large clock face and one red hand, wall-hook on the back (14 × 16 × 7 cm).
5. A handheld stereo slide viewer with two eyepieces and a card slot, bakelite (13 × 9 × 12 cm).
6. A small photographic enlarger head on a short column with a baseboard, black and chrome (30 × 36 × 26 cm).
```

B 시트 (재고 12종):
```
STOCK:
1. Three plastic darkroom trays stacked slightly offset, white / red / grey.
2. A row of five amber chemical bottles with black caps.
3. A shallow box of loose 35 mm film canisters standing upright.
4. A leaning pile of black light-proof photo-paper envelopes.
5. Soft camera bags stacked, canvas and leather, with straps hanging.
6. A wicker basket of lens caps and lens hoods.
7. Plastic slide-storage boxes in several pastel colours, stacked.
8. Upright photo albums with cloth spines, leaning.
9. A bundle of tripod legs standing upright, tied together (up to 60 cm tall, floor).
10. Folded round collapsible reflectors, silver and gold, leaning.
11. Boxes of flash bulbs in a tidy row, small square cartons.
12. Clothes-peg clips and film clips piled in a tin.
```

### CODE — 세운상가식 전자상가

첨부: `after-code-c.jpg`

```
SHOP: a cramped electronics market stall (like Sewoon Sangga). Grey steel racks, glass counters, a wire grid hung with cables, daylight from a skylight plus fluorescent tubes. Palette: beige and greige plastics, PCB green, black, solder silver, colourful wire insulation, white and orange cardboard.
```

A 시트:
```
OBJECTS:
1. A portable black-and-white CRT television with a carry handle and a pull-out antenna (24 × 22 × 22 cm).
2. A handheld two-way radio transceiver with a rubber antenna and a belt clip (6 × 22 × 4 cm).
3. A desktop calculator with big chunky keys and a green vacuum-fluorescent display (blank display, no digits) (18 × 6 × 24 cm).
4. A yellow-cased analogue multimeter with a needle dial and red/black probe leads coiled beside it (10 × 16 × 5 cm).
5. A portable cassette player with a clear window and a small headphone coiled beside it (generic, not resembling any real model) (12 × 3 × 9 cm).
6. A small wooden tabletop tube radio with a cloth speaker grille and two knobs (30 × 18 × 16 cm).
```

B 시트:
```
STOCK:
1. Clear plastic IC tubes (long thin rails) bundled with rubber bands, standing upright.
2. Reels of taped resistors stacked on their side.
3. Small zip bags of transistors hanging from a pegboard hook.
4. A wire basket of used remote controls.
5. A pile of aluminium heat sinks with fins.
6. Bare speaker cones stacked inside each other.
7. A rack of used circuit boards standing on edge in slots.
8. A tray of loose keyboard keycaps in beige and grey.
9. Small DC motors in an open cardboard box.
10. Coiled power cords with plugs, tied with twist ties.
11. Glass jars of screws and nuts in a row.
12. Stacked flat boxes of LEDs and small parts (at most this one box-shaped stack).
```

### WEB — 90년대 컴퓨터 가게

첨부: `after-web-c.jpg`

```
SHOP: a 1990s computer shop. White-painted metal shelves, mint-green tiled walls, a green-and-cream checkerboard linoleum floor, fluorescent tubes. Palette: putty beige, light grey, translucent coloured plastics (blue, green, smoke), navy and sky-blue binders.
```

A 시트:
```
OBJECTS:
1. A pair of small beige PC speakers with a volume knob on one (each 9 × 16 × 11 cm).
2. A flatbed scanner, beige, lid slightly open (32 × 8 × 44 cm, counter only).
3. An external box modem with a row of small indicator lights on the front (unlit, no text) (16 × 4 × 24 cm).
4. A beige trackball with a large ball and two buttons (12 × 6 × 15 cm).
5. A grey game pad with a direction pad and four round buttons, cable coiled (15 × 4 × 10 cm).
6. A 5.25-inch external disk drive in a beige case with a latch door (16 × 7 × 24 cm).
```

B 시트:
```
STOCK:
1. Big colourful software boxes standing upright like books, with abstract graphics only (no text) — up to 30 cm tall.
2. A tall tower of clear CD jewel cases.
3. A stack of ribbon-cartridge boxes in two colours.
4. Expansion cards in silver anti-static bags standing on edge in a cardboard divider box.
5. A pile of mouse pads with simple geometric prints.
6. Bundled grey serial and parallel cables hanging from a hook.
7. A tray of memory modules standing in a foam strip.
8. Stacked beige keyboard wrist rests.
9. Coloured translucent floppy disks fanned out in a row.
10. A shelf crate of beige computer mice, cables tied.
11. Rolled printer cables in clear bags.
12. Two stacked beige monitor tilt-swivel stands (box-shaped group allowed).
```

### UI — 을지로 계기·스위치 부품상

첨부: `after-ui-c.jpg`

```
SHOP: an Euljiro electrical parts shop for meters and switches. Grey-green steel walls and shelves, parts drawers and pegboards, bare amber bulbs. Palette: hammertone grey-green, black bakelite, cream enamel, signal red / amber / green, brass terminals.
```

A 시트:
```
OBJECTS:
1. A red mushroom emergency-stop button on a yellow steel box (12 × 14 × 12 cm).
2. A pair of analogue VU meters side by side in a small wooden panel, cream faces with a red zone (no words) (20 × 9 × 7 cm).
3. A seven-segment display board with four large digits showing "88:88", on a green PCB (20 × 8 × 3 cm).
4. An industrial cam-type timer dial with a pointer knob on a square grey plate (12 × 12 × 9 cm).
5. A rotary selector switch with a chunky black knob on a cream enamel plate with plain tick marks (10 × 10 × 8 cm).
6. A row of three illuminated push buttons (red, green, amber) on a long aluminium strip (24 × 6 × 6 cm).
```

B 시트:
```
STOCK:
1. Small zip bags of connectors hanging from pegboard hooks in a row.
2. Black terminal-block strips bundled together.
3. Clear relay boxes lined up, each showing a relay inside.
4. A tray of lamp sockets and coloured lamp lenses.
5. Bundles of black and white cable ties.
6. Rolls of coloured heat-shrink tubing on a rod.
7. Small transformers piled up, copper windings visible.
8. Glass jars of coloured button caps in a row.
9. Coils of thick red and black battery cable.
10. A stack of meter faces (blank dials) in a cardboard sleeve.
11. Toggle switches standing upright in a foam block.
12. Grey steel junction boxes stacked (box-shaped group allowed).
```

### GRAPHIC — 을지로 인쇄소·화방

첨부: `after-graphic-c.jpg`

```
SHOP: an Euljiro print shop and art-supply store. Whitewashed brick walls, flat-file cabinets, cool north light, prints hung on lines. Palette: paper whites and kraft brown, risograph inks (fluorescent pink, blue, yellow, green), black.
```

A 시트:
```
OBJECTS:
1. A long-reach heavy stapler, black cast metal (45 × 10 × 8 cm).
2. A set of bone folders and a burnisher on a leather pad (20 × 3 × 12 cm).
3. A small comb-binding machine with a lever handle (34 × 14 × 26 cm).
4. A single-hole paper drill or heavy-duty punch with a long handle (20 × 22 × 26 cm).
5. A rolled-poster carrying tube with a shoulder strap, kraft and black (8 × 8 × 60 cm, counter only).
6. An open box of embossed and letterpressed paper samples showing only abstract patterns (22 × 6 × 16 cm).
```

B 시트:
```
STOCK:
1. Bundles of coloured paper standing upright in a wire rack.
2. Boxes of envelopes in a row, kraft and white (box-shaped).
3. Spools of masking tape stacked into a tall tower.
4. A row of small glass ink bottles with coloured inks.
5. Chipboard sheets leaning in a group.
6. Pencils standing in a tin, many colours.
7. A tied bundle of rolled prints with coloured edges visible.
8. Rubber erasers piled in an open tray.
9. Clipboards hanging from hooks.
10. Stacked sketchbooks with coloured cloth spines lying flat.
11. A jar of brushes and spatulas.
12. Folded paper fans of riso colour proofs.
```

### TYPE — 활판 공방

첨부: `after-type-c.jpg`

```
SHOP: a letterpress and type workshop. Dark wood panelling, type-case cabinets, bare bulbs making pools of warm light in a dark room. Palette: dark walnut, brass, lead grey, black ink, cream paper, oxblood red.
Type faces, if visible, show only single mirrored letters, numbers or ornaments as on real printing type — never words.
```

A 시트 (14종은 이미 만드는 중이라 6종만 더):
```
OBJECTS:
1. A heavy office typewriter with a wide carriage, black enamel (45 × 22 × 38 cm, counter only).
2. A small hand mould for casting metal type, steel and wood (16 × 8 × 10 cm).
3. A brass composing stick partly filled with lines of type and spacing (25 × 4 × 8 cm).
4. A wooden ink knife and a palette of rolled-out black ink on a glass slab (24 × 3 × 18 cm).
5. A table-top proof roller with a rubber roller and wooden handles (30 × 10 × 12 cm).
6. A small wooden sign of wood-type ornaments (stars, arrows, fleurons) locked in a frame (20 × 3 × 14 cm).
```

B 시트:
```
STOCK:
1. Bundles of wooden furniture sticks (spacers) standing upright, tied with string.
2. A row of ink tins with coloured lids (black, red, blue, gold).
3. Balls and spools of twine in a basket.
4. Proof sheets clipped together with bulldog clips, hanging from a nail.
5. Small paper-wrapped packets of lead type stacked (box-shaped).
6. Blotting paper sheets in a loose pile.
7. Brass rules and leads in a narrow wooden tray.
8. Rolled cream paper tied with ribbon, lying flat.
9. A jar of wooden quoins and keys.
10. Cotton rags folded in a stack, ink-stained.
11. Small cardboard boxes of printed cards in a row (abstract ornaments only).
12. A wire spike with paper slips stuck on it.
```

### MOTION — 영사실·필름 가게

첨부: `after-motion-c.jpg`

```
SHOP: a projection booth and film shop. Navy velvet curtains, a flickering blue projection screen at the back, warm bare bulbs. Palette: gunmetal, black crinkle paint, brushed aluminium, film-can silver and teal, VHS black, red accents.
```

A 시트:
```
OBJECTS:
1. A hand-crank 16 mm film camera with a side crank and lens turret (20 × 24 × 30 cm).
2. A director's viewfinder on a neck cord, black metal (6 × 14 × 6 cm).
3. A pair of film rewinders on a short wooden bench with a reel on each (40 × 18 × 14 cm, counter only).
4. A small fresnel spotlight with barn doors on a yoke (16 × 22 × 20 cm).
5. A vintage boom microphone with a foam cover, short pole (10 × 10 × 34 cm, lying down).
6. A projector lamp-house spare in its open padded box (18 × 12 × 14 cm).
```

B 시트:
```
STOCK:
1. A basket of empty plastic film cores.
2. Rolls of splicing tape stacked on a spindle.
3. Boxes of projector bulbs in a tidy row (box-shaped).
4. Video tapes in cardboard sleeves standing upright, plain colour sleeves.
5. Tripod heads piled together.
6. A bowl of lens caps.
7. Cable drums of black cable.
8. Film cans standing on edge in a wire rack.
9. Sheets of coloured gel filters leaning, translucent.
10. Small film reels hanging from pegboard hooks.
11. Spare projector belts and pulleys in a tray.
12. Stacked aluminium film shipping cases (flat, low).
```

### COLOR — 페인트·안료 가게

첨부: `after-color-c.jpg`

```
SHOP: a paint and pigment shop. White plaster walls, white shelves, a colour-swatch wall, a paint-splattered floor, clean white light. Palette: saturated paint colours (primary red, cobalt blue, chrome yellow, green, violet, orange), galvanised metal, glass, white.
```

A 시트:
```
OBJECTS:
1. A paint-mixing scale with a metal pan and a dial (no words) (24 × 20 × 20 cm).
2. A canvas brush roll partly unrolled, showing brushes of several sizes (30 × 4 × 22 cm).
3. A paint roller resting in a ribbed paint tray with wet colour (34 × 10 × 24 cm).
4. A set of palette knives fanned out on a wooden palette with dabs of colour (30 × 3 × 22 cm).
5. A small glass mortar and pestle with coloured pigment powder (12 × 10 × 12 cm).
6. A tinting dispenser cartridge rack in miniature: six coloured tubes with nozzles on a stand (24 × 22 × 12 cm).
```

B 시트:
```
STOCK:
1. Spray cans in a row, plain coloured caps (no labels).
2. Bundles of roller covers in plastic sleeves.
3. Paper sacks of pigment, folded tops, standing.
4. Bundles of wooden paint stirring sticks.
5. Paint tubes standing upright in a box.
6. A tray of empty glass jars.
7. Plastic palettes stacked.
8. New brushes bundled with rubber bands, standing in a cup.
9. Colour-card holders with fanned chips in a wire rack.
10. Small tester pots in a long row, many colours.
11. Folded drop cloths with paint splashes, stacked.
12. Galvanised buckets nested inside each other.
```

### ICON — 간판·표지 공방

첨부: `after-icon-c.jpg`

```
SHOP: a sign and signage workshop. Corrugated tin walls covered with enamel signs, work lamps, a red neon sign. Palette: enamel red, blue, yellow and white, galvanised steel, rust, black.
All signs show only pictograms, arrows, numbers or plain shapes — never words.
```

A 시트:
```
OBJECTS:
1. A bent glass neon tube sample shaped like an arrow, mounted on a black board with electrodes (unlit) (30 × 18 × 6 cm).
2. A small light-box sign with a pictogram (a running figure or a cup), white acrylic face, metal frame (24 × 18 × 8 cm).
3. A wrought-iron hanging sign bracket with a scroll, lying flat (40 × 4 × 24 cm, counter only).
4. A set of round red roadside reflectors on stalks (14 × 18 × 6 cm).
5. Embossed aluminium door-number plates, three numbers (20 × 3 × 10 cm).
6. A tin sign stencil with a big arrow cut out and a stencil brush (30 × 4 × 22 cm).
```

B 시트:
```
STOCK:
1. Coloured acrylic sheets leaning in a group.
2. Rolls of reflective sheeting, red and white, standing.
3. Boxes of rivets and bolts in a row (box-shaped).
4. Steel brackets tied in bundles.
5. A coil of steel chain.
6. Small blank enamel plates in different shapes stacked (round, triangle, square).
7. Lettering brushes standing in a jar.
8. Hanging hooks with S-hooks on a rail.
9. Offcuts of corrugated tin leaning.
10. A tray of number and arrow stencil tiles.
11. Cans of enamel paint with dripped lids in a pyramid.
12. Sign posts / poles bundled lying flat (up to 60 cm long, floor).
```
