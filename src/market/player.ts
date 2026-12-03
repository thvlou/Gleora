import * as THREE from 'three'

import type { Input } from './input.ts'
import { EYE, RADIUS, type Box } from './layout.ts'

// 1인칭 보행 — 프레임레이트와 무관한 가속·감속, 바닥 높이 고정, 원(반경 0.3 m) 대 상자 충돌.
const SPEED = 1.9 // m/s (걷기)
const ACCEL = 9 // 1/s
const LOOK = 0.0032 // rad/px
const PITCH = 0.85 // 위아래 한계 (rad)
const TURN = 2.1 // 방향키 좌우 회전 (rad/s)
const TILT = 1.2 // 방향키 위아래 (rad/s)

export class Player {
  pos = new THREE.Vector2(0, 0) // x, z
  vel = new THREE.Vector2()
  yaw = 0 // 0 = -Z 를 본다
  pitch = 0
  colliders: Box[] = []
  eye = EYE
  lookScale = 1
  private turn = new THREE.Vector2() // 방향키 회전 속도 (부드럽게 붙고 떨어진다)

  set(x: number, z: number, yaw: number, pitch = 0) {
    this.pos.set(x, z)
    this.vel.set(0, 0)
    this.yaw = yaw
    this.pitch = pitch
  }

  update(dt: number, input: Input) {
    const l = input.takeLook()
    this.yaw -= l.x * LOOK * this.lookScale
    this.pitch = THREE.MathUtils.clamp(this.pitch - l.y * LOOK * this.lookScale, -PITCH, PITCH)
    const [lx, ly] = input.lookAxis()
    const kt = 1 - Math.exp(-12 * dt)
    this.turn.x += (lx * TURN - this.turn.x) * kt
    this.turn.y += (ly * TILT - this.turn.y) * kt
    this.yaw -= this.turn.x * dt
    this.pitch = THREE.MathUtils.clamp(this.pitch - this.turn.y * dt, -PITCH, PITCH)
    const [f, s] = input.axis()
    // 바라보는 방향 기준 → 월드 (x, z)
    const sin = Math.sin(this.yaw)
    const cos = Math.cos(this.yaw)
    const tx = (-sin * f + cos * s) * SPEED
    const tz = (-cos * f - sin * s) * SPEED
    const k = 1 - Math.exp(-ACCEL * dt)
    this.vel.x += (tx - this.vel.x) * k
    this.vel.y += (tz - this.vel.y) * k
    if (Math.abs(this.vel.x) < 1e-4 && Math.abs(this.vel.y) < 1e-4) return
    this.move(this.vel.x * dt, 0)
    this.move(0, this.vel.y * dt)
  }

  private move(dx: number, dz: number) {
    this.pos.x += dx
    this.pos.y += dz
    for (let pass = 0; pass < 2; pass++) {
      for (const b of this.colliders) {
        const cx = THREE.MathUtils.clamp(this.pos.x, b.x0, b.x1)
        const cz = THREE.MathUtils.clamp(this.pos.y, b.z0, b.z1)
        const ex = this.pos.x - cx
        const ez = this.pos.y - cz
        const d2 = ex * ex + ez * ez
        if (d2 >= RADIUS * RADIUS) continue
        if (d2 > 1e-8) {
          const d = Math.sqrt(d2)
          this.pos.x = cx + (ex / d) * RADIUS
          this.pos.y = cz + (ez / d) * RADIUS
        } else {
          // 상자 안으로 파고든 경우 — 가장 가까운 면으로 밀어낸다
          const pushes = [b.x0 - RADIUS - this.pos.x, b.x1 + RADIUS - this.pos.x, b.z0 - RADIUS - this.pos.y, b.z1 + RADIUS - this.pos.y]
          const i = pushes.reduce((best, v, j) => (Math.abs(v) < Math.abs(pushes[best]) ? j : best), 0)
          if (i < 2) this.pos.x += pushes[i]
          else this.pos.y += pushes[i]
        }
      }
    }
  }

  apply(camera: THREE.PerspectiveCamera) {
    camera.position.set(this.pos.x, this.eye, this.pos.y)
    camera.rotation.set(this.pitch, this.yaw, 0, 'YXZ')
  }

  inside(b: Box) {
    return this.pos.x >= b.x0 && this.pos.x <= b.x1 && this.pos.y >= b.z0 && this.pos.y <= b.z1
  }
}
