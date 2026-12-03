"""props_type_b 전용 도우미 (TYPE 보조 키트). market_core / print_common 은 읽기만 한다.

- HAtlas: 알베도 + 거칠기 + 높이(→ 노멀맵) 를 함께 담는 인쇄면 아틀라스.
  활자 면(납 활자·판틀 조판)은 글리프가 실제로 솟아 보이도록 높이를 그려 노멀맵으로 굽는다.
- Face: 활자 면 / 인쇄물 구성 도구. 활자 면은 마지막에 좌우 반전(기존 나무 활자·납 활자와 같은 규칙),
  인쇄물(종이·카드)은 바로 읽히는 방향으로 그린다.
- 작은 형상 도우미: 평면 사각형(pquad), 굵은 꺾은선 단면(bar_outline), 네모 고리판(square_ring),
  둥근 사각 고리(contour_ring), 톱니 쐐기(quoin), 펜촉(nib), 코일 스프링 점.
"""
import math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

import market_core as m
import print_common as pc

RAD = math.radians
INK = (.06, .06, .08)
RED = (.70, .10, .08)

FONT_FILES = {"orn": "seguisym.ttf", "bodoni": "BOD_R.TTF", "bodoni_b": "BOD_B.TTF"}


def load_fonts():
    for k, fn in FONT_FILES.items():
        p = pc.FONTS / fn
        f = None
        if p.exists():
            try:
                f = bpy.data.fonts.load(str(p), check_existing=True)
            except Exception:
                f = None
        pc._FONTS[k] = f or pc.font("serif")


# ---------------------------------------------------------------- raster helpers

def blur(a, it=1):
    for _ in range(it):
        p = np.pad(a, 1, mode="edge")
        a = (2 * p[1:-1, 1:-1] + p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 6
    return a


def erode(mask, k):
    b = mask > .5
    for _ in range(k):
        p = np.pad(b, 1, mode="constant", constant_values=False)
        b = b & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return b.astype(float)


def noise(h, w, cells, rng, octv=4, sx=1, sy=1):
    n = max(h, w)
    return m.fbm(n, cells, rng, octv, sx, sy)[:h, :w]


def mix(a, b, t):
    t = np.clip(t, 0, 1)
    if np.ndim(t) == 2:
        t = t[..., None]
    return a * (1 - t) + np.asarray(b) * t


def paste_max(dst, src, x0, y0):
    H, W = dst.shape
    h, w = src.shape
    xs0, ys0 = max(0, x0), max(0, y0)
    xs1, ys1 = min(W, x0 + w), min(H, y0 + h)
    if xs0 >= xs1 or ys0 >= ys1:
        return
    dst[ys0:ys1, xs0:xs1] = np.maximum(dst[ys0:ys1, xs0:xs1], src[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0])


_GC = {}


def glyph(s, px, fk):
    """Tight-cropped coverage mask of a string (one line) and the baseline row inside the crop."""
    key = (s, round(px, 2), fk)
    if key in _GC:
        return _GC[key]
    msk, base = pc.text_mask(s, px, fk)
    cols = np.where(msk.max(0) > .05)[0]
    rows = np.where(msk.max(1) > .05)[0]
    if not len(cols):
        out = (np.zeros((1, 1)), 0)
    else:
        out = (msk[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1], base - rows[0])
    _GC[key] = out
    return out


def stamp(dst, s, x, y, px, fk="serif", align="center", valign="base", rot=0):
    """Paste text into a 2D mask. Horizontal anchor on the ink box; y = baseline or ink-box centre.
    Returns the ink box (x0, y0, x1, y1)."""
    g, b = glyph(s, px, fk)
    if rot:
        g = np.rot90(g, rot)
    h, w = g.shape
    x0 = x - (w / 2 if align == "center" else w if align == "right" else 0)
    y0 = y - h / 2 if (valign == "center" or rot) else y - b
    x0, y0 = int(round(x0)), int(round(y0))
    paste_max(dst, g, x0, y0)
    return x0, y0, x0 + w, y0 + h


def rect_mask(h, w, x0, y0, x1, y1):
    xs, ys = pc.grid_xy(h, w)
    return np.clip(np.minimum(np.minimum(xs - x0, x1 - xs), np.minimum(ys - y0, y1 - ys)) + .5, 0, 1)


def seg_mask(h, w, x0, y0, x1, y1, r):
    xs, ys = pc.grid_xy(h, w)
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    d = np.hypot(xs - (x0 + t * dx), ys - (y0 + t * dy))
    return np.clip(r - d + .5, 0, 1)


def diamond_mask(h, w, cx, cy, rx, ry):
    return pc.poly_mask(h, w, [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)])


def ellipse_mask(h, w, cx, cy, rx, ry, ang=0.0):
    xs, ys = pc.grid_xy(h, w)
    ca, sa = math.cos(ang), math.sin(ang)
    u = ((xs - cx) * ca + (ys - cy) * sa) / rx
    v = (-(xs - cx) * sa + (ys - cy) * ca) / ry
    d = np.sqrt(u * u + v * v)
    return np.clip((1 - d) * min(rx, ry) + .5, 0, 1)


# ---------------------------------------------------------------- composition (type face / print)

class Face:
    """Composes a forme (type bodies + inked faces) or a printed sheet with the same calls.
    body = raised type bodies (shoulder), ink = printing surface, seam = joints between sorts."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.ink = np.zeros((h, w))
        self.ink2 = np.zeros((h, w))
        self.body = np.zeros((h, w))
        self.seam = np.zeros((h, w))

    def sort(self, x0, y0, x1, y1):
        x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1))
        X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
        if X0 >= X1 or Y0 >= Y1:
            return
        self.body[Y0:Y1, X0:X1] = 1
        s = self.seam
        s[Y0:Y1, X0] = 1; s[Y0:Y1, X1 - 1] = 1
        s[Y0, X0:X1] = 1; s[Y1 - 1, X0:X1] = 1

    def text(self, s, cx, base, px, fk="serif", second=False, align="center", pad=.08, sorts=True):
        tgt = self.ink2 if second else self.ink
        x0, y0, x1, y1 = stamp(tgt, s, cx, base, px, fk, align, "base")
        if sorts:
            top, bot = base - px * .98, base + px * .26
            if len(s) > 1 and " " not in s:
                step = (x1 - x0 + 2 * pad * px) / len(s)
                for k in range(len(s)):
                    self.sort(x0 - pad * px + k * step, top, x0 - pad * px + (k + 1) * step, bot)
            else:
                self.sort(x0 - pad * px, top, x1 + pad * px, bot)
        return x0, y0, x1, y1

    def orn(self, ch, cx, cy, px, rot=0, second=False, pad=2, fit=None):
        """Ornament glyph centred at (cx, cy). fit = wanted ink height in px (overrides the font size)."""
        tgt = self.ink2 if second else self.ink
        if fit:
            g, _ = glyph(ch, 100, "orn")
            px = 100 * fit / max(1, g.shape[0])
        x0, y0, x1, y1 = stamp(tgt, ch, cx, cy, px, "orn", "center", "center", rot)
        self.sort(x0 - pad, y0 - pad, x1 + pad, y1 + pad)
        return x0, y0, x1, y1

    def rule(self, x0, y0, x1, y1, t, second=False):
        self.sort(x0, y0, x1, y1)
        tgt = self.ink2 if second else self.ink
        if (x1 - x0) >= (y1 - y0):
            c = (y0 + y1) / 2
            tgt[:] = np.maximum(tgt, rect_mask(self.h, self.w, x0 + 1, c - t / 2, x1 - 1, c + t / 2))
        else:
            c = (x0 + x1) / 2
            tgt[:] = np.maximum(tgt, rect_mask(self.h, self.w, c - t / 2, y0 + 1, c + t / 2, y1 - 1))

    def mask(self, msk, second=False, body_pad=2):
        """Arbitrary ink shape on its own body (cut ornament / block)."""
        tgt = self.ink2 if second else self.ink
        tgt[:] = np.maximum(tgt, msk)
        ys, xs = np.where(msk > .1)
        if len(xs):
            self.sort(xs.min() - body_pad, ys.min() - body_pad, xs.max() + 1 + body_pad, ys.max() + 1 + body_pad)

    def lines(self, x0, y0, x1, y1, px, rng, lead=1.3, fk="serif", alphabet="0123456789", sep=" ",
              ragged=.22, leaders=.15):
        """Lines of single-glyph sorts (figures / signs only — never words) with quad spaces."""
        lh = px * lead
        y = y0 + px
        sw = px * .52
        while y + px * .3 <= y1:
            x = x0
            end = x1 if rng.random() > ragged else x0 + (x1 - x0) * rng.uniform(.3, .8)
            while x + sw <= end:
                if rng.random() < leaders and x + sw * 8 < end:
                    for _ in range(int(rng.integers(4, 9))):
                        self.text(".", x + sw / 2, y, px, fk)
                        self.sort(x, y - px * .98, x + sw, y + px * .26)
                        x += sw
                    continue
                n = int(rng.integers(1, 5))
                for _ in range(n):
                    if x + sw > end:
                        break
                    ch = alphabet[int(rng.integers(len(alphabet)))]
                    stamp(self.ink, ch, x + sw / 2, y, px, fk, "center", "base")
                    self.sort(x, y - px * .98, x + sw, y + px * .26)
                    x += sw
                x += sw * rng.choice([.5, .5, 1.0])
            y += lh


def finish_type(F, rng, mirror=True, lead=(.38, .38, .40), ink_wear=.08):
    """Lead forme → (albedo, roughness, height). Mirrored like real type (reads backwards)."""
    ink = np.clip(F.ink + F.ink2, 0, 1)
    body = np.maximum(F.body, (ink > .3).astype(float))
    seam = F.seam * body
    if mirror:
        ink, body, seam = ink[:, ::-1], body[:, ::-1], seam[:, ::-1]
    h, w = ink.shape
    n1 = noise(h, w, 10, rng, 4)
    n2 = noise(h, w, 40, rng, 2)
    deep = np.ones((h, w, 3)) * np.array((.13, .13, .14)) * (.75 + .5 * n1)[..., None]
    shoulder = np.ones((h, w, 3)) * np.array(lead) * (.82 + .3 * n1)[..., None] * (.92 + .12 * n2)[..., None]
    smudge = m._smooth(noise(h, w, 6, rng, 4), .45, .8)
    shoulder = mix(shoulder, np.array((.08, .08, .09)), smudge * .45)
    wear = m._smooth(noise(h, w, 18, rng, 4), .62, .74) * ink_wear * 3
    inkc = mix(np.ones((h, w, 3)) * np.array((.028, .028, .036)), np.array((.42, .41, .40)), np.clip(wear, 0, .8))
    alb = mix(deep, shoulder, body)
    alb = mix(alb, inkc, ink)
    alb = alb * (1 - .32 * seam)[..., None]
    hgt = blur(body * .05 + ink * .07 - seam * .02, 1)
    rough = .62 - .2 * body
    rough = rough * (1 - ink) + (.24 + .3 * np.clip(wear, 0, 1)) * ink
    return alb, rough, hgt


def finish_print(F, rng, paper=(.95, .93, .87), c1=INK, c2=RED, deboss=.06, fox=.05):
    h, w = F.ink.shape
    alb = pc.paper_base(h, w, paper, rng, .06, fox)
    t1 = noise(h, w, 30, rng, 3)
    alb = mix(alb, np.array(c1) * (.85 + .3 * t1)[..., None], F.ink * .96)
    alb = mix(alb, np.array(c2) * (.85 + .3 * t1)[..., None], F.ink2 * .94)
    allink = np.clip(F.ink + F.ink2, 0, 1)
    hgt = noise(h, w, 50, rng, 2) * .008 - blur(allink, 2) * deboss
    rough = .86 - .3 * allink
    return alb, rough, hgt


# ---------------------------------------------------------------- atlases

class HAtlas(pc.Atlas):
    """Print atlas that also carries a height field (→ tangent-space normal map)."""

    def __init__(self, name, w, h, color=(.5, .5, .5)):
        super().__init__(name, w, h, color)
        self.hgt = np.zeros((h, w))
        self.pending = []

    def add(self, key, alb, rough=.8, hgt=None):
        self.pending.append((key, alb, rough, hgt))

    def pack(self):
        """Place pending regions tallest-first (better shelf packing)."""
        for key, alb, rough, hgt in sorted(self.pending, key=lambda p: -p[1].shape[0]):
            h, w = alb.shape[:2]
            v = self.alloc(key, w, h)
            v[:] = np.clip(alb, 0, 1)
            x, y, _, _ = self.rects[key]
            self.rough[y:y + h, x:x + w] = rough
            if hgt is not None:
                self.hgt[y:y + h, x:x + w] = hgt
        self.pending = []

    def material(self, normal=1.0, rough_div=4):
        # roughness is re-encoded as PNG by the glTF exporter → keep that map small (it is low-frequency anyway)
        H, W = self.rough.shape
        rs = self.rough.reshape(H // rough_div, rough_div, W // rough_div, rough_div).mean((1, 3))
        self.mat = pc.arrays_mat(self.name, self.img, rs, h=self.hgt, normal=normal)
        return self.mat


class DecalAtlas:
    """RGBA decal sheet (gold lining) → alpha-mask material."""

    def __init__(self, name, w, h, color=(.80, .62, .28)):
        self.name, self.W, self.H = name, w, h
        self.color = np.array(color)
        self.alpha = np.zeros((h, w))
        self.rects = {}
        self._x = self._y = self._row = 0

    def put(self, key, alpha):
        h, w = alpha.shape
        if self._x + w > self.W:
            self._x = 0; self._y += self._row; self._row = 0
        if self._y + h > self.H:
            raise RuntimeError(f"decal atlas full at {key}")
        x, y = self._x, self._y
        self.alpha[y:y + h, x:x + w] = alpha
        self.rects[key] = (x, y, w, h)
        self._x += w + 2
        self._row = max(self._row, h + 2)

    def uv(self, key):
        x, y, w, h = self.rects[key]
        return (x / self.W, 1 - (y + h) / self.H, (x + w) / self.W, 1 - y / self.H)

    def material(self, rng):
        # flat colour + scalar roughness keeps the RGBA PNG tiny; wear lives in the alpha
        alb = np.ones((self.H, self.W, 3)) * self.color
        wear = m._smooth(noise(self.H, self.W, 12, rng, 4), .66, .72)
        a = (self.alpha * (1 - wear) > .5).astype(float)
        self.mat = pc.arrays_mat(self.name, alb, .34, metallic=.9, alpha=a)
        return self.mat


def profile_alpha(outline, ppm, inset_m, line_m, pad=4):
    """Gold lining inside a 2D outline (metres). Returns (alpha HxW, (a0, b0, a1, b1) metric bbox)."""
    A = [p[0] for p in outline]
    B = [p[1] for p in outline]
    a0, a1, b0, b1 = min(A), max(A), min(B), max(B)
    w = int(math.ceil((a1 - a0) * ppm)) + 2 * pad
    h = int(math.ceil((b1 - b0) * ppm)) + 2 * pad
    pts = [((a - a0) * ppm + pad, (b1 - b) * ppm + pad) for a, b in outline]
    msk = pc.poly_mask(h, w, pts)
    k0 = max(1, int(round(inset_m * ppm)))
    k1 = k0 + max(1, int(round(line_m * ppm)))
    line = np.clip(erode(msk, k0) - erode(msk, k1), 0, 1)
    line = np.clip(blur(line, 1) * 1.6, 0, 1)
    return line, (a0 - pad / ppm, b0 - pad / ppm, a1 + pad / ppm, b1 + pad / ppm)


# ---------------------------------------------------------------- geometry

def pquad(name, c, ua, va, size, mat, parent=None, uvr=(0, 0, 1, 1)):
    """Quad centred at c spanning ua (u) × va (v). Normal = ua × va."""
    c, ua, va = Vector(c), Vector(ua).normalized(), Vector(va).normalized()
    w, h = size[0] / 2, size[1] / 2
    vs = [c - ua * w - va * h, c + ua * w - va * h, c + ua * w + va * h, c - ua * w + va * h]
    u0, v0, u1, v1 = uvr
    return pc.mesh(name, [tuple(v) for v in vs], [(0, 1, 2, 3)], mat, parent,
                   uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def bar_outline(pts, half):
    """Closed 2D outline of a thick polyline; half = scalar or per-point half widths."""
    P = [Vector(p) for p in pts]
    hw = half if isinstance(half, (list, tuple)) else [half] * len(P)
    L, R = [], []
    for i, p in enumerate(P):
        a = P[max(i - 1, 0)]
        b = P[min(i + 1, len(P) - 1)]
        t = (b - a).normalized()
        nrm = Vector((-t.y, t.x))
        L.append(p + nrm * hw[i])
        R.append(p - nrm * hw[i])
    return [tuple(v) for v in L + R[::-1]]


def _ring_faces(n, rings):
    faces = []
    for a, b in rings:
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    return faces


def contour_ring(name, outer, inner, z0, z1, mat, parent=None, uv=.05):
    """Wall between two closed 2D contours (same point count), z0..z1, with top and bottom ring faces."""
    n = len(outer)
    verts = [(x, y, z0) for x, y in outer] + [(x, y, z1) for x, y in outer] + \
            [(x, y, z1) for x, y in inner] + [(x, y, z0) for x, y in inner]
    faces = _ring_faces(n, [(0, n), (n, 2 * n), (2 * n, 3 * n), (3 * n, 0)])
    o = pc.mesh(name, verts, faces, mat, parent, uv=uv)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def square_ring(name, half, r_in, z0, z1, mat, parent=None, segs=32, uv=.05):
    """Square plate (±half) with a round hole r_in."""
    outer, inner = [], []
    for k in range(segs):
        a = 2 * math.pi * k / segs + math.pi / 4
        s = half / max(abs(math.cos(a)), abs(math.sin(a)))
        outer.append((s * math.cos(a), s * math.sin(a)))
        inner.append((r_in * math.cos(a), r_in * math.sin(a)))
    return contour_ring(name, outer, inner, z0, z1, mat, parent, uv)


def quoin_outlines(L, W, teeth=16, amp=.0007, gap=.0006, slide=.004):
    """Two toothed wedges of a quoin pair (local XY, centred). Returns (lower, upper) outlines."""
    a, b = .22 * W, -.22 * W
    pts = []
    for k in range(teeth + 1):
        x = -L / 2 + L * k / teeth
        y = a + (b - a) * k / teeth + (amp if k % 2 else -amp)
        pts.append((x, y))
    lower = [(-L / 2, -W / 2), (L / 2, -W / 2)] + [(x, y - gap / 2) for x, y in reversed(pts)]
    upper = [(x + slide, y + gap / 2) for x, y in pts] + [(L / 2 + slide, W / 2), (-L / 2 + slide, W / 2)]
    return lower, upper


def gear_outline(n, r_root, r_tip):
    pts = []
    for k in range(n * 4):
        a = 2 * math.pi * k / (n * 4)
        r = r_tip if k % 4 in (1, 2) else r_root
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def nib(name, L, W, mat, parent=None, arch=.0011, nu=8, nv=4):
    """Pen nib sheet along +X (shoulder at x=0, point at x=L), arched cross-section toward +Z."""
    verts, faces = [], []
    for i in range(nu + 1):
        u = i / nu
        if u <= .38:
            hw = W / 2 * (1 - .08 * u)
        else:
            t = (u - .38) / .62
            hw = max(W / 2 * .97 * (1 - t ** 1.25), .00012)
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            k = 1.0 if u < .5 else max(0.15, 1 - (u - .5) * 1.6)
            verts.append((u * L, v * hw, arch * k * (1 - v * v)))
    W1 = nv + 1
    for i in range(nu):
        for j in range(nv):
            faces.append((i * W1 + j, i * W1 + j + 1, (i + 1) * W1 + j + 1, (i + 1) * W1 + j))
    o = pc.mesh(name, verts, faces, mat, parent, uv=.02, smooth=True)
    return o


def helix(r, z0, z1, turns, per=10):
    n = int(turns * per)
    return [(r * math.cos(2 * math.pi * k / per), r * math.sin(2 * math.pi * k / per), z0 + (z1 - z0) * k / n)
            for k in range(n + 1)]
