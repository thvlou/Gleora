# Gleora 시장 에셋 계약 (런타임 ↔ Blender 키트)

이 문서는 웹 런타임(`src/market/`)과 Blender 키트 스크립트(`assets-src/market/*.py`) 사이의 약속이다.

- 아트디렉션 원문: `C:/Users/user/Desktop/AIA/ref_prototype/design/gleora-market-handoff/`
  - `IMPLEMENTATION_PROMPT.md`, `ASSET_BRIEF.md`
  - 콘셉트 이미지 `images/01~05`

## 공통

- **실행**: `"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python assets-src/market/<kit>.py`
- **공용 헬퍼**: `market_core.py`. 수정이 필요하면 기존 함수 동작은 바꾸지 말고 새 함수를 추가한다. 키트 스크립트끼리 공유한다.
- **단위와 축**:
  - 단위는 미터, 실물 비례다.
  - Blender 는 Z-up 이고 물건 정면은 -Y 를 본다. glTF 로 내보내면 Y-up, 정면 +Z 가 된다(웹에서 카메라 쪽).
- **변형 루트**:
  - 각 변형(variant)은 빈 오브젝트 루트 `<KIT>.<variant>` 아래에 메시를 둔다.
  - 루트의 원점은 물건 바닥 중앙(바닥 z=0)이다.
- **움직이는 부품**:
  - `<KIT>.<variant>.<part>` 이름의 빈 오브젝트로 두고, 피벗은 경첩·축 위치에 둔다.
  - 애니메이션은 `market_core.anim(obj, channel, keys, "<KIT>.<variant>:<action>")` 로 만든다. 30fps, 1프레임에 시작해 시작 자세로 돌아오는 클립이다.
  - 토글형은 0초 = 닫힘, 클립 끝 = 열림으로 하고 manifest 에 `"trigger": "toggle"` 을 쓴다.
- **재질**:
  - `market_core.pbr(...)` 생성 텍스처(baseColor·roughness·normal)를 쓰고, 작은 부품은 `flat(...)` 을 쓴다.
  - Blender 전용 절차 셰이더만으로 된 재질은 금지다.
  - 색은 사물 고유색으로 한다. 화면 전체를 갈색으로 덮는 필터 처리는 하지 않는다.
- **텍스처 크기와 밀도**:
  - 큰 면은 512~1024, 작은 소품은 256~512.
  - 같은 재질은 이름·seed 를 같게 해 캐시를 재사용한다.
  - 작은 물건은 `uv=.1~.25`(텍스처 반복 크기, m), 노멀 강도 `normal=.3~.8` 로 한다. 큰 면은 `uv=.5~1`.
- **상표 금지**: 실존 제조사명·제품명·로고를 모델과 텍스처 어디에도 넣지 않는다. 문자가 필요하면 무의미한 숫자나 일반 단어(예: "35", "ISO 400", "f/2.8")만 쓴다.
- **레퍼런스 이름**: 사이트 이름은 런타임 UI 가 따로 그린다. 모델에 넣지 않는다.
- **출력** (`market_core.export(kit, roots, manifest_variants)`):
  - `src/assets/market/<kit>.glb`
  - `src/assets/market/<kit>.json` (manifest)
  - `assets-src/market/blend/<kit>.blend`
- **확인**:
  - `market_core.preview(...)` 로 전체 렌더를 남긴다.
  - 검사 대상(hero)은 `closeup(...)` 렌더를 남기고, 렌더를 직접 열어 보며 다듬는다.
  - 렌더는 `assets-src/market/previews/` 에 저장된다.

### manifest 변형 항목 (`manifest_variants[root_name]`)

```json
{
  "label": "레인지파인더 카메라",        // 일반 명사 한국어. 실존 제품명 금지
  "role": "item" | "hero" | "prop",     // item = 레퍼런스 사이트와 연결되는 탐색용 물건, hero = 가까이 집어 볼 수 있는 고디테일 item, prop = 배경 소품(선택 불가)
  "display": ["shelf", "counter", "table", "hang", "floor", "wall"],  // 놓일 수 있는 자리
  "clips": [{"name": "<KIT>.<variant>:<action>", "trigger": "click" | "toggle", "label": "셔터"}]
}
```

`export()` 가 `size`(웹 축 [폭, 높이, 깊이] m), `parts`, `clips`(이름 목록)를 자동으로 채운다. `clips` 를 위처럼 객체 목록으로 직접 주면 그 값을 쓴다.

## 예산 (웹 성능)

| 키트 | GLB 크기 | 삼각형 |
|---|---|---|
| 소품 키트 1개 | ≤ 8 MB | hero ≤ 40k, item ≤ 12k, prop ≤ 5k |
| env_alley | ≤ 10 MB | 배치 전체 ≤ 400k |
| env_shop | ≤ 8 MB | — |
| env_cover | ≤ 6 MB | — |

- 같은 변형은 런타임이 인스턴싱하므로 변형 수가 많은 것이 복사본보다 낫다.
- 곡선(케이블)은 `res` 를 낮게 둔다.

## 공간 치수 (런타임 배치 기준. 키트 모듈은 이 치수에 맞춘다)

- **눈높이**: 1.6 m. 보행 반경 0.3 m.
- **골목**:
  - 중앙 통로 폭 4.0 m, 길이 약 60 m. 양옆에 가게 전면이 이어진다.
  - 가게 전면 모듈 1칸은 폭 5.0 m(통로 방향), 높이 3.0~3.4 m, 깊이 2.4 m 다.
  - 전면은 열려 있고(진열이 보임), 뒷벽 가운데에 폭 1.4 m 문(어두운 실내 + 천막·발)이 있다. 이 문이 가게 내부로 들어가는 입구다.
  - 간판 면은 런타임이 텍스트를 그린다. `ENV.signboard` 의 `ENV.signboard.face` 메시는 UV 0..1 평면이고 정면 +Z 를 본다.
- **가게 내부**:
  - 폭 4.4 m × 깊이 12 m × 높이 3.2 m 의 복도형이고, 중앙 통로는 폭 1.6 m 이상이다.
  - 양쪽 벽에 진열대, 통로 중간에 유리장·작업대가 있다. 안쪽 끝은 밝은 출구(뒷골목 빛)다.
  - 바닥·벽·천장 모듈은 2 m 단위로 타일링한다.
- **진열면 높이**:
  - 벽 선반 단 높이 0.35 / 0.75 / 1.15 / 1.55 / 1.95 m, 선반 깊이 0.42 m
  - 카운터·유리장 윗면 0.95 m, 테이블 0.75 m
  - 런타임이 각 진열면에 item 을 놓는다
- **충돌**: 런타임이 단순 상자로 따로 만든다. 모듈 manifest 에는 바닥 footprint(size) 만 정확하면 된다.
