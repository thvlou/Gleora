import * as THREE from 'three'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'

import { buildAlley, type Alley } from './alley.ts'
import { Inspector, type InspectClip } from './inspect.ts'
import { Input } from './input.ts'
import { loadKit, releaseKit, setAnisotropy } from './kits.ts'
import { ALLEY, EYE, PLOTS, ROOM_EXIT_Z, ROOM_START, stallBackX } from './layout.ts'
import { Player } from './player.ts'
import { createPost, GRADE_DEFAULT, type Post } from './post.ts'
import { buildShop, ENV_KITS, shopKits, type Item, type Shop } from './shop.ts'
import type { Theme } from './themes.ts'

// 시장 엔진 — 렌더러·장면 전환·보행·선택·검사. React 는 상태가 바뀔 때만 다시 그린다 (프레임마다 아님).

export type Phase = 'boot' | 'cover' | 'entering' | 'alley' | 'shop'
export type FocusInfo = { id: string; name: string; url: string; feature: string } | null
export type InspectInfo = { id: string; name: string; url: string; also: string | null; feature: string; label: string | null; clips: InspectClip[] } | null
export type EngineState = {
  phase: Phase
  shop: string | null
  loading: { label: string; progress: number } | null
  focus: FocusInfo
  inspect: InspectInfo
  door: string | null // 문 앞 — 들어갈 수 있는 가게
  moved: boolean // 한 번이라도 걸었는지 (조작 안내 숨김)
}

const FOG = 0xe9e2d3
const DOOR_PROMPT = 2.6 // m

// 가게 환경광 세기 기본값 (테마 bounce 로 가게마다 바꾼다)
const BOUNCE = 0.9

export class MarketEngine {
  readonly renderer: THREE.WebGLRenderer
  readonly camera = new THREE.PerspectiveCamera(62, 1, 0.05, 120)
  readonly input: Input
  private post: Post
  private alleyScene = new THREE.Scene()
  private shopScene = new THREE.Scene()
  private scene: THREE.Scene
  private alley: Alley | null = null
  private shop: Shop | null = null
  private player = new Player()
  private inspector: Inspector
  private raf = 0
  private last = 0
  private clock = 0
  private listeners = new Set<() => void>()
  private reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  private ray = new THREE.Raycaster()
  private label: HTMLElement | null = null
  private focusItem: Item | null = null
  private outline: THREE.Object3D | null = null
  private keyFocus = -1
  private inspected: Item | null = null
  private alleyPose: { x: number; z: number; yaw: number; pitch: number } | null = null
  private doorArmed = true
  private entering: { t: number; from: THREE.Vector3 } | null = null
  private fade = 0
  private fadeTarget = 0
  private busy = false
  private preloading = new Set<string>()
  private frameTimes: number[] = []
  private dpr: number
  private dprFloor: number // 이 밑으로는 해상도를 내리지 않는다 (화면이 픽셀처럼 깨지지 않게)
  private disposed = false
  private defaultEnv!: THREE.Texture // 골목·가게 공용 범용 환경 맵 (RoomEnvironment)
  private shopEnv: THREE.Texture | null = null // 가게에 들어갈 때 그 방에서 찍은 환경 맵 (3단계)
  private floatOk = false
  private warp = 0
  private shadowZ = NaN // 골목 해 그림자를 마지막으로 그린 자리
  private aoWanted = true // 화면 공간 그늘 (느리면 가장 먼저 끈다)
  private warpTarget = 0
  state: EngineState = { phase: 'boot', shop: null, loading: { label: 'Gleora', progress: 0 }, focus: null, inspect: null, door: null, moved: false }

  constructor(private host: HTMLElement) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' })
    const coarse = window.matchMedia('(pointer: coarse)').matches
    this.dpr = Math.min(window.devicePixelRatio || 1, coarse ? 1.5 : 1.75)
    this.dprFloor = Math.min(1, this.dpr)
    this.renderer.setPixelRatio(this.dpr)
    setAnisotropy(Math.min(8, this.renderer.capabilities.getMaxAnisotropy()))
    this.renderer.outputColorSpace = THREE.SRGBColorSpace
    this.renderer.toneMapping = THREE.AgXToneMapping
    this.renderer.toneMappingExposure = 1.05
    this.renderer.shadowMap.enabled = true
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap
    // 그림자 맵은 필요할 때만 다시 그린다 — 매 프레임 장면 전체를 한 번 더 그리던 것이 시점을 돌릴 때 끊김의 큰 몫이었다.
    // 가게: 빛·가구가 움직이지 않아 들어갈 때 한 번. 골목: 해 그림자 범위가 사람을 0.5 m 단위로 따라갈 때만.
    this.renderer.shadowMap.autoUpdate = false
    this.renderer.domElement.className = 'market-canvas'
    this.renderer.info.autoReset = false
    host.prepend(this.renderer.domElement)
    const pm = new THREE.PMREMGenerator(this.renderer)
    const env = pm.fromScene(new RoomEnvironment(), 0.04).texture
    this.defaultEnv = env
    pm.dispose()
    for (const s of [this.alleyScene, this.shopScene]) {
      s.background = new THREE.Color(FOG)
      s.environment = env
      s.environmentIntensity = 0.3
    }
    this.alleyScene.fog = new THREE.FogExp2(FOG, 0.042)
    this.shopScene.fog = new THREE.FogExp2(0xe6dccb, 0.02)
    this.scene = this.alleyScene
    // 고해상도 화면은 픽셀이 이미 촘촘하므로 2배, 보통 화면은 4배 MSAA
    // (반정밀도 버퍼에 MSAA 를 못 거는 GPU 는 끈다)
    const floatOk = this.renderer.extensions.has('EXT_color_buffer_float') || this.renderer.extensions.has('EXT_color_buffer_half_float')
    this.floatOk = floatOk
    const samples = floatOk ? Math.min(this.dpr >= 1.5 ? 2 : 4, this.renderer.capabilities.maxSamples) : 0
    this.post = createPost(this.renderer, this.scene, this.camera, samples)
    this.inspector = new Inspector(this.renderer, this.reduced)
    this.input = new Input(host)
    this.input.onTap = (x, y) => this.tap(x, y)
    this.input.onWheel = (dy) => this.inspected && this.inspector.zoomBy(Math.exp(-dy * 0.0012))
    this.input.onPinch = (s) => this.inspected && this.inspector.zoomBy(s)
    const look = this.input.onDrag
    this.input.onDrag = (dx, dy) => (this.inspected ? this.inspector.rotate(dx, dy) : look(dx, dy))
    if (coarse) this.player.lookScale = 1.25
    this.player.set(0, ALLEY.cover, 0, -0.04)
    window.addEventListener('resize', this.resize)
    this.resize()
    this.raf = requestAnimationFrame(this.frame)
    if (import.meta.env.DEV || location.search.includes('debug')) Object.assign(window, { __market: this })
    void this.boot()
  }

  // ---------------------------------------------------------------- 상태 구독 (React)
  subscribe = (fn: () => void) => {
    this.listeners.add(fn)
    return () => this.listeners.delete(fn)
  }
  getState = () => this.state
  private set(patch: Partial<EngineState>) {
    const next = { ...this.state, ...patch }
    if (Object.keys(patch).every((k) => (this.state as Record<string, unknown>)[k] === (next as Record<string, unknown>)[k])) return
    this.state = next
    this.listeners.forEach((f) => f())
  }
  setLabelElement(el: HTMLElement | null) {
    this.label = el
  }

  // ---------------------------------------------------------------- 흐름
  private async boot() {
    this.alley = await buildAlley((p) => this.set({ loading: { label: 'Gleora', progress: p } }))
    if (this.disposed) return this.alley.dispose()
    this.alleyScene.add(this.alley.scene)
    this.player.colliders = this.alley.colliders
    // 첫 화면을 그린 뒤 표지로 (쉐이더 컴파일로 인한 첫 프레임 끊김을 미리 치른다)
    this.renderer.compile(this.alleyScene, this.camera)
    this.set({ phase: 'cover', loading: null })
    // 표지가 뜬 뒤 가게 앞 진열·대표 사물을 천천히 채운다
    void this.alley.decorate().then(() => {
      if (!this.alley) return
      this.renderer.compile(this.alleyScene, this.camera)
      this.shadowZ = NaN // 새로 놓인 진열품의 그림자
    })
  }

  enterMarket() {
    if (this.state.phase !== 'cover') return
    this.input.clear()
    if (this.reduced) {
      this.player.set(0, ALLEY.start, 0, 0)
      this.set({ phase: 'alley' })
      return
    }
    this.entering = { t: 0, from: new THREE.Vector3(0, EYE, ALLEY.cover) }
    this.set({ phase: 'entering' })
  }

  async toCover() {
    if (this.inspected) this.closeInspect(true)
    if (this.shop) await this.leaveShop(true)
    this.player.set(0, ALLEY.cover, 0, -0.04)
    this.input.clear()
    this.set({ phase: 'cover', focus: null, door: null, shop: null })
  }

  async enterShop(feature: string) {
    if (this.busy || this.state.shop === feature) return
    this.busy = true
    this.input.clear()
    const plot = PLOTS.find((p) => p.feature === feature)
    if (this.shop) await this.leaveShop(true)
    // 지금 골목 위치·방향을 기억 (바로 가기면 그 가게 문 앞)
    if (this.state.phase === 'alley' || this.state.phase === 'entering') {
      this.alleyPose = { x: this.player.pos.x, z: this.player.pos.y, yaw: this.player.yaw, pitch: this.player.pitch }
    }
    if (!this.alleyPose || this.state.phase === 'cover' || (plot && Math.abs(this.alleyPose.z - plot.z) > 4)) {
      const p = plot!
      this.alleyPose = { x: p.side * 0.6, z: p.z, yaw: p.side < 0 ? Math.PI / 2 : -Math.PI / 2, pitch: 0 }
    }
    this.fadeTarget = 1
    this.set({ loading: { label: feature, progress: 0 }, focus: null, door: null })
    await this.waitFade()
    let shop: Shop
    try {
      shop = await buildShop(feature, (p) => this.set({ loading: { label: feature, progress: p } }), { reduced: this.reduced })
    } catch (e) {
      console.warn('shop failed', e)
      this.fadeTarget = 0
      this.busy = false
      this.set({ loading: null })
      return
    }
    if (this.disposed) return
    this.shop = shop
    this.applyLook(shop.theme)
    this.shopScene.add(shop.scene)
    this.renderer.compile(this.shopScene, this.camera)
    // 텍스처도 화면이 가려진 동안 GPU 에 올려 둔다 (2단계: 재고 키트로 텍스처가 늘어 입장 직후 몇 초간 프레임이 끊겼다)
    const seen = new Set<THREE.Texture>()
    shop.scene.traverse((o) => {
      const m = (o as THREE.Mesh).material
      for (const mat of m ? (Array.isArray(m) ? m : [m]) : []) {
        for (const v of Object.values(mat)) {
          if ((v as THREE.Texture)?.isTexture && !seen.has(v as THREE.Texture)) {
            seen.add(v as THREE.Texture)
            this.renderer.initTexture(v as THREE.Texture)
          }
        }
      }
    })
    this.bakeShopEnv(shop)
    this.scene = this.shopScene
    this.post.setScene(this.shopScene)
    this.renderer.shadowMap.needsUpdate = true
    this.post.ao.enabled = this.aoWanted
    this.player.colliders = shop.colliders
    this.player.set(ROOM_START.x, ROOM_START.z, ROOM_START.yaw, -0.08)
    this.keyFocus = -1
    this.set({ phase: 'shop', shop: feature, loading: null })
    this.fadeTarget = 0
    this.busy = false
  }

  // 가게 환경광 (3단계) — 방 가운데 눈높이에서 큐브 카메라로 한 번 찍어 PMREM 환경 맵으로 쓴다.
  // 벽·선반의 색과 밝기가 물건에 번지는 한 번 튄 빛(바운스)을 싸게 흉내 낸다. 화면이 가려진 입장 중에 한 번만 찍는다.
  // Blender 에서 구운 그늘 맵(AO)이 이 빛을 선반 안쪽·구석에서 가린다.
  private bakeShopEnv(shop: Shop) {
    const rt = new THREE.WebGLCubeRenderTarget(128, { type: this.floatOk ? THREE.HalfFloatType : THREE.UnsignedByteType })
    const cam = new THREE.CubeCamera(0.05, 40, rt)
    cam.position.set(0, 1.5, -shop.depth * 0.5)
    this.shopScene.environment = this.defaultEnv
    this.shopScene.environmentIntensity = 0.3
    cam.update(this.renderer, this.shopScene)
    const pm = new THREE.PMREMGenerator(this.renderer)
    this.shopEnv = pm.fromCubemap(rt.texture).texture
    pm.dispose()
    rt.dispose()
    this.shopScene.environment = this.shopEnv
    this.shopScene.environmentIntensity = shop.theme.bounce ?? BOUNCE
  }

  async leaveShop(instant = false) {
    if (!this.shop) return
    if (this.inspected) this.closeInspect(true)
    if (!instant) {
      this.busy = true
      this.fadeTarget = 1
      await this.waitFade()
    }
    const feature = this.shop.feature
    this.outline?.removeFromParent()
    this.outline = null
    this.focusItem = null
    this.shopScene.remove(this.shop.scene)
    this.shop.dispose()
    this.shop = null
    this.shopEnv?.dispose()
    this.shopEnv = null
    this.shopScene.environment = this.defaultEnv
    this.shopScene.environmentIntensity = 0.3
    shopKits(feature).forEach(releaseKit)
    this.scene = this.alleyScene
    this.post.setScene(this.alleyScene)
    this.shadowZ = NaN
    this.post.ao.enabled = false
    this.player.colliders = this.alley?.colliders ?? []
    this.applyLook(null)
    const pose = this.alleyPose ?? { x: 0, z: ALLEY.start, yaw: 0, pitch: 0 }
    this.player.set(pose.x, pose.z, pose.yaw, pose.pitch)
    this.doorArmed = false // 문 영역을 한 번 벗어나야 다시 들어간다
    this.set({ phase: 'alley', shop: null, focus: null })
    if (!instant) {
      this.fadeTarget = 0
      this.busy = false
    }
  }

  // 가게마다 다른 공기·노출·색감 (null = 골목 기본값)
  private applyLook(t: Theme | null) {
    const g = this.post.grade.uniforms
    const grade = t?.grade ?? GRADE_DEFAULT
    g.tint.value.set(...grade.tint)
    g.lift.value.set(...grade.lift)
    this.renderer.toneMappingExposure = t?.exposure ?? 1.05
    if (t) {
      const fog = this.shopScene.fog as THREE.FogExp2
      fog.color.set(t.fog.color)
      fog.density = t.fog.density
      ;(this.shopScene.background as THREE.Color).set(t.fog.color)
    }
  }

  // Esc — 검사 닫기 → 가게에서 골목 → 표지
  back() {
    if (this.inspected) return this.closeInspect()
    if (this.shop) return void this.leaveShop()
    if (this.state.phase === 'alley' || this.state.phase === 'entering') return void this.toCover()
  }

  private waitFade() {
    return new Promise<void>((res) => {
      const check = () => (this.fade > 0.98 || this.reduced ? res() : setTimeout(check, 16))
      if (this.reduced) this.fade = this.fadeTarget
      check()
    })
  }

  // ---------------------------------------------------------------- 선택·검사
  private pickAt(x: number, y: number): Item | null {
    if (!this.shop) return null
    const r = this.renderer.domElement.getBoundingClientRect()
    const ndc = new THREE.Vector2(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1)
    this.ray.setFromCamera(ndc, this.camera)
    this.ray.far = 4.2
    const hit = this.ray.intersectObjects(this.shop.pickables, false)[0]
    if (hit && hit.instanceId != null) return this.shop.itemAt(hit.object, hit.instanceId)
    // 가운데가 비었거나 얇은 물건(루페·확대경·트레이)은 광선이 구멍을 지나간다 — 화면에서 물건 크기 안에 포인터가 있으면 가장 가까운 것을 고른다
    const cam = this.camera
    const up = new THREE.Vector3(0, 1, 0).applyQuaternion(cam.quaternion)
    let best: Item | null = null
    let bestD = Infinity
    for (const it of this.shop.items) {
      const d = it.center.distanceTo(cam.position)
      if (d > 4.2 || d >= bestD) continue
      const c = it.center.clone()
      c.y -= 0.04 + it.size.y * 0.5 // center 는 윗면 위 4 cm — 몸통 가운데로
      const rad = Math.max(it.size.x, it.size.y, it.size.z) * 0.42
      const q = c.clone().project(cam)
      if (q.z > 1) continue
      const e = c.clone().addScaledVector(up, rad).project(cam)
      const rr = Math.abs(e.y - q.y) // 화면 높이 기준 반지름 (NDC)
      const dx = (ndc.x - q.x) * cam.aspect
      const dy = ndc.y - q.y
      if (dx * dx + dy * dy < rr * rr) {
        best = it
        bestD = d
      }
    }
    return best
  }

  private tap(x: number, y: number) {
    if (this.inspected || this.busy) return
    if (this.state.phase === 'shop') {
      const it = this.pickAt(x, y)
      if (it) this.openInspect(it)
      return
    }
    if (this.state.phase === 'alley') {
      // 간판·문을 누르면 그 가게로 (가까울 때)
      const r = this.renderer.domElement.getBoundingClientRect()
      this.ray.setFromCamera(new THREE.Vector2(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1), this.camera)
      this.ray.far = 12
      for (const d of this.alley?.doors ?? []) {
        if (this.ray.intersectObject(d.sign, true).length) return void this.enterShop(d.plot.feature)
      }
      if (this.state.door) void this.enterShop(this.state.door)
    }
  }

  openInspect(item: Item) {
    if (!this.shop || this.inspected) return
    const clone = this.shop.makeClone(item)
    this.outline?.removeFromParent()
    this.outline = null
    const screen = item.center.clone().project(this.camera)
    this.inspected = item
    this.shop.setHidden(item, true)
    this.input.enabled = false
    this.input.clear()
    void this.inspector.open(item, clone, new THREE.Vector2(screen.x, screen.y), () => {
      this.shop?.setHidden(item, false)
    }).then((clips) => {
      if (this.inspected !== item) return
      const r = item.ref
      // 진열품 이름은 변형 노드 이름에서 (화면 글자는 영어만)
      const object = item.variant === '@rep' ? null : (item.variant.split('.').pop() ?? '').replace(/_/g, ' ')
      this.set({ inspect: { id: r.id, name: r.name, url: r.url, also: r.also, feature: item.feature, label: object, clips }, focus: null })
    })
  }

  closeInspect(instant = false) {
    if (!this.inspected) return
    const it = this.inspected
    this.inspected = null
    this.inspector.close(instant)
    this.input.enabled = true
    this.focusItem = null
    this.set({ inspect: null })
    // 포커스는 그 물건에 남긴다 (키보드로 이어서 둘러보기)
    if (this.shop) this.keyFocus = this.shop.items.indexOf(it)
  }

  // 사이트로 빨려 들어가는 전환 — 0 평소, 0.14 스위치에 손을 올렸을 때, 1 들어가는 중
  warpTo(v: number) {
    this.warpTarget = this.reduced ? 0 : v
  }
  // 빨려 들어가는 점 (화면 px). 검사 중이면 물건 중심, 아니면 화면 가운데
  warpPoint() {
    const r = this.renderer.domElement.getBoundingClientRect()
    const c = this.inspector.active ? this.inspector.screenCenter() : new THREE.Vector2(0.5, 0.5)
    return { x: r.left + c.x * r.width, y: r.top + c.y * r.height }
  }

  playClip(name: string) {
    return this.inspector.play(name)
  }
  resetInspect() {
    this.inspector.reset()
  }
  rotateInspect(dx: number, dy: number) {
    this.inspector.rotate(dx, dy)
  }
  zoomInspect(f: number) {
    this.inspector.zoomBy(f)
  }

  // 키보드 순회 (Tab) — 가까이 보이는 물건을 화면 왼쪽부터
  cycleFocus(dir: 1 | -1): boolean {
    if (!this.shop || this.inspected) return false
    const cam = this.camera.position
    const visible = this.shop.items
      .map((it, i) => ({ it, i, p: it.center.clone().project(this.camera), d: it.center.distanceTo(cam) }))
      .filter((v) => v.d < 4.2 && v.p.z < 1 && Math.abs(v.p.x) < 0.95 && Math.abs(v.p.y) < 0.95)
      .sort((a, b) => a.p.x - b.p.x || a.p.y - b.p.y)
    if (!visible.length) return false
    const cur = visible.findIndex((v) => v.i === this.keyFocus)
    const next = cur + dir
    if (cur >= 0 && (next < 0 || next >= visible.length)) {
      this.keyFocus = -1
      return false // 끝까지 돌면 다음 화면 요소로 Tab 이 넘어간다
    }
    this.keyFocus = visible[cur < 0 ? (dir > 0 ? 0 : visible.length - 1) : next].i
    return true
  }
  activateFocus() {
    if (this.focusItem) this.openInspect(this.focusItem)
    else if (this.state.door) void this.enterShop(this.state.door)
  }

  // ---------------------------------------------------------------- 루프
  private frame = (now: number) => {
    this.raf = requestAnimationFrame(this.frame)
    const dt = Math.min(0.05, this.last ? (now - this.last) / 1000 : 0.016)
    this.last = now
    this.clock += dt
    this.adapt(dt)
    this.fade += (this.fadeTarget - this.fade) * (1 - Math.exp(-dt * 9))
    if (Math.abs(this.fade - this.fadeTarget) < 0.01) this.fade = this.fadeTarget

    const phase = this.state.phase
    if (phase === 'entering' && this.entering) {
      this.entering.t += dt / 1.9
      const t = Math.min(1, this.entering.t)
      const e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2
      this.player.set(0, THREE.MathUtils.lerp(ALLEY.cover, ALLEY.start, e), 0, THREE.MathUtils.lerp(-0.04, 0, e))
      if (t >= 1) {
        this.entering = null
        this.set({ phase: 'alley' })
      }
    } else if (phase === 'alley' || phase === 'shop') {
      if (!this.busy && !this.inspected) {
        const before = this.player.pos.clone()
        this.player.update(dt, this.input)
        if (!this.state.moved && before.distanceTo(this.player.pos) > 0.3) this.set({ moved: true })
      }
      if (phase === 'alley') this.alleyLogic()
      else this.shopLogic()
    }
    this.player.apply(this.camera)
    // 그림자 영역이 사람을 따라온다
    const sun = this.alleyScene.getObjectByName('sun') as THREE.DirectionalLight | undefined
    if (sun) {
      const z = Math.round(this.player.pos.y * 2) / 2
      if (z !== this.shadowZ) {
        this.shadowZ = z
        sun.target.position.set(0, 0, z - 6)
        sun.position.set(-6, 14, z)
        this.renderer.shadowMap.needsUpdate = true
      }
    }
    // 전환은 들어갈 때 0.6초, 돌아올 때 0.45초
    if (this.warp !== this.warpTarget) {
      const step = dt / (this.warpTarget > this.warp ? 0.6 : 0.45)
      this.warp = this.warpTarget > this.warp ? Math.min(this.warpTarget, this.warp + step) : Math.max(this.warpTarget, this.warp - step)
    }
    this.inspector.setRush(this.warp)
    this.inspector.update(dt)
    this.shop?.update(this.clock)
    this.updateLabel()
    const g = this.post.grade.uniforms
    g.time.value = this.reduced ? 0.37 : this.clock
    g.dim.value += ((this.inspected ? 1 : 0) - g.dim.value) * (1 - Math.exp(-dt * 8))
    g.fade.value = this.fade
    g.warp.value = this.warp
    if (this.warp > 0) {
      const c = this.inspector.active ? this.inspector.screenCenter() : new THREE.Vector2(0.5, 0.5)
      g.warpCenter.value.set(c.x, 1 - c.y)
    }
    this.renderer.info.reset()
    this.post.composer.render(dt)
    if (this.inspector.active) {
      this.renderer.autoClear = false
      this.renderer.clearDepth()
      this.renderer.render(this.inspector.scene, this.inspector.camera)
      this.renderer.autoClear = true
    }
  }

  private alleyLogic() {
    if (!this.alley || this.busy) return
    let near: string | null = null
    for (const d of this.alley.doors) {
      const z = this.player.inside(d.zone)
      if (z && this.doorArmed) return void this.enterShop(d.plot.feature)
      const bx = stallBackX(d.plot.side)
      const dist = Math.hypot(this.player.pos.x - bx, this.player.pos.y - d.plot.z)
      if (dist < DOOR_PROMPT) near = d.plot.feature
      // 가까워지면 가게 키트를 미리 받는다 (입장 때 빈 화면 방지)
      if (Math.abs(this.player.pos.y - d.plot.z) < 9 && !this.preloading.has(d.plot.feature)) {
        this.preloading.add(d.plot.feature)
        shopKits(d.plot.feature).forEach((k) => void loadKit(k))
        ENV_KITS.forEach((k) => void loadKit(k))
      }
    }
    if (!this.alley.doors.some((d) => this.player.inside(d.zone))) this.doorArmed = true
    this.set({ door: near })
  }

  private shopLogic() {
    if (!this.shop || this.busy) return
    if (this.player.pos.y > ROOM_EXIT_Z) return void this.leaveShop()
    if (this.inspected) return
    let f: Item | null = null
    if (this.input.hoverX >= 0) f = this.pickAt(this.input.hoverX, this.input.hoverY)
    if (!f && this.keyFocus >= 0) f = this.shop.items[this.keyFocus] ?? null
    if (f !== this.focusItem) {
      this.focusItem = f
      if (this.outline) this.outline.removeFromParent()
      this.outline = f ? this.shop.makeOutline(f) : null
      if (this.outline) this.shop.scene.add(this.outline)
      this.set({ focus: f ? { id: f.ref.id, name: f.ref.name, url: f.ref.url, feature: f.feature } : null })
      this.host.style.cursor = f ? 'pointer' : ''
    }
  }

  private updateLabel() {
    const el = this.label
    if (!el) return
    const f = this.focusItem
    if (!f || this.inspected) {
      el.style.opacity = '0'
      return
    }
    const p = f.center.clone().project(this.camera)
    if (p.z > 1) {
      el.style.opacity = '0'
      return
    }
    const r = this.renderer.domElement.getBoundingClientRect()
    el.style.opacity = '1'
    el.style.transform = `translate(${((p.x + 1) / 2) * r.width}px, ${((1 - p.y) / 2) * r.height}px)`
  }

  // 프레임 시간을 보고 화질을 한 단계씩 낮춘다 (측정 근거로만).
  // 선명도에 덜 보이는 것부터: 블룸 → MSAA 4→2 → 해상도(바닥 1배까지) → MSAA 끔.
  // 예전에는 해상도를 0.75배까지 바로 내려 화면이 픽셀처럼 보였다.
  private slowWindows = 0
  private degrade() {
    const p = this.post
    if (this.aoWanted) {
      this.aoWanted = false
      p.ao.enabled = false
    } else if (p.bloom.enabled) p.bloom.enabled = false
    else if (p.samples > 2) p.setSamples(2)
    else if (this.dpr > this.dprFloor + 0.01) {
      this.dpr = Math.max(this.dprFloor, this.dpr - 0.25)
      this.renderer.setPixelRatio(this.dpr)
      this.resize()
    } else if (p.samples > 0) p.setSamples(0)
    else return false
    return true
  }
  private adapt(dt: number) {
    // 로딩·전환 중의 끊김은 빼고, 2초 창 두 번 연속 느릴 때만 낮춘다
    if (this.busy || this.state.loading || this.fade > 0.05) {
      this.frameTimes.length = 0
      return
    }
    this.frameTimes.push(dt * 1000)
    if (this.frameTimes.length < 120) return
    // 60fps 를 지키는 기준: 2초 창에서 프레임 넷 중 하나 넘게 20 ms 를 넘으면 느린 창 (예전 기준은 중앙값 30 ms — 30fps 까지 버텼다)
    const late = this.frameTimes.filter((t) => t > 20).length
    this.frameTimes.length = 0
    this.slowWindows = late > 30 ? this.slowWindows + 1 : 0
    if (this.slowWindows >= 2) {
      this.slowWindows = 0
      this.degrade()
    }
  }

  stats() {
    const i = this.renderer.info
    return { dpr: this.dpr, msaa: this.post.samples, ao: this.post.ao.enabled, aniso: this.renderer.capabilities.getMaxAnisotropy(), bloom: this.post.bloom.enabled, calls: i.render.calls, triangles: i.render.triangles, geometries: i.memory.geometries, textures: i.memory.textures, phase: this.state.phase, shop: this.state.shop }
  }

  private resize = () => {
    const w = this.host.clientWidth || window.innerWidth
    const h = this.host.clientHeight || window.innerHeight
    const aspect = w / h
    // 가로 시야 약 80° 를 지키되 세로가 너무 넓어지지 않게 (세로 화면에서도 통로·입구가 보이도록)
    const hfov = aspect < 1 ? 78 : 86
    const vfov = (2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(hfov / 2)) / aspect) * 180) / Math.PI
    this.camera.fov = THREE.MathUtils.clamp(vfov, 50, aspect < 0.8 ? 96 : 82) // 세로 폰: 위아래를 조금 더 넓혀 가로 시야 약 54°
    this.camera.aspect = aspect
    this.camera.updateProjectionMatrix()
    this.player.eye = aspect < 1 ? EYE - 0.05 : EYE
    this.renderer.setSize(w, h, false)
    this.post.setSize(w, h)
    this.inspector.resize(aspect)
  }

  dispose() {
    this.disposed = true
    cancelAnimationFrame(this.raf)
    window.removeEventListener('resize', this.resize)
    this.input.dispose()
    this.shop?.dispose()
    this.alley?.dispose()
    this.inspector.dispose()
    this.post.composer.dispose()
    this.renderer.dispose()
    this.renderer.domElement.remove()
  }
}
