// 시장 공간 배치 (미터). 골목은 -Z 방향으로 뻗고, x 는 좌우. 눈높이 1.6 m.
// 가게 내부는 별도 장면: 입구 z=0 → 안쪽 끝 z=-depth (가게마다 다르다, roomDepth).

export const EYE = 1.6
export const RADIUS = 0.3 // 보행 반경

export type Box = { x0: number; x1: number; z0: number; z1: number } // 바닥 평면 충돌 상자

// ---------------------------------------------------------------- 골목

export const ALLEY = {
  half: 2.0, // 중앙 통로 반폭
  stallDepth: 2.4, // 가게 전면 모듈 깊이 (통로 밖으로)
  stallWidth: 5.0, // 통로 방향 폭
  door: 1.4, // 뒷벽 문 폭
  start: 2.2, // 걷기 시작 z
  cover: 6.4, // 표지 카메라 z (입구 바깥)
  end: -47, // 막힌 끝 (안개 너머)
}

export type Plot = { feature: string; side: -1 | 1; z: number }

// 콘셉트 02 — 들어서면 왼쪽 PHOTO, 오른쪽 CODE. 이후 좌우로 이어진다.
export const PLOTS: Plot[] = [
  { feature: 'photo', side: -1, z: -6 },
  { feature: 'code', side: 1, z: -6 },
  { feature: 'web', side: -1, z: -14 },
  { feature: 'ui', side: 1, z: -14 },
  { feature: 'graphic', side: -1, z: -22 },
  { feature: 'type', side: 1, z: -22 },
  { feature: 'motion', side: -1, z: -30 },
  { feature: 'color', side: 1, z: -30 },
  { feature: 'icon', side: -1, z: -38 },
]

// 들어갈 수 없는 가게 (셔터·옷가게) — 골목이 이어져 보이게
export const FILLERS: { side: -1 | 1; z: number; kind: 'clothes' | 'closed' | 'junk' }[] = [
  { side: 1, z: -38, kind: 'clothes' },
  { side: -1, z: -46, kind: 'closed' },
  { side: 1, z: -46, kind: 'junk' },
]

export const stallFrontX = (side: -1 | 1) => side * ALLEY.half
export const stallBackX = (side: -1 | 1) => side * (ALLEY.half + ALLEY.stallDepth)

// 문 앞 입장 영역 — 뒷벽 문 앞 0.7 m 안으로 들어서면 가게로
export function doorZone(p: Plot): Box {
  const bx = stallBackX(p.side)
  const inner = bx - p.side * 0.75
  return { x0: Math.min(bx, inner), x1: Math.max(bx, inner), z0: p.z - ALLEY.door / 2, z1: p.z + ALLEY.door / 2 }
}

// 골목 충돌: 가게 옆벽·뒷벽(문 제외)·가게 사이 벽·양 끝
export function alleyColliders(): Box[] {
  const out: Box[] = []
  const t = 0.12
  const plots = [...PLOTS.map((p) => ({ side: p.side, z: p.z, door: true })), ...FILLERS.map((f) => ({ ...f, door: false }))]
  for (const p of plots) {
    const fx = stallFrontX(p.side)
    const bx = stallBackX(p.side)
    const lo = Math.min(fx, bx)
    const hi = Math.max(fx, bx)
    const z0 = p.z - ALLEY.stallWidth / 2
    const z1 = p.z + ALLEY.stallWidth / 2
    // 옆벽
    out.push({ x0: lo, x1: hi, z0: z0 - t, z1: z0 + t }, { x0: lo, x1: hi, z0: z1 - t, z1: z1 + t })
    // 뒷벽 (문 양옆) — 문은 입장 영역이 막지 않게 뒷벽 밖에 둔다
    const bx0 = p.side < 0 ? bx - t : bx - t
    if (p.door) {
      out.push({ x0: bx0, x1: bx0 + 2 * t, z0, z1: p.z - ALLEY.door / 2 }, { x0: bx0, x1: bx0 + 2 * t, z0: p.z + ALLEY.door / 2, z1 })
      // 문 너머로는 못 나가게 (입장 영역이 먼저 걸린다)
      const ox = bx + p.side * 0.3
      out.push({ x0: Math.min(bx, ox), x1: Math.max(bx, ox), z0: p.z - 1, z1: p.z + 1 })
    } else {
      // 셔터 가게: 전면이 막혀 있다
      out.push({ x0: fx - t, x1: fx + t, z0, z1 })
    }
  }
  // 가게 사이 빈칸은 벽으로 (통로 가장자리)
  const zs = plots.map((p) => p.z).sort((a, b) => b - a)
  const sides: (-1 | 1)[] = [-1, 1]
  for (const side of sides) {
    const taken = plots.filter((p) => p.side === side).map((p) => [p.z - ALLEY.stallWidth / 2, p.z + ALLEY.stallWidth / 2])
    let z = ALLEY.start + 6
    const stop = ALLEY.end - 4
    const edge = stallFrontX(side)
    const segs = taken.sort((a, b) => b[1] - a[1])
    for (const [a, b] of segs) {
      if (z > b) out.push({ x0: edge - (side < 0 ? 0.6 : 0), x1: edge + (side > 0 ? 0.6 : 0), z0: b, z1: z })
      z = Math.min(z, a)
    }
    if (z > stop) out.push({ x0: edge - (side < 0 ? 0.6 : 0), x1: edge + (side > 0 ? 0.6 : 0), z0: stop, z1: z })
  }
  void zs
  // 양 끝
  out.push({ x0: -ALLEY.half, x1: ALLEY.half, z0: ALLEY.end - 1, z1: ALLEY.end })
  out.push({ x0: -ALLEY.half - 1, x1: ALLEY.half + 1, z0: ALLEY.cover + 0.6, z1: ALLEY.cover + 1.6 })
  return out
}

// ---------------------------------------------------------------- 가게 내부

export const ROOM = { half: 1.85, depth: 12, height: 3.2, unit: 2 } // 통로가 진열대에 가깝게 (콘셉트 03). depth 는 5칸 가게 기준값

export type Surface = {
  // 물건을 늘어놓는 면 (월드 좌표). 방향 = 물건 정면이 볼 방향 (rad, y축)
  x: number
  y: number // 윗면 높이
  z0: number
  z1: number // z 방향으로 늘어놓는다
  depth: number
  clear: number // 위로 남은 높이
  face: number
  order: number // 채우는 우선순위 (작을수록 먼저)
  kind: 'shelf' | 'top' | 'counter' | 'cabinet' | 'floor' | 'back' // top = 선반 꼭대기 앞줄, back = 선반 안쪽 줄 (배경 소품만)
}

// 가게 안 진열 구성 — 벽마다 2 m 칸(slotZ)에 진열 단위(unit)를 하나씩 놓는다.
// 칸 수는 가게마다 다르다 (2단계: 레퍼런스가 적은 가게는 짧고 많은 가게는 길다, themes.ts 의 plan 길이).
// 단위가 가구(fixture)·물건 놓는 면(surface)·충돌 상자를 함께 정해서, 가게마다 구성을 바꿔도 셋이 어긋나지 않는다.
// 가게별 구성은 themes.ts 의 plan 이 정한다.
export type Fixture = { module: string; x: number; y: number; z: number; rot: number; scale?: number }

export type UnitKind =
  | 'shelf' // 벽 선반 (앞줄 물건 + 안쪽 줄 소품)
  | 'vitrines' // 세로 유리 진열장 2개
  | 'glass_counter' // 낮은 유리 진열장
  | 'counter' // 나무 카운터
  | 'counter_peg' // 카운터 + 위 벽 타공판
  | 'counter_grid' // 카운터 + 위 벽 철망 (케이블 다발)
  | 'drawers' // 부품 서랍장 2개 + 위 벽 타공판
  | 'flat_file' // 도면 서랍장
  | 'type_cabinet' // 활자 케이스 캐비닛
  | 'swatch' // 카운터 + 위 벽 색 견본대
  | 'open' // 비워 둔다

export type RoomPlan = {
  left: UnitKind[] // 칸 순서 (입구 → 안쪽). 길이 = 가게 칸 수
  right: UnitKind[]
  floor: -1 | 0 | 1 // 바닥 진열 줄을 둘 쪽 (그쪽 선반 앞)
  shelf: string // 'shelf' 단위에 쓸 모듈
}

// i 번째 칸의 가운데 z. 입구 0.5 m, 칸 2 m 씩, 맨 안쪽 1.5 m 는 상자 더미·출구 자리
export const slotZ = (i: number) => -1.5 - i * ROOM.unit
export const roomDepth = (slots: number) => slots * ROOM.unit + 2
export const slotCount = (plan: RoomPlan) => Math.max(plan.left.length, plan.right.length)
const SHELF_LEVELS = [0.35, 0.75, 1.15, 1.55, 1.95]
const SHELF_CLEARS = SHELF_LEVELS.map((y, i) => (i < SHELF_LEVELS.length - 1 ? SHELF_LEVELS[i + 1] - y - 0.04 : 0.9))

// 단위에 필요한 모듈 (키트에 없으면 대신 쓸 단위)
export const UNIT_NEEDS: Partial<Record<UnitKind, { module: string; fallback: UnitKind }>> = {
  vitrines: { module: 'FIX.vitrine', fallback: 'glass_counter' },
  flat_file: { module: 'FIX.flat_file', fallback: 'counter' },
  type_cabinet: { module: 'FIX.type_cabinet', fallback: 'drawers' },
  swatch: { module: 'FIX.swatch_wall', fallback: 'counter_peg' },
  counter_grid: { module: 'DECOR.wire_grid', fallback: 'counter_peg' },
}

export function resolvePlan(plan: RoomPlan, has: (module: string) => boolean): RoomPlan {
  const fix = (u: UnitKind): UnitKind => {
    const need = UNIT_NEEDS[u]
    return need && !has(need.module) ? fix(need.fallback) : u
  }
  return { ...plan, left: plan.left.map(fix), right: plan.right.map(fix), shelf: has(plan.shelf) ? plan.shelf : 'ENV.shelf_wall' }
}

type Layout = { depth: number; fixtures: Fixture[]; surfaces: Surface[]; colliders: Box[]; hooks: { x: number; y: number; z: number; rot: number }[] }

export function roomLayout(plan: RoomPlan): Layout {
  const fixtures: Fixture[] = []
  const surfaces: Surface[] = []
  const colliders: Box[] = []
  const hooks: Layout['hooks'] = [] // 철망 케이블 다발 거는 자리
  const h = ROOM.half
  const depth = roomDepth(slotCount(plan))
  for (const s of [-1, 1] as const) {
    const units = s < 0 ? plan.left : plan.right
    const rot = s < 0 ? Math.PI / 2 : -Math.PI / 2 // 정면이 통로를 본다
    const inward = (d: number) => s * (h - d) // 벽에서 d m 안쪽
    const surf = (d: number, z: number, len: number, kind: Surface['kind'], levels: number[], clears: number[], depth: number, base: number) =>
      levels.forEach((y, k) => {
        // 눈높이(1.15·1.55) 칸 먼저, 입구 가까운 칸 먼저 — 물건이 적은 가게도 한곳에 모여 빽빽해 보이게
        const eye = Math.abs(y - 1.3)
        // 선반 맨 윗단 앞줄은 'top' — 천장 쪽으로 쌓는 재고 더미 자리 (레퍼런스도 놓일 수 있다)
        const k2 = kind === 'shelf' && k === levels.length - 1 ? 'top' : kind
        surfaces.push({ x: inward(d), y, z0: z - len / 2 + 0.06, z1: z + len / 2 - 0.06, depth, clear: clears[k], face: rot, kind: k2, order: base + eye * 4 + Math.abs(z) * 0.12 })
      })
    const fx = (module: string, d: number, z: number, y = 0) => fixtures.push({ module, x: inward(d), y, z, rot })
    const block = (d: number, z: number, len = 2) => colliders.push(s < 0 ? { x0: -h - 1, x1: -h + d, z0: z - len / 2, z1: z + len / 2 } : { x0: h - d, x1: h + 1, z0: z - len / 2, z1: z + len / 2 })
    const counterUnit = (z: number) => {
      fx('ENV.counter', 0.4, z)
      surf(0.4, z, 1.9, 'counter', [0.95], [0.9], 0.6, -0.5)
      block(0.78, z)
    }
    units.forEach((u, i) => {
      const z = slotZ(i)
      switch (u) {
        case 'shelf': {
          fx(plan.shelf, 0.225, z)
          surf(0.32, z, 1.9, 'shelf', SHELF_LEVELS, SHELF_CLEARS, 0.24, 0)
          surf(0.12, z, 1.9, 'back', SHELF_LEVELS, SHELF_CLEARS, 0.16, 10)
          if (plan.floor === s) {
            surf(0.55, z, 1.9, 'floor', [0], [0.32], 0.3, 3)
            block(0.75, z)
          } else block(0.47, z)
          break
        }
        case 'vitrines':
          for (const dz of [-0.5, 0.5]) {
            fx('FIX.vitrine', 0.27, z + dz)
            surf(0.27, z + dz, 0.85, 'cabinet', [0.45, 0.85, 1.25, 1.65], [0.36, 0.36, 0.36, 0.26], 0.4, 0)
          }
          block(0.55, z)
          break
        case 'glass_counter':
          fx('ENV.glass_cabinet', 0.35, z)
          surf(0.35, z, 1.5, 'cabinet', [1.0], [0.6], 0.5, -1) // 유리장 위 (가장 잘 보이는 자리)
          surf(0.35, z, 1.45, 'cabinet', [0.42, 0.7], [0.24, 0.26], 0.48, 1)
          block(0.78, z)
          break
        case 'counter':
          counterUnit(z)
          break
        case 'counter_peg':
          counterUnit(z)
          fx('ENV.pegboard', 0.01, z, 1.02)
          break
        case 'counter_grid':
          counterUnit(z)
          fx('DECOR.wire_grid', 0.02, z, 1.0)
          for (let k = 0; k < 5; k++) hooks.push({ x: inward(0.07), y: 2.72, z: z - 0.76 + k * 0.38, rot })
          break
        case 'drawers':
          for (const dz of [-0.48, 0.48]) {
            fx('ENV.drawer_cabinet', 0.29, z + dz)
            surf(0.3, z + dz, 0.8, 'counter', [1.3], [0.7], 0.42, 1.5)
          }
          fx('ENV.pegboard', 0.01, z, 1.55)
          block(0.62, z)
          break
        case 'flat_file':
          fx('FIX.flat_file', 0.43, z)
          surf(0.45, z, 1.8, 'counter', [0.95], [1.0], 0.72, -0.5)
          block(0.88, z)
          break
        case 'type_cabinet':
          fx('FIX.type_cabinet', 0.36, z)
          surf(0.51, z, 1.8, 'counter', [1.05], [0.6], 0.36, -0.5)
          block(0.73, z)
          break
        case 'swatch':
          counterUnit(z)
          fx('FIX.swatch_wall', 0.06, z, 0.98)
          break
        case 'open':
          break
      }
    })
  }
  colliders.push({ x0: -h, x1: h, z0: -depth - 1, z1: -depth + 0.2 }) // 안쪽 끝
  colliders.push({ x0: -h - 1, x1: -h + 0.08, z0: -depth - 1, z1: 1 }, { x0: h - 0.08, x1: h + 1, z0: -depth - 1, z1: 1 }) // 벽 (빈 칸에서도)
  colliders.push({ x0: -h - 1, x1: -h + 0.5, z0: -depth - 1, z1: -depth + 1.55 }, { x0: h - 0.5, x1: h + 1, z0: -depth - 1, z1: -depth + 1.55 }) // 안쪽 상자·재고 더미
  return { depth, fixtures, surfaces: surfaces.sort((a, b) => a.order - b.order), colliders, hooks }
}

// 가게 출구 (입구 쪽으로 걸어 나가면 골목) — z>0.35
export const ROOM_EXIT_Z = 0.35
export const ROOM_START = { x: 0, z: -0.9, yaw: 0 }
