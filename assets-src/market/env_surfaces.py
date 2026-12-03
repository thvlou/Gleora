"""env_surfaces — 가게별 벽·바닥 마감 모듈 키트 (SURF.*): 벽 7종 + 바닥 4종.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/env_surfaces.py                       # 빌드 + 내보내기 + 확인 렌더
    ... --python assets-src/market/env_surfaces.py -- --no-render        # 렌더 생략
    ... --python assets-src/market/env_surfaces.py -- --only wall_tin,floor_lino   # 내보내기 없이 확인 렌더만

치수 (THEMES.md "env_surfaces", 런타임과 약속):
- 벽: 2.0 (X) × 0.1 (Y) × 3.2 (Z) 판. 원점은 바닥 가운데. 가장 앞면이 y = -0.05 에서 -Y 를 본다.
  걸레받이·몰딩·리벳 같은 돌출부가 y = -0.05 에 닿고, 넓은 벽면은 그보다 0~16 mm 뒤에 있다(골함석은 골 꼭대기가 -0.05).
  그래서 경계 상자는 정확히 2.0 × 0.1 × 3.2 이다.
- 바닥: 2.0 × 2.0 × 0.03 판. 윗면 z = 0, 원점은 윗면 가운데.
- 런타임이 같은 판을 2 m 마다 반복한다. 텍스처(1024)는 주기 경계로 만든다. 벽은 좌우, 바닥은 상하좌우가 이어진다.
  판자·벽돌·타일·골 간격은 모두 2 m 를 나누어떨어지게 정했다.
- UV: 벽은 u = (x+1)/2, v = z/3.2 로 판 전체에 텍스처 1장이 덮인다(앞에서 투영). 바닥 윗면은 u = (x+1)/2, v = (y+1)/2.
- 재질: 모듈마다 1개, 이름 `surf <모듈 짧은 이름>`. baseColor·거칠기·노멀은 모두 JPEG 1024 다.
  거칠기는 G 채널에 넣고 Separate Color(G) 로 연결해, glTF 내보내기에서 다시 묶이지 않고 원본 JPEG 로 들어간다.
  골함석만 B 채널에 금속도 맵이 있다.
"""
import sys, math, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import bpy
from mathutils import Vector, Matrix
import market_core as m

KIT = "env_surfaces"
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NO_RENDER = "--no-render" in ARGV
ONLY = set(ARGV[ARGV.index("--only") + 1].split(",")) if "--only" in ARGV else None
SAMPLES = 32

N = 1024                      # texture size (all maps)
W, D, H = 2.0, 0.1, 3.2       # wall panel
FY = -D / 2                   # front-most plane of a wall (y = -0.05)
FT = 0.03                     # floor slab thickness
PREV = m.ROOT / "previews"
T0 = time.time()

m.reset()
bpy.context.scene.render.fps = 30


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


# ============================================================ periodic raster toolkit (numpy)

class Grid:
    """Raster over a physical rectangle wm × hm (metres). Column j ↔ x' = (j+.5)/n·wm from the left edge (u),
    row i ↔ y' = (1-(i+.5)/n)·hm from the bottom edge (v) — row 0 is the top of the image.
    wrap_y=False (walls): only left↔right must tile; True (floors): both directions tile."""

    def __init__(self, wm, hm, wrap_y=True, n=N):
        self.wm, self.hm, self.n, self.wrap_y = wm, hm, n, wrap_y
        c = (np.arange(n) + .5) / n
        self.x = (c * wm)[None, :]
        self.y = ((1 - c) * hm)[:, None]
        self.px, self.py = wm / n, hm / n
        self.X = np.broadcast_to(self.x, (n, n))
        self.Y = np.broadcast_to(self.y, (n, n))


def C(*c):
    return np.array(c, float)


def sm(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    """Colour lerp: a, b are (3,) or (n,n,3); t is (n,n) or scalar."""
    t = np.asarray(t, float)
    return a + (b - a) * (t[..., None] if t.ndim == 2 else t)


def lerp1(a, b, t):
    return a + (b - a) * t


def thr(f, frac):
    """Threshold above which `frac` of the values of f lie."""
    v = np.asarray(f).ravel()
    k = int(np.clip(v.size * (1 - frac), 0, v.size - 1))
    return np.partition(v, k)[k]


def vnoise(n, cx, cy, rng):
    """Value noise on an n×n raster with cx × cy lattice cells; periodic in both axes (quintic fade)."""
    g = rng.random((cy, cx))
    xs = np.arange(n) * (cx / n)
    ys = np.arange(n) * (cy / n)
    x0 = np.floor(xs).astype(int); y0 = np.floor(ys).astype(int)
    fx = xs - x0; fy = ys - y0
    fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    fy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    x0 %= cx; y0 %= cy
    x1 = (x0 + 1) % cx; y1 = (y0 + 1) % cy
    r0 = g[y0]; r1 = g[y1]
    top = r0[:, x0] + (r0[:, x1] - r0[:, x0]) * fx[None, :]
    bot = r1[:, x0] + (r1[:, x1] - r1[:, x0]) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def fbm(g, rng, fx, fy=None, octaves=5, gain=.5):
    """Periodic fBm, base feature size fx × fy metres; returned standardised (mean 0, std 1)."""
    fy = fx if fy is None else fy
    out = np.zeros((g.n, g.n)); amp = 1.0; tot = 0.0
    for o in range(octaves):
        cx = int(round(g.wm / fx * 2 ** o)); cy = int(round(g.hm / fy * 2 ** o))
        if min(cx, cy) > g.n // 2 and o > 0:
            break
        cx = int(np.clip(cx, 1, g.n // 2)); cy = int(np.clip(cy, 1, g.n // 2))
        nz = vnoise(g.n, cx, cy, rng)
        out += np.roll(nz, (int(rng.integers(g.n)), int(rng.integers(g.n))), (0, 1)) * amp
        tot += amp; amp *= gain
    out /= tot
    return (out - out.mean()) / (out.std() + 1e-9)


def blur(g, a, sx, sy=None):
    """Periodic gaussian blur, sigma in metres."""
    sy = sx if sy is None else sy
    kx = np.fft.rfftfreq(g.n)[None, :] * (sx / g.px)
    ky = np.fft.fftfreq(g.n)[:, None] * (sy / g.py)
    k = np.exp(-2 * np.pi ** 2 * (kx * kx + ky * ky))
    return np.fft.irfft2(np.fft.rfft2(a) * k, s=a.shape)


def voronoi(g, rng, fx, fy=None):
    """Periodic jittered-grid Voronoi. Returns F1, F2 (metres) and the cell id of F1."""
    fy = fx if fy is None else fy
    cx = max(2, int(round(g.wm / fx))); cy = max(2, int(round(g.hm / fy)))
    pts = rng.random((cy, cx, 2))
    X = np.broadcast_to(((np.arange(g.n) + .5) / g.n * cx)[None, :], (g.n, g.n))
    Y = np.broadcast_to(((np.arange(g.n) + .5) / g.n * cy)[:, None], (g.n, g.n))
    ci = np.floor(X).astype(int); cj = np.floor(Y).astype(int)
    d1 = np.full((g.n, g.n), 9.0); d2 = np.full((g.n, g.n), 9.0); ids = np.zeros((g.n, g.n), int)
    sx, sy = g.wm / cx, g.hm / cy
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            ii = ci + di; jj = cj + dj
            p = pts[jj % cy, ii % cx]
            d = np.hypot((ii + p[..., 0] - X) * sx, (jj + p[..., 1] - Y) * sy)
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            ids = np.where(closer, (jj % cy) * cx + (ii % cx), ids)
            d1 = np.minimum(d1, d)
    return d1, d2, ids


def stamp(g, arr, x0, y0, r, fn, op="max"):
    """Evaluate fn(dx, dy) (metres from (x0, y0), wrapped) in a window of radius r and combine into arr."""
    cj = x0 / g.px - .5; ci = (g.hm - y0) / g.py - .5
    rj = int(r / g.px) + 2; ri = int(r / g.py) + 2
    js = np.arange(int(math.floor(cj)) - rj, int(math.floor(cj)) + rj + 2)
    iz = np.arange(int(math.floor(ci)) - ri, int(math.floor(ci)) + ri + 2)
    if not g.wrap_y:
        iz = iz[(iz >= 0) & (iz < g.n)]
        if iz.size == 0:
            return
    dx = ((js + .5) * g.px - x0)[None, :]
    dy = ((g.hm - (iz + .5) * g.py) - y0)[:, None]
    v = fn(dx, dy)
    ix = np.ix_(iz % g.n, js % g.n)
    if op == "max":
        arr[ix] = np.maximum(arr[ix], v)
    elif op == "min":
        arr[ix] = np.minimum(arr[ix], v)
    else:
        arr[ix] = arr[ix] + v


def disc(r, soft):
    return lambda dx, dy: sm(r - np.hypot(dx, dy), -soft, soft)


def path(rng, x0, y0, ang, length, step, bend=0.0):
    """Gently curving polyline (metres)."""
    pts = []
    x, y, a = x0, y0, ang
    for _ in range(max(2, int(length / step))):
        pts.append((x, y))
        a += rng.normal(0, bend)
        x += math.cos(a) * step; y += math.sin(a) * step
    return pts


def stroke(g, arr, pts, r, val=1.0):
    soft = .6 * min(g.px, g.py)
    f = lambda dx, dy: val * sm(r - np.hypot(dx, dy), -soft, soft)
    for (x0, y0) in pts:
        stamp(g, arr, x0, y0, r + 2 * soft, f)


def band(z, z0, z1, soft=.0012):
    """1 inside [z0, z1] with soft edges."""
    return sm(z, z0 - soft, z0 + soft) * (1 - sm(z, z1 - soft, z1 + soft))


def wrapd(g, x, x0, period):
    return np.abs((x - x0 + period / 2) % period - period / 2)


def normal_map(g, h, strength=1.0):
    """Tangent-space normal map (OpenGL / glTF: +X = +u, +Y = +v) from a height field in metres."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * g.px)
    dv = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * g.py)
    if not g.wrap_y:
        dv[0] = (h[0] - h[1]) / g.py
        dv[-1] = (h[-2] - h[-1]) / g.py
    nx, ny = -dx * strength, -dv * strength
    ln = np.sqrt(nx * nx + ny * ny + 1)
    return np.stack([nx / ln, ny / ln, 1 / ln], -1) * .5 + .5


def seam_report(name, g, arrs):
    """Edge-difference / typical neighbour difference (≈1 means no visible seam)."""
    out = []
    for lab, a in arrs:
        a = a.mean(-1) if a.ndim == 3 else a
        inner = np.abs(np.diff(a, axis=1)).mean() + 1e-9
        rx = np.abs(a[:, 0] - a[:, -1]).mean() / inner
        s = f"{lab} x {rx:.2f}"
        if g.wrap_y:
            innery = np.abs(np.diff(a, axis=0)).mean() + 1e-9
            s += f" y {np.abs(a[0] - a[-1]).mean() / innery:.2f}"
        out.append(s)
    log("SEAM", name, " | ".join(out))


# ============================================================ materials

def _img(name, arr, non_color=False, quality=90):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False)
    rgba = np.ones((h, w, 4), np.float32)
    if arr.ndim == 2:
        rgba[..., :3] = arr[..., None]
    else:
        rgba[..., :3] = arr
    img.pixels.foreach_set(np.flipud(np.clip(rgba, 0, 1)).ravel())
    img.filepath_raw = str(m.TEX_DIR / f"{name}.jpg")
    img.file_format = "JPEG"
    img.save(quality=quality)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def surf_mat(short, alb, rough, nrm, metal=None):
    """glTF-friendly PBR material. Roughness sits in G (and R) of one JPEG, metallic (optional) in B:
    wired through Separate Color so the exporter can embed the JPEG as the metallicRoughness map as-is."""
    tag = f"surf_{short}"
    mt = bpy.data.materials.new(f"surf {short}")
    mt.use_nodes = True
    nt = mt.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ia = nt.nodes.new("ShaderNodeTexImage"); ia.image = _img(f"{tag}_albedo", alb, quality=90)
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    rq = np.clip(rough, .04, 1)
    # Roughness (G) and Metallic (B) must both come from this one image, else the glTF exporter fills B itself
    # and re-packs the map as PNG. Non-metals store plain grayscale (no JPEG chroma error) and wire
    # Metallic = B × 0, which the exporter writes as metallicFactor 0 while keeping the original JPEG.
    rm = np.stack([rq, rq, rq if metal is None else np.clip(metal, 0, 1)], -1)
    ir = nt.nodes.new("ShaderNodeTexImage"); ir.image = _img(f"{tag}_orm", rm, True, quality=88)
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(ir.outputs["Color"], sp.inputs["Color"])
    nt.links.new(sp.outputs["Green"], bs.inputs["Roughness"])
    if metal is None:
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.0
        nt.links.new(sp.outputs["Blue"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], bs.inputs["Metallic"])
    else:
        nt.links.new(sp.outputs["Blue"], bs.inputs["Metallic"])
    inn = nt.nodes.new("ShaderNodeTexImage"); inn.image = _img(f"{tag}_normal", nrm, True, quality=92)
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
    nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    mt.diffuse_color = (*np.clip(alb.reshape(-1, 3).mean(0), 0, 1), 1)
    return mt


def finish(short, g, alb, rough, h, strength, metal=None):
    """Clip, report seams, write a tiled albedo check image, build the material."""
    alb = np.clip(alb, 0, 1); rough = np.clip(rough, .04, 1)
    nrm = normal_map(g, h, strength)
    seam_report(short, g, [("alb", alb), ("rough", rough), ("nrm", nrm)])
    tile_check(short, g, alb, nrm)
    return surf_mat(short, alb, rough, nrm, metal)


def tile_check(short, g, alb, nrm):
    """Albedo + normal tiled (2×1 walls, 2×2 floors) at half resolution → previews/env_surfaces__tex_<short>.png."""
    a = np.concatenate([alb, nrm], 0)[::2, ::2] if not g.wrap_y else alb[::2, ::2]
    t = np.concatenate([a, a], 1)
    if g.wrap_y:
        t = np.concatenate([t, t], 0)
        nn = nrm[::2, ::2]
        t = np.concatenate([t, np.concatenate([np.concatenate([nn, nn], 1)] * 2, 0)], 1)
    h, w = t.shape[:2]
    img = bpy.data.images.new(f"tex check {short}", w, h, alpha=False)
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :3] = t
    img.pixels.foreach_set(np.flipud(rgba).ravel())
    img.filepath_raw = str(PREV / f"{KIT}__tex_{short}.png")
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


# ============================================================ mesh builder

def newell(pts):
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        x1, y1, z1 = pts[i]; x2, y2, z2 = pts[(i + 1) % len(pts)]
        nx += (y1 - y2) * (z1 + z2); ny += (z1 - z2) * (x1 + x2); nz += (x1 - x2) * (y1 + y2)
    return np.array((nx, ny, nz))


class MB:
    """Accumulates polygons for one module mesh (one material)."""

    def __init__(self):
        self.v, self.f, self.s = [], [], []

    def _add(self, pts):
        b = len(self.v)
        self.v += [tuple(float(c) for c in p) for p in pts]
        return list(range(b, b + len(pts)))

    def poly(self, pts, want=None, smooth=False):
        idx = self._add(pts)
        if want is not None and np.dot(newell(pts), want) < 0:
            idx.reverse()
        self.f.append(idx); self.s.append(smooth)

    def grid(self, rows, want=None, smooth=False):
        idx = [self._add(r) for r in rows]
        quads = [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(idx, idx[1:]) for i in range(len(a) - 1)]
        if want is not None:
            tot = sum(newell([self.v[k] for k in q]) for q in quads)
            if np.dot(tot, want) < 0:
                quads = [q[::-1] for q in quads]
        self.f += quads; self.s += [smooth] * len(quads)

    def box(self, lo, hi, skip=()):
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        F = {"-y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
             "+y": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
             "-x": [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)],
             "+x": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
             "-z": [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
             "+z": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}
        W_ = {"-y": (0, -1, 0), "+y": (0, 1, 0), "-x": (-1, 0, 0), "+x": (1, 0, 0), "-z": (0, 0, -1), "+z": (0, 0, 1)}
        for k, pts in F.items():
            if k not in skip:
                self.poly(pts, W_[k])

    def quad_y(self, x0, x1, z0, z1, y, want=(0, -1, 0)):
        self.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], want)

    def moulding(self, prof, x0=-1.0, x1=1.0, smooth=False, caps=True):
        """Profile [(y, z), ...] (bottom → front → top) extruded along X across the panel, with end caps."""
        self.grid([[(x0, y, z) for (y, z) in prof], [(x1, y, z) for (y, z) in prof]], want=(0, -1, 0), smooth=smooth)
        if caps:
            self.poly([(x0, y, z) for (y, z) in prof], want=(-1, 0, 0))
            self.poly([(x1, y, z) for (y, z) in prof], want=(1, 0, 0))

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def build(self, name, mat, parent, uvfn):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.update()
        uv = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            poly.use_smooth = self.s[poly.index]
            for li in poly.loop_indices:
                uv.data[li].uv = uvfn(me.vertices[me.loops[li].vertex_index].co)
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        o.parent = parent
        return o


def wall_uv(co):
    return ((co.x + 1) / 2, co.z / H)


def floor_uv(co):
    return ((co.x + 1) / 2, (co.y + 1) / 2)


def joints(rng, nb, lo, hi, total=W):
    w = rng.uniform(lo, hi, nb)
    j = np.concatenate([[0.0], np.cumsum(w * total / w.sum())])
    j[-1] = total
    return j


def vgroove_profile(J, yface, gw, gd, offs=None):
    """Board faces between V-grooves across x ∈ [-1, 1]. J = joints in x' (0..2); groove bottoms at the joints
    (including both panel edges, so neighbouring panels meet in a groove)."""
    pts = [(J[0] - 1, yface + gd)]
    for k in range(len(J) - 1):
        x0, x1 = J[k] - 1, J[k + 1] - 1
        yb = yface + (offs[k] if offs is not None else 0.0)
        pts += [(x0 + gw, yb), (x1 - gw, yb), (x1, yface + gd)]
    return pts


def extrude_z(mb, prof_xy, z0, z1, smooth=False):
    mb.grid([[(x, y, z0) for (x, y) in prof_xy], [(x, y, z1) for (x, y) in prof_xy]], want=(0, -1, 0), smooth=smooth)


def colbands(J, col):
    """Per-column board index and distance to the nearest joint."""
    nb = len(J) - 1
    bid = np.clip(np.searchsorted(J, col, side="right") - 1, 0, nb - 1)
    dj = np.minimum(col - J[bid], J[bid + 1] - col)
    return bid, dj


# ============================================================ walls

def wall_green_planks():
    """PHOTO — 짙은 병색 녹색 세로 판자, 칠이 벗겨진 나무. V홈 판자(기하), 걸레받이, 액자 레일."""
    short = "wall_green_planks"
    rng = np.random.default_rng(1101)
    J = joints(rng, 16, .108, .142)
    offs = rng.uniform(0, .0014, 16)
    SK, RAIL0, RAIL1 = .14, 2.30, 2.345
    FIELD = FY + .013
    # ---- texture
    g = Grid(W, H, wrap_y=False); n = g.n; X, Z = g.X, g.Y
    bid1, dj1 = colbands(J, g.x[0])
    B = np.broadcast_to(bid1[None, :], (n, n)); DJ = np.broadcast_to(dj1[None, :], (n, n))
    nb = len(J) - 1
    tone = rng.normal(0, 1, nb); ph = rng.random(nb)
    low = fbm(g, rng, .7, .7, 4); mid = fbm(g, rng, .12, .2, 4)
    brush = fbm(g, rng, .0025, .2, 3); fine = fbm(g, rng, .004, .004, 2)
    green = C(.112, .25, .182)
    paint = green * (1 + .035 * tone[B] + .035 * low + .018 * mid + .02 * brush)[..., None]
    warp = fbm(g, rng, .03, .6, 4)
    ring = .5 + .5 * np.sin(2 * np.pi * (X * 70 + warp * 1.2 + ph[B] * 7))
    wood = C(.40, .34, .27) * (.8 + .24 * ring + .05 * fine)[..., None]
    cream = C(.60, .59, .49) * (.95 + .04 * mid)[..., None]
    # flakes: few, irregular, gathered along the board edges and in the kick zone (not scattered confetti)
    edge = np.exp(-np.maximum(DJ - .004, 0) / .009)
    lowz = sm(.9 - Z, 0, .9)
    f = fbm(g, rng, .04, .07, 6, .6) + 1.6 * edge + 1.7 * lowz ** 1.6 + .4 * low
    t = thr(f[Z[:, 0] > SK], .022)
    chip = sm(f, t, t + .06)
    deep = sm(f, t + .14, t + .3)
    rim = np.clip(sm(f, t - .22, t) - chip, 0, 1)
    craze = (1 - sm(np.abs(fbm(g, rng, .01, .22, 4)), 0, .045)) * sm(fbm(g, rng, .35, .5, 3), .5, 1.5)
    groove = 1 - sm(DJ, .0032, .0062)
    alb = lerp(paint, paint * .8, rim * .55)
    alb = alb * (1 - .2 * craze)[..., None]
    alb = lerp(alb, cream, chip)
    alb = lerp(alb, wood, deep)
    # nails into the battens (painted over; a few bleed rust)
    nail = np.zeros((n, n)); rust = np.zeros((n, n))
    for zb in (.45, 1.45, 2.45, 3.08):
        for k in range(nb):
            for xx in (J[k] + .021, J[k + 1] - .021):
                x0, z0 = xx + rng.normal(0, .0015), zb + rng.normal(0, .004)
                stamp(g, nail, x0, z0, .004, disc(.0026, .0007))
                if rng.random() < .28:
                    L, w = rng.uniform(.02, .07), rng.uniform(.0012, .002)
                    a = rng.uniform(.25, .6)
                    stamp(g, rust, x0, z0, L + .004, lambda dx, dy, L=L, w=w, a=a: a * np.exp(-(dx / w) ** 2) *
                          np.clip(1 + dy / L, 0, 1) * sm(-dy, -.003, .0))
    alb = lerp(alb, alb * .7, nail * .35)
    alb = lerp(alb, C(.36, .2, .11), np.clip(rust, 0, 1) * .55)
    alb *= (1 - .45 * groove)[..., None]
    gl = sm(.4 - Z, 0, .4) * (.6 + .4 * sm(low, -1, 1))
    alb *= (1 - .16 * gl)[..., None]
    # skirting (z < .14): near-black green, kicked along the top edge
    sk = 1 - sm(Z, SK - .0015, SK + .0015)
    sf = fbm(g, rng, .012, .008, 5, .6) + 2.4 * sm(Z, .095, .14) + 1.4 * sm(.025 - Z, 0, .025)
    rows = Z[:, 0] < SK
    ts = thr(sf[rows], .05)
    schip = sm(sf, ts, ts + .1) * sk
    skc = C(.055, .083, .07) * (1 + .05 * low + .03 * mid)[..., None]
    scuff = np.zeros((n, n))
    for _ in range(22):
        stroke(g, scuff, path(rng, rng.uniform(0, W), rng.uniform(.02, .12), rng.normal(0, .08),
                              rng.uniform(.03, .14), .0015, .02), rng.uniform(.0008, .0016), rng.uniform(.25, .6))
    skc = lerp(skc, C(.20, .21, .20), scuff * .7)
    skc = lerp(skc, cream * .9, schip * .7)
    skc = lerp(skc, wood * .8, schip * sm(sf, ts + .3, ts + .45))
    alb = lerp(alb, skc, sk)
    # picture rail
    rail = band(Z, RAIL0, RAIL1)
    rf = fbm(g, rng, .015, .006, 4, .6) + 2.2 * band(Z, 2.314, 2.33, .004)
    tr = thr(rf[(Z[:, 0] > RAIL0) & (Z[:, 0] < RAIL1)], .025)
    rchip = sm(rf, tr, tr + .1) * rail
    railc = lerp(green * (1 + .02 * mid)[..., None] * .9, cream, rchip)
    alb = lerp(alb, railc, rail)
    # contact darkening under / over the trims
    ao = sm(.2 - Z, 0, .06) * (1 - sk) * .14 + band(Z, RAIL0 - .05, RAIL0, .02) * .1
    alb *= (1 - ao)[..., None]
    # ---- height (metres) & roughness
    hh = .00003 * brush + .00002 * fine + .00004 * mid + .00006 * ring * deep
    hh -= .00022 * chip + .00012 * deep + .00008 * craze
    hh += .0004 * nail
    hh = lerp1(hh, .00002 * fine - .0002 * schip, sk)
    hh = lerp1(hh, .00002 * fine - .00018 * rchip, rail)
    rough = .56 + .05 * mid + .03 * brush
    rough = lerp1(rough, .7, chip); rough = lerp1(rough, .86, deep)
    rough = lerp1(rough, .88, groove) + .08 * gl + .1 * np.clip(rust, 0, 1)
    rough = lerp1(rough, lerp1(.5 + .04 * mid, .75, schip), sk)
    rough = lerp1(rough, lerp1(.52, .72, rchip), rail)
    mat = finish(short, g, alb, rough, hh, 2.0)
    # ---- geometry
    mb = MB()
    mb.box((-1, FIELD + .006, 0), (1, .05, H), skip=("-y",))
    extrude_z(mb, vgroove_profile(J, FIELD, .004, .004, offs), SK - .01, H)
    mb.moulding([(FIELD + .004, 0), (FY, 0), (FY, SK - .015), (FY + .006, SK), (FIELD + .002, SK)])
    mb.moulding([(FIELD, RAIL0), (FY + .004, RAIL0 + .004), (FY, RAIL0 + .018), (FY + .001, RAIL1 - .012),
                 (FY + .006, RAIL1 - .002), (FIELD, RAIL1)], smooth=True)
    return short, mb, mat


def wall_white_brick():
    """GRAPHIC — 흰 회칠 벽돌 (반장 쌓기, 9장/2 m, 48켜/3.2 m) + 시멘트 걸레받이."""
    short = "wall_white_brick"
    rng = np.random.default_rng(1102)
    PL = .15                       # cement plinth height
    FIELD = FY + .008
    g = Grid(W, H, wrap_y=False); n = g.n; X, Z = g.X, g.Y
    nc, nbk = 48, 9
    ch, bl, jw = H / nc, W / nbk, .0048
    zr = g.y[:, 0]; xc = g.x[0]
    crow = np.clip(np.floor(zr / ch).astype(int), 0, nc - 1)
    lz = zr - crow * ch
    dz_row = np.minimum(lz, ch - lz)
    # head joints per course (running bond, slight wander), wrapped distance + brick id
    off = (np.arange(nc) % 2) * bl / 2 + rng.normal(0, .004, nc)
    jit = rng.normal(0, .003, (nc, nbk))
    dh = np.zeros((nc, n)); bid = np.zeros((nc, n), int)
    for c in range(nc):
        P = np.sort((off[c] + np.arange(nbk) * bl + jit[c]) % W)
        d = np.abs((xc[:, None] - P[None, :] + W / 2) % W - W / 2)
        dh[c] = d.min(1)
        left = (np.searchsorted(P, xc, side="right") - 1) % nbk
        bid[c] = c * nbk + left
    DH = dh[crow]; BID = bid[crow]
    DZ = np.broadcast_to(dz_row[:, None], (n, n))
    e = fbm(g, rng, .012, .012, 3) * .0007
    de = np.minimum(DH, DZ) + e
    mortar = 1 - sm(de, jw - .0007, jw + .0007)
    R = rng.random((nc * nbk, 4))
    # brick body under the wash
    brick = C(.57, .35, .27)
    brick = lerp(brick, C(.66, .47, .34), R[BID, 0] * .6)
    brick = lerp(brick, C(.42, .24, .19), np.clip(R[BID, 1] - .6, 0, 1) * 1.6)
    bfine = fbm(g, rng, .006, .006, 3)
    brick = brick * (1 + .06 * bfine)[..., None]
    low = fbm(g, rng, .5, .5, 4); mid = fbm(g, rng, .06, .06, 4)
    wash = C(.885, .876, .848) * (1 + .018 * low + .01 * mid)[..., None]
    # lime wash is nearly opaque: the brick only ghosts through where the coat is thin (a few bricks, rubbed
    # arrises) and in a handful of small flakes, mostly low down
    thin = np.clip(.05 + .1 * np.clip(R[BID, 2] - .55, 0, 1) * 2.2 + .07 * sm(fbm(g, rng, .09, .09, 4), .3, 1.8)
                   + .05 * (1 - sm(de - jw, 0, .004)), 0, .3) * (.6 + .4 * sm(bfine, -1, 1.5))
    flake_f = fbm(g, rng, .035, .03, 5, .6) + .8 * sm(1.4 - Z, 0, 1.4) + .7 * (1 - sm(de - jw, 0, .006))
    tf = thr(flake_f[Z[:, 0] > PL], .005)
    flake = sm(flake_f, tf, tf + .1)
    pits = sm(fbm(g, rng, .0025, .0025, 2), 2.0, 2.6)
    bface = lerp(wash * (1 + .025 * (R[BID, 1] - .5))[..., None], brick * 1.08, np.clip(thin + .85 * flake, 0, 1))
    bface = lerp(bface, wash * 1.01, pits * .5)
    mortc = lerp(C(.64, .63, .60), wash * .965, .85 + .1 * mid) * (1 + .04 * fbm(g, rng, .003, .003, 2))[..., None]
    alb = lerp(bface, mortc, mortar)
    # faint run-off streaks and low grime
    streak = sm(fbm(g, rng, .008, .5, 4), 1.2, 2.4) * sm(fbm(g, rng, .25, 3.2, 2), .3, 1.3)
    alb *= (1 - .06 * streak)[..., None]
    gl = sm(.55 - Z, 0, .4) * (.55 + .45 * sm(low, -1.2, 1.2))
    alb *= (1 - .1 * gl)[..., None]
    # cement plinth, painted grey
    pl = 1 - sm(Z, PL - .0015, PL + .0015)
    pf = fbm(g, rng, .01, .01, 5, .6) + 2.6 * sm(Z, .12, .15)
    tp = thr(pf[Z[:, 0] < PL], .05)
    pchip = sm(pf, tp, tp + .12) * pl
    plc = C(.46, .46, .44) * (1 + .022 * low + .025 * mid + .03 * bfine)[..., None]
    scuff = np.zeros((n, n))
    for _ in range(18):
        stroke(g, scuff, path(rng, rng.uniform(0, W), rng.uniform(.02, .13), rng.normal(0, .1),
                              rng.uniform(.03, .12), .0015, .02), rng.uniform(.0008, .0016), rng.uniform(.25, .55))
    plc = lerp(plc, C(.25, .25, .24), scuff * .55)
    plc = lerp(plc, C(.58, .57, .53), pchip * .8)
    alb = lerp(alb, plc, pl)
    alb *= (1 - .1 * sm(PL + .06 - Z, 0, .06) * (1 - pl))[..., None]
    # height
    pillow = .0012 * sm(de - jw, 0, .007)
    hb = pillow + .0004 * (R[BID, 3] - .5) + .00012 * bfine - .0004 * pits - .0012 * flake * .4
    hm = -.0035 + .0002 * fbm(g, rng, .002, .002, 2)
    hh = lerp1(hb, hm, mortar)
    hh = lerp1(hh, .00015 * mid + .00006 * bfine - .0005 * pchip, pl)
    rough = lerp1(.9 + .03 * mid, .95, mortar)
    rough = lerp1(rough, .84, flake)
    rough = lerp1(rough, .74 + .04 * low + .1 * pchip - .1 * scuff, pl)
    mat = finish(short, g, alb, rough, hh, 1.6)
    mb = MB()
    mb.box((-1, FIELD, 0), (1, .05, H), skip=())
    mb.moulding([(FIELD, 0), (FY, 0), (FY, PL - .006), (FY + .003, PL), (FIELD, PL)])
    return short, mb, mat


def wall_mint_tile():
    """WEB — 위는 연민트 회벽, 아래 1.1 m 는 크림색 정사각 타일(15.4 cm, 13장/2 m) + 녹색 갓 타일."""
    short = "wall_mint_tile"
    rng = np.random.default_rng(1103)
    ts = W / 13; TT = 7 * ts               # tile top ≈ 1.077
    CAP0, CAP1 = TT - .002, 1.10
    TILE_Y, PLAST_Y = FY + .002, FY + .010
    g = Grid(W, H, wrap_y=False); n = g.n; X, Z = g.X, g.Y
    low = fbm(g, rng, .5, .5, 4); mid = fbm(g, rng, .05, .05, 4); fine = fbm(g, rng, .002, .002, 2)
    # ---- tiles
    ti = np.floor(X / ts).astype(int) % 13; tj = np.clip(np.floor(Z / ts).astype(int), 0, 6)
    tid = ti + 13 * tj
    lx = X - np.floor(X / ts) * ts; lz = Z - np.floor(Z / ts) * ts
    de = np.minimum(np.minimum(lx, ts - lx), np.minimum(lz, ts - lz))
    gj = .0022
    grout = 1 - sm(de, gj - .0005, gj + .0005)
    R = rng.random((13 * 7, 6))
    cream = C(.885, .845, .715)
    tc = cream * (1 + .03 * (R[tid, 0] - .5) * 2)[..., None]
    tc = lerp(tc, C(.90, .86, .76), (R[tid, 1] > .93) * .8)        # odd replacement tiles
    tc = lerp(tc, C(.87, .82, .69), (R[tid, 1] < .12) * .6)
    tc *= (1 + .012 * mid + .006 * fine)[..., None]
    d1, d2, _ = voronoi(g, rng, .011, .011)
    craze = (1 - sm(d2 - d1, 0, .0006)) * (R[tid, 2] < .22) * sm(fbm(g, rng, .08, .08, 3), -.2, .8)
    tc = lerp(tc, C(.62, .57, .47), craze * .35)
    # chipped corners on a few tiles, one cracked tile
    chip = np.zeros((n, n))
    for _ in range(4):
        i0, j0 = rng.integers(0, 13), rng.integers(0, 4)
        cx, cz = i0 * ts + rng.choice([0, ts]), j0 * ts + rng.choice([0, ts])
        rr = rng.uniform(.004, .008)
        stamp(g, chip, cx, cz, rr * 1.6, lambda dx, dy, rr=rr: sm(rr * (1 + .3 * np.sin(np.arctan2(dy, dx) * 5))
                                                                 - np.hypot(dx, dy), -.0006, .0006))
    crack = np.zeros((n, n))
    ci, cj = rng.integers(0, 13), rng.integers(1, 4)
    stroke(g, crack, path(rng, ci * ts + .02, cj * ts + .01, rng.uniform(.6, 1.2), ts * 1.1, .0008, .03),
           .0005, 1.0)
    crack *= (tid == ci + 13 * cj)
    groutc = C(.73, .72, .68) * (1 + .04 * fine)[..., None] * (1 - .13 * sm(.35 - Z, 0, .35) - .05 * sm(mid, 0, 2))[..., None]
    tile = lerp(tc, groutc, grout)
    tile = lerp(tile, C(.80, .74, .62), chip)
    tile = lerp(tile, C(.35, .32, .28), crack * .7)
    # ---- cap (glazed bullnose, joints every tile)
    cap = band(Z, CAP0, CAP1, .0008)
    capc = C(.29, .50, .42) * (1 + .03 * low + .015 * mid)[..., None]
    cj_ = 1 - sm(wrapd(g, X, 0, ts), .0012, .0022)
    capc = lerp(capc, groutc, cj_)
    # ---- plaster
    pc = C(.68, .835, .75) * (1 + .01 * low + .006 * mid + .006 * fine)[..., None]
    pd1, pd2, _ = voronoi(g, rng, .25, .25)
    hair = (1 - sm(pd2 - pd1 + .01 * fbm(g, rng, .02, .02, 3), 0, .0014)) * sm(fbm(g, rng, .3, .3, 3), 1.3, 1.9)
    pc = lerp(pc, C(.55, .62, .58), hair * .45)
    scuff = np.zeros((n, n))
    for _ in range(9):
        stroke(g, scuff, path(rng, rng.uniform(0, W), rng.uniform(1.13, 1.45), rng.normal(0, .06),
                              rng.uniform(.04, .16), .0015, .015), rng.uniform(.001, .0025), rng.uniform(.15, .35))
    pc = lerp(pc, C(.45, .50, .48), scuff)
    pc *= (1 - .05 * sm(1.13 - Z, 0, .03) - .03 * sm(Z, 2.7, 3.2) * sm(low, -1, 1))[..., None]
    tile_m = 1 - sm(Z, CAP0 - .0012, CAP0 + .0012)
    plast_m = sm(Z, CAP1 - .0012, CAP1 + .0012)
    alb = pc
    alb = lerp(alb, capc, cap)
    alb = lerp(alb, tile, tile_m)
    alb *= (1 - .07 * band(Z, CAP0 - .03, CAP0, .012))[..., None]
    # ---- height
    tilt = (R[tid, 3] - .5) * .0007 * (lx - ts / 2) / ts + (R[tid, 4] - .5) * .0007 * (lz - ts / 2) / ts
    ht = -.0012 * (1 - sm(de - gj, 0, .0028)) + tilt + .00003 * mid - .00005 * craze - .0008 * chip - .0002 * crack
    ht = lerp1(ht, -.0018 + .00015 * fine, grout)
    hc = -.0012 * cj_ + .00002 * mid
    hp = .00005 * fine + .00008 * fbm(g, rng, .006, .006, 3) + .00012 * low * .3 - .00012 * hair
    hh = hp * plast_m + hc * cap + ht * tile_m
    rough = .74 + .03 * mid - .1 * scuff
    rough = lerp1(rough, .13 + .02 * mid, cap); rough = lerp1(rough, .85, cap * cj_)
    rt = .11 + .03 * mid + .1 * (R[tid, 5] > .85) + .2 * craze
    rt = lerp1(rt, .86, grout); rt = lerp1(rt, .8, chip)
    rough = lerp1(rough, rt, tile_m)
    mat = finish(short, g, alb, rough, hh, 1.8)
    mb = MB()
    mb.box((-1, PLAST_Y + .004, 0), (1, .05, H), skip=("-y",))
    mb.quad_y(-1, 1, CAP1 - .006, H, PLAST_Y)
    mb.quad_y(-1, 1, 0, TT + .001, TILE_Y)
    mb.moulding([(TILE_Y, CAP0), (FY + .0006, CAP0 + .004), (FY, CAP0 + .009), (FY + .001, CAP0 + .015),
                 (FY + .0035, CAP0 + .0205), (FY + .0068, CAP1 - .0008), (PLAST_Y, CAP1)], smooth=True)
    return short, mb, mat


def wall_dark_wood():
    """TYPE — 짙은 갈색 나무 판벽: 위는 세로 판재, 허리 몰딩(0.9~0.965), 아래는 틀+솟은 판넬 2칸, 걸레받이."""
    short = "wall_dark_wood"
    rng = np.random.default_rng(1104)
    SK, BR, P0, P1, TR, DADO0, DADO1 = .14, .10, .22, .78, .89, .89, .965
    ST = .045                      # half stile width
    FRAME_Y, OPEN_Y, PANEL_Y, BEV = FY + .006, FY + .016, FY + .010, .035
    BOARD_Y = FY + .006
    J = np.linspace(0, W, 21)
    g = Grid(W, H, wrap_y=False); n = g.n; X, Z = g.X, g.Y
    xs = g.x[0]
    # regions (texture space mirrors the geometry)
    sk = 1 - sm(Z, SK - .0012, SK + .0012)
    dado = band(Z, DADO0, DADO1)
    boards = sm(Z, DADO1 - .0012, DADO1 + .0012)
    stile_d = np.minimum(np.minimum(xs, W - xs), np.abs(xs - 1.0))
    stile1 = 1 - sm(stile_d, ST - .0008, ST + .0008)
    STL = np.broadcast_to(stile1[None, :], (n, n))
    inz = band(Z, P0, P1, .0008)
    panel = (1 - STL) * inz * (1 - sk)
    rail = np.clip((1 - sk) * (1 - dado) * (1 - boards) * (1 - panel) * (1 - STL * inz), 0, 1)  # rails
    stile = STL * inz
    vgrain = np.clip(stile + panel + boards, 0, 1)
    # piece ids for tone / phase
    bid1, dj1 = colbands(J, xs)
    pid = np.zeros((n, n), int)
    pid += (boards > .5) * (100 + bid1[None, :])
    pid += (stile > .5) * (200 + np.where(stile_d == np.abs(xs - 1.0), 1, 0)[None, :])
    pid += (panel > .5) * (300 + (xs > 1.0)[None, :])
    pid += (rail > .5) * (400 + (Z > .5))
    pid += (dado > .5) * 500 + (sk > .5) * 600
    R = rng.random((700, 4))
    # grain: stripes across the grain warped slowly along it
    wv = fbm(g, rng, .09, 1.4, 4) + .25 * fbm(g, rng, .02, .25, 3)
    wh = fbm(g, rng, 1.4, .09, 4) + .25 * fbm(g, rng, .25, .02, 3)
    pv = fbm(g, rng, .0012, .12, 3); ph_ = fbm(g, rng, .12, .0012, 3)
    sv = .5 + .5 * np.sin(2 * np.pi * (X * 65 + wv * 1.0 + R[pid, 0] * 9))
    sh = .5 + .5 * np.sin(2 * np.pi * (Z * 65 + wh * 1.0 + R[pid, 0] * 9))
    stripe = lerp1(sh, sv, vgrain); pores = lerp1(ph_, pv, vgrain)
    late = stripe ** 4
    low = fbm(g, rng, .5, .5, 4); mid = fbm(g, rng, .06, .06, 4)
    base = C(.235, .15, .088)
    tone = (1 + .16 * (R[pid, 1] - .5) + .04 * low)[..., None]
    alb = base * tone * (1 - .3 * late - .05 * pores)[..., None]
    alb = lerp(alb, alb * C(1.05, .97, .92), (R[pid, 2] > .7) * .5)   # a few redder pieces
    # wear: dado nose, frame edges, scuffed skirting, dust on the lower panel bevel
    wearf = fbm(g, rng, .03, .015, 4)
    wear = band(Z, .905, .945, .006) * sm(wearf, 0, 1.6) * .8
    wear += (1 - sm(np.abs(stile_d - ST)[None, :] * np.ones((n, 1)), 0, .004)) * inz * sm(wearf, .5, 2) * .5
    wear = np.clip(wear, 0, 1)
    alb = lerp(alb, alb * 1.35 + C(.02, .012, .004), wear * .55)
    scuff = np.zeros((n, n))
    for _ in range(26):
        stroke(g, scuff, path(rng, rng.uniform(0, W), rng.uniform(.015, .125), rng.normal(0, .07),
                              rng.uniform(.02, .1), .0015, .02), rng.uniform(.0006, .0012), rng.uniform(.3, .7))
    alb = lerp(alb, C(.36, .27, .19), scuff * sk * .6)
    dust = band(Z, P0, P0 + BEV, .004) * panel * sm(fbm(g, rng, .05, .05, 3), -.5, 1.5)
    alb = lerp(alb, C(.42, .38, .33), dust * .18)
    # dark lines where pieces meet (shadow / dirt in the joints)
    jline = np.zeros((n, n))
    jline = np.maximum(jline, (1 - sm(np.abs(Z - P0), .0006, .0025)) * (1 - STL))
    jline = np.maximum(jline, (1 - sm(np.abs(Z - P1), .0006, .0025)) * (1 - STL))
    jline = np.maximum(jline, (1 - sm(np.abs(stile_d - ST), .0006, .0022))[None, :] * inz)
    groove = (1 - sm(dj1, .0022, .0042))[None, :] * boards
    jline = np.maximum(jline, groove)
    alb *= (1 - .45 * jline)[..., None]
    ao = band(Z, DADO0 - .045, DADO0, .02) * .12 + sm(SK + .05 - Z, 0, .05) * (1 - sk) * .12
    ao += band(Z, P0, P0 + .012, .004) * panel * .12
    alb *= (1 - ao)[..., None]
    sc2 = np.zeros((n, n))
    for _ in range(40):
        stroke(g, sc2, path(rng, rng.uniform(0, W), rng.uniform(.15, 1.5), rng.uniform(0, 6.3),
                            rng.uniform(.01, .06), .0012, .05), .0005, rng.uniform(.2, .5))
    alb = lerp(alb, alb * 1.25, sc2 * .5)
    hh = .00003 * late - .00006 * pores - .00004 * sc2
    rough = .33 + .05 * mid + .08 * sm(pores, .5, 2) + .18 * wear + .2 * scuff * sk + .1 * sc2
    rough = lerp1(rough, .8, jline * .8)
    mat = finish(short, g, alb, rough, hh, 2.0)
    # ---- geometry
    mb = MB()
    mb.box((-1, OPEN_Y + .004, 0), (1, .05, H), skip=("-y",))
    extrude_z(mb, vgroove_profile(J, BOARD_Y, .003, .003), DADO1 - .008, H)
    mb.moulding([(FRAME_Y, DADO0), (FY + .003, DADO0 + .003), (FY + .0005, DADO0 + .014), (FY, DADO0 + .03),
                 (FY + .0005, DADO0 + .046), (FY + .0028, DADO0 + .057), (FY + .003, DADO0 + .064),
                 (FY + .0045, DADO1 - .003), (BOARD_Y, DADO1)], smooth=True)
    mb.moulding([(FRAME_Y, 0), (FY, 0), (FY, SK - .02), (FY + .004, SK - .004), (FRAME_Y, SK)])
    # frame: rails + stiles (front faces), openings with a step and a raised-panel bevel
    mb.quad_y(-1, 1, SK - .01, P0, FRAME_Y)
    mb.quad_y(-1, 1, P1, DADO0 + .004, FRAME_Y)
    for xa, xb in ((-1, -1 + ST), (-ST, ST), (1 - ST, 1)):
        mb.quad_y(xa, xb, P0, P1, FRAME_Y)
    for xa, xb in ((-1 + ST, -ST), (ST, 1 - ST)):
        o = [(xa, P0), (xb, P0), (xb, P1), (xa, P1)]
        ins = [(xa + BEV, P0 + BEV), (xb - BEV, P0 + BEV), (xb - BEV, P1 - BEV), (xa + BEV, P1 - BEV)]
        for k in range(4):
            a, b = o[k], o[(k + 1) % 4]
            mb.poly([(a[0], FRAME_Y, a[1]), (b[0], FRAME_Y, b[1]), (b[0], OPEN_Y, b[1]), (a[0], OPEN_Y, a[1])])
            ia, ib = ins[k], ins[(k + 1) % 4]
            mb.poly([(a[0], OPEN_Y, a[1]), (b[0], OPEN_Y, b[1]), (ib[0], PANEL_Y, ib[1]), (ia[0], PANEL_Y, ia[1])],
                    want=(0, -1, 0))
        mb.poly([(p[0], PANEL_Y, p[1]) for p in ins], want=(0, -1, 0))
    # step faces must face into the opening (toward its centre) — fix orientation explicitly
    _fix_step_faces(mb, OPEN_Y, FRAME_Y)
    return short, mb, mat


def _fix_step_faces(mb, y_in, y_out):
    """The 4 step quads of each opening have no easy 'want'; orient them toward the opening centre."""
    for fi, f in enumerate(mb.f):
        pts = [mb.v[k] for k in f]
        ys = {round(p[1], 5) for p in pts}
        if len(f) == 4 and ys == {round(y_in, 5), round(y_out, 5)}:
            c = np.mean(pts, 0)
            nrm = newell(pts)
            # opening centres
            oc = np.array((-.5 if c[0] < 0 else .5, c[1], .5))
            if np.dot(nrm, oc - c) < 0:
                mb.f[fi] = f[::-1]


def wall_grey_metal():
    """UI — 회녹색 도장 철판(1 m 폭), 띠철 덮개와 리벳(기하), 아래 1 m 는 짙은 색, 걸레받이 철판."""
    short = "wall_grey_metal"
    rng = np.random.default_rng(1105)
    KICK, HS = .12, ((1.03, 1.08), (2.13, 2.18))
    VS = (.5, 1.5)                 # strap centres in x'
    SW = .025                      # strap half width
    FIELD, STRAP = FY + .008, FY + .003
    g = Grid(W, H, wrap_y=False); n = g.n; X, Z = g.X, g.Y
    xs = g.x[0]
    low = fbm(g, rng, .4, .4, 4); mid = fbm(g, rng, .06, .06, 4); fine = fbm(g, rng, .0025, .0025, 2)
    roll = fbm(g, rng, .03, .3, 3)
    kick = 1 - sm(Z, KICK - .001, KICK + .001)
    hs = np.clip(sum(band(Z, a, b, .0008) for a, b in HS), 0, 1)
    vdist = np.min(np.stack([wrapd(g, xs, c, W) for c in VS]), 0)
    vs = np.broadcast_to((1 - sm(vdist, SW - .0008, SW + .0008))[None, :], (n, n)) * (1 - kick) * (1 - hs)
    strap = np.clip(hs + vs, 0, 1)
    lower = 1 - sm(Z, HS[0][1] - .001, HS[0][1] + .001)
    sheet = (np.floor(((xs - .5) % W) / 1.0)).astype(int)[None, :] + 2 * (Z > 1.055) + 4 * (Z > 2.155)
    R = rng.random((8, 3))
    light, dark = C(.50, .56, .52), C(.305, .365, .335)
    paint = lerp(light, dark, lower) * (1 + .025 * (R[sheet, 0] - .5) * 2 + .02 * low + .008 * mid
                                        + .006 * fine + .012 * roll)[..., None]
    # strap & kick edges, rivet heads, low impacts: chip exposure
    sedge_v = np.broadcast_to((1 - sm(np.abs(vdist - SW), 0, .004))[None, :], (n, n)) * (1 - kick) * (1 - hs)
    sedge_h = sum(np.clip(1 - sm(np.abs(Z - a), 0, .004), 0, 1) + np.clip(1 - sm(np.abs(Z - b), 0, .004), 0, 1)
                  for a, b in HS)
    rivets = [(x, z) for (z0, z1) in HS for x in .05 + np.arange(20) * .1 for z in [(z0 + z1) / 2]]
    for c in VS:
        for (za, zb) in ((KICK, HS[0][0]), (HS[0][1], HS[1][0]), (HS[1][1], H)):
            for z in np.arange(za + .05, zb - .03, .1):
                rivets.append((c, z))
    rv = np.zeros((n, n)); rtop = np.zeros((n, n)); rring = np.zeros((n, n)); streak = np.zeros((n, n))
    for (x0, z0) in rivets:
        stamp(g, rv, x0, z0, .009, disc(.0065, .0006))
        if rng.random() < .55:
            stamp(g, rtop, x0 + rng.normal(0, .0008), z0 + .0012, .004, disc(rng.uniform(.0012, .0024), .0006))
        if rng.random() < .16:
            a = rng.uniform(.4, .8)
            stamp(g, rring, x0, z0, .012, lambda dx, dy, a=a: a * np.exp(-((np.hypot(dx, dy) - .0068) / .0018) ** 2))
            L, w, s = rng.uniform(.04, .2), rng.uniform(.0015, .003), rng.uniform(.12, .3)
            stamp(g, streak, x0, z0 - .006, L + .01, lambda dx, dy, L=L, w=w, s=s: s * np.exp(-(dx / (w * (1 - dy / L * .6))) ** 2)
                  * np.clip(1 + dy / L, 0, 1) ** 1.5 * sm(-dy, -.002, .002))
    f = fbm(g, rng, .03, .03, 6, .6) + 2.0 * np.clip(sedge_v + sedge_h, 0, 1) + 1.2 * sm(.9 - Z, 0, .8) * lower \
        + 2.2 * (1 - sm(np.abs(Z - KICK), 0, .006)) + .3 * low
    t = thr(f, .008)
    chip = sm(f, t, t + .06)
    deep = sm(f, t + .2, t + .35)
    rim = np.clip(sm(f, t - .22, t) - chip, 0, 1)
    primer, steel = C(.34, .23, .18), C(.21, .17, .14)
    alb = lerp(paint, paint * .82, rim * .5)
    alb = lerp(alb, primer * (1 + .08 * fine)[..., None], chip)
    alb = lerp(alb, steel, deep)
    # kick plate
    kc = C(.15, .17, .16) * (1 + .05 * low + .04 * mid)[..., None]
    alb = lerp(alb, kc, kick * (1 - chip))
    # scuffs on the lower sheets (cart bumps, boxes)
    scuff = np.zeros((n, n)); rub = np.zeros((n, n))
    for _ in range(16):
        stroke(g, scuff, path(rng, rng.uniform(0, W), rng.uniform(.16, .85), rng.normal(0, .05),
                              rng.uniform(.04, .2), .0015, .015), rng.uniform(.0008, .002), rng.uniform(.2, .45))
    for _ in range(10):
        stroke(g, rub, path(rng, rng.uniform(0, W), rng.uniform(.16, .7), rng.normal(0, .05),
                            rng.uniform(.05, .18), .002, .01), rng.uniform(.002, .005), rng.uniform(.15, .3))
    alb = lerp(alb, alb * 1.25 + .03, scuff * .6)
    alb = lerp(alb, C(.1, .1, .1), rub * .6)
    alb = lerp(alb, C(.46, .27, .15), np.clip(streak, 0, 1) * .8)
    alb = lerp(alb, C(.36, .2, .12), np.clip(rring, 0, 1) * .7)
    alb = lerp(alb, C(.52, .53, .50), rtop * rv * .6)
    gl = sm(.35 - Z, 0, .3) * (.5 + .5 * sm(low, -1, 1)) * (1 - kick)
    alb *= (1 - .12 * gl)[..., None]
    ao = np.clip(sum(band(Z, a - .03, a, .012) + band(Z, b, b + .02, .008) for a, b in HS), 0, 1) * (1 - strap) * .1
    ao += np.broadcast_to((1 - sm(np.abs(vdist - SW), 0, .015))[None, :], (n, n)) * (1 - strap) * .07
    ao += sm(KICK + .04 - Z, 0, .04) * (1 - kick) * .1
    alb *= (1 - ao)[..., None]
    oil = sm(fbm(g, rng, .25, .25, 4), .6, 1.4) * .5 + sm(fbm(g, rng, .03, .03, 4), 1.1, 1.9) * .5
    oil *= sm(1.0 - Z, 0, .9) * lower
    alb *= (1 - .08 * oil)[..., None]
    hh = .000025 * fine + .00004 * roll + .0003 * low * .3 - .00018 * chip - .0001 * deep
    rough = lerp1(.42 + .03 * mid + .02 * roll, .48 + .03 * mid, lower)
    rough = lerp1(rough, .58, kick)
    rough = lerp1(rough, .72, chip); rough = lerp1(rough, .82, deep)
    rough = rough + .15 * np.clip(streak + rring, 0, 1) - .08 * scuff + .12 * rub - .12 * oil + .06 * gl
    rough = lerp1(rough, .3, rtop * rv * .6)
    mat = finish(short, g, alb, rough, hh, 2.0)
    # ---- geometry
    mb = MB()
    mb.box((-1, FIELD + .004, 0), (1, .05, H), skip=("-y",))
    mb.quad_y(-1, 1, KICK - .01, H, FIELD)
    mb.box((-1, STRAP, 0), (1, FIELD + .001, KICK), skip=("-z", "+y", "-x", "+x"))
    mb.poly([(-1, STRAP, 0), (-1, STRAP, KICK), (-1, FIELD, KICK), (-1, FIELD, 0)], want=(-1, 0, 0))
    mb.poly([(1, STRAP, 0), (1, STRAP, KICK), (1, FIELD, KICK), (1, FIELD, 0)], want=(1, 0, 0))
    for a, b in HS:
        mb.box((-1, STRAP, a), (1, FIELD + .001, b), skip=("+y", "-x", "+x"))
        mb.poly([(-1, STRAP, a), (-1, STRAP, b), (-1, FIELD, b), (-1, FIELD, a)], want=(-1, 0, 0))
        mb.poly([(1, STRAP, a), (1, STRAP, b), (1, FIELD, b), (1, FIELD, a)], want=(1, 0, 0))
    for c in VS:
        xc = c - 1
        for za, zb in ((KICK, HS[0][0]), (HS[0][1], HS[1][0]), (HS[1][1], H)):
            mb.box((xc - SW, STRAP, za), (xc + SW, FIELD + .001, zb), skip=("+y", "-z", "+z"))
    # rivet heads: low 6-sided domes on the straps, apex at y = -0.05
    for (x0, z0) in rivets:
        xw = x0 - 1
        ring = [(xw + .0062 * math.cos(a), STRAP, z0 + .0062 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
        mid_ = [(xw + .0042 * math.cos(a), STRAP - .0022, z0 + .0042 * math.sin(a))
                for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
        top = (xw, FY, z0)
        for k in range(6):
            mb.poly([ring[k], ring[(k + 1) % 6], mid_[(k + 1) % 6], mid_[k]], want=(0, -1, 0), smooth=True)
            mb.poly([mid_[k], mid_[(k + 1) % 6], top], want=(0, -1, 0), smooth=True)
    return short, mb, mat


def wall_white_plaster():
    """COLOR — 깨끗한 흰 회벽(흙손 자국, 아주 옅은 실금) + 연회색 칠 걸레받이."""
    short = "wall_white_plaster"
    rng = np.random.default_rng(1106)
    SK = .10
    FIELD = FY + .012
    g = Grid(W, H, wrap_y=False); n = g.n; X, Z = g.X, g.Y
    low = fbm(g, rng, .5, .5, 4); mid = fbm(g, rng, .08, .08, 4); fine = fbm(g, rng, .0018, .0018, 2)
    # trowel passes: layered plateaus with crisp-ish edges
    tro = np.zeros((n, n))
    for k in range(4):
        fx, fy = rng.uniform(.12, .3), rng.uniform(.06, .14)
        if rng.random() < .5:
            fx, fy = fy, fx
        fld = fbm(g, rng, fx, fy, 4, .45) + .6 * fbm(g, rng, .5, .5, 2)
        tro += sm(fld, .1 + .3 * k, .16 + .3 * k)
    tro = blur(g, tro, .0015)
    sand = fbm(g, rng, .003, .003, 3)
    pin = sm(fbm(g, rng, .0022, .0022, 2), 2.4, 2.9)
    pd1, pd2, _ = voronoi(g, rng, .3, .3)
    hair = (1 - sm(pd2 - pd1 + .008 * fbm(g, rng, .02, .02, 3), 0, .0012)) * sm(fbm(g, rng, .35, .35, 3), 1.5, 2.1)
    pc = C(.885, .88, .858) * (1 + .014 * low + .006 * mid + .004 * sand - .004 * tro)[..., None]
    pc = lerp(pc, C(.70, .69, .66), hair * .4)
    pc = lerp(pc, C(.75, .74, .71), pin * .35)
    smudge = sm(fbm(g, rng, .1, .1, 4), 1.4, 2.3) * sm(1.6 - Z, 0, .6)
    pc *= (1 - .035 * smudge - .04 * sm(.35 - Z, 0, .25))[..., None]
    sk = 1 - sm(Z, SK - .0012, SK + .0012)
    skf = fbm(g, rng, .012, .008, 5, .6) + 2.4 * sm(Z, .075, .1)
    ts_ = thr(skf[Z[:, 0] < SK], .04)
    schip = sm(skf, ts_, ts_ + .1) * sk
    skc = C(.665, .66, .64) * (1 + .03 * low + .02 * mid)[..., None]
    scuff = np.zeros((n, n))
    for _ in range(26):
        stroke(g, scuff, path(rng, rng.uniform(0, W), rng.uniform(.012, .09), rng.normal(0, .08),
                              rng.uniform(.02, .12), .0015, .02), rng.uniform(.0007, .0015), rng.uniform(.25, .6))
    skc = lerp(skc, C(.30, .30, .29), scuff * .55)
    skc = lerp(skc, C(.80, .78, .72), schip * .8)
    alb = lerp(pc, skc, sk)
    alb *= (1 - .08 * sm(SK + .05 - Z, 0, .05) * (1 - sk))[..., None]
    hh = .00022 * tro + .00004 * sand + .00002 * fine + .00015 * low * .4 - .00025 * pin - .00012 * hair
    hh = lerp1(hh, .00002 * mid + .00001 * fine - .0002 * schip, sk)
    rough = .88 + .02 * mid - .03 * tro
    rough = lerp1(rough, .46 + .04 * mid + .15 * schip + .1 * scuff, sk)
    mat = finish(short, g, alb, rough, hh, 2.4)
    mb = MB()
    mb.box((-1, FIELD + .004, 0), (1, .05, H), skip=("-y",))
    mb.quad_y(-1, 1, SK - .01, H, FIELD)
    mb.moulding([(FIELD + .002, 0), (FY, 0), (FY, SK - .007), (FY + .004, SK), (FIELD, SK)])
    return short, mb, mat


TIN_P, TIN_A, TIN_LAP0, TIN_LAP1 = W / 26, .009, 1.62, 1.72


def wall_tin():
    """ICON — 회색 골함석(골 간격 76.9 mm = 2 m/26, 골 깊이 18 mm, 기하). 위 판이 아래 판을 1.62~1.72 m 에서 덮는다."""
    short = "wall_tin"
    rng = np.random.default_rng(1107)
    g = Grid(W, H, wrap_y=False); n = g.n; X, Z = g.X, g.Y
    xs = g.x[0]
    low = fbm(g, rng, .5, .5, 4); mid = fbm(g, rng, .06, .06, 4); fine = fbm(g, rng, .003, .003, 2)
    phase = (xs / TIN_P) % 1.0                        # 0 = crest (front-most)
    trough = np.broadcast_to((.5 + .5 * np.cos(2 * np.pi * (phase - .5)))[None, :], (n, n))   # 1 in troughs
    # spangle: big zinc crystals with flat facets
    d1, d2, cid = voronoi(g, rng, .016, .016)
    cr = rng.random(cid.max() + 1)
    spang = cr[cid]
    zinc = C(.585, .605, .61) * (1 + .07 * (spang - .5) + .01 * fine)[..., None]
    zinc = lerp(zinc, zinc * .93, (1 - sm(d2 - d1, 0, .0007)) * .5)
    # aged patina: broad soft dull/dark variation instead of blotches
    patina = sm(fbm(g, rng, .3, .45, 5, .55), -1.2, 1.6)
    zinc = lerp(zinc * .9, C(.64, .65, .64) * (1 + .04 * (spang - .5))[..., None], patina * .55)
    # white rust (zinc oxide bloom): a soft haze, heavier low down and running down the troughs
    wr_f = fbm(g, rng, .12, .2, 5, .5) + 1.1 * sm(1.1 - Z, 0, 1.1) + .5 * trough + .25 * low
    twr = thr(wr_f, .16)
    mott = sm(fbm(g, rng, .008, .012, 3), -1.2, 1.2)
    wr = sm(wr_f, twr - .7, twr + .6) * (.45 + .55 * mott)
    wr = np.clip(wr + .35 * sm(fbm(g, rng, .012, .5, 4), .6, 2.0) * trough * mott, 0, 1)
    alb = lerp(zinc, C(.70, .705, .69), wr * .4)
    # run-off: grime streaks down the troughs, darker toward the bottom
    run = sm(fbm(g, rng, .02, .9, 4), .3, 1.8) * trough
    alb *= (1 - .1 * run - .12 * sm(.5 - Z, 0, .5) * (.5 + .5 * trough))[..., None]
    # screws (hex head + dark washer) at every other crest on the girts, rust bleed on a few
    wash_m = np.zeros((n, n)); head = np.zeros((n, n)); rust = np.zeros((n, n))
    for zg in (.32, 1.15, 1.67, 2.4, 3.08):
        for k in range(0, 26, 2):
            x0 = k * TIN_P + rng.normal(0, .0008); z0 = zg + rng.normal(0, .003)
            stamp(g, wash_m, x0, z0, .011, disc(.0078, .0007))
            stamp(g, head, x0, z0, .006, lambda dx, dy: sm(.0042 - np.maximum(np.abs(dx) * .866 + np.abs(dy) * .5,
                                                                                 np.abs(dy)), -.0005, .0005))
            if rng.random() < .3:
                L, w, a = rng.uniform(.05, .3), rng.uniform(.002, .004), rng.uniform(.25, .55)
                stamp(g, rust, x0, z0 - .006, L + .01, lambda dx, dy, L=L, w=w, a=a: a * np.exp(
                    -(dx / (w * (1 - dy / L * .8))) ** 2) * np.clip(1 + dy / L, 0, 1) ** 1.3 * sm(-dy, -.002, .002))
                stamp(g, rust, x0, z0, .012, lambda dx, dy, a=a: a * 1.2 * sm(.0095 - np.hypot(dx, dy), -.0015, .0015))
    rust = np.clip(rust, 0, 1)
    alb = lerp(alb, C(.45, .25, .12) * (1 + .1 * fine)[..., None], rust * .7)
    alb = lerp(alb, C(.11, .11, .11), wash_m)
    alb = lerp(alb, C(.50, .50, .48) * (1 - .3 * rust)[..., None], head)
    # sheet laps: shadow line under the upper sheet's edge, side lap at x' = 1.0
    lap = band(Z, TIN_LAP0 - .02, TIN_LAP0, .006) * .25 + band(Z, TIN_LAP0 - .003, TIN_LAP0, .001) * .3
    side = np.broadcast_to((1 - sm(np.abs(xs - (1.0 + .006)), .0006, .002))[None, :], (n, n)) * .35
    alb *= (1 - lap - side)[..., None]
    # bottom edge: a little rust and dirt where it meets the floor
    be = sm(.05 - Z, 0, .05) * sm(fbm(g, rng, .02, .01, 4), -.4, 1.2)
    alb = lerp(alb, C(.33, .24, .17), be * .45)
    dents = np.zeros((n, n))
    for _ in range(6):
        x0, z0, rr = rng.uniform(0, W), rng.uniform(.2, 1.2), rng.uniform(.03, .07)
        stamp(g, dents, x0, z0, rr * 2, lambda dx, dy, rr=rr: np.exp(-(dx * dx + dy * dy) / (rr * rr)), op="add")
    sc = np.zeros((n, n))
    for _ in range(40):
        stroke(g, sc, path(rng, rng.uniform(0, W), rng.uniform(.1, 2.0), rng.uniform(0, 6.3),
                           rng.uniform(.02, .12), .0015, .04), .0005, rng.uniform(.3, .7))
    alb = lerp(alb, alb * 1.12, sc * .5)
    hh = .000015 * fine + .00002 * (spang - .5) - .0012 * dents + .0008 * wash_m + .0012 * head - .00003 * sc
    hh += .00004 * wr * fbm(g, rng, .004, .004, 2)
    rough = .38 + .12 * (spang - .5) + .03 * mid
    rough = lerp1(rough, .72, wr * .7) + .08 * (1 - patina); rough = lerp1(rough, .86, rust)
    rough = lerp1(rough, .82, wash_m); rough = lerp1(rough, .45, head) + .12 * run + .08 * be
    metal = .78 - .1 * (spang - .5)
    metal = lerp1(metal, .25, wr * .7) - .15 * (1 - patina); metal = lerp1(metal, 0, rust); metal = lerp1(metal, 0, wash_m)
    metal = lerp1(metal, .8, head * (1 - rust))
    mat = finish(short, g, alb, rough, hh, 2.0, metal=metal)
    # ---- geometry: two corrugated sheets (smooth), dark backing for bounds/solidity
    mb = MB()
    mb.box((-1, -.026, 0), (1, .05, H), skip=("-y",))
    seg = 8

    def prof(crest):
        return [(-1 + i * W / (26 * seg), crest + TIN_A * (1 - math.cos(2 * math.pi * i / seg)))
                for i in range(26 * seg + 1)]
    extrude_z(mb, prof(FY + .0025), 0, TIN_LAP1, smooth=True)
    extrude_z(mb, prof(FY), TIN_LAP0, H, smooth=True)
    return short, mb, mat


# ============================================================ floors

def floor_boards():
    """PHOTO·TYPE — 오래된 나무 마루: Y 방향 판재 16줄, 장선(0.4 m) 위 맞댐 이음, 못, 닳은 통로."""
    short = "floor_boards"
    rng = np.random.default_rng(1201)
    g = Grid(W, W, wrap_y=True); n = g.n; X, Y = g.X, g.Y
    xs = g.x[0]; ys = g.y[:, 0]
    nb = 16
    J = joints(rng, nb, .11, .14)
    bid1, dj1 = colbands(J, xs)
    B = np.broadcast_to(bid1[None, :], (n, n)); DJ = np.broadcast_to(dj1[None, :], (n, n))
    joists = .2 + .4 * np.arange(5)
    ends, prev = [], set()
    first = None
    for k in range(nb):
        cnt = int(rng.choice([1, 1, 2]))
        ban = set(prev) | (set(first) if (k == nb - 1 and first is not None) else set())
        choices = [j for j in range(5) if j not in ban]
        sel = list(rng.choice(choices, min(cnt, len(choices)), replace=False))
        if first is None:
            first = sel
        ends.append(np.sort(joists[sel])); prev = set(sel)
    seg = np.zeros((n, n), int); dye = np.zeros((n, n))
    for k in range(nb):
        cols = bid1 == k
        e = ends[k]
        s = np.searchsorted(e, ys, side="right") % len(e)
        d = np.min(np.abs((ys[:, None] - e[None, :] + W / 2) % W - W / 2), 1)
        seg[:, cols] = (k * 3 + s)[:, None]
        dye[:, cols] = d[:, None]
    R = rng.random((nb * 3, 6))
    xl = X - J[B]
    bw = (J[1:] - J[:-1])[B]
    # growth rings cut by the board face: ring coordinate = distance from the pith (offset c across the board,
    # depth d behind the face) + a slow tilt along the board (period 2 m → tiles) + gentle warp → long lines on
    # quarter-sawn boards, nested arches on flat-sawn ones
    warpA = fbm(g, rng, .15, .9, 4); warpB = fbm(g, rng, .025, .3, 3)
    c_ = R[seg, 0] * bw
    d_ = .015 + .12 * R[seg, 1] ** 1.5
    tilt = (.01 + .035 * R[seg, 2]) * np.sin(2 * np.pi * (Y / W + R[seg, 5]))
    dens = 1 / (.007 + .006 * R[seg, 4])
    rc = np.sqrt((xl - c_) ** 2 + d_ ** 2) + tilt + .004 * warpA + .0012 * warpB
    # knots: rings swirl around them
    knot = np.zeros((n, n))
    for _ in range(5):
        k = int(rng.integers(nb)); x0 = J[k] + rng.uniform(.03, (J[k + 1] - J[k]) - .03); y0 = rng.uniform(0, W)
        rr = rng.uniform(.006, .011)
        dx, dy = (X - x0 + W / 2) % W - W / 2, (Y - y0 + W / 2) % W - W / 2
        m_ = (B == k)
        rc = rc + .02 * np.exp(-(np.hypot(dx, dy * .5) / (rr * 3.5)) ** 2) * m_
        knot = np.maximum(knot, sm(rr - np.hypot(dx, dy * .8), -.0012, .0012) * m_)
    stripe = .5 + .5 * np.sin(2 * np.pi * rc * dens)
    late = stripe ** 4
    pores = fbm(g, rng, .0012, .04, 3)
    low = fbm(g, rng, .5, .5, 4); mid = fbm(g, rng, .06, .06, 4); fine = fbm(g, rng, .003, .003, 2)
    base = C(.41, .28, .17)
    tone = (1 + .22 * (R[seg, 3] - .5) + .04 * low)[..., None]
    alb = base * tone * (1 - .24 * late - .05 * pores)[..., None]
    alb = lerp(alb, alb * C(1.06, .96, .9), (R[seg, 4] > .75) * .6)   # redder boards
    alb = lerp(alb, alb * C(.92, .95, 1.0) * 1.05, (R[seg, 4] < .2) * .6)   # greyer boards
    alb = lerp(alb, C(.16, .1, .06), knot * .85)
    # traffic wear: broad lane down the panel middle + patches; finish worn to paler, greyer wood
    lane = np.exp(-((X - 1.0) / .5) ** 2)
    wear = np.clip(.55 * lane + .3 * sm(fbm(g, rng, .3, .5, 4), -.4, 1.3), 0, 1) * (.65 + .35 * sm(fbm(g, rng, .02, .06, 3), -1, 1))
    alb = lerp(alb, C(.50, .42, .32) * (1 - .2 * late)[..., None], wear * .32)
    alb *= (1 - .07 * wear * sm(mid, -.5, 1.5))[..., None]
    # gaps & butt joints, dirt along edges
    gap = 1 - sm(DJ, .0009, .0019)
    butt = 1 - sm(dye, .0005, .0014)
    edge_dirt = (1 - sm(DJ, .0015, .006)) * .5 + (1 - sm(dye, .001, .006)) * .4
    alb *= (1 - .2 * edge_dirt)[..., None]
    alb = lerp(alb, C(.06, .045, .035), np.clip(gap + butt, 0, 1))
    # nails: two per board per joist, extra pair next to each butt joint
    nail = np.zeros((n, n)); nhi = np.zeros((n, n))
    for k in range(nb):
        for jy in joists:
            ylist = [jy - .022, jy + .022] if np.any(np.isclose(ends[k], jy)) else [jy]
            for y0 in ylist:
                for x0 in (J[k] + .017, J[k + 1] - .017):
                    x0 += rng.normal(0, .001); y0b = y0 + rng.normal(0, .002)
                    stamp(g, nail, x0, y0b, .004, disc(.0022, .0005))
                    if rng.random() < .5:
                        stamp(g, nhi, x0 + .0005, y0b + .0005, .003, disc(.0011, .0005))
    alb = lerp(alb, C(.11, .10, .09), nail * .9)
    alb = lerp(alb, C(.36, .35, .33), nhi * nail * .6)
    alb = lerp(alb, C(.30, .17, .08), np.clip(blur(g, nail, .0025) * 2 - nail, 0, 1) * .25)
    # scratches mostly along the boards
    sc = np.zeros((n, n))
    for _ in range(110):
        y0 = rng.uniform(0, W); x0 = rng.uniform(.6, 1.4) if rng.random() < .6 else rng.uniform(0, W)
        stroke(g, sc, path(rng, x0, y0, math.pi / 2 + rng.normal(0, .25), rng.uniform(.03, .2), .0012, .01),
               .00045, rng.uniform(.25, .7))
    alb = lerp(alb, alb * 1.25 + .02, sc * .45)
    # height
    cup = .00035 * ((xl - bw / 2) / (bw / 2)) ** 2 + .0003 * (R[seg, 5] - .5)
    hh = cup + .00008 * late - .00005 * pores + .00003 * fine - .0001 * knot * 0
    hh -= .0016 * blur(g, np.clip(gap + butt, 0, 1), .0012) + .00025 * nail + .00003 * sc
    hh -= .00025 * (1 - sm(dye, .0014, .006))      # worn board ends
    rough = .42 + .05 * mid + .1 * sm(pores, .5, 2) + .25 * wear
    rough = lerp1(rough, .92, np.clip(gap + butt, 0, 1)); rough = lerp1(rough, .4, nail * nhi) + .1 * sc
    mat = finish(short, g, alb, rough, hh, 1.8)
    return short, floor_slab(), mat


def floor_lino():
    """WEB — 녹색·크림 체크무늬 리놀륨(25 cm 타일 8×8), 결 무늬, 닳은 통로, 뒤꿈치 자국."""
    short = "floor_lino"
    rng = np.random.default_rng(1202)
    g = Grid(W, W, wrap_y=True); n = g.n; X, Y = g.X, g.Y
    ts = .25
    ii = np.floor(X / ts).astype(int) % 8; jj = np.floor(Y / ts).astype(int) % 8
    chk = (ii + jj) % 2
    tid = ii + 8 * jj
    lx = X - np.floor(X / ts) * ts; ly = Y - np.floor(Y / ts) * ts
    de = np.minimum(np.minimum(lx, ts - lx), np.minimum(ly, ts - ly))
    R = rng.random((64, 6))
    orient = R[tid, 0] < .5
    # marbled VCT streaks: directional noise, domain-warped so the streaks wander
    I_, J_ = np.indices((n, n))
    wx = (fbm(g, rng, .05, .05, 3) * 7).astype(int); wy = (fbm(g, rng, .05, .05, 3) * 7).astype(int)
    mv = fbm(g, rng, .005, .07, 4, .55)[(I_ + wy) % n, (J_ + wx) % n]
    mh = fbm(g, rng, .07, .005, 4, .55)[(I_ + wy) % n, (J_ + wx) % n]
    mot = np.where(orient, mv, mh)
    spk = sm(fbm(g, rng, .0024, .0024, 2), 1.9, 2.4)
    low = fbm(g, rng, .5, .5, 4); mid = fbm(g, rng, .05, .05, 4); fine = fbm(g, rng, .002, .002, 2)
    green, cream = C(.25, .42, .30), C(.87, .80, .63)
    tc = np.where(chk[..., None] == 1, green, cream) * (1 + .05 * (R[tid, 1] - .5) + .02 * low)[..., None]
    gmot = lerp(tc, tc * 1.13, sm(mot, .6, 1.8) * .5)
    gmot = lerp(gmot, tc * .9, sm(-mot, .6, 1.8) * .4)
    cmot = lerp(tc, tc * C(.95, .94, .91), sm(mot, .4, 1.6) * .6)
    alb = np.where(chk[..., None] == 1, gmot, cmot)
    alb = lerp(alb, np.where(chk[..., None] == 1, cream * .92, C(.5, .58, .5)), spk * .45)
    # seams
    seam = 1 - sm(de, .0007, .0021)
    # wear: lanes along the room (Y) + patches; worn wax goes dull and greyish
    lane = np.exp(-((X - 1.0) / .55) ** 2)
    wear = np.clip(.55 * lane + .35 * sm(fbm(g, rng, .3, .45, 4), -.3, 1.3), 0, 1)
    wear *= (.6 + .4 * sm(fbm(g, rng, .025, .05, 3), -1, 1))
    lum = alb.mean(-1, keepdims=True)
    alb = lerp(alb, lum * C(.97, .97, .95) * .9 + C(.03, .03, .025), wear * .42)
    alb *= (1 - (.04 + .05 * (1 - chk)) * wear * sm(mid, -.8, 1.5))[..., None]
    alb = lerp(alb, alb * .62, seam * (.55 + .3 * sm(mid, -1, 1)))
    # heel marks & scuffs (mostly in the lanes), fine scratches
    heel = np.zeros((n, n))
    for _ in range(34):
        x0 = 1.0 + rng.normal(0, .45) if rng.random() < .7 else rng.uniform(0, W)
        stroke(g, heel, path(rng, x0 % W, rng.uniform(0, W), rng.uniform(0, 6.3), rng.uniform(.015, .07), .001, .12),
               rng.uniform(.0008, .0018), rng.uniform(.25, .6))
    alb = lerp(alb, C(.13, .13, .13), heel * .7)
    sc = np.zeros((n, n))
    for _ in range(90):
        x0 = 1.0 + rng.normal(0, .5) if rng.random() < .7 else rng.uniform(0, W)
        stroke(g, sc, path(rng, x0 % W, rng.uniform(0, W), math.pi / 2 + rng.normal(0, .5), rng.uniform(.02, .12),
                           .0012, .05), .0004, rng.uniform(.2, .5))
    alb = lerp(alb, alb * .85 + .06, sc * .4)
    curl = (R[tid, 2] > .75) * .00012 * (1 - sm(de, .002, .02))
    hh = -.0006 * seam + .00015 * (R[tid, 3] - .5) + curl + .00001 * mot + .00001 * fine - .00003 * sc + .00002 * heel
    rough = .28 + .04 * mid + .3 * wear + .3 * seam + .15 * sc - .05 * heel
    mat = finish(short, g, alb, rough, hh, 1.6)
    return short, floor_slab(), mat


def _concrete(g, rng, col, var=1.0):
    low = fbm(g, rng, .6, .6, 4); mid = fbm(g, rng, .08, .08, 4); fine = fbm(g, rng, .003, .003, 2)
    burn = sm(fbm(g, rng, .15, .15, 5, .55), .3, 1.6)               # trowel burnish clouds
    agg = sm(fbm(g, rng, .0035, .0035, 2), 1.7, 2.3)
    pepper = sm(fbm(g, rng, .0018, .0018, 2), 1.9, 2.5)
    alb = C(*col) * (1 + .03 * var * low + .02 * mid + .03 * fine - .025 * burn - .08 * pepper)[..., None]
    pits = sm(fbm(g, rng, .002, .002, 2), 2.3, 2.8)
    cd1, cd2, _ = voronoi(g, rng, .45, .45)
    crack = (1 - sm(cd2 - cd1 + .01 * fbm(g, rng, .03, .03, 3), 0, .0013)) * sm(fbm(g, rng, .4, .4, 3), 1.2, 1.8)
    return alb, dict(low=low, mid=mid, fine=fine, burn=burn, agg=agg, pits=pits, crack=crack)


def floor_paint():
    """COLOR·GRAPHIC — 옅은 쇠흙손 콘크리트에 페인트·잉크 방울과 튄 자국 (밟혀 옅어진 것 섞임)."""
    short = "floor_paint"
    rng = np.random.default_rng(1203)
    g = Grid(W, W, wrap_y=True); n = g.n
    alb, k = _concrete(g, rng, (.69, .68, .65), .6)
    alb = lerp(alb, C(.78, .77, .74), k["agg"] * .35)
    alb = lerp(alb, C(.45, .44, .42), k["pits"] * .6)
    alb = lerp(alb, C(.42, .41, .39), k["crack"] * .5)
    pal = [((.05, .05, .055), .55), ((.07, .11, .26), .5), ((.58, .1, .08), .45), ((.92, .91, .88), .3),
           ((.86, .64, .12), .4), ((.12, .42, .40), .45), ((.55, .56, .57), .35)]
    weights = np.array([.16, .13, .13, .14, .15, .13, .08])
    layers = []
    for c in range(24):
        ci = int(rng.choice(len(pal), p=weights / weights.sum()))
        col, ink_r = pal[ci]
        msk = np.zeros((n, n))
        x0, y0 = rng.uniform(0, W), rng.uniform(0, W)
        r0 = float(np.exp(rng.uniform(np.log(.006), np.log(.04))))
        th = rng.uniform(0, 6.3)
        ph = rng.uniform(0, 6.3, 3)

        def blob(dx, dy, r=r0, ph=ph):
            a = np.arctan2(dy, dx)
            re = r * (1 + .12 * np.sin(3 * a + ph[0]) + .07 * np.sin(7 * a + ph[1]) + .05 * np.sin(13 * a + ph[2]))
            return sm(re - np.hypot(dx, dy), -.0007, .0007)
        stamp(g, msk, x0, y0, r0 * 1.4, blob)
        for _ in range(int(rng.integers(8, 40))):
            dist = r0 * rng.uniform(1.3, 9) * (1 if rng.random() < .8 else 1.8)
            a = th + rng.normal(0, .55)
            rr = max(.0013, r0 * rng.uniform(.06, .35) * (1 - dist / (r0 * 18)))
            el = 1 + 2.5 * (dist / (r0 * 9)) * rng.random()
            ca, sa = math.cos(a), math.sin(a)
            stamp(g, msk, x0 + ca * dist, y0 + sa * dist, rr * el * 1.5,
                  lambda dx, dy, rr=rr, el=el, ca=ca, sa=sa: sm(rr - np.hypot((dx * ca + dy * sa) / el,
                                                                            -dx * sa + dy * ca), -.0006, .0006))
        age = rng.uniform(0, .85)
        layers.append((C(*col), msk, age, ink_r))
    # drip trails from a carried can / brush
    for _ in range(3):
        ci = int(rng.choice(len(pal), p=weights / weights.sum()))
        msk = np.zeros((n, n))
        for (x0, y0) in path(rng, rng.uniform(0, W), rng.uniform(0, W), rng.uniform(0, 6.3), rng.uniform(.4, 1.1),
                             .008, .05):
            if rng.random() > .22:
                continue
            rr = rng.uniform(.0018, .005)
            stamp(g, msk, x0 + rng.normal(0, .004), y0 + rng.normal(0, .004), rr * 1.5, disc(rr, .0006))
        layers.append((C(*pal[ci][0]), msk, rng.uniform(0, .6), pal[ci][1]))
    # two larger blots where a loaded brush or a can lid was set down
    for _ in range(2):
        ci = int(rng.choice(len(pal), p=weights / weights.sum()))
        msk = np.zeros((n, n))
        r0 = rng.uniform(.03, .05); ph = rng.uniform(0, 6.3, 3); el = rng.uniform(1, 1.5)
        stamp(g, msk, rng.uniform(0, W), rng.uniform(0, W), r0 * el * 1.4,
              lambda dx, dy, r0=r0, ph=ph, el=el: sm(r0 * (1 + .1 * np.sin(3 * np.arctan2(dy, dx) + ph[0])
                                                           + .06 * np.sin(8 * np.arctan2(dy, dx) + ph[1]))
                                                     - np.hypot(dx / el, dy), -.0008, .0008))
        layers.append((C(*pal[ci][0]), msk, rng.uniform(.3, .7), pal[ci][1]))
    # a couple of trodden smears
    for _ in range(3):
        msk = np.zeros((n, n))
        stroke(g, msk, path(rng, rng.uniform(0, W), rng.uniform(0, W), rng.uniform(0, 6.3), rng.uniform(.06, .2),
                            .002, .05), rng.uniform(.006, .012), 1.0)
        msk = blur(g, msk, .002) * sm(fbm(g, rng, .006, .006, 3), -.6, .9)
        ci = int(rng.choice(len(pal), p=weights / weights.sum()))
        layers.append((C(*pal[ci][0]), np.clip(msk, 0, 1), .9, pal[ci][1]))
    wearn = fbm(g, rng, .012, .012, 4)
    paint_any = np.zeros((n, n)); rough_p = np.zeros((n, n)); h_p = np.zeros((n, n))
    for col, msk, age, ink_r in layers:
        cov = msk * np.clip(1 - age * .7 * sm(wearn, -1.2, .8), 0, 1)
        alb = lerp(alb, col * (1 + .03 * k["fine"])[..., None], cov * .95)
        paint_any = np.maximum(paint_any, cov)
        rough_p = np.where(cov > .3, ink_r + .2 * age, rough_p)
        h_p = np.maximum(h_p, cov * (1 - age * .6))
    dirt = sm(fbm(g, rng, .25, .25, 4), .6, 1.8)
    alb *= (1 - .03 * dirt)[..., None]
    hh = .0003 * k["low"] * .3 + .0001 * k["fine"] + .00012 * k["agg"] - .0004 * k["pits"] - .0006 * k["crack"]
    hh += .00035 * blur(g, h_p, .0006)
    rough = .74 + .04 * k["mid"] - .1 * k["burn"] + .06 * dirt
    rough = lerp1(rough, rough_p, paint_any)
    mat = finish(short, g, alb, rough, hh, 1.8)
    return short, floor_slab(), mat


def floor_dark():
    """UI·MOTION·ICON — 기름 밴 짙은 콘크리트: 기름 얼룩(테두리 진함, 윤기), 방울, 쇳가루, 실금."""
    short = "floor_dark"
    rng = np.random.default_rng(1204)
    g = Grid(W, W, wrap_y=True); n = g.n
    alb, k = _concrete(g, rng, (.215, .21, .2), 1.4)
    alb = lerp(alb, C(.38, .37, .355), k["agg"] * .45)
    alb = lerp(alb, C(.12, .12, .115), k["pits"] * .6)
    alb = lerp(alb, C(.10, .10, .095), k["crack"] * .6)
    # oil stains: soaked soft-edged pools with a slightly darker wicking margin; overlaps go darker
    inner = sm(fbm(g, rng, .03, .03, 4), -1, 1.5)
    wrp = fbm(g, rng, .09, .09, 4, .45)
    oil = np.zeros((n, n)); gloss = np.zeros((n, n))
    for _ in range(7):
        x0, y0 = rng.uniform(0, W), rng.uniform(0, W)
        R0 = rng.uniform(.04, .2); el = rng.uniform(1, 1.6); a = rng.uniform(0, 6.3)
        ca, sa = math.cos(a), math.sin(a)
        ag = rng.uniform(0, 1)
        tmp = np.full((n, n), 9.0)
        stamp(g, tmp, x0, y0, R0 * el * 1.5, lambda dx, dy, R0=R0, el=el, ca=ca, sa=sa:
              np.hypot((dx * ca + dy * sa) / el, -dx * sa + dy * ca) / R0, op="min")
        dd = tmp + .12 * wrp
        body = (1 - sm(dd, .5, 1.0)) * (.8 + .2 * inner)
        margin = np.exp(-((dd - .93) / .06) ** 2) * (tmp < 2)
        s = np.clip((.45 + .25 * (1 - ag)) * body + .18 * margin, 0, 1)
        oil = 1 - (1 - oil) * (1 - s)
        gloss = np.maximum(gloss, body * (1 - .6 * ag))
    drops = np.zeros((n, n))
    for _ in range(40):
        rr = rng.uniform(.002, .008)
        stamp(g, drops, rng.uniform(0, W), rng.uniform(0, W), rr * 1.5, disc(rr, .001))
    for _ in range(2):                                     # drip trail from a leaking machine moved across
        for (x0, y0) in path(rng, rng.uniform(0, W), rng.uniform(0, W), rng.uniform(0, 6.3), rng.uniform(.5, 1.2),
                             .01, .04):
            if rng.random() > .2:
                continue
            rr = rng.uniform(.002, .009)
            stamp(g, drops, x0 + rng.normal(0, .005), y0 + rng.normal(0, .005), rr * 1.5, disc(rr, .001))
    oil = 1 - (1 - oil) * (1 - .6 * drops)
    gloss = np.maximum(gloss, drops * .8)
    alb *= (1 - .45 * oil)[..., None]
    # dusty traffic film and metal swarf specks
    dust = sm(fbm(g, rng, .3, .3, 4), -.2, 1.6) * (1 - oil)
    alb = lerp(alb, C(.36, .35, .33), dust * .18)
    sw = sm(fbm(g, rng, .0018, .0018, 2), 2.6, 3.0) * sm(fbm(g, rng, .2, .2, 3), 0, 1.2)
    alb = lerp(alb, C(.55, .55, .53), sw * .7)
    sc = np.zeros((n, n))
    for _ in range(60):
        stroke(g, sc, path(rng, rng.uniform(0, W), rng.uniform(0, W), rng.uniform(0, 6.3), rng.uniform(.03, .2),
                           .0012, .03), .0005, rng.uniform(.2, .5))
    alb = lerp(alb, alb * 1.4 + .02, sc * .4)
    hh = .0003 * k["low"] * .3 + .00011 * k["fine"] + .00015 * k["agg"] - .0004 * k["pits"] - .0007 * k["crack"]
    hh += .00003 * sw - .00003 * sc
    rough = .76 + .05 * k["mid"] - .08 * k["burn"] + .06 * dust
    rough = lerp1(rough, .26 + .1 * inner, np.clip(gloss, 0, 1)) - .15 * sw
    mat = finish(short, g, alb, rough, hh, 1.8)
    return short, floor_slab(), mat


def floor_slab():
    mb = MB()
    mb.box((-1, -1, -FT), (1, 1, 0))
    return mb


# ============================================================ build

WALLS = [wall_green_planks, wall_white_brick, wall_mint_tile, wall_dark_wood, wall_grey_metal, wall_white_plaster,
         wall_tin]
FLOORS = [floor_boards, floor_lino, floor_paint, floor_dark]

INFO = {
    "wall_green_planks": ("녹색 판자벽", ["PHOTO"]),
    "wall_white_brick": ("흰 회칠 벽돌벽", ["GRAPHIC"]),
    "wall_mint_tile": ("연민트 회벽·타일 허리벽", ["WEB"]),
    "wall_dark_wood": ("짙은 나무 판벽", ["TYPE"]),
    "wall_grey_metal": ("회녹색 철판벽", ["UI"]),
    "wall_white_plaster": ("흰 회벽", ["COLOR"]),
    "wall_tin": ("골함석 벽", ["ICON"]),
    "floor_boards": ("나무 마루", ["PHOTO", "TYPE"]),
    "floor_lino": ("체크무늬 리놀륨 바닥", ["WEB"]),
    "floor_paint": ("페인트 튄 콘크리트 바닥", ["COLOR", "GRAPHIC"]),
    "floor_dark": ("기름 밴 콘크리트 바닥", ["UI", "MOTION", "ICON"]),
}


def build(fn, is_wall):
    short = fn.__name__
    log("build", short)
    short, mb, mat = fn()
    r = m.empty(f"SURF.{short}")
    mb.build(f"{short} ~ surf", mat, r, wall_uv if is_wall else floor_uv)
    return r, mb.tris()


todo = [(f, False) for f in FLOORS] + [(f, True) for f in WALLS]   # floors first: front row of the preview grid
if ONLY:
    todo = [(f, w) for f, w in todo if f.__name__ in ONLY]
roots, tris = [], {}
for fn, is_wall in todo:
    r, t = build(fn, is_wall)
    roots.append(r); tris[r.name] = t
    log("TRIS", r.name, t)
bpy.context.view_layer.update()

man_v = {}
for r in roots:
    short = r.name.split(".", 1)[1]
    lab, shops = INFO[short]
    wall = short.startswith("wall")
    e = {"label": lab, "role": "prop", "display": ["wall"] if wall else ["floor"], "tris": tris[r.name],
         "material": f"surf {short}", "shops": shops, "tile": 2.0, "texture": N}
    if wall:
        e.update(face="Blender y = -0.05 facing -Y (web z = +0.05 facing +Z); front-most parts (trims, rivets, tin crests) touch it, flat field sits 0-16 mm behind",
                 uv="u = (x+1)/2, v = z/3.2", seamless="left-right")
    else:
        e.update(top="z = 0 (web y = 0)", uv="u = (x+1)/2, v = (y+1)/2", seamless="both")
    man_v[r.name] = e

if ONLY is None:
    man, step, cols = m.export(KIT, roots, man_v, meta={
        "notes": "벽 2.0×0.1×3.2 (보이는 면 y=-0.05, -Y), 바닥 2.0×2.0×0.03 (윗면 z=0). 2 m 마다 이음매 없이 반복. "
                 "재질 이름 'surf <모듈>'."})
    log("GLB bytes", man["bytes"])
    for v in man["variants"]:
        log("SIZE", v["node"], v["size"])
else:
    step, cols = None, None


# ============================================================ check renders

def qa_scene():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising = True
    s.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("qa world"); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.78, .79, .8, 1); bg.inputs[1].default_value = .7
    cam = bpy.data.objects.new("qa cam", bpy.data.cameras.new("qa cam")); s.collection.objects.link(cam)
    s.camera = cam
    sd = bpy.data.lights.new("qa sun", "SUN"); sd.energy = 4.5; sd.angle = math.radians(2)
    sun = bpy.data.objects.new("qa sun", sd); s.collection.objects.link(sun)
    gm = bpy.data.meshes.new("qa ground")
    gm.from_pydata([(-6, -8, 0), (8, -8, 0), (8, -.05, 0), (-6, -.05, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("qa ground", gm); s.collection.objects.link(ground)
    ground.data.materials.append(m.flat("qa ground", (.42, .41, .39), 0, .85))
    return s, cam, sun, ground


def look(cam, loc, at, lens):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(at) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_start = .01


def aim_sun(sun, d):
    sun.rotation_euler = Vector(d).normalized().to_track_quat("-Z", "Y").to_euler()


def render_to(s, path_, res):
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.filepath = str(path_)
    bpy.ops.render.render(write_still=True)


def read_png(path_):
    im = bpy.data.images.load(str(path_))
    w, h = im.size
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(h, w, 4)


def write_png(path_, arr):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("qa out", w, h, alpha=False)
    im.pixels.foreach_set(arr.ravel())
    im.filepath_raw = str(path_); im.file_format = "PNG"; im.save()
    bpy.data.images.remove(im)


def seam_shots(roots):
    s, cam, sun, ground = qa_scene()
    home = {r.name: r.location.copy() for r in roots}
    meshes = [o for o in s.objects if o.type == "MESH" and o.name not in ("qa ground",)]
    for r in roots:
        short = r.name.split(".", 1)[1]
        wall = short.startswith("wall")
        r.location = (0, 0, 0)
        bpy.context.view_layer.update()
        kids = [o for o in r.children_recursive if o.type == "MESH"]
        offs = [(2, 0, 0)] if wall else [(2, 0, 0), (0, 2, 0), (2, 2, 0)]
        dups = []
        for o in kids:
            for off in offs:
                d = bpy.data.objects.new(o.name + " qa", o.data)
                s.collection.objects.link(d)
                d.matrix_world = Matrix.Translation(Vector(off)) @ o.matrix_world
                dups.append(d)
        keep = set(kids) | set(dups) | ({ground} if wall else set())
        for o in meshes + [ground]:
            o.hide_render = o not in keep
        outs = []
        if wall:
            aim_sun(sun, (.78, .36, -.52))
            look(cam, (1.4, -4.7, 1.7), (1.0, 0, 1.6), 30)
            render_to(s, PREV / f"_qa_{short}_a.png", (900, 720))
            aim_sun(sun, (.85, .28, -.45))
            look(cam, (.5, -1.45, 1.5), (1.0, -.05, 1.15), 35)
            render_to(s, PREV / f"_qa_{short}_b.png", (900, 720))
        else:
            aim_sun(sun, (.35, .75, -.42))
            look(cam, (1.0, -2.4, 3.3), (1.0, 1.0, 0), 28)
            render_to(s, PREV / f"_qa_{short}_a.png", (900, 720))
            look(cam, (.55, .15, 1.0), (1.0, 1.0, 0), 32)
            render_to(s, PREV / f"_qa_{short}_b.png", (900, 720))
        a = read_png(PREV / f"_qa_{short}_a.png"); b = read_png(PREV / f"_qa_{short}_b.png")
        write_png(PREV / f"{KIT}__seam_{short}.png", np.concatenate([a, b], 1))
        for p in (PREV / f"_qa_{short}_a.png", PREV / f"_qa_{short}_b.png"):
            p.unlink()
        log("SEAM PNG", PREV / f"{KIT}__seam_{short}.png")
        for d in dups:
            bpy.data.objects.remove(d, do_unlink=True)
        r.location = home[r.name]
    for o in s.objects:
        o.hide_render = False
    for nm_ in ("qa cam", "qa sun", "qa ground"):
        bpy.data.objects.remove(bpy.data.objects[nm_], do_unlink=True)
    s.camera = None


if not NO_RENDER:
    seam_shots(roots)
    if ONLY is None:
        # market_core.preview frames a compact grid; lay the panels out for it instead (after export, so the GLB
        # is unaffected): walls in one row, floors in front (lifted 1 mm off the preview ground)
        ws = [r for r in roots if r.name.startswith("SURF.wall")]
        fs = [r for r in roots if r.name.startswith("SURF.floor")]
        for i, r in enumerate(ws):
            r.location = ((i - (len(ws) - 1) / 2) * 2.25, 1.0, 0)
        for i, r in enumerate(fs):
            r.location = ((i - (len(fs) - 1) / 2) * 2.25, -1.6, .001)
        m.preview(KIT, 18.0, 1, rows=1, res=(1600, 1000), samples=24)
log("DONE")
