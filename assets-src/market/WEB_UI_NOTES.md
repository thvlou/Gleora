# WEB / UI 소품 키트 노트

이 노트는 `props_web`(오래된 컴퓨터·인터넷 단말 상점)와 `props_ui`(스위치·계기·조작 장치 상점) 두 키트를 설명한다.

## 공통

- **재생성 명령**: 아래 명령으로 다시 만든다. 렌더를 생략하려면 `-- --no-render` 를 붙인다.

  ```
  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/props_web.py
  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/props_ui.py
  ```

- **공용 도구**: `webui_common.py` 에 모았다.
  - `market_core` 는 고치지 않고 import 만 한다.
  - 추가 프리셋은 `m.PRESETS` 에 `wu_*` 이름으로 등록만 한다. 등록한 프리셋은 `slate`, `bakelite`, `hammertone`, `crinkle`, `brushed`, `copper`, `porcelain`, `aged_plastic`, `enamel_steel` 이다.
  - 그 밖에 인쇄·화면 아틀라스와 5x7 비트맵 글꼴, 메시 빌더, `finalize()` 를 둔다. `finalize()` 는 모디파이어를 적용한 뒤 (부모, 재질)별로 병합해 드로콜을 줄인다.
- **좌표**: Blender 는 Z-up 이고 정면은 -Y 다. glTF 에서는 Y-up, 정면 +Z 가 된다. 루트 원점은 바닥 중앙(z=0)이다.
- **애니메이션**: 30 fps 다(`scene.render.fps = 30`).
  - 클릭 클립은 시작 자세로 돌아온다.
  - 토글 클립은 0 s 가 닫힘·정지, 끝이 열림·켜짐이다.
  - 클립 하나가 여러 부품을 움직이면 같은 이름의 NLA 트랙을 부품마다 둔다. 내보낼 때 클립 하나로 합쳐진다.
- **글자**: 모든 문자는 생성 텍스처로 그렸다. 실존 상표·제품명은 쓰지 않았다. 쓴 문자는 `READY`, `ONLINE`, `AMPERES`, `BAR`, `ON/OFF`, 숫자 같은 일반 단어뿐이다.
- **재질**: 아틀라스는 키트마다 다음과 같이 둔다.
  - WEB: `web print atlas` 1024(라벨·용지·다이얼·표지)와 `web screen atlas` 1024(발광: 앰버/녹색 화면, LED)
  - UI: `ui print atlas` 1024(계기 눈금, 패널 인쇄, 키 각인)
  - 패널 인쇄는 높이맵을 노멀로 바꿔 각인·도장 요철을 표현했다.
- **크기·삼각형·드로콜**: 각 변형의 `size`(웹 축 [폭, 높이, 깊이] m)는 manifest 에 있다. manifest 에는 `tris`, `drawCalls` 도 함께 기록한다.

## props_web

| 변형 | 역할 | 라벨 | 크기 W×H×D (m) | 진열 |
|---|---|---|---|---|
| `WEB.terminal_amber` | hero | 앰버 단말기 | .41 × .36 × .51 | counter, table, floor |
| `WEB.modem_acoustic` | hero | 음향 결합 모뎀 | .32 × .16 × .26 | shelf, counter, table |
| `WEB.portable_computer` | hero | 휴대용 컴퓨터 | .45 × .34 × .28 (닫힘) | shelf, counter, table |
| `WEB.teletype_printer` | hero | 도트 프린터 | .43 × .21 × .34 | shelf, counter, table |
| `WEB.small_monitor_green` | item | 녹색 모니터 | .24 × .22 × .27 | shelf… |
| `WEB.mouse_ball` | item | 볼 마우스 | .13 × .03 × .17 | shelf… |
| `WEB.network_hub` | item | 네트워크 허브 | .28 × .05 × .22 | shelf… |
| `WEB.floppy_box` | item | 디스켓 상자 | .17 × .15 × .20 | shelf… |
| `WEB.phone_rotary` | item | 다이얼 전화기 | .27 × .16 × .27 | shelf… |
| `WEB.handheld_pda` | item | 휴대 단말기 | .10 × .20 × .13 (거치대 포함) | shelf… |
| `WEB.web_cam_ball` | item | 공 모양 웹캠 | .11 × .14 × .12 | shelf… |
| `WEB.cable_bundle_grey` | prop | 회색 케이블 묶음 | .27 × .05 × .25 | shelf, counter, table, floor |
| `WEB.manual_stack` | prop | 설명서 더미 | .27 × .06 × .32 | shelf, counter, table |
| `WEB.disk_crate` | prop | 디스켓 운반 상자 | .32 × .13 × .22 | shelf, counter, floor |

### 움직이는 부품 (WEB)

- **`WEB.terminal_amber.power`**: 앞쪽 오른쪽 옆면의 주황 로커다.
  - 피벗은 로커 중심이고, 회전축은 Y(앞뒤)다.
  - 클립 `WEB.terminal_amber:power` 는 click 이며 라벨은 "전원"이다. 1→20 프레임(0.63 s) 동안 rotY 0 → -0.32 rad(약 18°) → 0 으로 움직인다.
  - 정지 자세는 0 이다.
- **`WEB.modem_acoustic.handset`**: 위치를 담당하는 부품이고, 피벗은 왼쪽 컵 중심이다.
  - 자식 `.handset_tilt` 가 회전을 맡는다. 말린 코드도 수화기와 함께 움직인다.
  - 클립 `WEB.modem_acoustic:handset` 은 toggle 이며 라벨은 "수화기"다. 길이는 16 프레임이다.
  - 닫힘(0 s)은 수화기가 고무컵에 꽂힌 상태다.
  - 열림(끝)에서 수화기는 z +0.06 m 올라가고 rotY -0.3 rad, rotX 0.05 rad 기울어진다.
- **`WEB.portable_computer.lid`**: 키보드 겸 앞덮개다. 경첩은 앞쪽 아래 모서리(y -0.145, z 0.02)에 있다.
  - 클립 `WEB.portable_computer:lid` 는 toggle 이며 라벨은 "키보드 덮개"다. 길이는 20 프레임이다.
  - 닫힘은 rotX 0 이다. 열림은 rotX +π/2 이고, 이때 덮개가 앞으로 내려와 키가 위를 향한다.
  - 열면 앞쪽으로 약 0.28 m 나온다.
- **`WEB.teletype_printer.carriage` / `.platen_knob` / `.paper`**: 클립 `WEB.teletype_printer:feed` 하나가 세 부품을 함께 움직인다.
  - 클립은 click 이며 라벨은 "용지 이송", 길이는 45 프레임(1.5 s)이다.
  - 캐리지는 x -0.11 ↔ +0.09 사이를 2회 왕복한다.
  - 노브는 rotX 0 → 2π 로 한 바퀴 돈다.
  - 용지는 z 0 → +0.008 → +0.016 으로 오른 뒤 0 으로 돌아온다. 끝에 역이송하는 셈이다.
- **정지 부품**: 다음 빈 노드는 움직이지 않고 기울기만 정한다. 클립은 없다.
  - `WEB.modem_acoustic.panel`(경사 조작판)
  - `WEB.phone_rotary.dial`(다이얼 면)
  - `WEB.phone_rotary.handset`
  - `WEB.handheld_pda.body`
  - `WEB.web_cam_ball.head`

## props_ui

| 변형 | 역할 | 라벨 | 크기 W×H×D (m) | 진열 |
|---|---|---|---|---|
| `UI.knife_switch_panel` | hero | 나이프 스위치 판 | .30 × .32 × .19 | shelf, counter, table |
| `UI.meter_panel` | hero | 계기 패널 | .30 × .22 × .20 | shelf, counter, table |
| `UI.rotary_dial_box` | hero | 로터리 선택 스위치 | .25 × .18 × .18 | shelf, counter, table |
| `UI.slider_mixer` | hero | 슬라이더 믹서 | .34 × .10 × .28 | shelf, counter, table |
| `UI.toggle_switch_plate` | item | 토글 스위치 판 | .16 × .09 × .10 | shelf… |
| `UI.push_button_box` | item | 누름 버튼함 | .11 × .27 × .18 (케이블 포함) | shelf… |
| `UI.pressure_gauge` | item | 압력계 | .11 × .15 × .06 | shelf… |
| `UI.indicator_lamp_strip` | item | 표시등 줄 | .32 × .06 × .13 | shelf… |
| `UI.dial_knob_set` | item | 다이얼 노브 세트 | .22 × .08 × .07 | shelf… |
| `UI.joystick_lever` | item | 조작 레버 | .15 × .24 × .17 | shelf… |
| `UI.keypad_metal` | item | 금속 키패드 | .10 × .06 × .13 | shelf… |
| `UI.wire_spool` | prop | 전선 릴 | .11 × .14 × .17 | shelf, counter, table, floor |
| `UI.fuse_box_small` | prop | 소형 퓨즈함 | .14 × .21 × .08 | shelf, counter, table, floor |
| `UI.label_tape_roll` | prop | 라벨 테이프 | .10 × .06 × .11 | shelf, counter, table |

### 움직이는 부품 (UI)

- **`UI.knife_switch_panel.lever`**: 피벗은 아래쪽 경첩 핀(z 0.118)이다.
  - 함께 도는 부품은 구리 칼날 2개, 절연 가로대, 베이클라이트 손잡이다.
  - 클립 `UI.knife_switch_panel:lever` 는 toggle 이며 라벨은 "레버"다. 길이는 18 프레임이다.
  - 닫힘(0 s)은 rotX 0 으로, 칼날이 위쪽 조(jaw)에 물린 상태다.
  - 열림은 rotX +1.42 rad(약 81°)로, 칼날이 앞으로 넘어와 손잡이가 아래를 향한다.
- **`UI.meter_panel.needle_l` / `.needle_r`**: 바늘이다. 회전축은 패널 법선(국소 Y)이다.
  - 클립 `UI.meter_panel:needles` 는 click 이며 라벨은 "바늘"이다. 길이는 44 프레임이다.
  - 바늘은 rotY -0.78(0 눈금)에서 +0.45 / +0.62 까지 오버슈트하며 올라갔다가 다시 -0.78 로 돌아온다.
  - 정지 자세는 0 눈금이다.
- **`UI.meter_panel.toggle1~3`**: 토글 손잡이다. 회전축은 국소 X 다.
  - 클립 `UI.meter_panel:toggles` 는 toggle 이며 라벨은 "스위치"다. 길이는 14 프레임이고, 세 개가 순차로 움직인다.
  - 닫힘(OFF)은 rotX +0.45 로 아래쪽이다. 열림(ON)은 rotX -0.45 로 위쪽이다.
  - `UI.meter_panel.face` 는 경사 15°의 정지 노드다.
- **`UI.rotary_dial_box.knob`**: 피벗은 노브 축(면 법선 = 국소 Y)이다.
  - 클립 `UI.rotary_dial_box:knob` 은 click 이며 라벨은 "손잡이"다. 길이는 55 프레임이다.
  - OFF(rotY -2.356 = -135°)에서 시작해 27° 씩 멈춤을 두며 5 까지 돈 뒤 OFF 로 돌아온다.
- **`UI.slider_mixer.fader1~6`**: 페이더다. 국소 Z(면의 위쪽)를 따라 이동한다.
  - 슬롯은 중심 -0.035, 행정 0.085 m 다. 위치 범위는 -0.075 ~ +0.003 이다.
  - 클립 `UI.slider_mixer:faders` 는 click 이며 라벨은 "페이더"다. 길이는 34 프레임이다.
  - 각 페이더가 ±0.027 m 움직였다가 반쯤 되돌아오고, 끝에서 정지 위치로 돌아온다.
  - `UI.slider_mixer.face` 는 정지 노드다.
- **정지 부품**: 다음 노드는 정지 상태다.
  - 면 기울기 노드: `UI.toggle_switch_plate.face`, `UI.dial_knob_set.face`, `UI.keypad_metal.face`
  - 고정 바늘: `UI.pressure_gauge.needle`(약 3.5 bar)
  - 기울어진 레버: `UI.joystick_lever.lever`(약 10°)

## 남은 차이

- hero 의 삼각형 수는 4k~8k 다. 예산(40k)보다 훨씬 낮다.
  - 형태와 부품은 모델링했다. 다만 키캡 각인, 나사산, 통풍구 안쪽 같은 미세 형상은 생략했거나 텍스처로 처리했다.
- 투명 재질은 세 가지다: 디스켓 상자 뚜껑, 프린터 덮개, 계기 유리. 런타임 정렬은 브라우저에서 확인해야 한다.
- 화면과 램프 렌즈는 발광 재질이다. 안개 속에서 너무 밝으면 런타임에서 `emissiveIntensity` 를 조정한다.
