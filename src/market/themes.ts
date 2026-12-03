import type { RoomPlan } from './layout.ts'

// 가게별 분위기 (1단계, 2026-11-12) — 근거와 의도는 assets-src/market/THEMES.md.
// 진열 구성(plan), 벽·바닥 모듈, 재질 바꾸기, 조명, 안개, 화면 색감, 장식을 가게마다 정한다.
// 2단계: plan 의 칸 수가 가게 길이다 — 레퍼런스 수에 맞춰 3~7칸 (8~16 m). 조명·장식 위치는 fitTheme 이 길이에 맞춘다.
//   COLOR 19 · ICON 21 · CODE 25 → 3칸, MOTION 33 → 4칸, WEB 43 · PHOTO 46 · UI 47 → 5칸, GRAPHIC 71 → 6칸, TYPE 112 → 7칸
// 키트에 없는 모듈은 shop.ts 가 기존 env_shop 모듈로 대신한다 (layout.resolvePlan).

export type MatRule = {
  color?: number // 기본색 (텍스처에 곱해진다)
  map?: null // 텍스처를 지운다 (도장면처럼 고르게)
  rough?: number
  metal?: number
  emissive?: number
  emissiveIntensity?: number
  opacity?: number
}

export type LampKind = 'pendant' | 'tube' | 'bulb'
export type DecorKind = 'photo_lines' | 'print_lines' | 'safelight' | 'cables' | 'shafts' | 'screen' | 'signs' | 'neon' | 'paint_cans'

export type Theme = {
  key: string
  mood: string // 한 줄 설명 (기록용)
  plan: RoomPlan
  wall: [string, string] // 왼쪽, 오른쪽 벽 모듈
  floor: string
  restyle: Record<string, MatRule> // 키트 재질 이름 → 바꿀 값 (env_* 모듈에만)
  hemi: [number, number, number] // 하늘색, 바닥색, 세기
  sun: { color: number; intensity: number } | null // 천창으로 드는 빛 (그림자)
  lamps: { kind: LampKind; color: number; intensity: number; distance: number; z: number[] } // z 는 5칸(12 m) 가게 기준, 간격을 지켜 길이에 맞춘다
  exit: { color: number; intensity: number; glow: number } // 안쪽 끝 출구 빛
  accents: { color: number; intensity: number; distance: number; at: [number, number, number] }[] // z ≤ -9 는 안쪽 끝 기준, 나머지는 길이에 비례
  fog: { color: number; density: number }
  exposure: number
  grade: { tint: [number, number, number]; lift: [number, number, number] } // 후처리 색감 (곱하기, 더하기)
  decor: DecorKind[]
  stock: number[] // 안쪽 줄 재고 상자 색
  bounce?: number // 3단계: 방에서 찍은 환경광 세기 (기본 0.9)
  fill?: number // 3단계: 반구광(채움광)에 곱하는 값 — 환경광이 바운스를 맡으므로 줄인다 (기본 0.5)
}

const PAINT_WHITE: MatRule = { color: 0xe8e4d8, map: null, rough: 0.55, metal: 0.2 }
const KRAFT = [0x9a7b55, 0xb59a72, 0x8a6d4c, 0xc9b892, 0x7d6a55, 0xa3836a, 0xd8cdb4, 0x6f7b74]

export const THEMES: Record<string, Theme> = {
  photo: {
    key: 'photo',
    mood: '사진관 겸 중고 카메라점 — 짙은 나무와 유리장, 백열등, 금빛 안개, 안쪽 붉은 암실등',
    plan: { left: ['shelf', 'shelf', 'shelf', 'shelf', 'shelf'], right: ['vitrines', 'vitrines', 'glass_counter', 'counter', 'vitrines'], floor: -1, shelf: 'FIX.wood_shelf' },
    wall: ['SURF.wall_green_planks', 'SURF.wall_green_planks'],
    floor: 'SURF.floor_boards',
    restyle: { 'env skylight glass': { color: 0x2a2018, emissive: 0x000000, opacity: 1 } },
    hemi: [0xffd9a8, 0x2a1c12, 0.45],
    sun: { color: 0xffcf98, intensity: 1.1 },
    lamps: { kind: 'pendant', color: 0xffa250, intensity: 12, distance: 6, z: [-2.4, -5.4, -8.4] },
    exit: { color: 0xffb46a, intensity: 4, glow: 0xffd9a8 },
    accents: [{ color: 0xff2a10, intensity: 7, distance: 5, at: [0, 2.3, -10.7] }],
    fog: { color: 0xc49b62, density: 0.05 },
    exposure: 1.08, // 3단계: 2단계 밝기에 맞춤
    grade: { tint: [1.03, 0.97, 0.86], lift: [0.05, 0.035, 0.015] },
    decor: ['photo_lines', 'safelight'],
    stock: [0x5a3a26, 0x7a4a2c, 0x3b2a1e, 0xd9b45a, 0x8a6d4c, 0x2f2a26, 0xb59a72],
    bounce: 2.0, // 3단계: 2단계 밝기의 97% 가 되도록 맞춤 (어두운 가게는 2.0 상한, 대비를 지키려고)
  },
  code: {
    key: 'code',
    mood: '세운상가식 전자상가 — 철제 선반·유리 카운터·철망, 천창 낮빛과 먼지 빛줄기, 형광등',
    plan: { left: ['shelf', 'shelf', 'shelf'], right: ['glass_counter', 'counter_grid', 'counter_grid'], floor: -1, shelf: 'ENV.shelf_wall' }, // 25개 → 3칸 (모니터·전자레인지처럼 깊은 물건은 카운터에만 놓여 오른쪽은 카운터로)
    wall: ['ENV.room_wall', 'ENV.room_wall_b'],
    floor: 'ENV.room_floor',
    restyle: {},
    hemi: [0xeef2f2, 0x3e3a34, 0.65],
    sun: { color: 0xfff6ea, intensity: 3.4 },
    lamps: { kind: 'tube', color: 0xe6f2ff, intensity: 6, distance: 6, z: [-2.5, -6, -9.5] },
    exit: { color: 0xfff6e8, intensity: 9, glow: 0xfff6e2 },
    accents: [],
    fog: { color: 0xd8d4c8, density: 0.032 },
    exposure: 1.05,
    grade: { tint: [0.96, 0.97, 0.96], lift: [0.04, 0.04, 0.04] },
    decor: ['cables', 'shafts'],
    stock: [0x3a3d40, 0x6f7b74, 0xb59a72, 0x2f3236, 0x8a8f94, 0xc9b892, 0x4a5a6a],
    bounce: 1.2, // 3단계: 2단계 밝기의 97% 가 되도록 맞춤 (어두운 가게는 2.0 상한, 대비를 지키려고)
  },
  web: {
    key: 'web',
    mood: '90년대 컴퓨터 가게 — 흰 도장 선반, 연민트 벽과 타일, 체크무늬 리놀륨, 형광등 줄',
    plan: { left: ['shelf', 'shelf', 'shelf', 'shelf', 'shelf'], right: ['shelf', 'counter', 'counter_peg', 'glass_counter', 'shelf'], floor: 0, shelf: 'ENV.shelf_wall' },
    wall: ['SURF.wall_mint_tile', 'SURF.wall_mint_tile'],
    floor: 'SURF.floor_lino',
    restyle: { 'env shop dark steel': PAINT_WHITE, 'env shop rust iron': PAINT_WHITE, 'env shop board': { color: 0xd8d2c4 }, 'env skylight glass': { color: 0xdfe8e4 } },
    hemi: [0xf4fbf6, 0x7a8478, 1.05],
    sun: null,
    lamps: { kind: 'tube', color: 0xeef8ff, intensity: 7, distance: 6, z: [-1.5, -4.5, -7.5, -10] },
    exit: { color: 0xf2fff8, intensity: 6, glow: 0xf0fff8 },
    accents: [],
    fog: { color: 0xdfe8e0, density: 0.016 },
    exposure: 1.1,
    grade: { tint: [0.95, 1.0, 0.97], lift: [0.035, 0.045, 0.04] },
    decor: [],
    stock: [0xe6e1d4, 0xcfd6d0, 0xb7c4bd, 0xd8cdb4, 0x9aa8a0, 0xf0ece2, 0x7d8a84],
    bounce: 0.75, // 3단계: 2단계 밝기의 97% 가 되도록 맞춤 (어두운 가게는 2.0 상한, 대비를 지키려고)
  },
  ui: {
    key: 'ui',
    mood: '을지로 계기·스위치 부품상 — 부품 서랍장과 타공판, 회녹색 철판벽, 나전구 아래 앰버 빛',
    plan: { left: ['shelf', 'drawers', 'shelf', 'drawers', 'shelf'], right: ['drawers', 'counter_peg', 'drawers', 'counter_peg', 'drawers'], floor: 0, shelf: 'ENV.shelf_wall' },
    wall: ['SURF.wall_grey_metal', 'SURF.wall_grey_metal'],
    floor: 'SURF.floor_dark',
    restyle: { 'env shop dark steel': { color: 0x5f6b60, map: null, rough: 0.6, metal: 0.45 }, 'env shop rust iron': { color: 0x5f6b60, map: null, rough: 0.6, metal: 0.45 }, 'env skylight glass': { color: 0x1c1a16, emissive: 0x000000, opacity: 1 } },
    hemi: [0xffd9a0, 0x231a12, 0.32],
    sun: null,
    lamps: { kind: 'bulb', color: 0xffaa55, intensity: 9, distance: 5, z: [-2, -4.6, -7.2, -9.8] },
    exit: { color: 0xffcf90, intensity: 3, glow: 0xffd9a0 },
    accents: [],
    fog: { color: 0x7a5c3a, density: 0.05 },
    exposure: 1.0,
    grade: { tint: [1.04, 0.97, 0.85], lift: [0.04, 0.028, 0.012] },
    decor: [],
    stock: [0x4a5048, 0x6f6a5a, 0x8a6d4c, 0x3a3a36, 0x5f6b60, 0xb59a72],
    bounce: 1.9, // 3단계: 2단계 밝기의 97% 가 되도록 맞춤 (어두운 가게는 2.0 상한, 대비를 지키려고)
  },
  graphic: {
    key: 'graphic',
    mood: '을지로 인쇄소·화방 — 도면 서랍장, 흰 회칠 벽돌, 북창 같은 흰 낮빛, 줄에 널린 인쇄물',
    plan: { left: ['shelf', 'shelf', 'flat_file', 'shelf', 'shelf', 'shelf'], right: ['flat_file', 'flat_file', 'counter', 'flat_file', 'shelf', 'flat_file'], floor: -1, shelf: 'ENV.shelf_wall' }, // 71개 → 6칸
    wall: ['SURF.wall_white_brick', 'SURF.wall_white_brick'],
    floor: 'SURF.floor_paint',
    restyle: { 'env shop dark steel': PAINT_WHITE, 'env shop rust iron': PAINT_WHITE, 'env shop board': { color: 0xe6e0d2 } },
    hemi: [0xf7f6f2, 0x9c968a, 0.95],
    sun: { color: 0xf2f5ff, intensity: 2.4 },
    lamps: { kind: 'tube', color: 0xfffaf0, intensity: 5, distance: 6, z: [-3, -7.5] },
    exit: { color: 0xffffff, intensity: 8, glow: 0xffffff },
    accents: [],
    fog: { color: 0xeeeae2, density: 0.012 },
    exposure: 1.1,
    grade: { tint: [0.99, 0.99, 0.97], lift: [0.045, 0.045, 0.045] },
    decor: ['print_lines'],
    stock: [0xf2efe6, 0xe8e2d4, 0xdcd4c2, 0xb59a72, 0xf6f4ee, 0xc9b892],
    bounce: 1.0, // 3단계: 2단계 밝기의 97% 가 되도록 맞춤 (어두운 가게는 2.0 상한, 대비를 지키려고)
  },
  type: {
    key: 'type',
    mood: '활판 공방 — 활자 케이스 캐비닛과 짙은 나무, 어두운 방에 나전구 아래만 밝은 웅덩이',
    plan: { left: ['shelf', 'shelf', 'type_cabinet', 'shelf', 'shelf', 'type_cabinet', 'shelf'], right: ['type_cabinet', 'shelf', 'counter', 'type_cabinet', 'shelf', 'shelf', 'type_cabinet'], floor: -1, shelf: 'FIX.wood_shelf' }, // 112개 → 7칸 (선반 8 + 바닥 줄)
    wall: ['SURF.wall_dark_wood', 'SURF.wall_dark_wood'],
    floor: 'SURF.floor_boards',
    restyle: { 'env skylight glass': { color: 0x16110c, emissive: 0x000000, opacity: 1 }, 'env counter top': { color: 0x6a4a30 } },
    hemi: [0xffcf98, 0x140e08, 0.28],
    sun: null,
    lamps: { kind: 'bulb', color: 0xffa040, intensity: 10, distance: 4.6, z: [-2.2, -4.6, -7, -9.4] },
    exit: { color: 0xffb870, intensity: 2.5, glow: 0xe0b080 },
    accents: [],
    fog: { color: 0x3a2a1c, density: 0.055 },
    exposure: 1.35, // 3단계: 노출로 밝기를 되돌린다 (환경광을 세게 하면 방이 주황으로 물든다)
    grade: { tint: [1.05, 0.96, 0.84], lift: [0.03, 0.02, 0.01] },
    decor: [],
    stock: [0x3b2a1e, 0x5a3a26, 0x2a201a, 0x7a5a3a, 0xc9b892, 0x1e1a16],
    bounce: 1.2, fill: 1.0, // 3단계: 반구광을 그대로 두고 환경광은 약하게 — 강하면 방 전체가 주황으로 물들어 나전구 빛 웅덩이가 사라진다
  },
  motion: {
    key: 'motion',
    mood: '영사실·필름 가게 — 검은 벨벳 커튼, 안쪽 스크린이 푸르게 깜빡이고 영사 빛줄기가 지나간다',
    plan: { left: ['shelf', 'shelf', 'glass_counter', 'shelf'], right: ['shelf', 'counter', 'shelf', 'counter'], floor: 0, shelf: 'ENV.shelf_wall' }, // 33개 → 4칸
    wall: ['DECOR.curtain', 'DECOR.curtain'],
    floor: 'SURF.floor_dark',
    restyle: { 'env shop dark steel': { color: 0x1c1c1e, map: null, rough: 0.5, metal: 0.6 }, 'env shop rust iron': { color: 0x1c1c1e, map: null, rough: 0.5, metal: 0.6 }, 'env skylight glass': { color: 0x0c0c10, emissive: 0x000000, opacity: 1 }, 'env shop board': { color: 0x4a4440 } },
    hemi: [0x8a9ac8, 0x0a0a12, 0.22],
    sun: null,
    lamps: { kind: 'bulb', color: 0xffb070, intensity: 6, distance: 4, z: [-2.2, -6.2] },
    exit: { color: 0x7aa8ff, intensity: 0, glow: 0x05060a },
    accents: [{ color: 0x86b0ff, intensity: 9, distance: 7, at: [0, 1.7, -10.4] }],
    fog: { color: 0x141a28, density: 0.055 },
    exposure: 1.3, // 3단계: 2단계 밝기에 맞춤
    grade: { tint: [0.92, 0.96, 1.06], lift: [0.015, 0.02, 0.035] },
    decor: ['screen'],
    stock: [0x2a2c30, 0x3a3d44, 0x55585e, 0x1e2026, 0x6a5a48, 0x8a8f94],
    bounce: 2.2, fill: 1.0, // 3단계: 푸른 반구광은 그대로, 환경광은 세게 — 줄이면 가까운 선반 물건이 안 읽힌다
  },
  color: {
    key: 'color',
    mood: '페인트·안료 가게 — 흰 회벽과 흰 선반, 색 견본 벽, 페인트 튄 바닥, 맑은 백색광',
    plan: { left: ['shelf', 'swatch', 'shelf'], right: ['swatch', 'shelf', 'counter'], floor: 0, shelf: 'ENV.shelf_wall' }, // 19개 → 3칸
    wall: ['SURF.wall_white_plaster', 'SURF.wall_white_plaster'],
    floor: 'SURF.floor_paint',
    restyle: { 'env shop dark steel': PAINT_WHITE, 'env shop rust iron': PAINT_WHITE, 'env shop board': { color: 0xeee8dc }, 'env counter top': { color: 0xe0d8c8 } },
    hemi: [0xffffff, 0xb8b2a8, 0.9],
    sun: { color: 0xfffdf8, intensity: 1.7 },
    lamps: { kind: 'tube', color: 0xffffff, intensity: 5, distance: 6, z: [-2, -5.5, -9] },
    exit: { color: 0xffffff, intensity: 8, glow: 0xffffff },
    accents: [],
    fog: { color: 0xf2f0ec, density: 0.01 },
    exposure: 1.0,
    grade: { tint: [0.98, 0.98, 0.98], lift: [0.04, 0.04, 0.04] },
    decor: ['paint_cans'],
    stock: [0xd8442e, 0x2f6fb2, 0xe8c23a, 0x3a9a5a, 0xe9e6dc, 0x7a3a8a, 0xf08a2a, 0x1f2a44],
    bounce: 0.85, // 3단계: 2단계 밝기의 97% 가 되도록 맞춤 (어두운 가게는 2.0 상한, 대비를 지키려고)
  },
  icon: {
    key: 'icon',
    mood: '간판·표지 공방 — 골함석 벽에 에나멜 표지판, 작업등과 붉은 네온',
    plan: { left: ['shelf', 'shelf', 'counter'], right: ['counter_peg', 'counter', 'shelf'], floor: 0, shelf: 'ENV.shelf_wall' }, // 21개 → 3칸 (네온이 걸리는 가운데 오른쪽 칸은 카운터라 벽이 비어 보인다)
    wall: ['SURF.wall_tin', 'SURF.wall_tin'],
    floor: 'SURF.floor_dark',
    restyle: { 'env shop dark steel': { color: 0x9a9c96, rough: 0.5, metal: 0.55 }, 'env shop rust iron': { color: 0x8a8d88, rough: 0.5, metal: 0.6 } },
    hemi: [0xffe0c0, 0x2a1810, 0.45],
    sun: { color: 0xffe8cc, intensity: 1.4 },
    lamps: { kind: 'pendant', color: 0xffb070, intensity: 8, distance: 5.5, z: [-3, -8] },
    exit: { color: 0xffe0c0, intensity: 4, glow: 0xffe8d0 },
    accents: [{ color: 0xff2030, intensity: 8, distance: 6, at: [1.2, 2.5, -5.5] }],
    fog: { color: 0xa8705e, density: 0.035 },
    exposure: 1.0,
    grade: { tint: [1.05, 0.96, 0.94], lift: [0.05, 0.03, 0.03] },
    decor: ['signs', 'neon'],
    stock: [0xb2382e, 0xe9e6dc, 0x2f4f8a, 0xe8c23a, 0x6f7b74, 0x3a3a36],
    bounce: 1.7, // 3단계: 2단계 밝기의 97% 가 되도록 맞춤 (어두운 가게는 2.0 상한, 대비를 지키려고)
  },
}

export const DEFAULT_THEME = THEMES.code
export const themeFor = (feature: string) => THEMES[feature] ?? { ...DEFAULT_THEME, key: feature }

// 가게 길이(depth)에 맞춘 테마 — 천장 조명은 같은 간격으로 늘리거나 줄이고, 강조 조명은 안쪽 끝 기준으로 옮긴다.
// 기준은 5칸 12 m 가게 (1단계 값). 12 m 가게는 1단계 값을 그대로 쓴다.
const BASE_DEPTH = 12
export function fitTheme(t: Theme, depth: number): Theme {
  if (depth === BASE_DEPTH) return t
  const z = t.lamps.z
  const step = z.length > 1 ? (z[z.length - 1] - z[0]) / (z.length - 1) : 0
  let lampZ = z.filter((v) => v > -depth + 1.6)
  if (step < 0) {
    lampZ = []
    for (let v = z[0]; v > -depth + 1.6; v += step) lampZ.push(+v.toFixed(2))
  }
  // 짧은 가게에서 간격이 넓어 조명이 하나만 남으면 둘로 나눈다
  if (z.length > 1 && lampZ.length < 2) lampZ = [-depth * 0.3, -depth * 0.7].map((v) => +v.toFixed(2))
  const shift = (at: [number, number, number]): [number, number, number] => [at[0], at[1], +(at[2] <= -9 ? at[2] - (depth - BASE_DEPTH) : (at[2] * depth) / BASE_DEPTH).toFixed(2)]
  return { ...t, lamps: { ...t.lamps, z: lampZ }, accents: t.accents.map((a) => ({ ...a, at: shift(a.at) })) }
}
export { KRAFT }
