import * as THREE from 'three'

import { instanced, place, seeded } from './build.ts'
import { anisotropy, bakedVariant, type Kit } from './kits.ts'
import { ROOM, slotZ } from './layout.ts'
import type { Theme } from './themes.ts'

// 가게 장식과 천장 조명 (1단계 테마). 선택할 수 없는 배경이다.
// 모듈(Blender 키트)이 없으면 그 장식만 빠진다 — 가게는 그대로 열린다.

export type DecorCtx = {
  scene: THREE.Group
  theme: Theme
  module: (node: string) => THREE.Object3D | null // 테마 재질이 적용된 모듈
  propKit: Kit | null
  hooks: { x: number; y: number; z: number; rot: number }[]
  depth: number // 가게 길이 (입구 0 → 안쪽 끝 -depth). 장식은 이 길이에 맞춰 놓는다
  slots: number
  own: (o: THREE.Object3D) => void // 장면을 떠날 때 지오메트리·재질을 버린다
  ownTex: (t: THREE.Texture) => void
  ownMat: (m: THREE.Material) => void // 복제한 재질 (지오메트리는 키트 것이라 버리지 않는다)
  onFrame: (fn: (t: number) => void) => void
  reduced: boolean
}

const H = ROOM.height

// ---------------------------------------------------------------- 천장 조명
export function ceilingLamps(ctx: DecorCtx) {
  const { theme, scene } = ctx
  const L = theme.lamps
  const node = L.kind === 'pendant' ? 'ENV.pendant_lamp' : L.kind === 'tube' ? 'DECOR.tube_light' : 'DECOR.bulb_cord'
  // 모듈이 없으면 펜던트로 (매다는 높이·빛 위치도 펜던트 기준)
  const kind = ctx.module(node) ? L.kind : 'pendant'
  const src = ctx.module(node) ?? ctx.module('ENV.pendant_lamp')
  // 형광등은 통로 방향으로 길게
  const rot = kind === 'tube' ? Math.PI / 2 : 0
  if (src) scene.add(instanced(src, L.z.map((z) => place(0, kind === 'pendant' ? H - 0.02 : H, z, rot)), { shadow: false }))
  const drop = kind === 'bulb' ? 0.95 : kind === 'tube' ? 0.62 : 0.55
  L.z.forEach((z) => {
    const p = new THREE.PointLight(L.color, L.intensity, L.distance, 1.6)
    p.position.set(0, H - drop, z)
    scene.add(p)
  })
}

export function buildDecor(ctx: DecorCtx) {
  for (const d of ctx.theme.decor) {
    if (d === 'photo_lines') photoLines(ctx)
    if (d === 'print_lines') printLines(ctx)
    if (d === 'safelight') safelight(ctx)
    if (d === 'cables') cables(ctx)
    if (d === 'shafts') shafts(ctx)
    if (d === 'screen') screen(ctx)
    if (d === 'signs') signs(ctx)
    if (d === 'neon') neon(ctx)
    if (d === 'paint_cans') paintCans(ctx)
  }
}

// ---------------------------------------------------------------- 빨랫줄 (통로를 가로지른다)
// 2.35 m 간격, 안쪽 끝 2.3 m 앞까지 (12 m 가게는 1단계와 같은 4줄)
function lineZ(depth: number) {
  const out: number[] = []
  for (let z = -2.6; z >= -depth + 2.3; z -= 2.35) out.push(z)
  return out
}
function lineCurve(z: number, y: number, sag: number, x0 = -1.5, x1 = 1.5) {
  const pts: THREE.Vector3[] = []
  for (let i = 0; i <= 12; i++) {
    const t = i / 12
    const x = x0 + (x1 - x0) * t
    pts.push(new THREE.Vector3(x, y - sag * 4 * t * (1 - t), z + Math.sin(t * Math.PI) * 0.03))
  }
  return new THREE.CatmullRomCurve3(pts)
}
function stringLine(ctx: DecorCtx, curve: THREE.Curve<THREE.Vector3>) {
  const m = new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.0035, 4), new THREE.MeshStandardMaterial({ color: 0xd8cfbd, roughness: 0.9 }))
  ctx.scene.add(m)
  ctx.own(m)
}
// 줄에 매달 자리 (줄 위치·살짝 흔들린 각도)
function pegs(curve: THREE.Curve<THREE.Vector3>, step: number, rnd: () => number) {
  const out: { p: THREE.Vector3; yaw: number; roll: number }[] = []
  const len = curve.getLength()
  for (let s = 0.22; s < len - 0.18; s += step * (0.85 + rnd() * 0.3)) {
    out.push({ p: curve.getPointAt(s / len), yaw: (rnd() - 0.5) * 0.35, roll: (rnd() - 0.5) * 0.12 })
  }
  return out
}

function photoLines(ctx: DecorCtx) {
  const kit = ctx.propKit
  const v = kit?.manifest.variants.find((x) => x.display?.includes('hang'))
  const src = kit && v ? bakedVariant(kit, v.node) : null
  if (!src) return
  const box = new THREE.Box3().setFromObject(src)
  const rnd = seeded('photo-lines')
  const mats: THREE.Matrix4[] = []
  for (const z of lineZ(ctx.depth)) {
    const curve = lineCurve(z, 2.66, 0.16)
    stringLine(ctx, curve)
    for (const g of pegs(curve, 0.4, rnd)) {
      const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, g.yaw, g.roll))
      // 물건 윗변이 줄에 오게
      mats.push(new THREE.Matrix4().compose(new THREE.Vector3(g.p.x, g.p.y - box.max.y + 0.01, g.p.z), q, new THREE.Vector3(1, 1, 1)))
    }
  }
  ctx.scene.add(instanced(src, mats, { shadow: false }))
}

// 인쇄물 — 글자 없는 2도 인쇄(리소 느낌) 6종을 캔버스로 그린다
function printTexture(k: number) {
  const c = document.createElement('canvas')
  c.width = 256
  c.height = 352
  const g = c.getContext('2d')!
  const rnd = seeded(`print-${k}`)
  const inks = [
    ['#f2efe6', '#e8432e', '#1f4fa0'],
    ['#efe9dc', '#f4b81c', '#222222'],
    ['#f4f1ea', '#2a8a5a', '#e8432e'],
    ['#ece6d8', '#1f4fa0', '#f08aa0'],
    ['#f6f3ec', '#111111', '#f4b81c'],
    ['#efe6d6', '#7a3a8a', '#2a9ad0'],
  ][k % 6]
  g.fillStyle = inks[0]
  g.fillRect(0, 0, 256, 352)
  g.globalAlpha = 0.92
  if (k % 3 === 0) {
    // 큰 원과 띠
    g.fillStyle = inks[1]
    g.beginPath()
    g.arc(128 + (rnd() - 0.5) * 60, 150, 70 + rnd() * 30, 0, Math.PI * 2)
    g.fill()
    g.fillStyle = inks[2]
    g.fillRect(0, 230 + rnd() * 40, 256, 34)
  } else if (k % 3 === 1) {
    // 망점
    g.fillStyle = inks[1]
    for (let y = 20; y < 340; y += 14)
      for (let x = 10; x < 250; x += 14) {
        const r = 6 * Math.max(0, Math.sin(x / 40 + k) * Math.cos(y / 50))
        if (r > 0.5) {
          g.beginPath()
          g.arc(x, y, r, 0, Math.PI * 2)
          g.fill()
        }
      }
    g.fillStyle = inks[2]
    g.fillRect(30, 40, 90, 260)
  } else {
    // 격자 사각형
    for (let i = 0; i < 9; i++) {
      g.fillStyle = i % 2 ? inks[1] : inks[2]
      g.fillRect(24 + (i % 3) * 72, 40 + Math.floor(i / 3) * 96, 60 * (0.6 + rnd() * 0.4), 84 * (0.6 + rnd() * 0.4))
    }
  }
  g.globalAlpha = 1
  // 여백·종이결
  for (let i = 0; i < 1800; i++) {
    g.fillStyle = `rgba(80,60,40,${rnd() * 0.05})`
    g.fillRect(rnd() * 256, rnd() * 352, 1, 1)
  }
  g.strokeStyle = inks[0]
  g.lineWidth = 14
  g.strokeRect(0, 0, 256, 352)
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  t.anisotropy = anisotropy()
  return t
}

function printLines(ctx: DecorCtx) {
  const rnd = seeded('print-lines')
  const groups: THREE.Matrix4[][] = Array.from({ length: 6 }, () => [])
  const clips: THREE.Matrix4[] = []
  for (const z of lineZ(ctx.depth)) {
    const curve = lineCurve(z, 2.7, 0.12)
    stringLine(ctx, curve)
    for (const g of pegs(curve, 0.42, rnd)) {
      const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, g.yaw, g.roll))
      groups[Math.floor(rnd() * 6)].push(new THREE.Matrix4().compose(new THREE.Vector3(g.p.x, g.p.y - 0.2, g.p.z), q, new THREE.Vector3(1, 1, 1)))
      clips.push(new THREE.Matrix4().compose(new THREE.Vector3(g.p.x, g.p.y - 0.005, g.p.z), q, new THREE.Vector3(1, 1, 1)))
    }
  }
  // 종이는 살짝 휜 판 (가운데가 앞으로)
  const paper = new THREE.PlaneGeometry(0.29, 0.4, 4, 1)
  const pos = paper.attributes.position
  for (let i = 0; i < pos.count; i++) pos.setZ(i, Math.cos((pos.getX(i) / 0.29) * Math.PI) * 0.012)
  paper.computeVertexNormals()
  groups.forEach((mats, k) => {
    if (!mats.length) return
    const tex = printTexture(k)
    ctx.ownTex(tex)
    const im = new THREE.InstancedMesh(paper, new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95, side: THREE.DoubleSide }), mats.length)
    mats.forEach((m, i) => im.setMatrixAt(i, m))
    im.computeBoundingSphere()
    ctx.scene.add(im)
    ctx.own(im)
  })
  const clip = new THREE.InstancedMesh(new THREE.BoxGeometry(0.018, 0.045, 0.012), new THREE.MeshStandardMaterial({ color: 0x9a7b55, roughness: 0.8 }), clips.length)
  clips.forEach((m, i) => clip.setMatrixAt(i, m))
  clip.computeBoundingSphere()
  ctx.scene.add(clip)
  ctx.own(clip)
}

// ---------------------------------------------------------------- 암실등 (PHOTO 안쪽)
function safelight(ctx: DecorCtx) {
  const g = new THREE.Group()
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.17, 0.12), new THREE.MeshStandardMaterial({ color: 0x1e1b18, roughness: 0.6, metalness: 0.4 }))
  const lens = new THREE.Mesh(new THREE.PlaneGeometry(0.2, 0.12), new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 0.35, 0.15) }))
  lens.position.z = 0.061
  g.add(body, lens)
  g.position.set(0, 2.3, -ctx.depth + 1.14)
  ctx.scene.add(g)
  ctx.own(g)
}

// ---------------------------------------------------------------- 철망에 건 케이블 (CODE)
function cables(ctx: DecorCtx) {
  const kinds = ['DECOR.cable_hank_a', 'DECOR.cable_hank_b', 'DECOR.cable_hank_c'].filter((n) => ctx.module(n))
  if (!kinds.length) return
  const rnd = seeded('cables')
  const by = new Map<string, THREE.Matrix4[]>()
  ctx.hooks.forEach((h, i) => {
    if (rnd() < 0.15) return
    const n = kinds[(i + Math.floor(rnd() * 2)) % kinds.length]
    by.set(n, [...(by.get(n) ?? []), place(h.x, h.y - rnd() * 0.25, h.z, h.rot + (rnd() - 0.5) * 0.3)])
  })
  by.forEach((mats, n) => ctx.scene.add(instanced(ctx.module(n)!, mats, { shadow: false })))
}

// ---------------------------------------------------------------- 빛줄기 (천창 → 바닥, 먼지에 비친 빛)
const BEAM = new THREE.ShaderMaterial({
  transparent: true,
  depthWrite: false,
  blending: THREE.AdditiveBlending,
  uniforms: { color: { value: new THREE.Color(1, 0.96, 0.88) }, strength: { value: 0.11 } },
  vertexShader: /* glsl */ `
    varying float vT; varying vec3 vN; varying vec3 vV;
    void main() {
      vT = uv.y;
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      vN = normalize(normalMatrix * normal);
      vV = normalize(-mv.xyz);
      gl_Position = projectionMatrix * mv;
    }`,
  fragmentShader: /* glsl */ `
    uniform vec3 color; uniform float strength;
    varying float vT; varying vec3 vN; varying vec3 vV;
    void main() {
      float edge = pow(abs(dot(normalize(vN), normalize(vV))), 2.0); // 가장자리는 옅게
      float along = smoothstep(0.0, 0.35, vT) * (0.35 + 0.65 * vT);  // 위가 진하고 바닥 쪽은 사라진다
      gl_FragColor = vec4(color * strength * edge * along, 1.0);
    }`,
})
function beam(from: THREE.Vector3, to: THREE.Vector3, r0: number, r1: number, mat: THREE.Material) {
  const len = from.distanceTo(to)
  // 원뿔 윗면(r0)이 from, 아랫면(r1)이 to
  const geo = new THREE.CylinderGeometry(r0, r1, len, 20, 1, true)
  const m = new THREE.Mesh(geo, mat)
  m.position.copy(from).add(to).multiplyScalar(0.5)
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), from.clone().sub(to).normalize())
  m.renderOrder = 5
  return m
}
function shafts(ctx: DecorCtx) {
  const dir = new THREE.Vector3(-0.8, -6, -3).normalize()
  for (let z = -2; z >= -ctx.depth + 1.5; z -= 4) {
    for (const x of [-0.9, 0.9]) {
      const from = new THREE.Vector3(x, H - 0.05, z)
      const to = from.clone().addScaledVector(dir, (H - 0.05) / -dir.y)
      const m = beam(from, to, 0.42, 0.62, BEAM)
      ctx.scene.add(m)
      ctx.own(m)
    }
  }
}

// ---------------------------------------------------------------- 영사 스크린과 빛줄기 (MOTION)
function screen(ctx: DecorCtx) {
  const src = ctx.module('DECOR.projector_screen')
  const glow = new THREE.Color(0.62, 0.74, 1.0)
  let screenMat: THREE.MeshStandardMaterial | null = null
  if (src) {
    const s = src.clone(true)
    s.traverse((o) => {
      const m = o as THREE.Mesh
      if (!m.isMesh) return
      const mat = m.material as THREE.MeshStandardMaterial
      if (mat.name === 'decor screen') {
        screenMat = mat.clone()
        screenMat.emissive = glow.clone()
        screenMat.emissiveIntensity = 1.6
        ctx.ownMat(screenMat)
        m.material = screenMat
      }
    })
    s.position.set(0, 0.55, -ctx.depth + 1.05)
    ctx.scene.add(s)
  } else {
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 1.5), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: glow, emissiveIntensity: 1.6 }))
    plane.position.set(0, 1.55, -ctx.depth + 1.05)
    screenMat = plane.material as THREE.MeshStandardMaterial
    ctx.scene.add(plane)
    ctx.own(plane)
  }
  // 영사기 자리 (입구 위) — 어두운 상자와 렌즈 빛
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.22, 0.42), new THREE.MeshStandardMaterial({ color: 0x18181a, roughness: 0.5, metalness: 0.5 }))
  head.position.set(0, 2.82, -0.55)
  const lens = new THREE.Mesh(new THREE.CircleGeometry(0.05, 16), new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 4.4, 5) }))
  lens.position.set(0, 2.8, -0.77)
  lens.rotation.y = Math.PI
  ctx.scene.add(head, lens)
  ctx.own(head)
  ctx.own(lens)
  const mat = BEAM.clone()
  mat.uniforms.color.value = new THREE.Color(0.7, 0.8, 1)
  mat.uniforms.strength.value = 0.09
  const b = beam(new THREE.Vector3(0, 2.8, -0.8), new THREE.Vector3(0, 1.55, -ctx.depth + 1.1), 0.04, 1.15, mat)
  ctx.scene.add(b)
  ctx.own(b)
  const light = ctx.scene.children.find((o) => (o as THREE.PointLight).isPointLight && o.userData.accent) as THREE.PointLight | undefined
  const base = light?.intensity ?? 0
  // 필름이 도는 듯한 깜빡임 (동작 줄이기면 멈춘다)
  if (!ctx.reduced)
    ctx.onFrame((t) => {
      const f = 0.86 + 0.08 * Math.sin(t * 23) * Math.sin(t * 7.3) + 0.06 * Math.sin(t * 61)
      if (screenMat) screenMat.emissiveIntensity = 1.6 * f
      mat.uniforms.strength.value = 0.09 * f
      if (light) light.intensity = base * f
    })
}

// ---------------------------------------------------------------- 에나멜 표지판 (ICON 벽 위쪽)
function signs(ctx: DecorCtx) {
  // 왼쪽 짝수 칸, 오른쪽 홀수 칸 (가게 길이만큼)
  const spots: [number, number, string][] = []
  for (let i = 0; i < ctx.slots; i++) spots.push([i % 2 ? 1 : -1, slotZ(i), (i >> 1) % 2 ? 'b' : 'a'])
  const by = new Map<string, THREE.Matrix4[]>()
  for (const [s, z, v] of spots) {
    const n = `DECOR.sign_plates_${v}`
    if (!ctx.module(n)) continue
    by.set(n, [...(by.get(n) ?? []), place(s * (ROOM.half - 0.04), 2.2, z, s < 0 ? Math.PI / 2 : -Math.PI / 2, 0.8)])
  }
  by.forEach((mats, n) => ctx.scene.add(instanced(ctx.module(n)!, mats, { shadow: false })))
}

// 붉은 네온 (오른쪽 벽, 화살표와 고리)
function neon(ctx: DecorCtx) {
  const x = ROOM.half - 0.06
  const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(7, 0.35, 0.45) })
  const tube = (pts: [number, number][]) => {
    const curve = new THREE.CatmullRomCurve3(pts.map(([z, y]) => new THREE.Vector3(x, y, z)), false, 'catmullrom', 0.05)
    const m = new THREE.Mesh(new THREE.TubeGeometry(curve, 48, 0.012, 6), mat)
    ctx.scene.add(m)
    ctx.own(m)
  }
  // 가게 가운데쯤 (12 m 가게에서 z -5.5, 길이에 비례 — themes.fitTheme 의 강조 조명과 같은 자리)
  const zc = (-5.5 * ctx.depth) / 12
  // 화살표 (안쪽을 가리킨다)
  tube([[zc + 0.6, 2.05], [zc - 0.6, 2.05]])
  tube([[zc - 0.3, 2.3], [zc - 0.65, 2.05], [zc - 0.3, 1.8]])
  // 고리
  const ring: [number, number][] = []
  for (let i = 0; i <= 32; i++) ring.push([zc + Math.cos((i / 32) * Math.PI * 2) * 0.32, 2.62 + Math.sin((i / 32) * Math.PI * 2) * 0.2])
  tube(ring)
}

// 페인트 깡통 무더기 (COLOR 바닥)
function paintCans(ctx: DecorCtx) {
  const src = ctx.module('DECOR.paint_cans')
  if (!src) return
  const d = ctx.depth
  ctx.scene.add(instanced(src, [place(-1.42, 0, -d + 1.65, 0.6), place(1.38, 0, -d + 1.5, -0.4), place(-1.35, 0, -0.22, 1.9)]))
}
