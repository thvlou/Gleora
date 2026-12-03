"""Gleora market — PHOTO image-reference stock kit (stock_photo_b), stock cells 7-16 of
design/asset-refs/photo/photo-detail.webp (sizes from photo-scale.webp). See IMAGE_ASSETS.md / STOCK.md.

    7 darkroom tray stack     8 amber bottle row      9 open box of film canisters   10 photo-paper envelopes
    11 camera bags on a rack  12 basket of lens caps  13 slide box stack             14 upright albums
    15 tied tripod legs       16 folded reflectors

Run headless:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_photo_b.py -- [render=all|none]

Output: src/assets/market/stock_photo_b.glb + .json, assets-src/market/blend/stock_photo_b.blend,
assets-src/market/previews/stock_photo_b.png and stock_photo_b__vs_ref.png (render beside the reference cell).

Materials (6 texture sets): one printed/finish atlas "stock photo b atlas" + five light-grey value/grain
sets (plastic, glass, card, cloth, wicker) used by the ` tint` materials. A tint material = grey texture x
baseColorFactor (the representative colour from the image); the runtime swaps that factor per instance.
Modules whose pieces differ in colour in the image (trays, slide boxes, bags, albums) use two or three tint
materials that share one texture set. No text, numbers, logos or brands anywhere.
"""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m
import stock_common_pcw as sc
import photo_c_common as pc
from stock_common_pcw import PI, rad
import bpy
import numpy as np
from mathutils import Vector

OPT = dict((a.split("=", 1) + ["1"])[:2] for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
m.reset()
K = sc.Kit("photo")
K.kit = "stock_photo_b"
A = sc.Atlas("stock photo b atlas", 512, seed=57, aux=256)
S, FBM = m._smooth, m.fbm

# ---------------------------------------------------------------- atlas (non-tint finishes)
STEEL = A.region(64, 40).fill((.50, .50, .49), "plastic").hlines(2, (.34, .34, .33), .70, .80, finish="plastic").specks(18, [(.36, .35, .33), (.62, .62, .60)], (.8, 2.0), 3, "plastic")
CANTOP = A.region(48, 48).fill((.58, .58, .57), "plastic").ring(.5, .5, 14, 15.5, (.40, .40, .39), "plastic").ring(.5, .5, 20, 21, (.44, .44, .43), "plastic")
CAPTOP = A.region(56, 56).fill((.085, .085, .08), "plastic").ring(.5, .5, 20, 21.5, (.16, .16, .15), "plastic") \
    .ring(.5, .5, 25, 27.5, (.05, .05, .05), "plastic").specks(30, [(.22, .21, .19)], (.6, 1.2), 4, "plastic")
CAPSIDE = A.region(64, 12).fill((.06, .06, .058), "rubber").vlines(22, (.15, .15, .14), width=1, finish="rubber")
BC_BLK = A.region(48, 16).fill((.07, .07, .068), "plastic").vlines(16, (.16, .16, .15), width=1, finish="plastic")
BC_CRM = A.region(48, 16).fill((.82, .76, .62), "plastic").vlines(16, (.62, .56, .44), width=1, finish="plastic")
BC_ALU = A.region(48, 16).fill((.72, .72, .70), "metal").hlines(4, (.50, .50, .48), width=1, finish="metal")
BULB = A.region(16, 16).fill((.05, .05, .05), "rubber")
PAGES = A.region(64, 24).fill((.84, .78, .64), "card").hlines(9, (.60, .54, .42), seed=1, jitter=.03)
WOOD = A.region(96, 24).fill((.42, .28, .17), "wood")
LEATHER = A.region(32, 32).fill((.36, .22, .12), "leather")
BRASS = A.region(16, 16).fill((.70, .55, .26), "metal")
CHROME = A.region(96, 32).fill((.68, .68, .66), "metal").specks(26, [(.42, .26, .14), (.36, .30, .24)], (.8, 2.2), 7, "card")
DARK = A.region(32, 32).fill((.11, .11, .105), "plastic").specks(14, [(.30, .27, .22)], (.6, 1.4), 9, "plastic")
RUBBER = A.region(32, 16).fill((.06, .06, .058), "rubber").vlines(10, (.12, .12, .115), width=1, finish="rubber")
ROPE = A.region(48, 16).fill((.66, .50, .30), "cloth").vlines(16, (.48, .35, .20), width=1, finish="cloth")
SILVER = A.region(150, 150).fill((.80, .80, .80), "crinkle").specks(1100, [(.66, .66, .67), (.95, .95, .95), (.74, .74, .75), (.90, .90, .90)], (1.0, 3.6), 5, "crinkle")
GOLD = A.region(150, 150).fill((.80, .60, .25), "crinkle").specks(1100, [(.64, .46, .17), (.95, .78, .40), (.72, .52, .21), (.88, .70, .32)], (1.0, 3.6), 6, "crinkle")
WHITE = A.region(110, 110).fill((.88, .86, .79), "cloth")
RIM = A.region(48, 10).fill((.07, .07, .068), "cloth")
NOTCH = A.region(12, 12).fill((.34, .30, .26), "card")
print("ATLAS USE", round(A.usage(), 3), flush=True)
ATL = A.material(normal=.5)


# ---------------------------------------------------------------- tint texture sets (value + grain only)
def _grey(kind, seed, n=256):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    if kind == "plastic":         # moulded tray plastic: pale scratches, chipped pale spots, grime
        tone, sc_ = FBM(n, 3, rng, 4), m._scratches(n, rng, 70)
        grime = S(FBM(n, 6, rng, 4), .55, .85)
        chips = S(FBM(n, 34, rng, 3), .72, .76)
        g = .80 + .06 * tone - .20 * grime + .16 * sc_ + .16 * chips
        return g, .42 + .2 * grime + .15 * sc_, -sc_ * .2 - chips * .2 + FBM(n, 60, rng, 2) * .08
    if kind == "glass":           # bottle glass: clean, a little dust
        tone = FBM(n, 3, rng, 3)
        dust = S(FBM(n, 60, rng, 2), .70, .78)
        g = .88 + .06 * tone + .06 * dust
        return g, .07 + .30 * dust, np.zeros((n, n))
    if kind == "card":            # paper-covered box board: fibre, pale scuffs, soft stains
        fib = FBM(n, 50, rng, 3, sx=3, sy=.6)
        scuff = S(FBM(n, 26, rng, 4), .66, .76)
        stain = S(FBM(n, 4, rng, 4), .50, .90)
        sc_ = m._scratches(n, rng, 40)
        g = .80 + .07 * fib + .12 * scuff - .20 * stain + .10 * sc_
        return g, .84 + .08 * fib, fib * .2 - scuff * .1
    if kind == "cloth":           # canvas / book cloth: weave, fade, wear
        k = 2 * PI * 44 / n
        weave = (np.sin(xx * k) * np.sin(yy * k)) * .5 + .5
        thread = FBM(n, 60, rng, 2, sx=4, sy=.3)
        fade = FBM(n, 3, rng, 4)
        wear = S(FBM(n, 9, rng, 4), .64, .82)
        g = .74 + .09 * weave + .06 * thread + .14 * (fade - .5) + .12 * wear
        return g, .90 + .05 * weave, weave * .4 + thread * .15
    if kind == "wicker":          # woven cane: strands over / under stakes
        rows, stakes = 8, 8
        ph = (yy / n * rows) % 1.0
        row = np.floor(yy / n * rows)
        strand = np.sin(PI * ph) ** .6
        over = .5 + .5 * np.cos(2 * PI * (xx / n * stakes / 2 + row * .5))
        v = strand * (.55 + .45 * over)
        fibre = FBM(n, 40, rng, 2, sx=4, sy=.4)
        g = .26 + .66 * v + .08 * fibre
        return g, .58 + .2 * (1 - v), v
    raise KeyError(kind)


_G = {}
_LIN = {}


def tint(name, kind, srgb, seed, normal=.5):
    """Tint material: factor chosen so texture x factor shows the image's colour `srgb` (0..1)."""
    if kind not in _G:
        _G[kind] = _grey(kind, seed)
        _LIN[kind] = float(np.mean(np.clip(_G[kind][0], 0, 1) ** 2.2))
    g, r, h = _G[kind]
    lin = tuple(min(1.0, .74 * (c ** 2.2) / _LIN[kind]) for c in srgb)
    return pc.tint_mat(f"stock photo b {name} tint", g, r, h, lin, normal, tex_key=f"stock photo b {kind} grey")


TRAY = [tint("tray a", "plastic", (.69, .36, .30), 61, .5), tint("tray b", "plastic", (.47, .55, .61), 61, .5),
        tint("tray c", "plastic", (.49, .50, .36), 61, .5)]
GLASS = tint("amber glass", "glass", (.40, .19, .05), 62, 0)
BOXCARD = tint("canister box", "card", (.84, .78, .64), 63, .4)
SLIDEBOX = [tint("slide box a", "card", (.74, .50, .48), 63, .4), tint("slide box b", "card", (.60, .68, .74), 63, .4),
            tint("slide box c", "card", (.85, .80, .69), 63, .4)]
ENVELOPE = tint("envelope", "card", (.31, .31, .32), 63, .4)
BAG = [tint("bag a", "cloth", (.44, .28, .19), 64, .6), tint("bag b", "cloth", (.45, .45, .31), 64, .6),
       tint("bag c", "cloth", (.26, .25, .24), 64, .6)]
ALBUM = [tint("album a", "cloth", (.42, .45, .30), 64, .6), tint("album b", "cloth", (.52, .30, .24), 64, .6),
         tint("album c", "cloth", (.80, .73, .58), 64, .6)]
BASKET = tint("basket", "wicker", (.78, .56, .32), 65, .9)


# ---------------------------------------------------------------- geometry helpers (on top of sc.B)
def ring(pts, z, off=(0, 0)):
    return [(x + off[0], y + off[1], z) for x, y in pts]


def ell(a, bb, n):
    return [(a * math.cos(2 * PI * i / n), bb * math.sin(2 * PI * i / n)) for i in range(n)]


def rect(w, d):
    return [(w / 2, d / 2), (-w / 2, d / 2), (-w / 2, -d / 2), (w / 2, -d / 2)]


def loft(b, mat, rings, s=.12, smooth=False):
    """Quad bands between closed CCW rings (bottom -> up -> in -> down gives outward-facing walls)."""
    n = len(rings[0])
    per = [0.0]
    big = max(rings, key=lambda r: sum((Vector(r[(i + 1) % n]) - Vector(r[i])).length for i in range(n)))
    for i in range(n):
        per.append(per[-1] + (Vector(big[(i + 1) % n]) - Vector(big[i])).length)
    vd = [0.0]
    for k in range(1, len(rings)):
        vd.append(vd[-1] + max((Vector(rings[k][i]) - Vector(rings[k - 1][i])).length for i in range(n)))
    verts = [p for r in rings for p in r]
    faces, uvs = [], []
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
            uvs.append([(per[i] / s, vd[k] / s), (per[i + 1] / s, vd[k] / s), (per[i + 1] / s, vd[k + 1] / s), (per[i] / s, vd[k + 1] / s)])
    b.chunk(mat, verts, faces, uvs, smooth)


def cap(b, mat, rng_pts, s=.12, up=True, region=None):
    pts = list(rng_pts) if up else list(rng_pts)[::-1]
    if region is None:
        uv = [(p[0] / s, p[1] / s) for p in pts]
    else:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        r = sc._spec(region, "*")
        uv = [sc._lerp_rect(r, (p[0] - min(xs)) / (max(xs) - min(xs)), (p[1] - min(ys)) / (max(ys) - min(ys))) for p in pts]
    b.chunk(mat, pts, [tuple(range(len(pts)))], [uv], False)


def mid_uv(region):
    u0, v0, u1, v1 = region.uv[:4]
    return ((u0 + u1) / 2, (v0 + v1) / 2)


# ---------------------------------------------------------------- 7 tray stack
def tray_stack(b):
    def tray(mat, z0, W, D, H, yaw, dx, dy, full):
        with b.at((dx, dy, z0), (0, 0, yaw)):
            o = lambda w, d, r, z: ring(pc.rrect(w, d, r, 2), z)
            rings = [o(W - .040, D - .040, .016, 0), o(W - .004, D - .004, .020, H - .006), o(W + .012, D + .012, .026, H - .006),
                     o(W + .012, D + .012, .026, H), o(W - .012, D - .012, .018, H)]
            if full:
                rings.append(o(W - .050, D - .050, .012, .006))
            loft(b, mat, rings, .12)
            if full:
                cap(b, mat, rings[-1], .12)
                for i in range(6):
                    b.box(mat, (-.070 + i * .028, 0, .0072), (.008, D - .110, .003), uv=.12, skip=("nz",))
    tray(TRAY[2], 0, .262, .212, .058, rad(.8), .002, .001, False)
    tray(TRAY[1], .030, .256, .207, .058, rad(-1), -.002, -.001, False)
    tray(TRAY[0], .060, .256, .206, .058, rad(1.2), .001, .002, True)


# ---------------------------------------------------------------- 8 amber bottle row
def bottle_row(b):
    def bottle(x, y, r, hb, rn, kind):
        n = 12
        prof = [(0, 0), (r * .90, 0), (r, .006), (r, hb), (r * .84, hb + .010), (rn, hb + .022), (rn, hb + .030)]
        b.lathe(prof, GLASS, (x, y, 0), n=n, uv=.12, phase=x * 30)
        z = hb + .024
        rc = rn + .004
        if kind == "black":
            b.lathe([(rc, z), (rc, z + .024), (0, z + .024)], ATL, (x, y, 0), n=n, uv=[BC_BLK, BULB])
        elif kind == "cream":
            b.lathe([(rc, z), (rc, z + .020), (0, z + .020)], ATL, (x, y, 0), n=n, uv=[BC_CRM, BC_CRM.sub(.4, .2, .6, .8)])
        elif kind == "alu":
            b.lathe([(rc, z), (rc, z + .018), (0, z + .018)], ATL, (x, y, 0), n=n, uv=[BC_ALU, CANTOP])
        else:   # dropper: collar + rubber bulb
            b.lathe([(rc, z), (rc, z + .014), (rc * .62, z + .017), (rc * .70, z + .034), (rc * .45, z + .045), (0, z + .047)],
                    ATL, (x, y, 0), n=n, uv=[BC_BLK, BULB, BULB, BULB, BULB])
    bottle(-.080, .002, .0330, .112, .0125, "black")
    bottle(-.016, -.004, .0270, .082, .0115, "cream")
    bottle(.040, .003, .0250, .078, .0100, "dropper")
    bottle(.090, -.002, .0225, .062, .0100, "alu")


# ---------------------------------------------------------------- 9 open box of film canisters
def canister_box(b):
    W, D, H, t = .190, .112, .048, .0035
    loft(b, BOXCARD, [ring(rect(W, D), 0), ring(rect(W, D), H), ring(rect(W - 2 * t, D - 2 * t), H), ring(rect(W - 2 * t, D - 2 * t), t)], .14)
    cap(b, BOXCARD, ring(rect(W - 2 * t, D - 2 * t), t), .14)
    lh = .030
    with b.at((0, D / 2, H + .001), (rad(-106), 0, 0)):          # lid thrown back on its paper hinge
        b.box(BOXCARD, (0, -D / 2, t / 2), (W + .004, D + .002, t), uv=.14)
        b.box(BOXCARD, (0, -D - .001 + t / 2, -lh / 2), (W + .004, t, lh), uv=.14, skip=("pz",))
        for sx in (-1, 1):
            b.box(BOXCARD, (sx * (W / 2 + .002 - t / 2), -D / 2, -lh / 2), (t, D + .002, lh), uv=.14, skip=("pz",))
    r = .0195
    for row, y in enumerate((-.026, .026)):
        for i in range(4):
            x = -.066 + i * .044 + (.003 if row else -.002)
            b.lathe([(r, t), (r, .042), (r + .0011, .042), (r + .0011, .055), (0, .055)], ATL, (x, y, 0), n=10,
                    uv=[STEEL, STEEL.sub(0, .7, 1, .8), STEEL.sub(0, .6, 1, 1), CANTOP], phase=x * 50 + row)


# ---------------------------------------------------------------- 10 photo-paper envelopes
def paper_envelopes(b):
    W, H, T = .205, .168, .004
    lay = [(-.040, .036, rad(-15), rad(-9)), (-.018, .020, rad(-9), rad(-8)), (.006, .004, rad(-4), rad(-7)), (.034, -.014, rad(4), rad(-6))]
    for x, y, roll, lean in lay:
        with b.at((x, y, abs(math.sin(roll)) * W / 2), (lean, 0, 0)):
            with b.at((0, 0, 0), (0, roll, 0)):
                if True:
                    b.box(ENVELOPE, (0, 0, H / 2), (W, T, H), uv=.14)
                    # flap: shallow rounded tongue folded over the front
                    fy, ft = -T / 2 - .0012, .0012
                    top = [(-W / 2, H), (W / 2, H)]
                    curve = [(W / 2 * math.cos(a), H - .012 - .040 * math.sin(a) ** .7) for a in [PI * k / 8 for k in range(9)]]
                    pts = [(px, fy, pz) for px, pz in (top + curve)[::-1]]
                    cap_uv = [(p[0] / .14, p[2] / .14) for p in pts]
                    b.chunk(ENVELOPE, pts, [tuple(range(len(pts)))], [cap_uv], False)
                    edge_v = [(px, fy, pz) for px, pz in curve] + [(px, fy + ft, pz) for px, pz in curve]
                    n = len(curve)
                    b.chunk(ENVELOPE, edge_v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)],
                            [[(0, 0), (.1, 0), (.1, .05), (0, .05)]] * (n - 1), False)


# ---------------------------------------------------------------- 11 camera bags on a small rack
def bag_rack(b):
    RW, RZ = .44, .405
    for sx in (-1, 1):                                           # freestanding frame: feet, uprights, rail
        b.box(ATL, (sx * .205, 0, .011), (.030, .170, .022), uv=WOOD.rot(1), skip=("nz",))
        b.box(ATL, (sx * .205, .012, .215), (.022, .022, .386), uv=WOOD.rot(1), skip=("nz", "pz"))
    b.box(ATL, (0, .012, RZ + .008), (RW, .020, .050), uv=WOOD)
    b.box(ATL, (0, .012, .045), (RW - .02, .016, .020), uv=WOOD, skip=("nx", "px"))

    def bag(x, mat, w, h, d, drop, yaw):
        pz = RZ + .008
        b.cyl(ATL, (x, -.012, pz), .0075, .034, axis="Y", n=6, uv=WOOD.sub(0, 0, .3, 1))          # peg
        b.cyl(ATL, (x, -.031, pz), .0115, .012, axis="Y", n=6, uv=WOOD.sub(.3, 0, .6, 1))         # peg knob
        zt = pz - drop
        with b.at((x, -.030, zt - h), (0, 0, yaw)):
            o = lambda ww, dd, r, z, oy=0: ring(pc.rrect(ww, dd, r, 1), z, (0, oy))
            rings = [o(w * .84, d * .66, .012, 0), o(w * .98, d * .96, .016, h * .16), o(w, d, .016, h * .62), o(w * .95, d * .86, .014, h * .92),
                     o(w * .86, d * .56, .010, h)]
            loft(b, mat, rings, .12, smooth=True)
            cap(b, mat, rings[0], .12, up=False)
            cap(b, mat, rings[-1], .12)
            # flap over the top and down the front
            fw = w * 1.02
            prof = [(d * .30, h + .001), (-d * .05, h + .006), (-d * .50, h - .006), (-d * .56, h * .70), (-d * .57, h * .44)]
            verts, faces, uvs = [], [], []
            dist = 0
            for k, (py, pzz) in enumerate(prof):
                if k:
                    dist += math.hypot(py - prof[k - 1][0], pzz - prof[k - 1][1])
                kx = 1.0 if k < len(prof) - 1 else .86
                verts += [(-fw / 2 * kx, py, pzz), (fw / 2 * kx, py, pzz)]
            dd = 0
            for k in range(len(prof) - 1):
                d2 = dd + math.hypot(prof[k + 1][0] - prof[k][0], prof[k + 1][1] - prof[k][1])
                faces.append((2 * k + 1, 2 * k, 2 * k + 2, 2 * k + 3))
                uvs.append([(fw / .12, dd / .12), (0, dd / .12), (0, d2 / .12), (fw / .12, d2 / .12)])
                dd = d2
            b.chunk(mat, verts, faces, uvs, True)
            # buckle strap + brass buckle
            b.box(ATL, (0, -d * .58 - .001, h * .50), (.017, .003, h * .46), uv=LEATHER)
            b.box(ATL, (0, -d * .58 - .003, h * .40), (.026, .004, .020), uv=BRASS)
            # shoulder strap: two runs from the bag's ends up to the peg
            for sx in (-1, 1):
                p0 = Vector((sx * w * .44, .004, h * .90))
                p1 = Vector((0, .004, h + drop))
                L = (p1 - p0).length
                ang = math.atan2(p1.x - p0.x, p1.z - p0.z)
                with b.at(tuple((p0 + p1) / 2), (0, ang, 0)):
                    b.box(mat, (0, 0, 0), (.015, .003, L), uv=.12, skip=("nz", "pz"))
                b.box(ATL, (sx * w * .30, .002, h * .932 + drop * .318), (.019, .005, .012), uv=BRASS, rot=(0, ang, 0))
    bag(-.138, BAG[0], .128, .138, .062, .178, rad(5))
    bag(.000, BAG[1], .136, .146, .066, .168, rad(-3))
    bag(.138, BAG[2], .122, .132, .058, .184, rad(4))


# ---------------------------------------------------------------- 12 basket of lens caps
def cap_basket(b):
    n = 14
    rings = [ring(ell(.078, .052, n), 0), ring(ell(.092, .064, n), .030), ring(ell(.100, .072, n), .064), ring(ell(.105, .077, n), .070),
             ring(ell(.101, .073, n), .075), ring(ell(.095, .067, n), .068), ring(ell(.074, .048, n), .012)]
    loft(b, BASKET, rings, .052, smooth=True)
    cap(b, BASKET, rings[-1], .052)
    cap(b, BASKET, rings[0], .052, up=False)
    rng = random.Random(12)
    caps = [(-.038, -.010, .020, .034), (.030, -.016, .022, .035), (.000, .020, .024, .034),
            (-.046, .018, .040, .032), (.044, .014, .042, .034), (.004, -.022, .044, .035),
            (-.022, .002, .058, .035), (.030, -.002, .061, .033)]
    for i, (x, y, z, r) in enumerate(caps):
        tx, ty = rad(rng.uniform(-22, 22)), rad(rng.uniform(-22, 22))
        if i >= 6:
            tx, ty = rad(rng.uniform(-12, 4)), rad(-20 if i == 6 else 16)
        h = .0095
        b.lathe([(0, 0), (r, 0), (r, h), (r * .93, h + .0012), (0, h + .0012)], ATL, (x, y, z), rot=(tx, ty, rng.uniform(0, 6)), n=10,
                uv=[BULB, CAPSIDE, CAPSIDE.sub(0, 0, 1, .3), CAPTOP])


# ---------------------------------------------------------------- 13 slide box stack
def slide_box_stack(b):
    def box(mat, c, yaw, W, D, H):
        with b.at(c, (0, 0, yaw)):
            lh = H * .60
            b.box(mat, (0, 0, (H - lh) / 2 + .001), (W - .007, D - .007, H - lh + .002), uv=.14, skip=("nz", "pz"))
            b.box(mat, (0, 0, H - lh / 2), (W, D, lh), uv=.14, skip=("nz",))
            r, y, z0 = .012, -D / 2 - .0006, H - lh
            pts = [(r * math.cos(a), y, z0 + r * math.sin(a)) for a in [PI * k / 6 for k in range(7)]]
            b.chunk(ATL, pts, [tuple(range(7))], [[mid_uv(NOTCH)] * 7], False)
    box(SLIDEBOX[2], (.004, .002, 0), rad(-2), .168, .112, .040)
    box(SLIDEBOX[1], (-.004, .000, .040), rad(3), .160, .108, .040)
    box(SLIDEBOX[0], (.002, .006, .080), rad(-5), .150, .102, .038)


# ---------------------------------------------------------------- 14 upright albums
def album_upright(b):
    def book(cov, c, yaw, lean, Wd, H, T, dark=False):
        ct = .0045
        with b.at(c, (lean, 0, yaw)):
            b.box(cov, (0, -T / 2 + ct / 2, H / 2), (Wd, ct, H), uv=.14)
            b.box(cov, (0, T / 2 - ct / 2, H / 2), (Wd, ct, H), uv=.14)
            b.box(cov, (-Wd / 2 + ct / 2, 0, H / 2), (ct, T - 2 * ct, H), uv=.14, skip=("ny", "py"))
            b.box(ATL, (.003, 0, H / 2), (Wd - ct - .008, T - 2 * ct, H - .014), uv={"px": PAGES.rot(1), "*": PAGES}, skip=("ny", "py", "nx"))
    book(ALBUM[0], (-.030, -.052, 0), rad(3), rad(-5), .182, .246, .042)
    book(ALBUM[1], (.006, -.004, 0), rad(1), rad(-6), .176, .252, .040)
    book(ALBUM[2], (.036, .044, 0), rad(-2), rad(-7), .172, .240, .046)


# ---------------------------------------------------------------- 15 tied tripod legs
def tripod_tied(b):
    legs = [(-.0150, .0150), (.0150, .0150), (0, .0410)]
    with b.at((0, 0, 0), (0, 0, rad(6))):
        for i, (y, z) in enumerate(legs):
            b.cyl(ATL, (.040, y, z), .0138, .200, axis="X", n=8, uv=CHROME, caps=(False, False))
            b.cyl(ATL, (-.110, y, z), .0108, .100, axis="X", n=8, uv=CHROME.sub(0, 0, .5, 1), caps=(False, False))
            b.cyl(ATL, (-.062, y, z), .0158, .022, axis="X", n=8, uv=DARK)
            b.cyl(ATL, (-.174, y, z), .0148, .030, axis="X", n=8, uv=RUBBER, top=RUBBER.sub(.1, .1, .3, .9), bot=RUBBER.sub(.1, .1, .3, .9))
            b.cyl(ATL, (.142, y, z), .0158, .018, axis="X", n=8, uv=DARK)
        # head: yoke block, platform plate, screw, lock knob
        b.box(ATL, (.172, 0, .026), (.046, .060, .048), uv=DARK)
        b.box(ATL, (.201, 0, .026), (.012, .072, .060), uv=DARK)
        b.cyl(ATL, (.212, 0, .026), .0050, .012, axis="X", n=6, uv=BRASS)
        b.cyl(ATL, (.172, -.036, .026), .0055, .014, axis="Y", n=6, uv=DARK)
        b.cyl(ATL, (.172, -.050, .026), .0155, .016, axis="Y", n=8, uv=RUBBER)
        # twine: two turns + knot
        for x, tilt in ((-.014, rad(7)), (.004, rad(-6))):
            b.torus(ATL, (x, 0, .0245), .0355, .0042, axis="X", rot=(0, 0, tilt), nmaj=10, nmin=4, uv=ROPE)
        b.box(ATL, (-.005, -.008, .060), (.020, .016, .011), uv=ROPE, rot=(0, 0, rad(30)))
        b.sweep(ATL, [(-.005, -.008, .061), (-.022, -.026, .056), (-.032, -.046, .036)], .0032, sides=4, uv=ROPE, smooth_path=1)


# ---------------------------------------------------------------- 16 folded round reflectors
def reflector_lean(b):
    def disc(c, R, lean, yaw, face, back):
        with b.at(c, (lean, 0, yaw)):
            t = .010
            b.lathe([(0, -t / 2), (R, -t / 2), (R, t / 2), (R - .007, t / 2), (0, t / 2)], ATL, (0, 0, R), axis="Y", n=24,
                    uv=[back, RIM, RIM, face], phase=.1)
            for a in (rad(62), rad(118)):
                b.box(ATL, (R * math.cos(a), -.001, R + R * math.sin(a) - .004), (.022, .016, .014), uv=RIM, rot=(0, PI / 2 - a, 0))
    disc((.042, .034, 0), .150, rad(-12), rad(-3), GOLD, GOLD)
    disc((.004, -.004, 0), .150, rad(-11), rad(2), WHITE, WHITE)
    disc((-.036, -.042, 0), .150, rad(-10), rad(4), SILVER, WHITE)


# ---------------------------------------------------------------- build
MODULES = [
    ("tray_stack", 7, "현상 트레이 더미", ["shelf", "counter"], tray_stack, 800, TRAY, (.34, -1.0, .66)),
    ("bottle_row", 8, "갈색 약품병 줄", ["shelf", "back"], bottle_row, 800, [GLASS], (.04, -1.0, .16)),
    ("canister_box", 9, "필름통 상자", ["shelf", "counter"], canister_box, 800, [BOXCARD], (.50, -1.0, .62)),
    ("paper_envelopes", 10, "인화지 봉투 묶음", ["back", "shelf"], paper_envelopes, 800, [ENVELOPE], (.30, -1.0, .30)),
    ("bag_rack", 11, "카메라 가방 걸이", ["counter", "top"], bag_rack, 1500, BAG, (.02, -1.0, .10)),
    ("cap_basket", 12, "렌즈 캡 바구니", ["shelf", "counter"], cap_basket, 800, [BASKET], (.12, -1.0, .62)),
    ("slide_box_stack", 13, "슬라이드 보관 상자 더미", ["shelf", "back"], slide_box_stack, 800, SLIDEBOX, (.52, -1.0, .40)),
    ("album_upright", 14, "세운 사진 앨범", ["back", "shelf"], album_upright, 800, ALBUM, (.80, -1.0, .36)),
    ("tripod_tied", 15, "묶은 삼각대 다리", ["shelf", "counter"], tripod_tied, 800, [], (-.80, -1.0, 1.0)),
    ("reflector_lean", 16, "접이식 반사판", ["back", "shelf"], reflector_lean, 800, [], (.36, -1.0, .22)),
]

pairs = []
for name, cell, label, display, fn, budget, tints, view in MODULES:
    root = K.module(name, label, display, fn, budget)
    K.man[root.name]["tris"] = K.stats[-1][2]
    K.man[root.name]["tint"] = [t.name for t in tints]
    K.man[root.name]["ref_cell"] = cell
    pairs.append((root, cell, view))

man, step, cols = m.export(K.kit, K.roots, K.man)
for v in man["variants"]:
    print("SIZE", v["node"], v["size"], v["tris"], v["display"], v["tint"], flush=True)
print("GLB_BYTES", man["bytes"], flush=True)
if OPT.get("render", "all") != "none":
    # overview: two rows (tall / wide modules behind), all ten in frame
    order = ["bag_rack", "reflector_lean", "album_upright", "paper_envelopes", "bottle_row",
             "tripod_tied", "tray_stack", "canister_box", "cap_basket", "slide_box_stack"]
    by = {r.name.split(".")[-1]: r for r in K.roots}
    size = {v["node"].split(".")[-1]: v["size"] for v in man["variants"]}
    for row, y in ((order[:5], .22), (order[5:], -.22)):
        total = sum(size[n][0] for n in row) + .10 * (len(row) - 1)
        x = -total / 2
        for n in row:
            by[n].location = (x + size[n][0] / 2, y, 0)
            x += size[n][0] + .10
    pc.overview(K.kit, K.roots, res=(1600, 1000), samples=24)
    pc.compare_sheet(K.kit, pairs, tile=420, samples=24)
