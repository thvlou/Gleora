import * as THREE from 'three'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'

import { FEATURES } from '../features.ts'
import { clipsFor, clipSpecs, loadRep, type ClipSpec } from './kits.ts'
import type { Item } from './shop.ts'

// 물건 검사 — 고른 물건을 진열 위치에서 화면 앞으로 집어 와 돌려 보고(드래그), 당겨 보고(휠·핀치), 부품을 움직인다.
// 뒤 장면 위에 따로 그리는 작은 무대 (자체 조명·반사). 닫으면 같은 길로 제자리에 돌아간다.

export type InspectClip = ClipSpec & { duration: number }

export class Inspector {
  scene = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(30, 1, 0.01, 20)
  active = false
  private holder = new THREE.Group() // 회전
  private obj: THREE.Object3D | null = null
  private mixer: THREE.AnimationMixer | null = null
  private actions = new Map<string, { a: THREE.AnimationAction; spec: ClipSpec; on: boolean }>()
  private q = new THREE.Quaternion()
  private qTarget = new THREE.Quaternion()
  private zoom = 1
  private zoomTarget = 1
  private fly = 0 // 0 = 진열 위치, 1 = 검사 위치
  private flyDir = 0
  private from = new THREE.Vector3()
  private fromScale = 0.2
  private fit = 1
  private rush = 0 // 사이트로 빨려 들어갈 때 물건이 카메라로 달려든다 (0~1)
  private onClosed: (() => void) | null = null
  private envTex: THREE.Texture

  constructor(renderer: THREE.WebGLRenderer, private reduced: boolean) {
    const pm = new THREE.PMREMGenerator(renderer)
    this.envTex = pm.fromScene(new RoomEnvironment(), 0.04).texture
    pm.dispose()
    this.scene.environment = this.envTex
    this.scene.environmentIntensity = 0.55
    this.camera.position.set(0, 0, 3)
    const key = new THREE.DirectionalLight(0xfff1dc, 2.4)
    key.position.set(-2, 3, 3)
    const fill = new THREE.DirectionalLight(0xdfe6ff, 0.7)
    fill.position.set(3, 0.5, 2)
    const rim = new THREE.DirectionalLight(0xffd7a8, 1.6)
    rim.position.set(0.5, 2, -3)
    this.scene.add(key, fill, rim, new THREE.HemisphereLight(0xfff6e8, 0x55483a, 0.6), this.holder)
  }

  private aspect = 1.6
  resize(aspect: number) {
    this.aspect = aspect
    this.camera.aspect = aspect
    // 패널을 피해 물건을 비어 있는 쪽에 둔다: 가로 화면은 왼쪽으로, 세로 화면은 위로
    const W = 1000
    const H = W / aspect
    if (aspect < 0.9) this.camera.setViewOffset(W, H, 0, H * 0.2, W, H)
    else if (aspect > 2) this.camera.setViewOffset(W, H, W * 0.2, 0, W, H) // 가로 모바일 — 패널이 화면 반쯤
    else this.camera.setViewOffset(W, H, W * 0.13, 0, W, H)
    this.camera.updateProjectionMatrix()
  }

  async open(item: Item, clone: THREE.Object3D, screen: THREE.Vector2, onClosed: () => void): Promise<InspectClip[]> {
    this.close(true)
    this.onClosed = onClosed
    // 원점 맞춤: 물건 중심을 회전 중심으로
    const box = new THREE.Box3().setFromObject(clone)
    const size = box.getSize(new THREE.Vector3())
    const center = box.getCenter(new THREE.Vector3())
    clone.position.sub(center)
    const pivot = new THREE.Group()
    pivot.add(clone)
    this.fit = (0.82 * Math.min(1, this.aspect * 1.25)) / Math.max(size.x, size.y, size.z) // 세로 화면은 폭에 맞춰 줄인다
    this.obj = pivot
    this.holder.add(pivot)
    clone.traverse((o) => {
      const m = o as THREE.Mesh
      if (m.isMesh) m.frustumCulled = false
    })
    // 진열 때 방향 그대로에서 시작해 정면 3/4 로 돈다
    this.q.setFromEuler(new THREE.Euler(0.15, 0.9, 0))
    this.qTarget.setFromEuler(new THREE.Euler(0.22, -0.55, 0))
    this.zoom = this.zoomTarget = 1
    this.rush = 0
    // 화면에서 물건이 있던 자리 → 이 카메라 앞 같은 화면 위치
    const ndc = new THREE.Vector3(screen.x, screen.y, 0.5).unproject(this.camera)
    this.from.copy(ndc.sub(this.camera.position).normalize().multiplyScalar(3)).add(this.camera.position)
    this.fromScale = 0.25
    this.fly = this.reduced ? 1 : 0
    this.flyDir = 1
    this.active = true
    // 부품 클립
    this.mixer = new THREE.AnimationMixer(clone)
    this.actions.clear()
    let clips: THREE.AnimationClip[] = []
    let specs: ClipSpec[] = []
    if (item.kit) {
      clips = clipsFor(item.kit, item.variant)
      specs = clipSpecs(item.spec)
      if (!specs.length) specs = clips.map((c) => ({ name: c.name, trigger: 'click' as const }))
    } else {
      const f = FEATURES.find((x) => x.key === item.feature)
      if (f) {
        clips = (await loadRep(f.model)).animations
        const plan = f.clips
        specs = [
          ...(plan.toggle ? [{ name: plan.toggle.clip, trigger: 'toggle' as const }] : []),
          ...[...(plan.click ?? []), ...(plan.hoverOnce ?? []), ...(plan.hoverLoop ?? [])].map((n) => ({ name: n, trigger: 'click' as const })),
        ]
      }
    }
    const out: InspectClip[] = []
    specs.forEach((spec) => {
      const clip = clips.find((c) => c.name === spec.name)
      if (!clip || !this.mixer) return
      const a = this.mixer.clipAction(clip)
      a.setLoop(THREE.LoopOnce, 1)
      a.clampWhenFinished = spec.trigger === 'toggle'
      this.actions.set(spec.name, { a, spec, on: false })
      out.push({ ...spec, label: clipLabel(spec.name), duration: clip.duration }) // 화면 글자는 영어만 — 클립 이름의 동작 부분을 쓴다
    })
    return out
  }

  play(name: string) {
    const e = this.actions.get(name)
    if (!e) return false
    if (e.spec.trigger === 'toggle') {
      e.on = !e.on
      if (!e.a.isRunning() && !e.a.paused && e.on) e.a.reset()
      e.a.paused = false
      e.a.timeScale = e.on ? 1 : -1
      if (!e.on && e.a.time <= 0) e.a.time = e.a.getClip().duration
      e.a.play()
    } else {
      e.a.reset().play()
    }
    return e.on
  }

  reset() {
    this.qTarget.setFromEuler(new THREE.Euler(0.22, -0.55, 0))
    this.zoomTarget = 1
    this.actions.forEach((e) => {
      e.on = false
      e.a.stop()
    })
  }

  rotate(dx: number, dy: number) {
    const r = new THREE.Quaternion()
      .setFromAxisAngle(new THREE.Vector3(0, 1, 0), dx * 0.008)
      .multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), dy * 0.008))
    this.qTarget.premultiply(r)
  }

  zoomBy(f: number) {
    this.zoomTarget = THREE.MathUtils.clamp(this.zoomTarget * f, 0.6, 2.4)
  }

  setRush(v: number) {
    this.rush = v
  }
  // 물건 중심의 화면 위치 (0~1, 왼쪽 위 기준) — 빨려 들어가는 점
  screenCenter() {
    const p = new THREE.Vector3(0, 0, 0).project(this.camera)
    return new THREE.Vector2(p.x * 0.5 + 0.5, 0.5 - p.y * 0.5)
  }

  // 닫기 — 제자리로 날아간 뒤 onClosed (instant 면 바로)
  close(instant = false) {
    if (!this.active) return
    if (instant || this.reduced) return this.finish()
    this.flyDir = -1
  }

  private finish() {
    if (this.obj) {
      this.holder.remove(this.obj)
      // 복제본은 키트 지오메트리·재질을 공유한다 — 해제하지 않는다
    }
    this.mixer?.stopAllAction()
    this.mixer = null
    this.obj = null
    this.active = false
    const cb = this.onClosed
    this.onClosed = null
    cb?.()
  }

  update(dt: number) {
    if (!this.active || !this.obj) return
    this.mixer?.update(dt)
    this.fly = THREE.MathUtils.clamp(this.fly + this.flyDir * dt * 2.6, 0, 1)
    if (this.flyDir < 0 && this.fly <= 0) return this.finish()
    const t = easeInOut(this.fly)
    const k = 1 - Math.exp(-10 * dt)
    this.q.slerp(this.qTarget, k)
    this.zoom += (this.zoomTarget - this.zoom) * k
    this.holder.quaternion.copy(this.q)
    const r2 = this.rush * this.rush
    if (r2 > 0) this.holder.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), r2 * 1.1))
    const target = new THREE.Vector3(0, 0, r2 * 1.6)
    this.holder.position.lerpVectors(this.from, target, t)
    this.holder.scale.setScalar(THREE.MathUtils.lerp(this.fromScale, 1, t) * this.fit * this.zoom * (1 + r2 * 2.2))
  }

  dispose() {
    this.envTex.dispose()
  }
}

function easeInOut(t: number) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2
}

function clipLabel(name: string) {
  const action = name.split(/[:.]/).pop() ?? name
  return action.replace(/_/g, ' ')
}
