import * as THREE from 'three'
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'

// Blender 키트(src/assets/market/<kit>.glb + .json manifest)를 필요할 때만 불러온다.
// 가게 단위 지연 로딩 — import.meta.glob 의 lazy URL 로더라 번들에 미리 들어가지 않는다.

export type ClipSpec = { name: string; trigger: 'click' | 'toggle'; label?: string }
export type Variant = {
  node: string
  size: [number, number, number] // [폭, 높이, 깊이] m
  parts: string[]
  clips: (ClipSpec | string)[]
  label?: string
  role?: 'item' | 'hero' | 'prop'
  display?: string[]
}
export type Manifest = { kit: string; variants: Variant[] }

const glbs = import.meta.glob('../assets/market/*.glb', { query: '?url', import: 'default' }) as Record<string, () => Promise<string>>
const manifests = import.meta.glob('../assets/market/*.json', { import: 'default' }) as Record<string, () => Promise<Manifest>>

const key = (kit: string, ext: string) => `../assets/market/${kit}.${ext}`
export const hasKit = (kit: string) => key(kit, 'glb') in glbs && key(kit, 'json') in manifests

export type Kit = { name: string; gltf: GLTF; manifest: Manifest; variants: Map<string, Variant> }

const loader = new GLTFLoader()
const cache = new Map<string, Promise<Kit | null>>()

// 비스듬히 보이는 바닥·선반·간판이 뭉개지지 않게 비등방 필터를 켠다 (GLB 기본값은 1).
// 엔진이 렌더러 한도를 보고 정한다.
let aniso = 4
export const anisotropy = () => aniso
export function setAnisotropy(n: number) {
  aniso = Math.max(1, n)
}
const MAP_KEYS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap', 'bumpMap'] as const
export function sharpen(root: THREE.Object3D) {
  root.traverse((o) => {
    const m = (o as THREE.Mesh).material
    if (!m) return
    for (const mat of Array.isArray(m) ? m : [m]) {
      for (const k of MAP_KEYS) {
        const t = (mat as unknown as Record<string, THREE.Texture | null>)[k]
        if (t?.isTexture && t.anisotropy !== aniso) {
          t.anisotropy = aniso
          t.needsUpdate = true
        }
      }
    }
  })
}

export function loadKit(kit: string, onProgress?: (f: number) => void): Promise<Kit | null> {
  const hit = cache.get(kit)
  if (hit) return hit
  if (!hasKit(kit)) return Promise.resolve(null)
  const p = (async () => {
    const [url, manifest] = await Promise.all([glbs[key(kit, 'glb')](), manifests[key(kit, 'json')]()])
    const gltf = await loader.loadAsync(url, (e) => e.total && onProgress?.(e.loaded / e.total))
    gltf.scene.traverse((o) => {
      const m = o as THREE.Mesh
      if (m.isMesh) {
        m.castShadow = true
        m.receiveShadow = true
      }
    })
    sharpen(gltf.scene)
    return { name: kit, gltf, manifest, variants: new Map(manifest.variants.map((v) => [v.node, v])) }
  })().catch((e) => {
    console.warn(`kit ${kit} failed`, e)
    cache.delete(kit)
    return null
  })
  cache.set(kit, p)
  return p
}

// GLTFLoader 는 노드 이름에서 . : / [ ] 를 지운다 ("PHOTO.slr" → "PHOTOslr"). 두 이름 모두로 찾는다.
export function findNode(root: THREE.Object3D, name: string) {
  return root.getObjectByName(name) ?? root.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(name)) ?? null
}

// 변형 루트를 원점(바닥 중앙)으로 되돌린 복제본. 애니메이션 노드 이름은 그대로 둔다.
export function cloneVariant(kit: Kit, node: string): THREE.Object3D | null {
  const src = findNode(kit.gltf.scene, node)
  if (!src) return null
  const c = src.clone(true)
  c.position.set(0, 0, 0)
  c.rotation.set(0, 0, 0)
  c.scale.set(1, 1, 1)
  c.updateMatrixWorld(true)
  return c
}

// 진열·배경용 정적 사본 — 같은 재질 메시를 하나로 합쳐 그리기 호출을 줄인다 (부품 애니메이션은 검사용 원본에만).
const bakeCache = new WeakMap<object, Map<string, THREE.Object3D>>()
export function bakeObject(src: THREE.Object3D): THREE.Object3D {
  src.updateMatrixWorld(true)
  const inv = new THREE.Matrix4().copy(src.matrixWorld).invert()
  const groups = new Map<THREE.Material, THREE.BufferGeometry[]>()
  src.traverse((o) => {
    const m = o as THREE.Mesh
    if (!m.isMesh || Array.isArray(m.material)) return
    let g = m.geometry.clone()
    // uv1 = 두 번째 UV (3단계: Blender 에서 구운 그늘 맵이 쓴다). 재질에 그늘 맵이 없으면 버린다
    const keepUv1 = !!(m.material as THREE.MeshStandardMaterial).aoMap && !!g.attributes.uv1
    for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal' && k !== 'uv' && !(k === 'uv1' && keepUv1)) g.deleteAttribute(k)
    if (!g.attributes.normal) g.computeVertexNormals()
    if (!g.attributes.uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2))
    if ((m.material as THREE.MeshStandardMaterial).aoMap && !g.attributes.uv1) g.setAttribute('uv1', g.attributes.uv.clone()) // 같은 재질끼리 합칠 때 속성을 맞춘다
    if (!g.index) {
      const idx = new Uint32Array(g.attributes.position.count).map((_, i) => i)
      g.setIndex(new THREE.BufferAttribute(idx, 1))
    }
    g.morphAttributes = {}
    g = g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld))
    const list = groups.get(m.material) ?? []
    list.push(g)
    groups.set(m.material, list)
  })
  const out = new THREE.Group()
  out.name = src.name
  groups.forEach((geos, mat) => {
    const merged = geos.length === 1 ? geos[0] : mergeGeometries(geos, false)
    geos.forEach((g) => g !== merged && g.dispose())
    if (!merged) return
    const mesh = new THREE.Mesh(merged, mat)
    mesh.castShadow = mesh.receiveShadow = true
    out.add(mesh)
  })
  return out
}

export function bakedVariant(kit: Kit, node: string): THREE.Object3D | null {
  let m = bakeCache.get(kit)
  if (!m) bakeCache.set(kit, (m = new Map()))
  const hit = m.get(node)
  if (hit) return hit
  const src = cloneVariant(kit, node)
  if (!src) return null
  const b = bakeObject(src)
  m.set(node, b)
  return b
}

// 변형 하나의 삼각형 수 (배경 소품을 예산 안에서만 채우려고)
const triCache = new WeakMap<Kit, Map<string, number>>()
export function variantTris(kit: Kit, node: string) {
  let m = triCache.get(kit)
  if (!m) triCache.set(kit, (m = new Map()))
  const hit = m.get(node)
  if (hit != null) return hit
  let n = 0
  findNode(kit.gltf.scene, node)?.traverse((o) => {
    const g = (o as THREE.Mesh).geometry
    if ((o as THREE.Mesh).isMesh && g) n += (g.index ? g.index.count : g.attributes.position.count) / 3
  })
  m.set(node, n)
  return n
}

export function clipsFor(kit: Kit, node: string): THREE.AnimationClip[] {
  const prefix = node + ':'
  return kit.gltf.animations.filter((a) => a.name.startsWith(prefix) || a.name.startsWith(node + '.'))
}

export function clipSpecs(v: Variant | undefined): ClipSpec[] {
  return (v?.clips ?? []).map((c) => (typeof c === 'string' ? { name: c, trigger: 'click' as const } : c))
}

// 장면을 떠날 때 GPU 자원 해제. 키트 캐시까지 비우면 다음 방문 때 다시 받는다 (브라우저 캐시는 남음).
export function disposeObject(root: THREE.Object3D) {
  const mats = new Set<THREE.Material>()
  root.traverse((o) => {
    const m = o as THREE.Mesh
    if (m.isMesh || (o as THREE.InstancedMesh).isInstancedMesh) {
      m.geometry?.dispose()
      ;(Array.isArray(m.material) ? m.material : [m.material]).forEach((x) => x && mats.add(x))
    }
  })
  mats.forEach((m) => {
    Object.values(m).forEach((v) => (v as THREE.Texture)?.isTexture && (v as THREE.Texture).dispose())
    m.dispose()
  })
}

export function releaseKit(kit: string) {
  const p = cache.get(kit)
  if (!p) return
  cache.delete(kit)
  p.then((k) => {
    if (!k) return
    bakeCache.get(k)?.forEach((o) => o.traverse((m) => (m as THREE.Mesh).geometry?.dispose()))
    bakeCache.delete(k)
    disposeObject(k.gltf.scene)
  })
}

// 기존 피쳐 대표 GLB(최장 변 2.4 정규화) — 골목 가게 앞 간판 물건
const repLoader = new GLTFLoader()
const repCache = new Map<string, Promise<GLTF>>()
export function loadRep(url: string) {
  let p = repCache.get(url)
  if (!p) {
    p = repLoader.loadAsync(url).then((g) => {
      sharpen(g.scene)
      return g
    })
    repCache.set(url, p)
  }
  return p
}
