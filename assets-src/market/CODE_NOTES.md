# CODE 키트 (`props_code`) 제작 노트

빈티지 전자기기·부품 가게(CODE)용 소품 키트다. 계약은 `CONTRACT.md` 를 따른다.

## 실행과 출력

```
"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
    --python assets-src/market/props_code.py [-- noprev | items open detail | only=crt_monitor,keyboard]
```

- `only=...` 는 디버그용이다. 그 변형만 GLB 에 들어가므로 마지막 빌드는 반드시 옵션 없이(또는 `noprev`) 전체로 돌린다.
- 출력:
  - `src/assets/market/props_code.glb` (약 4.8 MB, 변형 19종, 클립 15개)
  - `src/assets/market/props_code.json` (manifest. 변형마다 `label`·`role`·`display`·`clips`·`size`·`parts`·`tris`, 일부는 `pose`)
  - `assets-src/market/blend/props_code.blend`
  - 렌더 `assets-src/market/previews/props_code*.png`
    - `props_code.png`: 전체
    - `props_code__<variant>.png`: closeup
    - `__<variant>_open.png`: 열린 상태
    - `__<variant>_detail.png`: 근접
- 클립은 30 fps 다. 스크립트가 `scene.render.fps = 30` 을 직접 설정한다. factory 기본값은 24 다.
- `market_core.py` 는 수정하지 않았다. 텍스처 프리셋 4개(`aged_beige`·`worn_enamel`·`clean_plastic`·`brushed_alu`)는 실행 중에 `market_core.PRESETS` 에 등록만 한다.

## 공통 규칙

- 각 변형의 루트는 빈 오브젝트 `CODE.<variant>` 이고, 원점은 바닥 중앙이다(bbox 기준 x·y 중앙, z=0). 정면은 Blender −Y 이고, glTF 에서는 +Z 다.
- 정지 메시는 부모 노드·재질별로 합쳐져 있다. 이름은 `<variant>.<part|body>~<재질>` 형식이다. 베벨은 적용된 상태다.
- 움직이는 부품은 빈 노드 `CODE.<variant>.<part>` 이고, 피벗은 경첩·축·버튼 바닥에 있다. 정지 자세 = 클립 0초 값이다.
  - `click` 클립은 원위치로 돌아온다.
  - `toggle` 클립은 0초가 닫힘, 끝이 열림이다. 닫을 때는 역재생한다.
- 상표·로고·모델명은 없다. 텍스처의 문자는 일반 단어와 숫자뿐이다: "READY.", "TESTED OK", "3500", "NO. 0417", "AC 220V", "DEMO_002", "R 10K", 키캡 글자, VU, 0274.
- 크기는 manifest 의 웹 축 [폭, 높이, 깊이] m 다. 케이블처럼 뒤로 늘어진 부분도 bbox 에 포함된다.

## 변형

| 변형 | role | 크기 W×H×D (m) | 삼각형 | 움직이는 부품 / 클립 |
|---|---|---|---|---|
| `crt_monitor` CRT 모니터 | hero | 0.36 × 0.377 × 0.484 (본체 깊이 0.38, 나머지는 뒤 케이블) | 4.2k | `head`(틸트), `power_button` / `:power` click, `:tilt` toggle |
| `desktop_case` 데스크톱 본체 | hero | 0.42 × 0.158 × 0.416 | 4.6k | `tray`, `floppy`, `floppy_button` / `:eject` click, `:tray` toggle |
| `keyboard` 기계식 키보드 | hero | 0.46 × 0.045 × 0.327 (본체 깊이 0.19, 나머지는 코일 코드) | 3.2k | `key_f`, `key_j`, `key_space`, `key_enter` / `:type` click |
| `handheld_console` 휴대용 게임기 | hero | 0.08 × 0.137 × 0.033 (세워 둔 자세) | 2.2k | `dpad`, `button_a`, `button_b` / `:press` click |
| `camcorder` 캠코더 | hero | 0.117 × 0.133 × 0.268 | 8.1k | `lcd`, `tape_door` / `:lcd` toggle, `:tape_door` toggle |
| `microwave` 전자레인지 | hero | 0.452 × 0.265 × 0.429 (본체 깊이 0.36, 나머지는 전원선) | 4.3k | `door`, `dial_timer`, `dial_power` / `:door` toggle, `:dial` click |
| `cassette_deck` 카세트 데크 | hero | 0.431 × 0.106 × 0.335 | 4.7k | `door`, `key_stop`, `key_play` / `:eject` click, `:play` click |
| `circuit_board` 회로 기판 | item | 0.20 × 0.013 × 0.12 (눕힌 자세) | 4.8k | — |
| `ram_stick` 메모리 모듈 | item | 0.133 × 0.003 × 0.03 (눕힌 자세) | 3.0k | — |
| `power_adapter` 멀티 어댑터 | item | 0.059 × 0.062 × 0.052 | 0.8k | `pins` / `:pins` toggle |
| `cable_coil_av` AV 케이블 | item | 0.415 × 0.026 × 0.306 | 2.7k | — |
| `game_cartridge` 게임 카트리지 | item | 0.057 × 0.065 × 0.0095 (세워 둔 자세) | 0.3k | — |
| `audio_cassette` 카세트테이프 | item | 0.10 × 0.013 × 0.063 (눕힌 자세, 라벨이 위) | 1.2k | `hub_l`, `hub_r` / `:spin` click |
| `soldering_iron` 인두와 거치대 | item | 0.234 × 0.223 × 0.228 | 4.3k | — |
| `toggle_box` 스위치 박스 | item | 0.112 × 0.079 × 0.132 (케이블 포함) | 2.0k | `switch` / `:switch` toggle |
| `speaker_small` 소형 스피커 | item | 0.12 × 0.184 × 0.162 | 2.3k | — |
| `cable_tangle` 엉킨 케이블 | prop | 0.356 × 0.037 × 0.259 | 4.0k | — |
| `cartridge_case_stack` 케이스 더미 | prop | 0.127 × 0.084 × 0.097 | 1.3k | — |
| `parts_bin` 부품 통 | prop | 0.30 × 0.125 × 0.202 | 2.4k | — |

모든 변형이 예산 안이다(hero ≤40k, item ≤12k, prop ≤5k). hero 는 예산의 5~20% 만 쓰므로 디테일을 더 넣을 여유가 크다.

## 동작 범위와 정지 자세

축은 Blender 로컬 기준이다. 웹(Y-up)에서는 exporter 가 회전·이동을 변환한다.

### CRT 모니터 (`crt_monitor`)

- **`head`**: 받침 위 틸트 축 (0, 0.02, 0.044) 에서 X 축으로 회전한다.
  - 정지 0°, `:tilt` 끝 −8°(−0.14 rad, 화면이 위로 향함). 0.8 s.
- **`power_button`**: Y 로 +4 mm 눌린다.
  - 프레임 1→4 눌림 → 10 복귀. 0.33 s.
- 화면은 정적 발광 텍스처다. 녹색 형광 "READY. / > _" 에 희미한 잔상이 있다.
  - 전원 클립이 발광을 바꾸지는 않는다. 필요하면 런타임에서 `code crt screen` 재질의 emissiveIntensity 를 조절한다.

### 데스크톱 본체 (`desktop_case`)

- **`:tray` toggle**: `tray` 가 −Y(앞)로 130 mm 나온다. 1.0 s. 디스크가 얹혀 있다.
- **`:eject` click**:
  - `floppy_button` 이 +2.5 mm 눌린다(f1→4→8).
  - `floppy` 디스크가 −30 mm 튀어나왔다가(f10~22 유지) f30 에 복귀한다. 1.0 s.

### 키보드 (`keyboard`)

- 본체가 앞 아래 모서리를 축으로 3.5° 기울어 있다. 뒤쪽 받침 다리가 있다.
- **`:type` click**: 키 4개가 기울어진 축을 따라 −3.5 mm 눌린다. 0.67 s.
  - 순서와 프레임: F (f1→3→6), J (f4→6→9), Space (f7→10→14), Enter (f12→15→20).
- 키캡은 101키 배열이다. 글자는 1024 아틀라스 한 장이다. 글자 키는 번들(roughness 낮음)하고, 기능 키는 회베이지다.

### 휴대용 게임기 (`handheld_console`)

- 세워 둔 자세이고 화면이 정면이다.
- **`:press` click**: 0.6 s.
  - `button_a`: +1.6 mm (f1→4→8)
  - `button_b`: +1.6 mm (f6→9→13)
  - `dpad`: Z 축 +0.12 rad 기울기 (f11→14→18)
- 셸은 반투명(alpha 0.7)이라 내부 기판·배터리·LCD 모듈이 비친다.

### 캠코더 (`camcorder`)

- **`lcd`**: 앞쪽 경첩 (x −0.0425, y −0.066) 에서 Z 축으로 0 → +90° 회전한다. 0.8 s.
  - 열리면 화면이 사용자(뒤)를 향한다.
- **`tape_door`**: 아래 경첩에서 Y 축으로 0 → −0.85 rad 회전한다. 0.8 s.
  - 문 안쪽에 테이프가 붙어 있어 같이 열린다.

### 전자레인지 (`microwave`)

- **`door`**: 왼쪽 경첩 (x −0.224, y −0.161) 에서 Z 축으로 0 → −100° 회전한다. 1.0 s.
  - 열리면 내부, 유리 회전판, 도파관 커버가 보인다.
- **`:dial` click**: `dial_timer` 가 Y 축으로 −80° 돌았다가(f8) 천천히 0 으로 돌아온다(f36). 1.2 s.
- `dial_power` 는 노드만 있고 클립은 없다.

### 카세트 데크 (`cassette_deck`)

- **`:eject` click**: 1.0 s.
  - `key_stop` 이 X +0.12 rad 눌린다(f1→4→9).
  - `door` 가 아래 경첩에서 X +0.38 rad 앞으로 기운다(f12~22 유지, f30 복귀).
- **`:play` click**: `key_play` 가 X +0.12 rad 눌린다(f1→4→12). 0.4 s.
- 덮개 창 안에 "DEMO_002" 라벨 테이프가 보인다. VU 미터 2개는 은은하게 발광한다.

### 멀티 어댑터 (`power_adapter`)

- **`:pins` toggle**: `pins` 가 뒤(+Y)로 17 mm 나온다. 0.5 s.
- 정지 상태에서는 핀이 본체 안에 숨어 있다.

### 카세트테이프 (`audio_cassette`)

- **`:spin` click**: `hub_l`·`hub_r` 이 Z 축으로 0 → −360° 돈다. 1.0 s.
- 끝 자세는 시작과 시각적으로 같다. 테이프 감긴 부분도 허브와 함께 돈다.

### 스위치 박스 (`toggle_box`)

- **`:switch` toggle**: 빨간 로커 `switch` 가 X 축으로 −0.2 rad(꺼짐, 정지 자세) → +0.2 rad(켜짐) 으로 움직인다. 0.27 s.

## 재질·텍스처

- 재질 77개, 텍스처 이미지 94장(합계 약 1.9 MB)이다. 노멀맵은 GLB 크기를 줄이려고 JPEG 로 저장했다.
- 큰 면은 512 를 쓴다: 베이지 2종, 크림 에나멜, PCB.
- 키캡 아틀라스는 1024 다.
- 나머지는 256 이고 `uv` 0.04~0.6 이다.
- 주요 재질:
  - **베이지 계열** (`aged_beige`): 누렇게 바랜 ABS 에 얼룩, 점, 스크래치가 있다. CRT·본체·키보드·어댑터·패널에 쓴다.
  - **`worn_enamel`**: 작은 칩과 녹, 때 자국이 있다. 전자레인지·데크 덮개·인두 받침·스위치 박스에 쓴다.
  - **`clean_plastic`**: 보라 반투명·회색·차콜·파랑에 쓴다.
  - 그 밖: 브러시드 알루미늄, 크롬, 녹슨 철, 금 접점, PCB, 고무, 인조가죽, 월넛.
- 생성 이미지:
  - CRT 화면 (발광)
  - LCD 픽셀 화면
  - VU 미터 (발광)
  - 테이프 카운터
  - 타공 그릴 3종
  - 스티커 아틀라스: TESTED / 가격표 / 바코드 / 정격 라벨
  - 카세트 라벨, 카트리지 라벨 (일반 우주 슈팅 장면)
  - 부품통 라벨
- 스티커는 모서리가 말려 올라가 있고 아래에 접착제 자국이 있다.
- 마스킹테이프 조각은 CRT 에 붙어 있다.

## 레퍼런스(`05-code-density-reference.png`) 대비 남은 차이

- **오목한 곳의 때**: AO 나 버텍스 컬러를 굽지 않았다. 때는 타일 텍스처의 얼룩으로만 표현해서, 홈·틈에 몰린 때는 레퍼런스보다 약하다. 틈은 어두운 판으로 대신했다.
- **때의 양**: 레퍼런스의 강한 얼룩·끈적임·두꺼운 먼지 대비, 표면이 전반적으로 깨끗하다.
  - 큰 얼룩 데칼을 시도했지만 판처럼 보여서 뺐다.
- **반복**: 박스 투영 UV 의 타일 텍스처라 같은 재질 큰 면에서 반복이 보일 수 있다.
- **CRT 화면 발광**: 클립으로 켜고 끄지 않는다. 정적 emissive 다.
- **실루엣**: 캠코더와 데크는 레퍼런스보다 단순하다. 캠코더에는 버튼 인쇄·각인 표기가 없다(상표 배제).
- **휴대용 게임기 자세**: 세워 둔 자세다. 진열대에 눕히려면 런타임에서 X −90° 를 준다.
- **케이블 포함 bbox**: CRT·키보드·전자레인지·스위치 박스의 bbox 에 뒤쪽 케이블이 들어가 깊이가 실제 본체보다 크다.
- **Blender 프리뷰 한정**: 반투명 셸(게임기·카세트·케이스)의 정렬은 Cycles 렌더에서만 확인했다. 브라우저 확인은 아직이다.
