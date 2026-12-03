import * as THREE from 'three'

import { FEATURES } from '../features.ts'
import { REFERENCES, type Reference } from '../references.ts'
import marketMap from '../data/market-map.json'
import { instanced, place, plainMat, seeded } from './build.ts'
import { buildDecor, ceilingLamps } from './decor.ts'
import { anisotropy, bakedVariant, bakeObject, clipSpecs, cloneVariant, hasKit, loadKit, loadRep, variantTris, type Kit, type Variant } from './kits.ts'
import { resolvePlan, ROOM, roomLayout, slotCount, type Box, type Surface } from './layout.ts'
import { fitTheme, themeFor, type MatRule, type Theme } from './themes.ts'

// 가게 내부 — 방(바닥·벽·천장), 진열대, 레퍼런스 물건(각 물건 = 레퍼런스 하나), 배경 재고, 조명.
// 방 길이는 가게마다 다르다 (themes.ts plan 의 칸 수 → layout.roomDepth).
// 물건은 변형마다 인스턴싱하고, 고른 물건만 따로 복제해 강조·검사한다.

type MapEntry = { shop: string; variant: string; order: number }
const MAP = (marketMap as { items: Record<string, MapEntry> }).items

export type Item = {
  ref: Reference
  feature: string
  variant: string
  matrix: THREE.Matrix4
  center: THREE.Vector3 // 라벨 기준점 (윗면 중앙)
  size: THREE.Vector3
  group: THREE.Group // 그 변형의 인스턴스 묶음
  index: number // 인스턴스 번호
  kit: Kit | null
  spec?: Variant
}

export type Shop = {
  feature: string
  scene: THREE.Group
  colliders: Box[]
  items: Item[]
  pickables: THREE.Object3D[]
  itemAt: (obj: THREE.Object3D, instanceId: number) => Item | null
  setHidden: (item: Item, hidden: boolean) => void
  makeClone: (item: Item) => THREE.Object3D
  makeOutline: (item: Item) => THREE.Object3D
  theme: Theme
  depth: number // 방 길이 (m)
  stockCount: number // 배경 재고 모듈 수 (기록·측정용)
  update: (t: number) => void
  dispose: () => void
}

// 선택 강조 — 화면에서 늘 같은 굵기로 보이는 빨간 외곽선 (뒷면을 법선 방향으로 부풀린다)
const OUTLINE = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  uniforms: { color: { value: new THREE.Color(0xff181c) }, width: { value: 0.0045 } },
  vertexShader: /* glsl */ `
    uniform float width;
    void main() {
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      vec3 n = normalize(normalMatrix * normal);
      mv.xyz += n * width * -mv.z;
      gl_Position = projectionMatrix * mv;
    }`,
  fragmentShader: /* glsl */ `
    uniform vec3 color;
    void main() { gl_FragColor = vec4(color, 1.0); }`,
})

// 가게 공용 env 키트 — 진열 가구·장식·벽바닥 (없으면 env_shop 으로 대신한다)
export const ENV_KITS = ['env_shop', 'env_fixtures', 'env_decor', 'env_surfaces']
// 가게마다 따로 받는 키트 — 레퍼런스 물건(props, 3단계에 더한 props_b)과 배경 재고(stock, 2단계)
// props_c·stock_b = 사용자 이미지 레퍼런스로 만든 키트 (2026-11-14, assets-src/market/IMAGE_ASSETS.md)
export const shopKits = (feature: string) => [`props_${feature}`, `props_${feature}_b`, `props_${feature}_c`, `stock_${feature}`, `stock_${feature}_b`]
const PREFIX: Record<string, string> = { ENV: 'env_shop', FIX: 'env_fixtures', DECOR: 'env_decor', SURF: 'env_surfaces' }

export async function buildShop(feature: string, onProgress: (f: number) => void, opts: { reduced?: boolean } = {}): Promise<Shop> {
  const base = themeFor(feature)
  const envNames = ENV_KITS.filter(hasKit)
  const own = shopKits(feature)
  const prog = new Array(envNames.length + own.length).fill(0)
  const report = () => onProgress(prog.reduce((a, b) => a + b, 0) / prog.length)
  const [kit, kitB, kitC, stock, stockB, ...envList] = await Promise.all([
    ...own.map((n, i) => loadKit(n, (f) => ((prog[i] = f), report()))),
    ...envNames.map((n, i) => loadKit(n, (f) => ((prog[i + own.length] = f), report()))),
  ])
  // 물건 변형이 들어 있는 키트 (기본 → 3단계 보조 → 이미지 레퍼런스 키트)
  const itemKits = [kit, kitB, kitC].filter((k): k is Kit => !!k)
  const kitOf = (node: string): Kit | null => itemKits.find((k) => k.variants.has(node)) ?? null
  const envs = new Map<string, Kit>()
  envNames.forEach((n, i) => {
    const k = envList[i]
    if (k) envs.set(n, k)
  })
  const scene = new THREE.Group()
  scene.name = `shop:${feature}`
  const disposables: THREE.Object3D[] = []
  const textures: THREE.Texture[] = []
  const ownMats: THREE.Material[] = []
  const frameFns: ((t: number) => void)[] = []

  // ---------------- 테마 재질 — 키트 재질을 복제해 색·거칠기를 바꾼다 (원본 키트 재질은 다른 가게도 쓴다)
  const restyled = new Map<THREE.Material, THREE.Material>()
  const styleMat = (m: THREE.Material) => {
    const rule: MatRule | undefined = base.restyle[baseName(m.name)]
    if (!rule) return m
    const hit = restyled.get(m)
    if (hit) return hit
    const n = (m as THREE.MeshStandardMaterial).clone()
    if (rule.color != null) n.color.set(rule.color)
    if (rule.map === null) n.map = null
    if (rule.rough != null) n.roughness = rule.rough
    if (rule.metal != null) n.metalness = rule.metal
    if (rule.emissive != null) n.emissive.set(rule.emissive)
    if (rule.emissiveIntensity != null) n.emissiveIntensity = rule.emissiveIntensity
    if (rule.opacity != null) {
      n.opacity = rule.opacity
      n.transparent = rule.opacity < 1
    }
    n.needsUpdate = true
    restyled.set(m, n)
    ownMats.push(n)
    return n
  }
  const styledCache = new Map<string, THREE.Object3D | null>()
  const moduleSrc = (node: string): THREE.Object3D | null => {
    const hit = styledCache.get(node)
    if (hit !== undefined) return hit
    const k = envs.get(PREFIX[node.split('.')[0]] ?? '')
    const src = k ? bakedVariant(k, node) : null
    let out: THREE.Group | null = null
    if (src) {
      out = new THREE.Group()
      for (const c of src.children) {
        const m = c as THREE.Mesh
        const mat = m.material as THREE.Material
        const ground = mat.name.startsWith(GROUND_MAT)
        if (ground) groundShadow(mat)
        const styled = ground ? mat : styleMat(mat)
        aoOnDirect(styled)
        const mesh = new THREE.Mesh(m.geometry, styled)
        mesh.castShadow = m.castShadow
        mesh.receiveShadow = m.receiveShadow
        if (ground) {
          mesh.userData.noShadow = true
          mesh.renderOrder = -2 // 바닥 바로 다음, 물건보다 먼저
        }
        out.add(mesh)
      }
    }
    styledCache.set(node, out)
    return out
  }
  const has = (node: string) => !!envs.get(PREFIX[node.split('.')[0]] ?? '')?.variants.has(node)
  const plan = resolvePlan(base.plan, has)
  const layout = roomLayout(plan)
  const depth = layout.depth
  const theme = fitTheme(base, depth) // 조명·강조 빛 위치를 방 길이에 맞춘다

  // ---------------- 방
  const tile = (node: string, mats: THREE.Matrix4[], fallback: () => THREE.Object3D) => {
    const src = moduleSrc(node)
    if (src) scene.add(instanced(src, mats))
    else
      mats.forEach((m) => {
        const o = fallback()
        o.applyMatrix4(m)
        scene.add(o)
        disposables.push(o)
      })
  }
  const floor: THREE.Matrix4[] = []
  const ceil: THREE.Matrix4[] = []
  const wallL: THREE.Matrix4[] = []
  const wallR: THREE.Matrix4[] = []
  for (let z = -1; z > -depth - 1; z -= ROOM.unit) {
    for (const x of [-1, 1]) {
      floor.push(place(x, 0, z))
      ceil.push(place(x, 0, z)) // 천장 모듈 원점은 바닥 높이 (판은 3.3 m)
    }
    wallL.push(place(-ROOM.half, 0, z, Math.PI / 2))
    wallR.push(place(ROOM.half, 0, z, -Math.PI / 2))
  }
  const pick = (node: string, fb: string) => (has(node) ? node : fb)
  tile(pick(theme.floor, 'ENV.room_floor'), floor, () => box(2, 0.02, 2, 0x8f877a, -0.01))
  tile('ENV.room_ceiling', ceil, () => box(2, 0.05, 2, 0x4a3e33, 0))
  tile(pick(theme.wall[0], 'ENV.room_wall'), wallL, () => box(2, ROOM.height, 0.06, 0xb9ab92, ROOM.height / 2))
  tile(pick(theme.wall[1], 'ENV.room_wall_b'), wallR, () => box(2, ROOM.height, 0.06, 0xa49a86, ROOM.height / 2))
  // 안쪽 끝: 출구 (뒷골목 빛)
  const exitSrc = moduleSrc('ENV.exit_frame')
  if (exitSrc) {
    const e = instanced(exitSrc, [place(0, 0, -depth + 0.05)])
    scene.add(e)
  }
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 3.2), new THREE.MeshBasicMaterial({ color: theme.exit.glow, fog: false }))
  glow.position.set(0, 1.6, -depth - 0.4)
  scene.add(glow)
  disposables.push(glow)
  // 입구 쪽 벽 (뒤돌면 골목 빛이 들어오는 문)
  const back = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 3.2), new THREE.MeshBasicMaterial({ color: 0xf3ead6, fog: false }))
  back.position.set(0, 1.6, 0.9)
  back.rotation.y = Math.PI
  scene.add(back)
  disposables.push(back)

  // ---------------- 진열대 (테마 구성)
  const byModule = new Map<string, THREE.Matrix4[]>()
  layout.fixtures.forEach((f) => byModule.set(f.module, [...(byModule.get(f.module) ?? []), place(f.x, f.y, f.z, f.rot, f.scale ?? 1)]))
  byModule.forEach((mats, node) => tile(node, mats, () => fixtureFallback(node)))

  // ---------------- 물건 배치
  const refs = (REFERENCES[feature] ?? [])
    .map((r) => ({ r, m: MAP[r.id] }))
    .filter((x) => x.m)
    .sort((a, b) => a.m.order - b.m.order)
  const variants = new Map<string, { src: THREE.Object3D; spec?: Variant; size: THREE.Vector3 }>()
  const feat = FEATURES.find((f) => f.key === feature)
  let rep: THREE.Object3D | null = null
  if (refs.some(({ m }) => m.variant === '@rep' || !kitOf(m.variant)) && feat) {
    const gltf = await loadRep(feat.model)
    rep = gltf.scene.clone(true)
    const b = new THREE.Box3().setFromObject(rep)
    const s = 0.3 / Math.max(...b.getSize(new THREE.Vector3()).toArray())
    rep.scale.setScalar(s)
    const b2 = new THREE.Box3().setFromObject(rep)
    rep.position.y -= b2.min.y
    const wrap = new THREE.Group()
    wrap.add(rep)
    rep = bakeObject(wrap)
  }
  const variantOf = (node: string) => {
    let v = variants.get(node)
    if (v) return v
    const k = node !== '@rep' ? kitOf(node) : null
    const src = k ? bakedVariant(k, node) : null
    const obj = src ?? rep ?? new THREE.Group()
    const spec = src ? k!.variants.get(node) : undefined
    const size = spec ? new THREE.Vector3(...spec.size) : new THREE.Box3().setFromObject(obj).getSize(new THREE.Vector3())
    v = { src: obj, spec, size }
    variants.set(node, v)
    return v
  }

  const surfaces = layout.surfaces.map((s) => ({ ...s, cursor: s.z1 }))
  const placeOn = (size: THREE.Vector3, rnd: () => number, kinds?: string[]) => {
    for (const s of surfaces) {
      if (kinds && !kinds.includes(s.kind)) continue
      if (size.y > s.clear || size.z > s.depth + 0.12) continue
      const w = size.x + 0.05 + rnd() * 0.04
      if (s.cursor - w < s.z0) continue
      const zc = s.cursor - w / 2
      s.cursor -= w
      return { s, zc }
    }
    return null
  }

  const groups = new Map<string, { mats: THREE.Matrix4[]; items: Item[] }>()
  const items: Item[] = []
  // 접촉 그림자 — 물건·재고 밑에 깔리는 부드러운 그늘 (3단계). 선반에 '얹힌' 느낌을 준다
  const blobs: { x: number; y: number; z: number; w: number; d: number; yaw: number }[] = []
  for (const { r, m } of refs) {
    const node = kitOf(m.variant) ? m.variant : '@rep'
    const v = variantOf(node)
    const rnd = seeded(r.id)
    const disp = v.spec?.display
    const kinds = disp?.length ? surfaceKinds(disp) : undefined
    const spot = placeOn(v.size, rnd, kinds) ?? placeOn(v.size, rnd, FRONT)
    if (!spot) continue
    const { s, zc } = spot
    // 앞줄 물건은 통로 쪽 가장자리에 맞춘다 (손 닿는 자리)
    const toAisle = s.face > 0 ? 1 : -1
    const x = s.x + toAisle * (s.depth / 2 - Math.min(v.size.z, s.depth) / 2 - 0.015)
    const yaw = s.face + (rnd() - 0.5) * 0.35
    const mat = place(x, s.y, zc, yaw)
    const g = groups.get(node) ?? { mats: [], items: [] }
    groups.set(node, g)
    const item: Item = {
      ref: r,
      feature,
      variant: node,
      matrix: mat,
      center: new THREE.Vector3(x, s.y + v.size.y + 0.04, zc),
      size: v.size.clone(),
      group: null as unknown as THREE.Group,
      index: g.mats.length,
      kit: node === '@rep' ? null : kitOf(node),
      spec: v.spec,
    }
    g.mats.push(mat)
    g.items.push(item)
    items.push(item)
    blobs.push({ x, y: s.y, z: zc, w: v.size.x, d: Math.min(v.size.z, s.depth + 0.12), yaw })
  }
  // 자리가 모자라 진열하지 못한 레퍼런스가 있으면 알린다 (목록에는 있지만 가게에서는 못 집는다)
  if (items.length < refs.length) console.warn(`shop ${feature}: ${refs.length - items.length} of ${refs.length} references have no shelf spot`)
  const pickables: THREE.Object3D[] = []
  const lookup = new Map<THREE.Object3D, Item[]>()
  groups.forEach((g, node) => {
    const grp = instanced(variantOf(node).src, g.mats, { shadow: false })
    grp.userData.variant = node
    g.items.forEach((it) => (it.group = grp))
    grp.children.forEach((c) => {
      pickables.push(c)
      lookup.set(c, g.items)
    })
    scene.add(grp)
  })

  // ---------------- 배경 재고 (2단계) — 레퍼런스를 놓고 남은 자리를 그 가게 물건 더미로 빽빽하게 채운다.
  // 재고 키트(stock_<가게>)와 소품 키트의 배경 소품(role prop)을 함께 쓴다. 선택할 수 없고 이름표도 없다.
  // 순서: 앞줄·꼭대기·카운터 남은 자리 → 안쪽 줄 → 안쪽 끝 바닥 → 그래도 남은 안쪽 줄 틈은 민무늬 상자.
  // 앞줄 재고는 벽 쪽에 붙여, 통로 쪽 가장자리에 선 레퍼런스 물건이 한 발 앞에 보이게 한다.
  const rndS = seeded(`stock:${feature}`)
  type Fill = { kit: Kit; node: string; size: THREE.Vector3; tris: number; spots: Set<Surface['kind']>; weight: number; mats: THREE.Matrix4[]; seeds: number[] }
  const pool: Fill[] = []
  const addPool = (k: Kit | null, weight: number) =>
    k?.manifest.variants.forEach((v) => {
      if (v.role !== 'prop') return
      const disp = v.display?.length ? v.display : ['shelf', 'counter']
      if (disp.every((d) => d === 'hang' || d === 'wall')) return // 매다는 소품은 선반에 세우지 않는다
      const spots = new Set<Surface['kind']>()
      disp.forEach((d) => {
        if (d === 'shelf') spots.add('shelf').add('top')
        if (d === 'back') spots.add('back')
        if (d === 'top') spots.add('top')
        if (d === 'counter' || d === 'table') spots.add('counter').add('cabinet')
        if (d === 'floor') spots.add('floor')
      })
      pool.push({ kit: k, node: v.node, size: new THREE.Vector3(...v.size), tris: variantTris(k, v.node), spots, weight, mats: [], seeds: [] })
    })
  // 이미지 레퍼런스 재고 > 2단계 재고 > 물건 키트의 배경 소품 순으로 자주 고른다
  addPool(stockB, 4)
  addPool(stock, 2)
  itemKits.forEach((k) => addPool(k, 1))
  const pickWeighted = (list: Fill[]) => {
    let r = rndS() * list.reduce((a, p) => a + p.weight, 0)
    for (const p of list) if ((r -= p.weight) <= 0) return p
    return list[list.length - 1]
  }
  // 민무늬 재고 상자 (인스턴스, 상자당 12 삼각형) — 안쪽 줄에서 재고 더미 사이사이와 남은 틈을 채운다
  const boxRnd = seeded(`stock-box:${feature}`)
  const boxMats: THREE.Matrix4[] = []
  const boxCols: THREE.Color[] = []
  const pushBox = (surf: (typeof surfaces)[number], w: number) => {
    const h = Math.min(surf.clear - 0.02, 0.07 + boxRnd() * 0.26)
    const d = 0.12 + boxRnd() * 0.04
    if (h < 0.05) return
    const toWall = surf.face > 0 ? -1 : 1
    boxMats.push(
      new THREE.Matrix4().compose(
        new THREE.Vector3(surf.x + toWall * (surf.depth / 2 - d / 2), surf.y + h / 2, surf.cursor - w / 2),
        new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), (boxRnd() - 0.5) * 0.12),
        new THREE.Vector3(d, h, w),
      ),
    )
    boxCols.push(new THREE.Color(theme.stock[Math.floor(boxRnd() * theme.stock.length)]).multiplyScalar(0.85 + boxRnd() * 0.25))
  }
  // 삼각형 예산 — 같은 모듈을 인스턴싱하므로 그리기 호출은 모듈 수만큼만 는다. 그림자는 그리지 않는다.
  let budget = STOCK_TRIS
  let stockCount = 0
  // 안쪽 줄에는 'back' 모듈 말고도 키가 있는 앞줄 모듈을 함께 쓴다 (안쪽 줄 모듈이 1~2종인 가게에서 같은 더미만 벽을 덮지 않게)
  const fitsOn = (p: Fill, s: (typeof surfaces)[number]) => p.spots.has(s.kind) || (s.kind === 'back' && p.spots.has('shelf') && p.size.y >= 0.09)
  const fillSurface = (s: (typeof surfaces)[number]) => {
    let last: Fill | null = null
    for (let guard = 0; guard < 80; guard++) {
      const room = s.cursor - s.z0
      if (room < 0.08) return
      // 안쪽 줄은 넷에 하나꼴로 민무늬 상자를 끼운다
      if (s.kind === 'back' && boxRnd() < 0.25 && room > 0.2) {
        const w = 0.1 + boxRnd() * 0.18
        pushBox(s, w)
        s.cursor -= w + 0.008 + boxRnd() * 0.02
        continue
      }
      // 인스턴스마다 크기를 0.88~1.12 배로 (자리에 맞는지는 바꾼 크기로 본다)
      const k = 0.88 + rndS() * 0.24
      const fits = pool.filter((p) => fitsOn(p, s) && p.size.y * k <= s.clear && p.size.z * k <= s.depth + 0.07 && p.size.x * k + 0.01 <= room && p.tris <= budget)
      if (!fits.length) return
      // 한 종류가 재고의 15% 를 넘지 않게 (처음 몇 개는 여유를 둔다). 다 막히면 상한 없이 고른다
      const capped = fits.filter((p) => p.mats.length < Math.max(4, STOCK_CAP * (stockCount + 10)))
      const list = capped.length ? capped : fits
      let p = pickWeighted(list)
      if (p === last && list.length > 1) p = pickWeighted(list) // 같은 더미가 줄지어 반복되지 않게
      last = p
      const w = p.size.x * k
      const zc = s.cursor - w / 2 - 0.004
      // 틈: 보통 1~4 cm, 가끔 한 뼘 (숨 쉴 자리)
      s.cursor -= w + 0.01 + rndS() * 0.03 + (rndS() < 0.07 ? 0.05 + rndS() * 0.08 : 0)
      const toWall = s.face > 0 ? -1 : 1
      const x = s.x + toWall * (s.depth / 2 - Math.min(p.size.z * k, s.depth) / 2 - 0.012)
      const yaw = s.face + (rndS() - 0.5) * 0.22
      p.mats.push(place(x, s.y, zc, yaw, k))
      p.seeds.push(rndS())
      blobs.push({ x, y: s.y, z: zc, w, d: Math.min(p.size.z * k, s.depth + 0.07), yaw })
      budget -= p.tris
      stockCount++
    }
  }
  for (const s of surfaces) if (s.kind !== 'back') fillSurface(s)
  for (const s of surfaces) if (s.kind === 'back') fillSurface(s)
  // 안쪽 끝 바닥 — 양쪽 벽에 큰 재고 더미 (상자 더미 앞)
  {
    const big = pool.filter((p) => p.spots.has('floor') && p.size.z > 0.33 && p.size.y > 0.35)
    const sides: (-1 | 1)[] = [-1, 1]
    sides.forEach((side, i) => {
      const p = big[(i + Math.floor(rndS() * 2)) % Math.max(1, big.length)]
      if (!p) return
      const rot = side < 0 ? Math.PI / 2 : -Math.PI / 2
      p.mats.push(place(side * (ROOM.half - p.size.z / 2 - 0.05), 0, -depth + 1.2 + side * 0.03, rot + (rndS() - 0.5) * 0.25))
      p.seeds.push(rndS())
      stockCount++
    })
  }
  pool.forEach((p) => {
    if (!p.mats.length) return
    const src = bakedVariant(p.kit, p.node)
    if (!src) return
    const g = instanced(src, p.mats, { shadow: false })
    g.userData.stock = p.node // 측정·디버그용 (?debug 에서 모듈별로 숨겨 볼 수 있다)
    tintInstances(g, p.seeds, theme.stock)
    scene.add(g)
  })
  // 안쪽 줄에 남은 틈도 상자로 (재고 키트가 없는 가게는 1단계처럼 상자만으로 채워진다)
  {
    for (const surf of surfaces) {
      if (surf.kind !== 'back') continue
      let guard = 0
      while (surf.cursor - 0.1 > surf.z0 && guard++ < 40) {
        const w = 0.1 + boxRnd() * 0.22
        if (surf.cursor - w < surf.z0) break
        if (boxRnd() >= 0.12) pushBox(surf, w) // 가끔 빈틈
        surf.cursor -= w + 0.008 + boxRnd() * 0.03
      }
    }
    // 겉면 세 종류로 나눠 같은 표시가 줄지어 반복되지 않게
    const geo = new THREE.BoxGeometry(1, 1, 1)
    for (let k = 0; k < 3; k++) {
      const idx = boxMats.map((_, i) => i).filter((i) => i % 3 === k)
      if (!idx.length) continue
      const tex = stockTexture(k)
      const im = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ map: tex, roughness: 0.92 }), idx.length)
      idx.forEach((i, j) => {
        im.setMatrixAt(j, boxMats[i])
        im.setColorAt(j, boxCols[i])
      })
      im.receiveShadow = true
      im.computeBoundingSphere()
      scene.add(im)
      disposables.push(im)
      textures.push(tex)
    }
  }

  // 접촉 그림자 그리기 — 인스턴스 하나 (그림자당 삼각형 2개). 물건 바닥보다 조금 넓게, 가운데가 진하다
  if (blobs.length) {
    const tex = blobTexture()
    textures.push(tex)
    const mat = new THREE.MeshBasicMaterial({ map: tex, color: 0x000000, transparent: true, opacity: 0.62, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })
    const im = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), mat, blobs.length)
    blobs.forEach((b, i) =>
      im.setMatrixAt(i, new THREE.Matrix4().compose(new THREE.Vector3(b.x, b.y + 0.002, b.z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), b.yaw), new THREE.Vector3(b.w * 1.3 + 0.05, 1, b.d * 1.3 + 0.05))),
    )
    im.renderOrder = -1
    im.computeBoundingSphere()
    scene.add(im)
    disposables.push(im)
  }

  // 상자 더미 (안쪽 끝)
  const boxSrc = moduleSrc('ENV.box_stack')
  if (boxSrc) scene.add(instanced(boxSrc, [place(-ROOM.half + 0.45, 0, -depth + 0.55, 0.4), place(ROOM.half - 0.5, 0, -depth + 0.65, -0.2)]))

  // ---------------- 빛 (테마)
  const [sky0, ground0, hemiI] = theme.hemi
  // 반구광은 채움광만 맡는다 — 바운스는 엔진이 방에서 찍은 환경광이 준다 (3단계)
  scene.add(new THREE.HemisphereLight(sky0, ground0, hemiI * (theme.fill ?? 0.5)))
  if (theme.sun) {
    const sky = new THREE.DirectionalLight(theme.sun.color, theme.sun.intensity)
    sky.position.set(0.8, 6, -3)
    sky.target.position.set(0, 0, -6)
    sky.castShadow = true
    sky.shadow.mapSize.set(2048, 2048)
    const cam = sky.shadow.camera as THREE.OrthographicCamera
    cam.left = -3
    cam.right = 3
    cam.top = 8
    cam.bottom = -8
    cam.near = 0.5
    cam.far = 14
    sky.shadow.bias = -0.0004
    sky.shadow.normalBias = 0.02
    scene.add(sky, sky.target)
  }
  if (theme.exit.intensity > 0) {
    const exitLight = new THREE.PointLight(theme.exit.color, theme.exit.intensity, 9, 1.4)
    exitLight.position.set(0, 2, -depth + 0.6)
    scene.add(exitLight)
  }
  theme.accents.forEach((a) => {
    const p = new THREE.PointLight(a.color, a.intensity, a.distance, 1.5)
    p.position.set(...a.at)
    p.userData.accent = true
    scene.add(p)
  })

  // ---------------- 천장 조명 · 장식
  const decorCtx = {
    scene,
    theme,
    module: moduleSrc,
    propKit: kit,
    hooks: layout.hooks,
    depth,
    slots: slotCount(plan),
    own: (o: THREE.Object3D) => void disposables.push(o),
    ownTex: (t: THREE.Texture) => void textures.push(t),
    ownMat: (m: THREE.Material) => void ownMats.push(m),
    onFrame: (fn: (t: number) => void) => void frameFns.push(fn),
    reduced: !!opts.reduced,
  }
  ceilingLamps(decorCtx)
  buildDecor(decorCtx)

  // ---------------- 물건 숨기기·복제 (검사용)
  const zero = new THREE.Matrix4().makeScale(0, 0, 0)
  const setHidden = (item: Item, hidden: boolean) => {
    const src = variantOf(item.variant).src
    src.updateMatrixWorld(true)
    const inv = new THREE.Matrix4().copy(src.matrixWorld).invert()
    const locals: THREE.Matrix4[] = []
    src.traverse((o) => (o as THREE.Mesh).isMesh && locals.push(new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld)))
    item.group.children.forEach((c, k) => {
      const im = c as THREE.InstancedMesh
      im.setMatrixAt(item.index, hidden ? zero : new THREE.Matrix4().multiplyMatrices(item.matrix, locals[k]))
      im.instanceMatrix.needsUpdate = true
    })
  }
  const makeClone = (item: Item) => {
    const src = item.kit ? cloneVariant(item.kit, item.variant) : variantOf('@rep').src.clone(true)
    return src ?? new THREE.Group()
  }
  const itemAt = (obj: THREE.Object3D, id: number) => lookup.get(obj)?.[id] ?? null
  const makeOutline = (item: Item) => {
    const o = makeClone(item)
    o.traverse((m) => {
      const mesh = m as THREE.Mesh
      if (mesh.isMesh) {
        mesh.material = OUTLINE
        mesh.castShadow = mesh.receiveShadow = false
      }
    })
    o.applyMatrix4(item.matrix)
    o.renderOrder = -1
    return o
  }

  return {
    feature,
    scene,
    colliders: layout.colliders,
    items,
    pickables,
    itemAt,
    setHidden,
    makeClone,
    makeOutline,
    theme,
    depth,
    stockCount,
    update: (t: number) => frameFns.forEach((f) => f(t)),
    dispose: () => {
      // 인스턴스 묶음은 키트 지오메트리·재질을 공유한다 — 키트 해제(releaseKit)에 맡기고, 여기서 만든 것만 버린다
      disposables.forEach((o) =>
        o.traverse((c) => {
          const m = c as THREE.Mesh
          m.geometry?.dispose()
          if (m.material && !Array.isArray(m.material)) m.material.dispose()
        }),
      )
      ownMats.forEach((m) => m.dispose())
      textures.forEach((t) => t.dispose())
      // 그림자 맵(2048²)은 빛을 버려야 풀린다 — 예전엔 가게를 나갈 때마다 남았다
      scene.traverse((o) => (o as THREE.Light).isLight && (o as THREE.Light).dispose())
      scene.clear()
    },
  }

  function box(w: number, h: number, d: number, color: number, y: number) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), plainMat(color))
    m.position.y = y
    m.receiveShadow = true
    const g = new THREE.Group()
    g.add(m)
    return g
  }
  function fixtureFallback(node: string) {
    if (node === 'ENV.shelf_wall') {
      const g = new THREE.Group()
      for (const y of [0.35, 0.75, 1.15, 1.55, 1.95]) {
        const p = new THREE.Mesh(new THREE.BoxGeometry(2, 0.03, 0.42), plainMat(0x6b4f35))
        p.position.y = y - 0.015
        p.receiveShadow = p.castShadow = true
        g.add(p)
      }
      const back = new THREE.Mesh(new THREE.BoxGeometry(2, 2.2, 0.02), plainMat(0x3a2e24))
      back.position.set(0, 1.1, -0.2)
      g.add(back)
      return g
    }
    if (node === 'ENV.glass_cabinet') return box(1.6, 1.0, 0.6, 0x6a5440, 0.5)
    if (node === 'ENV.counter') return box(2, 0.95, 0.7, 0x5a4330, 0.475)
    if (node === 'ENV.drawer_cabinet') return box(0.9, 1.3, 0.45, 0x5b5f58, 0.65)
    return new THREE.Group()
  }
}

// Blender 그늘 굽기(3단계)가 모듈마다 재질 사본을 만든다: "<원래 이름> ~ao <모듈>". 테마 규칙은 원래 이름으로 찾는다
const baseName = (name: string) => name.split(' ~ao ')[0]
// 구운 그늘(AO)을 직접광에도 건다. three.js 는 aoMap 을 간접광(환경광·반구광)에만 곱하는데,
// 가게는 대부분 직접광(천창 해·형광등·나전구)으로 밝아서 그대로는 선반 안쪽 그늘이 거의 보이지 않는다.
const AO_DIRECT = 0.8
const aoChunk = (shader: { fragmentShader: string }) => {
  shader.fragmentShader = shader.fragmentShader.replace(
    '#include <aomap_fragment>',
    `#include <aomap_fragment>
    #ifdef USE_AOMAP
      reflectedLight.directDiffuse *= mix( 1.0, ambientOcclusion, ${AO_DIRECT.toFixed(2)} );
      reflectedLight.directSpecular *= mix( 1.0, ambientOcclusion, ${AO_DIRECT.toFixed(2)} );
    #endif`,
  )
}
function aoOnDirect(m: THREE.Material) {
  if (!(m as THREE.MeshStandardMaterial).aoMap || m.onBeforeCompile === aoChunk) return
  m.onBeforeCompile = aoChunk
  m.needsUpdate = true
}

// 가구 밑 바닥 접촉 그림자 평면의 재질 (Blender 에서 구운 알파). 바닥과 겹쳐 깜박이지 않게 깊이 쓰기를 끄고 앞으로 당긴다
const GROUND_MAT = 'bake ground shadow'
function groundShadow(m: THREE.Material) {
  if (m.userData.groundReady) return
  m.transparent = true
  m.depthWrite = false
  m.polygonOffset = true
  m.polygonOffsetFactor = -1
  m.polygonOffsetUnits = -1
  m.userData.groundReady = true
  m.needsUpdate = true
}

// 접촉 그림자 무늬 — 가운데가 진하고 가장자리로 부드럽게 사라지는 둥근 사각형
function blobTexture() {
  const c = document.createElement('canvas')
  c.width = c.height = 64
  const g = c.getContext('2d')!
  const img = g.createImageData(64, 64)
  for (let y = 0; y < 64; y++)
    for (let x = 0; x < 64; x++) {
      const u = Math.abs((x + 0.5) / 32 - 1)
      const v = Math.abs((y + 0.5) / 32 - 1)
      const r = Math.pow(Math.pow(u, 4) + Math.pow(v, 4), 0.25) // 둥근 사각형 거리
      const a = Math.max(0, Math.min(1, (1 - r) / 0.45))
      img.data.set([255, 255, 255, Math.round(a * a * 255)], (y * 64 + x) * 4)
    }
  g.putImageData(img, 0, 0)
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  return t
}

// 재고 상자 겉면 — 골판지 결, 테이프, 손으로 쓴 숫자 (상표 없음)
function stockTexture(k: number) {
  const c = document.createElement('canvas')
  c.width = c.height = 256
  const g = c.getContext('2d')!
  const rnd = seeded(`stock-tex-${k}`)
  g.fillStyle = ['#e9e1cf', '#e3d9c2', '#ece6d8'][k]
  g.fillRect(0, 0, 256, 256)
  for (let i = 0; i < 256; i += 3) {
    g.fillStyle = `rgba(120,95,60,${0.03 + rnd() * 0.05})`
    g.fillRect(0, i, 256, 1)
  }
  // 테이프 · 끈 · 라벨지 — 상자마다 다른 자리
  g.fillStyle = 'rgba(205,185,135,0.5)'
  if (k === 0) g.fillRect(0, 108, 256, 34)
  if (k === 1) g.fillRect(112, 0, 30, 256)
  if (k === 2) {
    g.fillStyle = 'rgba(250,246,236,0.85)'
    g.fillRect(150, 30, 80, 46)
    g.fillStyle = 'rgba(60,50,40,0.35)'
    for (let i = 0; i < 3; i++) g.fillRect(158, 40 + i * 11, 40 + rnd() * 24, 3)
  }
  g.font = '600 26px ui-monospace, monospace'
  g.fillStyle = 'rgba(40,30,25,0.4)'
  if (k !== 2) g.fillText(String(10 + Math.floor(rnd() * 89)) + (k ? '' : '-' + Math.floor(rnd() * 9)), 26 + rnd() * 60, 70 + rnd() * 120)
  for (let i = 0; i < 26; i++) {
    g.fillStyle = `rgba(90,70,45,${rnd() * 0.1})`
    g.beginPath()
    g.arc(rnd() * 256, rnd() * 256, 4 + rnd() * 24, 0, Math.PI * 2)
    g.fill()
  }
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  t.anisotropy = anisotropy()
  return t
}

const FRONT: Surface['kind'][] = ['shelf', 'top', 'counter', 'cabinet', 'floor']
// 재고 한 종류가 차지할 수 있는 몫 (이미지 레퍼런스 단계 목표: 15%)
const STOCK_CAP = 0.15

// 재고 색 바꾸기 — 재질 이름이 ' tint' 로 끝나는 부분만 인스턴스마다 다른 색을 곱한다.
// 키트 재질의 기본색(이미지의 대표 색)을 흰색으로 옮기고, 그 색을 기준으로 색상만 조금 돌린 변형과 가게 재고 색을 섞어 고른다.
// 첫 번째 후보는 원래 색이라, 레퍼런스 이미지의 색이 가장 자주 나온다.
function tintInstances(g: THREE.Object3D, seeds: number[], shopColors: number[]) {
  g.children.forEach((c) => {
    const im = c as THREE.InstancedMesh
    const mat = im.material as THREE.MeshStandardMaterial
    if (!im.isInstancedMesh || !mat?.name?.endsWith(' tint')) return
    if (!mat.userData.tintBase) {
      mat.userData.tintBase = mat.color.clone()
      mat.color.set(0xffffff)
    }
    const base = mat.userData.tintBase as THREE.Color
    const palette = [base, base, base.clone().offsetHSL(0.07, 0, 0), base.clone().offsetHSL(-0.07, 0, 0), base.clone().offsetHSL(0, -0.1, 0.06)]
    shopColors.slice(0, 3).forEach((h) => palette.push(new THREE.Color(h).lerp(base, 0.35)))
    const salt = mat.name.length * 0.137
    seeds.forEach((sd, i) => im.setColorAt(i, palette[Math.floor(((sd * 9.73 + salt) % 1) * palette.length)]))
    if (im.instanceColor) im.instanceColor.needsUpdate = true
  })
}
// 배경 재고 삼각형 예산 (가게 하나). 1단계 실측: 가게 전체 33만~54만 삼각형에서 60fps (Intel Arc 내장 GPU, 1440×900)
const STOCK_TRIS = 320_000

function surfaceKinds(display: string[]): Surface['kind'][] {
  const out = new Set<Surface['kind']>()
  display.forEach((d) => {
    if (d === 'shelf' || d === 'wall' || d === 'hang') out.add('shelf').add('top')
    if (d === 'counter' || d === 'table') {
      out.add('counter')
      out.add('cabinet')
    }
    if (d === 'floor') out.add('floor')
  })
  return [...out]
}

export function itemClips(item: Item) {
  return clipSpecs(item.spec)
}
