import * as THREE from 'three'

import displayFont from '../assets/fonts/anton/anton-latin-400-normal.woff2?url'
import { anisotropy } from './kits.ts'

// 장면 조립 도구 — 인스턴싱, 간판 텍스처, 결정적 난수.

// 같은 변형을 여러 번 놓을 때: 하위 메시마다 InstancedMesh 하나 (그리기 호출 = 메시 수).
export function instanced(src: THREE.Object3D, mats: THREE.Matrix4[], opts: { shadow?: boolean } = {}): THREE.Group {
  const g = new THREE.Group()
  if (!mats.length) return g
  src.updateMatrixWorld(true)
  const inv = new THREE.Matrix4().copy(src.matrixWorld).invert()
  src.traverse((o) => {
    const m = o as THREE.Mesh
    if (!m.isMesh) return
    const local = new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld)
    const im = new THREE.InstancedMesh(m.geometry, m.material, mats.length)
    const tmp = new THREE.Matrix4()
    mats.forEach((w, i) => im.setMatrixAt(i, tmp.multiplyMatrices(w, local)))
    im.instanceMatrix.needsUpdate = true
    // userData.noShadow: 그림자를 주고받지 않는 메시 (구운 바닥 접촉 그림자 평면)
    im.castShadow = (opts.shadow ?? true) && !m.userData.noShadow
    im.receiveShadow = !m.userData.noShadow
    im.renderOrder = m.renderOrder
    im.computeBoundingSphere()
    im.name = m.name
    g.add(im)
  })
  return g
}

export function place(x: number, y: number, z: number, rotY = 0, s = 1): THREE.Matrix4 {
  return new THREE.Matrix4().compose(
    new THREE.Vector3(x, y, z),
    new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), rotY),
    new THREE.Vector3(s, s, s),
  )
}

// 문자열 → 0..1 결정적 난수열 (같은 id 는 언제나 같은 배치)
export function seeded(key: string) {
  let h = 2166136261
  for (let i = 0; i < key.length; i++) h = Math.imul(h ^ key.charCodeAt(i), 16777619)
  return () => {
    h += 0x6d2b79f5
    let t = h
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

let fontReady: Promise<void> | null = null
export function loadSignFont() {
  if (!fontReady) {
    // Anton (SIL OFL) — 간판 글자. 크기 보정은 index.css 의 @font-face 와 같게
    const face = new FontFace('Gleora Display', `url(${displayFont})`, { weight: '400 900', sizeAdjust: '77%' } as FontFaceDescriptors)
    fontReady = face.load().then((f) => {
      document.fonts.add(f)
    }).catch(() => {})
  }
  return fontReady
}

// 가게 간판 — 바랜 크림 법랑판에 Gleora 빨강보다 조금 바랜 붉은 글자, 녹·얼룩·긁힘
export function signTexture(word: string, seed: string) {
  const W = 1024
  const H = 512
  const c = document.createElement('canvas')
  c.width = W
  c.height = H
  const g = c.getContext('2d')!
  const rnd = seeded(seed)
  g.fillStyle = '#e6dcc4'
  g.fillRect(0, 0, W, H)
  // 얼룩
  for (let i = 0; i < 70; i++) {
    const x = rnd() * W
    const y = rnd() * H
    const r = 20 + rnd() * 120
    const grd = g.createRadialGradient(x, y, 0, x, y, r)
    grd.addColorStop(0, `rgba(${110 + rnd() * 40},${80 + rnd() * 30},${40},${0.05 + rnd() * 0.1})`)
    grd.addColorStop(1, 'rgba(0,0,0,0)')
    g.fillStyle = grd
    g.fillRect(x - r, y - r, r * 2, r * 2)
  }
  // 글자
  g.fillStyle = '#b3201c'
  g.textAlign = 'center'
  g.textBaseline = 'middle'
  let size = 360
  g.font = `700 ${size}px 'Gleora Display', Impact, sans-serif`
  while (g.measureText(word).width > W * 0.8 && size > 120) {
    size -= 10
    g.font = `700 ${size}px 'Gleora Display', Impact, sans-serif`
  }
  g.save()
  g.translate(W / 2, H / 2 + size * 0.04)
  g.scale(1, 1.08)
  g.fillText(word, 0, 0)
  g.restore()
  // 글자 칠이 벗겨진 자리
  g.globalCompositeOperation = 'destination-out'
  for (let i = 0; i < 900; i++) {
    g.fillStyle = `rgba(0,0,0,${0.2 + rnd() * 0.6})`
    g.fillRect(rnd() * W, rnd() * H, 1 + rnd() * 5, 1 + rnd() * 3)
  }
  g.globalCompositeOperation = 'destination-over'
  g.fillStyle = '#e6dcc4'
  g.fillRect(0, 0, W, H)
  g.globalCompositeOperation = 'source-over'
  // 가장자리 녹·때
  const edge = g.createLinearGradient(0, 0, 0, H)
  edge.addColorStop(0, 'rgba(90,55,25,0.35)')
  edge.addColorStop(0.12, 'rgba(90,55,25,0)')
  edge.addColorStop(0.85, 'rgba(90,55,25,0)')
  edge.addColorStop(1, 'rgba(70,40,20,0.45)')
  g.fillStyle = edge
  g.fillRect(0, 0, W, H)
  for (let i = 0; i < 40; i++) {
    g.strokeStyle = `rgba(60,40,20,${0.1 + rnd() * 0.2})`
    g.lineWidth = 1
    g.beginPath()
    const x = rnd() * W
    const y = rnd() * H
    g.moveTo(x, y)
    g.lineTo(x + (rnd() - 0.5) * 200, y + (rnd() - 0.5) * 40)
    g.stroke()
  }
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  t.anisotropy = anisotropy()
  return t
}

// 키트가 없을 때 쓰는 단색 재질 (개발 중 대체용)
export function plainMat(color: number, rough = 0.85, metal = 0) {
  return new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal })
}

// 가게 위·뒤 건물 벽 — 바랜 회반죽, 빗물 자국, 창(어두운 유리·덧창). 원경이라 텍스처 한 장으로 충분하다.
export function facadeTexture(seed: string) {
  const W = 512
  const H = 512
  const c = document.createElement('canvas')
  c.width = W
  c.height = H
  const g = c.getContext('2d')!
  const rnd = seeded(seed)
  g.fillStyle = '#cbbfa6'
  g.fillRect(0, 0, W, H)
  for (let i = 0; i < 120; i++) {
    const x = rnd() * W
    const w = 4 + rnd() * 30
    const grd = g.createLinearGradient(0, 0, 0, H)
    grd.addColorStop(0, `rgba(90,70,50,${0.04 + rnd() * 0.08})`)
    grd.addColorStop(1, 'rgba(90,70,50,0)')
    g.fillStyle = grd
    g.fillRect(x, rnd() * H * 0.5, w, H)
  }
  // 창 두 개 (한 층 = 텍스처 한 장 높이의 절반)
  for (const [x, y] of [[90, 120], [330, 120], [90, 370], [330, 370]]) {
    if (rnd() < 0.25) continue
    g.fillStyle = '#5b4a39'
    g.fillRect(x - 6, y - 6, 112, 92)
    g.fillStyle = rnd() < 0.5 ? '#3a352f' : '#6f7069'
    g.fillRect(x, y, 100, 80)
    g.strokeStyle = '#8a7a63'
    g.lineWidth = 4
    g.strokeRect(x, y, 100, 80)
    g.beginPath()
    g.moveTo(x + 50, y)
    g.lineTo(x + 50, y + 80)
    g.stroke()
  }
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  t.anisotropy = anisotropy()
  return t
}
