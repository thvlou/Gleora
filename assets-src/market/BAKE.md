# 진열 가구·벽 그늘 굽기 (3단계, 2026-11-12)

## 왜 하나

- 가게 안 빛이 평평하다. 선반 안쪽·카운터 밑·벽과 바닥이 만나는 구석이 앞면만큼 밝다. 콘셉트 이미지의 부드러운 느낌은 대부분 이런 구석 그늘(앰비언트 오클루전)과 바닥에 진 접촉 그림자에서 온다.
- 가게마다 조명 색과 세기가 다르다(테마). 그래서 **빛 자체는 굽지 않고, 빛과 상관없는 그늘(AO)만** Blender 에서 굽는다. 9개 가게가 같은 모듈을 공유하므로 모듈마다 한 번만 구우면 된다.
- 런타임은 같은 모듈을 인스턴싱한다. 따라서 굽기 결과는 **모듈 자기 좌표계 안**에 있어야 한다.

## 결과물 계약 (런타임이 기대하는 것)

1. **대상 키트와 모듈**

   | 키트 | 모듈 | AO 맵 | 바닥 접촉 그림자 |
   |---|---|---|---|
   | `env_shop` | `ENV.shelf_wall`, `ENV.counter`, `ENV.glass_cabinet`, `ENV.drawer_cabinet`, `ENV.box_stack` | 512 | 있음 |
   | `env_shop` | `ENV.pegboard` | 512 | 없음 (벽걸이) |
   | `env_shop` | `ENV.room_wall`, `ENV.room_wall_b` | 1024 | 없음 |
   | `env_shop` | `ENV.room_ceiling` | 1024 | 없음 |
   | `env_fixtures` | `FIX.wood_shelf`, `FIX.vitrine`, `FIX.flat_file`, `FIX.type_cabinet` | 512 | 있음 |
   | `env_fixtures` | `FIX.swatch_wall` | 512 | 없음 (벽걸이) |
   | `env_surfaces` | `SURF.wall_*` 7종 | 1024 | 없음 |

   - 나머지 모듈(바닥 `*.floor*`, 조명, 출구, 의자 등)은 손대지 않는다.
2. **두 번째 UV (`TEXCOORD_1`)**
   - 대상 모듈의 모든 메시에 두 번째 UV 를 만든다. 모듈 하나의 메시 전체를 한 UV 공간에 함께 펼친다(라이트맵 팩, 섬 간격 0.01~0.02).
   - 첫 번째 UV(기존 텍스처용)는 그대로 둔다.
3. **재질**
   - 대상 모듈이 쓰는 재질마다 모듈 전용 사본을 만든다. 이름은 `"<원래 이름> ~ao <모듈 노드>"` (예: `env shop dark steel ~ao ENV.shelf_wall`).
   - 사본은 원래 재질과 모든 값·텍스처가 같고, glTF occlusion 텍스처(AO 맵, `texCoord` 1)만 더해진다.
   - Blender glTF 내보내기는 `glTF Material Output` 노드 그룹의 Occlusion 입력을 occlusion 으로 내보낸다.
   - 런타임은 이름에서 ` ~ao …` 를 떼고 테마의 재질 바꾸기 규칙을 찾는다.
4. **바닥 접촉 그림자** (위 표에서 '있음')
   - 모듈 루트의 자식 메시 `<모듈>.ground` 로 만든다. 바닥 위 z = 0.002 의 평면이다.
   - 범위: 모듈 바닥 윤곽에서 앞쪽(통로, Blender -Y) 0.2 m, 양옆 0.03 m 더 나가고, 뒤(벽 쪽)는 0 이다.
   - 재질 `bake ground shadow ~ao <모듈>`: 검정, 알파 블렌드, 알파 = 그늘 진하기(최대 0.85 정도). 256~512 px RGBA.
   - 이 평면은 manifest `size` 에 넣지 않는다. 아래 6번처럼 원래 size 를 그대로 쓴다.
5. **AO 굽기 조건**
   - Cycles AO 굽기를 쓴다. 거리 0.35~0.5 m, 노이즈가 눈에 띄지 않을 만큼 샘플을 주고, 섬 가장자리 margin 을 둔다.
   - 굽는 동안만 임시 **주변 기하**를 둔다. 내보내지 않는다:
     - 바닥 서는 가구: 바닥 평면과 뒤 벽 평면. 벽은 모듈 뒷면에서 아래 표의 거리만큼 뒤에 둔다. 런타임에서 모듈 가운데가 벽에서 d m 떨어져 있으므로, 벽 = 모듈 중심 + (d) 뒤.

       | 모듈 | d (모듈 중심 ↔ 벽) |
       |---|---|
       | `ENV.shelf_wall`, `FIX.wood_shelf` | 0.225 |
       | `ENV.counter` | 0.40 |
       | `ENV.glass_cabinet` | 0.35 |
       | `ENV.drawer_cabinet` | 0.29 |
       | `FIX.vitrine` | 0.27 |
       | `FIX.flat_file` | 0.43 |
       | `FIX.type_cabinet` | 0.36 |
       | `ENV.box_stack` | 벽 없음 (안쪽 끝 구석에 비스듬히 놓인다) |

     - 벽걸이(`ENV.pegboard`, `FIX.swatch_wall`): 뒤 벽 평면만 둔다. 각각 벽에서 0.01 / 0.06 m 에 걸린다.
     - 벽 타일(2 m 폭, 높이 3.2 m, 런타임에서 2 m 마다 이어 붙는다): 바닥 평면(y 0), 천장 평면(높이 3.2), **양옆에 같은 타일을 하나씩** 둔다. 타일 이음매에 그늘 줄이 생기면 안 된다.
     - 천장(`ENV.room_ceiling`, 2 m × 2 m, 이어 붙음): 앞뒤·양옆에 같은 타일을 두고 굽는다. 보 사이·채광창 둘레만 그늘지게 한다.
   - 결과 확인: 같은 모듈을 나란히 놓았을 때 이음매 그늘이 없어야 한다. 선반 안쪽(뒤판 쪽·판 아래)이 앞보다 어두워야 한다.
6. **내보내기**
   - 원본 `.blend`(`assets-src/market/blend/<kit>.blend`)를 열어 작업한다. 결과는 `blend/<kit>_ao.blend` 로 저장한다. 원본 .blend 는 덮어쓰지 않는다.
   - `src/assets/market/<kit>.glb` 와 `.json` 은 덮어쓴다. 백업은 사용자 쪽에 있다.
   - manifest(.json)는 `bytes` 와 대상 모듈의 `"ao": true` 말고는 **원래 내용과 같아야 한다**(노드 이름, size, parts, clips, 그 밖의 필드).
   - 모듈 노드 이름·위치·원래 메시·원래 재질 값은 바꾸지 않는다.
   - 키트당 늘어나는 크기는 env_shop + 1.5 MB, env_fixtures + 1 MB, env_surfaces + 1.5 MB 이하. AO 맵은 회색 JPEG 로 저장한다.

## 런타임 쪽 (3단계 코드)

- `kits.ts` `bakeObject` 가 두 번째 UV(`uv1`)를 지우지 않게 한다. 그래야 AO 맵이 산다.
- 테마 재질 바꾸기는 이름에서 ` ~ao …` 를 뗀 뒤 찾는다.
- `bake ground shadow` 재질은 깊이 쓰기를 끄고 바닥 위에 살짝 띄워 그린다.
- 가게 안 환경광: 들어갈 때 방 가운데에서 큐브 카메라로 한 번 찍어 환경 맵(PMREM)을 만든다. 벽 색이 물건에 번지는 부드러운 빛을 준다. AO 맵은 이 환경광을 가린다.
