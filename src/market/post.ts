import * as THREE from 'three'
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js'
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js'
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js'
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js'

// 화면 마감 — 크림빛 들뜬 암부, 아주 약한 방사형 색수차·그레인·비네트.
// 색수차는 가장자리만, 글자(UI)는 DOM 이라 영향을 받지 않는다. dim 은 물건 검사 때 뒤 장면을 가라앉힌다.
export const GRADE_DEFAULT = { tint: [1.02 * 0.95, 0.95, 0.95 * 0.95] as [number, number, number], lift: [0.045, 0.04, 0.03] as [number, number, number] }

const Grade = {
  uniforms: {
    tDiffuse: { value: null },
    time: { value: 0 },
    grain: { value: 0.03 },
    ca: { value: 0.0025 },
    vignette: { value: 0.38 },
    dim: { value: 0 },
    fade: { value: 0 },
    fadeColor: { value: new THREE.Color(0.93, 0.9, 0.84) },
    // 색감 (곱하기·더하기). 골목 기본값 = 따뜻한 필름 톤, 가게마다 themes.ts 의 grade 로 바꾼다
    tint: { value: new THREE.Vector3(...GRADE_DEFAULT.tint) },
    lift: { value: new THREE.Vector3(...GRADE_DEFAULT.lift) },
    // 사이트로 빨려 들어가는 전환 (0 = 평소, 1 = 끝). center 는 빨려 들어가는 점 (uv)
    warp: { value: 0 },
    warpCenter: { value: new THREE.Vector2(0.5, 0.5) },
    // 선명도 (언샤프 마스크 세기) — MSAA 와 안개로 무뎌진 윤곽을 살짝 되살린다
    sharpen: { value: 0.22 },
    texel: { value: new THREE.Vector2(1 / 1440, 1 / 900) },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float time, grain, ca, vignette, dim, fade, warp, sharpen;
    uniform vec3 fadeColor, tint, lift;
    uniform vec2 warpCenter, texel;
    varying vec2 vUv;
    float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
    void main() {
      vec2 d = vUv - 0.5;
      float r = dot(d, d);
      vec2 off = d * ca * r * 4.0;
      vec3 col;
      if (warp > 0.001) {
        // 한 점으로 당겨지며 방사형으로 번진다 (8번 표본). 색수차도 함께 벌어진다
        float w = warp * warp;
        vec2 dir = vUv - warpCenter;
        vec2 base = warpCenter + dir * (1.0 - 0.5 * w);
        vec3 acc = vec3(0.0);
        for (int i = 0; i < 8; i++) {
          float t = float(i) / 7.0;
          vec2 u = warpCenter + (base - warpCenter) * (1.0 - 0.42 * w * t);
          vec2 o = (u - warpCenter) * (0.004 + 0.05 * w) * t;
          acc += vec3(texture2D(tDiffuse, u - o).r, texture2D(tDiffuse, u).g, texture2D(tDiffuse, u + o).b);
        }
        col = acc / 8.0;
        col += fadeColor * w * w * 0.5 * (1.0 - smoothstep(0.0, 0.7, length(dir)));
      } else {
        col = vec3(texture2D(tDiffuse, vUv - off).r, texture2D(tDiffuse, vUv).g, texture2D(tDiffuse, vUv + off).b);
        if (sharpen > 0.0) {
          vec3 blur = (texture2D(tDiffuse, vUv + vec2(texel.x, 0.0)).rgb + texture2D(tDiffuse, vUv - vec2(texel.x, 0.0)).rgb + texture2D(tDiffuse, vUv + vec2(0.0, texel.y)).rgb + texture2D(tDiffuse, vUv - vec2(0.0, texel.y)).rgb) * 0.25;
          col += (col - blur) * sharpen;
        }
      }
      // 필름 톤: 암부를 살짝 띄우고 색을 기운다 (골목은 크림빛, 가게마다 다르게)
      col = col * tint + lift;
      col *= 1.0 - vignette * smoothstep(0.08, 0.55, r);
      // 그레인은 화면 픽셀 하나에 한 알씩 (예전엔 1920×1080 격자라 다른 해상도에서 뭉쳐 보였다)
      float g = hash(gl_FragCoord.xy + fract(time) * 91.0) - 0.5;
      col += g * grain;
      col = mix(col, col * 0.42 + fadeColor * 0.18, dim);
      col = mix(col, fadeColor, fade);
      gl_FragColor = vec4(col, 1.0);
    }
  `,
}

export type Post = {
  composer: EffectComposer
  render: RenderPass
  bloom: UnrealBloomPass
  ao: GTAOPass // 화면 공간 그늘 — 가게 안에서만 켠다 (engine)
  setScene: (scene: THREE.Scene) => void
  grade: ShaderPass
  samples: number
  setSamples: (n: number) => void
  setSize: (w: number, h: number) => void
}

// 렌더러의 antialias 는 화면(캔버스)에 바로 그릴 때만 듣는다. 장면은 컴포저의 중간 버퍼에 그려지므로
// 그 버퍼에 MSAA(samples)를 직접 켜야 가장자리 계단이 사라진다.
export function createPost(renderer: THREE.WebGLRenderer, scene: THREE.Scene, camera: THREE.Camera, samples = 4): Post {
  const size = renderer.getDrawingBufferSize(new THREE.Vector2())
  const target = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType, samples })
  target.texture.name = 'EffectComposer.rt1'
  const composer = new EffectComposer(renderer, target)
  const render = new RenderPass(scene, camera)
  const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.32, 0.55, 0.92)
  const out = new OutputPass()
  const grade = new ShaderPass(Grade)
  // 화면 공간 AO (GTAO) — 물건·재고 사이 틈과 선반에 닿는 자리에 그늘을 넣는다. 장면을 한 번 더 그리므로(법선) 가게에서만 켠다.
  // 반 해상도로 계산해 부드럽게 한 뒤 곱한다
  const ao = new GTAOPass(scene, camera, Math.max(1, size.x >> 1), Math.max(1, size.y >> 1))
  ao.updateGtaoMaterial({ radius: 0.32, distanceExponent: 1.2, thickness: 1.0, scale: 1.15, samples: 8, screenSpaceRadius: false })
  ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, radiusExponent: 1.4, rings: 2, samples: 8 })
  ao.blendIntensity = 0.9
  ao.enabled = false
  // 빛줄기·유리·접촉 그림자처럼 비치는 면은 그늘 계산(법선·깊이 패스)에서 뺀다 — 안 빼면 빛줄기 모양대로 회색 띠가 생긴다
  const aoHide = ao as unknown as { _visibilityCache: THREE.Object3D[]; _overrideVisibility: () => void }
  const baseHide = aoHide._overrideVisibility.bind(ao)
  aoHide._overrideVisibility = () => {
    baseHide()
    ao.scene.traverse((o) => {
      const m = (o as THREE.Mesh).material as THREE.Material | undefined
      if (o.visible && (o as THREE.Mesh).isMesh && m && !Array.isArray(m) && (m.transparent || !m.depthWrite)) {
        o.visible = false
        aoHide._visibilityCache.push(o)
      }
    })
  }
  composer.addPass(render)
  composer.addPass(ao)
  composer.addPass(bloom)
  composer.addPass(out)
  composer.addPass(grade)
  const post: Post = {
    composer,
    render,
    bloom,
    ao,
    setScene(sc) {
      render.scene = sc
      ao.scene = sc
    },
    grade,
    samples,
    // 느린 기기에서 단계적으로 낮출 때. 버퍼를 버리면 다음 프레임에 새 샘플 수로 다시 만든다.
    setSamples(n) {
      post.samples = n
      for (const t of [composer.renderTarget1, composer.renderTarget2]) {
        t.samples = n
        t.dispose()
      }
    },
    setSize(w, h) {
      // 컴포저는 만들 때의 픽셀 비율을 기억하므로, 렌더러 비율이 바뀌면 같이 맞춘다
      composer.setPixelRatio(renderer.getPixelRatio())
      composer.setSize(w, h)
      const p = renderer.getPixelRatio()
      ao.setSize(Math.max(1, Math.round((w * p) / 2)), Math.max(1, Math.round((h * p) / 2))) // 컴포저가 전체 해상도로 맞춘 것을 반으로 되돌린다
      bloom.resolution.set(w / 2, h / 2)
      const px = renderer.getPixelRatio()
      grade.uniforms.texel.value.set(1 / Math.max(1, w * px), 1 / Math.max(1, h * px))
    },
  }
  return post
}
