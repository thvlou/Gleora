import * as THREE from 'three'

import { FEATURES } from '../features.ts'
import { facadeTexture, instanced, loadSignFont, place, plainMat, seeded, signTexture } from './build.ts'
import { bakedVariant, bakeObject, cloneVariant, findNode, loadKit, loadRep, type Kit } from './kits.ts'
import { ALLEY, FILLERS, PLOTS, alleyColliders, doorZone, stallBackX, stallFrontX, type Box, type Plot } from './layout.ts'

// 골목 — 바닥, 가게 전면 9칸 + 들어갈 수 없는 가게, 간판, 차양, 전봇대·전선, 백열등 줄, 골목 소품, 표지 앞 사물.
// 가운데 통로(폭 4 m)는 비워 둔다. 가게 안쪽 문(뒷벽)이 입장 영역이다.

export type Alley = {
  scene: THREE.Group
  colliders: Box[]
  doors: { plot: Plot; zone: Box; sign: THREE.Object3D }[]
  decorate: () => Promise<void> // 표지가 뜬 뒤 천천히 채우는 것 (가게 앞 진열, 대표 사물, 표지 앞 카메라·CRT)
  dispose: () => void
}

const SIGN_WORD: Record<string, string> = {
  web: 'WEB', ui: 'UI', graphic: 'GRAPHIC', type: 'TYPE', motion: 'MOTION', photo: 'PHOTO', color: 'COLOR', icon: 'ICON', code: 'CODE',
}

export async function buildAlley(onProgress: (f: number) => void): Promise<Alley> {
  const parts = [0, 0, 0, 0]
  const report = () => onProgress(parts.reduce((a, b) => a + b) / parts.length)
  const track = (i: number) => (f: number) => ((parts[i] = f), report())
  // 첫 화면에 필요한 것만 먼저 (골목·표지 앞 사물). 가게 물건은 decorate() 가 나중에.
  parts[2] = parts[3] = 1
  const [env, cover] = await Promise.all([loadKit('env_alley', track(0)), loadKit('env_cover', track(1)), loadSignFont()])
  const scene = new THREE.Group()
  scene.name = 'alley'
  const textures: THREE.Texture[] = []
  const own: THREE.Object3D[] = []
  const colliders = alleyColliders()
  const rnd = seeded('alley')

  const put = (kit: Kit | null, node: string, mats: THREE.Matrix4[], fallback?: () => THREE.Object3D) => {
    const src = kit ? bakedVariant(kit, node) : null
    if (src) {
      scene.add(instanced(src, mats))
      return true
    }
    if (fallback)
      mats.forEach((m) => {
        const o = fallback()
        o.applyMatrix4(m)
        scene.add(o)
        own.push(o)
      })
    return false
  }

  // ---------------- 바닥 (4×4 m 타일)
  const ground: THREE.Matrix4[] = []
  for (let z = ALLEY.cover + 4; z > ALLEY.end - 12; z -= 4) for (const x of [-6, -2, 2, 6]) ground.push(place(x, 0, z, Math.floor(rnd() * 4) * (Math.PI / 2)))
  put(env, 'ENV.ground_tile', ground, () => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(4, 4), plainMat(0x9a958a, 0.95))
    m.rotation.x = -Math.PI / 2
    m.receiveShadow = true
    return m
  })

  // ---------------- 건물 — 가게 뒤·위로 이어지는 벽 (골목 밖 빈 땅이 보이지 않게)
  const facTex = facadeTexture('facade')
  textures.push(facTex)
  const facMat = new THREE.MeshStandardMaterial({ map: facTex, roughness: 0.95 })
  const len = ALLEY.cover + 6 - (ALLEY.end - 14)
  const midZ = (ALLEY.cover + 6 + ALLEY.end - 14) / 2
  for (const side of [-1, 1] as const) {
    const t = facTex.clone()
    t.repeat.set(len / 7, 1.6)
    t.needsUpdate = true
    textures.push(t)
    const geo = new THREE.PlaneGeometry(len, 11)
    const wall = new THREE.Mesh(geo, facMat.clone())
    ;(wall.material as THREE.MeshStandardMaterial).map = t
    wall.position.set(side * (ALLEY.half + ALLEY.stallDepth + 0.05), 5.5, midZ)
    wall.rotation.y = side < 0 ? Math.PI / 2 : -Math.PI / 2
    wall.receiveShadow = true
    scene.add(wall)
    own.push(wall)
    // 가게 위층 — 통로 쪽으로 나온 벽 (전면 위 3.3 m 부터)
    const upper = new THREE.Mesh(new THREE.PlaneGeometry(len, 8), wall.material)
    upper.position.set(side * (ALLEY.half + 0.6), 3.3 + 4, midZ)
    upper.rotation.y = wall.rotation.y
    scene.add(upper)
    own.push(upper)
  }

  // ---------------- 가게 전면
  const fronts = ['ENV.stall_front_a', 'ENV.stall_front_b', 'ENV.stall_front_c']
  const doors: Alley['doors'] = []
  const stalls = [...PLOTS.map((p) => ({ ...p, filler: false as const })), ...FILLERS.map((f) => ({ ...f, feature: f.kind, filler: true as const }))]
  const awnings = ['ENV.awning_cloth_red', 'ENV.awning_cloth_cream', 'ENV.awning_tarp_yellow']
  const anchors: { plot: { side: -1 | 1; z: number; feature: string }; kind: string; at: THREE.Vector3 }[] = []
  stalls.forEach((p, i) => {
    const node = fronts[i % fronts.length]
    const cx = p.side * (ALLEY.half + ALLEY.stallDepth / 2)
    const rot = p.side < 0 ? Math.PI / 2 : -Math.PI / 2
    const mat = place(cx, 0, p.z, rot)
    const raw = env ? cloneVariant(env, node) : null
    const src = env ? bakedVariant(env, node) : null
    let signAnchor: THREE.Matrix4 | null = null
    if (src && raw) {
      const anchor = findNode(raw, `${node}.sign`)
      if (anchor) signAnchor = new THREE.Matrix4().multiplyMatrices(mat, anchor.matrixWorld)
      // A 형 가게는 둥근 함석 차양이 간판 윗부분을 가린다 — 조금 내려 단다
      if (signAnchor && node === 'ENV.stall_front_a') signAnchor.premultiply(new THREE.Matrix4().makeTranslation(0, -0.32, 0))
      for (const k of ['ledge_l', 'ledge_r', 'shelf_l', 'shelf_r', 'lamp']) {
        const e = findNode(raw, `${node}.${k}`)
        if (e) anchors.push({ plot: p, kind: k, at: new THREE.Vector3().setFromMatrixPosition(new THREE.Matrix4().multiplyMatrices(mat, e.matrixWorld)) })
      }
      scene.add(instanced(src, [mat]))
    } else {
      const g = stallFallback()
      g.applyMatrix4(mat)
      scene.add(g)
      own.push(g)
    }
    if (p.filler) {
      // 들어갈 수 없는 가게는 차양을 내려 닫힌 느낌 (가게 모듈에는 이미 지붕·천막이 있다)
      put(env, awnings[i % awnings.length], [place(stallFrontX(p.side) - p.side * 0.05, 2.8 + rnd() * 0.2, p.z, rot)])
      // 셔터 내린 가게·옷가게 — 들어갈 수 없다
      if (p.feature === 'clothes') put(env, 'ENV.clothes_rack', [place(stallFrontX(p.side) + p.side * 0.8, 0, p.z, rot)])
      else if (p.feature === 'junk') put(env, 'ENV.crate_stack', [place(stallFrontX(p.side) + p.side * 0.7, 0, p.z - 0.6, rot)])
      return
    }
    // 간판 — 글자는 런타임이 그린다 (모델 텍스처와 분리)
    const plot = p as Plot & { filler: false }
    const word = SIGN_WORD[plot.feature] ?? plot.feature.toUpperCase()
    const tex = signTexture(word, plot.feature)
    textures.push(tex)
    const signMat = signAnchor ?? place(stallFrontX(p.side) + p.side * 0.25, 2.55, p.z + (p.side < 0 ? 0.9 : -0.9), rot)
    const signSrc = env ? cloneVariant(env, 'ENV.signboard') : null
    let signObj: THREE.Object3D
    if (signSrc) {
      const face = findNode(signSrc, 'ENV.signboard.face') as THREE.Mesh | null
      if (face) {
        // glTF UV 는 v 가 아래로 자란다 — 캔버스 텍스처를 뒤집지 않는다
        tex.flipY = false
        face.material = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.7, metalness: 0.05 })
      }
      signSrc.applyMatrix4(signMat)
      // 간판 면이 통로 쪽을 보게 (모듈마다 빈 오브젝트 방향이 다를 수 있다)
      if (face) {
        signSrc.updateMatrixWorld(true)
        const n = new THREE.Vector3(0, 0, 1).transformDirection(face.matrixWorld)
        const g = face.geometry.getAttribute('normal')
        if (g) n.set(g.getX(0), g.getY(0), g.getZ(0)).transformDirection(face.matrixWorld)
        if (n.x * -p.side < 0) signSrc.rotateY(Math.PI)
      }
      signObj = signSrc
    } else {
      const board = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.75, 0.05), [plainMat(0x6b4f35), plainMat(0x6b4f35), plainMat(0x6b4f35), plainMat(0x6b4f35), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.7 }), plainMat(0x6b4f35)])
      board.castShadow = true
      board.applyMatrix4(signMat)
      signObj = board
      own.push(board)
    }
    scene.add(signObj)
    doors.push({ plot, zone: doorZone(plot), sign: signObj })
    // 가게 앞 진열대 — 피쳐 대표 사물 (기존 9종 GLB)
    put(env, 'ENV.table_round', [place(stallFrontX(p.side) + p.side * 0.75, 0, p.z + (p.side < 0 ? -1.4 : 1.4), 0)])
    colliders.push(circleBox(stallFrontX(p.side) + p.side * 0.75, p.z + (p.side < 0 ? -1.4 : 1.4), 0.42))
  })

  // ---------------- 전봇대·전선·백열등 줄
  const poles: THREE.Matrix4[] = []
  // 가게와 가게 사이 빈칸에만 (문·간판을 가리지 않게)
  ;[-10, -18, -26, -34, -42].forEach((z, i) => poles.push(place(i % 2 ? ALLEY.half + 0.15 : -ALLEY.half - 0.15, 0, z, 0)))
  put(env, 'ENV.pole_wires', poles)
  poles.forEach((m) => {
    const v = new THREE.Vector3().setFromMatrixPosition(m)
    colliders.push(circleBox(v.x, v.z, 0.18))
  })
  const bulbs: THREE.Matrix4[] = []
  for (let z = -3; z > ALLEY.end + 4; z -= 9) bulbs.push(place(0, 3.15 + rnd() * 0.2, z, Math.PI / 2 + (rnd() - 0.5) * 0.4))
  put(env, 'ENV.bulb_string', bulbs)

  // ---------------- 골목 소품 (통로 가장자리)
  const dressing: [string, number, number, number][] = []
  const edgeProps = ['ENV.bucket_flowers', 'ENV.crate_wood', 'ENV.stool', 'ENV.crate_metal', 'ENV.chair_folding']
  for (let z = -2.5; z > ALLEY.end + 3; z -= 4) {
    const side = rnd() < 0.5 ? -1 : 1
    const gap = !PLOTS.some((p) => p.side === side && Math.abs(p.z - z) < ALLEY.stallWidth / 2 + 0.2)
    if (!gap || rnd() < 0.35) continue
    dressing.push([edgeProps[Math.floor(rnd() * edgeProps.length)], side * (ALLEY.half - 0.35), z, rnd() * Math.PI * 2])
  }
  dressing.push(['ENV.umbrella_market', -ALLEY.half + 0.6, -10.2, 0.3], ['ENV.umbrella_market', ALLEY.half - 0.6, -26.1, 1.2])
  const byNode = new Map<string, THREE.Matrix4[]>()
  dressing.forEach(([node, x, z, r]) => {
    byNode.set(node, [...(byNode.get(node) ?? []), place(x, 0, z, r)])
    colliders.push(circleBox(x, z, node === 'ENV.umbrella_market' ? 0.25 : 0.3))
  })
  byNode.forEach((mats, node) => put(env, node, mats))

  // ---------------- 표지 앞 사물 (01-cover 구도: 가장자리를 사물이 감싼다)
  const c = ALLEY.cover
  const coverSet: [Kit | null, string, number, number, number, number][] = [
    [cover, 'ENV.cover_side_table', -1.25, 0, c - 1.6, 0.25],
    [cover, 'ENV.cover_desk_lamp', -1.05, 0.86, c - 1.45, 0.6],
    [cover, 'ENV.cover_books', -0.95, 0.86, c - 1.9, 0.2],
    [cover, 'ENV.cover_vase_branch', -1.45, 0.86, c - 2.0, 0],
    [cover, 'ENV.cover_letter', -0.85, 0.86, c - 1.25, 0.4],
    [cover, 'ENV.cover_coat_hook', 1.45, 0, c - 1.3, -0.4],
    [cover, 'ENV.cover_frame', 1.55, 0.82, c - 2.1, -0.6],
    [env, 'ENV.table_round', 1.15, 0, c - 1.7, 0],
    [cover, 'ENV.cover_teapot', 1.0, 0.74, c - 1.95, -0.3],
    [cover, 'ENV.cover_awning_red', 1.9, 2.4, c - 2.2, -Math.PI / 2],
    [cover, 'ENV.cover_cloth_hanging', -1.6, 2.1, c - 2.4, 0.2],
  ]
  coverSet.forEach(([kit, node, x, y, z, r]) => put(kit, node, [place(x, y, z, r)]))

  // ---------------- 빛
  const hemi = new THREE.HemisphereLight(0xfff4e0, 0x6f6455, 1.25)
  scene.add(hemi)
  const sun = new THREE.DirectionalLight(0xffe7c2, 2.2)
  sun.position.set(-6, 14, 6)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  const sc = sun.shadow.camera as THREE.OrthographicCamera
  sc.left = -14
  sc.right = 14
  sc.top = 14
  sc.bottom = -14
  sc.near = 1
  sc.far = 50
  sun.shadow.bias = -0.0005
  sun.shadow.normalBias = 0.03
  sun.name = 'sun'
  scene.add(sun, sun.target)
  // 가게 문 안쪽 — 따뜻한 실내 빛이 새어 나온다
  doors.forEach(({ plot }) => {
    const glow = new THREE.Mesh(
      new THREE.PlaneGeometry(1.3, 2.1),
      new THREE.MeshBasicMaterial({ color: 0x3b2a1c, fog: true }),
    )
    glow.position.set(stallBackX(plot.side) + plot.side * 0.02, 1.05, plot.z)
    glow.rotation.y = plot.side < 0 ? Math.PI / 2 : -Math.PI / 2
    scene.add(glow)
    own.push(glow)
  })
  const lamps = anchors.filter((a) => a.kind === 'lamp')
  put(env, 'ENV.pendant_lamp', lamps.map((a) => place(a.at.x, a.at.y, a.at.z)))
  lamps.forEach((a) => {
    const l = new THREE.PointLight(0xffc387, 3.2, 5, 1.7)
    l.position.set(a.at.x, a.at.y - 0.95, a.at.z)
    scene.add(l)
  })


  const decorate = async () => {
    const [photo, code] = await Promise.all([loadKit('props_photo'), loadKit('props_code')])
  // 피쳐 대표 사물 — 가게 앞 테이블 위 (가게 성격을 멀리서도 읽게)
    await Promise.all(
      PLOTS.map(async (p) => {
        const f = FEATURES.find((x) => x.key === p.feature)
        if (!f) return
        const g = await loadRep(f.model).catch(() => null)
        if (!g) return
        const o = bakeObject(g.scene)
        const b = new THREE.Box3().setFromObject(o)
        const s = 0.55 / Math.max(...b.getSize(new THREE.Vector3()).toArray())
        o.scale.setScalar(s)
        const b2 = new THREE.Box3().setFromObject(o)
        o.position.set(stallFrontX(p.side) + p.side * 0.75, 0.74 - b2.min.y, p.z + (p.side < 0 ? -1.4 : 1.4))
        o.rotation.y = p.side < 0 ? Math.PI / 2 - 0.4 : -Math.PI / 2 + 0.4
        scene.add(o)
        own.push(o)
      }),
    )

    // 가게 앞 진열 — PHOTO·CODE 낮은 진열대(ledge)·벽 선반 위에 물건 몇 개 (배경: 선택은 가게 안에서)
    const showcase = (kit: Kit | null, feature: string) => {
      if (!kit) return
      const nodes = kit.manifest.variants.filter((v) => v.role !== 'prop' && v.size[1] < 0.3 && v.size[0] < 0.5).map((v) => v.node)
      const spots = anchors.filter((a) => a.plot.feature === feature && a.kind.startsWith('ledge')) // 벽 선반 빈 오브젝트는 벽 밖으로 튀어나와 쓰지 않는다
      let k = 0
      spots.forEach((a) => {
        for (const dz of [-0.55, 0, 0.55]) {
          const node = nodes[k++ % nodes.length]
          const face = a.plot.side < 0 ? Math.PI / 2 : -Math.PI / 2
          put(kit, node, [place(a.at.x, a.at.y, a.at.z + dz, face + (rnd() - 0.5) * 0.7)])
        }
      })
    }
    showcase(photo, 'photo')
    showcase(code, 'code')

    put(photo, 'PHOTO.rangefinder', [place(-0.92, 0.86, c - 1.55, 0.45)])
    put(code, 'CODE.crt_monitor', [place(1.32, 0.74, c - 1.55, -0.55)])
    put(code, 'CODE.keyboard', [place(1.05, 0.74, c - 1.25, -0.5)])
  }

  return {
    scene,
    colliders,
    doors,
    decorate,
    dispose: () => {
      textures.forEach((t) => t.dispose())
      own.forEach((o) => o.traverse((m) => (m as THREE.Mesh).geometry?.dispose()))
      scene.clear()
    },
  }
}

function circleBox(x: number, z: number, r: number): Box {
  return { x0: x - r, x1: x + r, z0: z - r, z1: z + r }
}

// env 키트가 없을 때 대체 가게 전면 (개발용)
function stallFallback() {
  const g = new THREE.Group()
  const w = ALLEY.stallWidth
  const d = ALLEY.stallDepth
  const wall = (sx: number, sy: number, sz: number, x: number, y: number, z: number, c: number) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), plainMat(c))
    m.position.set(x, y, z)
    m.castShadow = m.receiveShadow = true
    g.add(m)
  }
  wall(0.1, 3.1, d, -w / 2, 1.55, -d / 2 + d / 2, 0x7d5a40)
  wall(0.1, 3.1, d, w / 2, 1.55, 0, 0x7d5a40)
  wall((w - ALLEY.door) / 2, 3.1, 0.1, -(w + ALLEY.door) / 4, 1.55, -d / 2, 0xb8a888)
  wall((w - ALLEY.door) / 2, 3.1, 0.1, (w + ALLEY.door) / 4, 1.55, -d / 2, 0xb8a888)
  wall(ALLEY.door, 0.9, 0.1, 0, 2.65, -d / 2, 0xb8a888)
  wall(w, 0.08, d, 0, 3.1, 0, 0x5b4a3a)
  return g
}
