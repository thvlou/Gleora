"""MOTION background stock (stock_motion) — bulk goods for the projection-room / film shop shelves.

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_motion.py               # build + export + previews
    ... --python assets-src/market/stock_motion.py -- dev film_cans reel_row   # quick look, no export

Modules follow STOCK.md (MOTION table). One atlas carries every small colour/label, one alpha-clip atlas the
reel flanges, two tiled PBR sets the big hard-case panels. Labels carry numbers only.
"""
import sys, math, random
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402
import stock_common_mci as S  # noqa: E402

KIT = "stock_motion"
SHOP = "motion"
TAU = math.tau
PI = math.pi
P = "stock motion "          # material name prefix

SPEC = {  # W, H, D (web axes) from STOCK.md
    "film_cans": (.20, .12, .20), "reel_row": (.22, .30, .18), "tape_stack": (.25, .20, .12),
    "lens_cases": (.20, .10, .12), "cable_coil": (.25, .08, .20), "top_cases": (.55, .60, .30),
    "floor_case": (.60, .60, .40),
}


# ---------------------------------------------------------------- textures

def preset_cell(kind, n, color, seed, metal=0.0, rough_mul=1.0):
    alb, rough, h = m.PRESETS[kind](n, S.RNG(seed), color)
    cv = c.Canvas(n, n, metal=metal)
    cv.rgb = np.clip(alb, 0, 1)
    cv.rough = np.clip(rough * rough_mul, .05, 1)
    cv.hgt = h
    return cv


def tin_cell(kind, color, seed, n=96):
    if kind == "silver":
        cv = preset_cell("galvanized", n, color, seed, metal=.85, rough_mul=.8)
    elif kind == "rust":
        cv = preset_cell("rust_iron", n, color, seed, metal=.3)
    else:
        cv = preset_cell("mci_worn_paint", n, color, seed)
    # pressed stiffening groove around the side
    g = np.exp(-((cv.Y - n * .5) / 1.6) ** 2)
    cv.rgb *= (1 - .18 * g[..., None])
    cv.hgt -= .5 * g
    return cv


def lid_cell(tin, number, seed, n=96, label=(.86, .80, .64), ink=(.10, .09, .12)):
    rng = S.RNG(seed)
    cv = c.Canvas(n, n)
    cv.rgb, cv.rough, cv.metal, cv.hgt = tin.rgb.copy(), tin.rough.copy(), tin.metal.copy(), tin.hgt.copy()
    cen = (n / 2, n / 2)
    for rr, w, d in ((n * .47, 2.2, .25), (n * .40, 1.6, .18), (n * .16, 1.4, .15)):
        ring = cv.ring(cen, rr, w)
        cv.paint(ring, None, h=-.6)
        cv.rgb *= (1 - d * ring[..., None])
    if number:
        ang = rng.uniform(-.25, .25)
        hw, hh = n * .24, n * .12
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [(cen[0] + x * ca - y * sa, cen[1] + x * sa + y * ca) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
        cv.paint(cv.poly(pts), label, rough=.85, metal=0.0, h=.1)
        S.text(cv, number, cen[0], cen[1], n * .12, ink, rot=ang, bold=.035)
    cv.grime(rng, .25, 3)
    return cv


def band_cell(col, number, ink, seed, w=96, h=24):
    """Sealing tape round a can: plain tape, a few short marker strokes (no digits: the band is stretched 10x)."""
    rng = S.RNG(seed)
    cv = S.cell(w, h, col, .75, 0, seed, var=.05, grime=.2)
    for x in (w * .2, w * .62):
        for k in range(2):
            x0 = x + k * 5
            cv.paint(cv.capsule((x0, h * .32), (x0 + 1.5, h * .68), .7), ink, opacity=.7)
    cv.paint(cv.rect(0, 0, w, 1.5), None, h=.3)
    cv.paint(cv.rect(0, h - 1.5, w, h), None, h=.3)
    return cv


def spine_cell(bg, number, stripe, seed, w=32, h=192):
    rng = S.RNG(seed)
    cv = S.cell(w, h, bg, .45, 0, seed, var=.06, grime=.15)
    y0, y1 = h * .14 + rng.uniform(-4, 4), h * .86 + rng.uniform(-4, 4)
    cv.paint(cv.rect(4, y0, w - 4, y1, 1.5), (.90, .89, .84), rough=.8, h=.1)
    cv.paint(cv.rect(4, y0, w - 4, y0 + 12), stripe, rough=.7)
    for yy in np.arange(y0 + 22, y1 - 6, 11):
        cv.paint(cv.rect(7, yy, w - 7, yy + .9), (.55, .62, .74), opacity=.6)
    S.text(cv, number, w / 2, (y0 + y1) / 2 + 6, 12, (.12, .11, .14), rot=-PI / 2, bold=.03)
    cv.grime(rng, .2, 4)
    return cv


def cassette_top_cell(w=32, h=128):
    cv = S.cell(w, h, (.06, .06, .065), .4, 0, 7, var=.1, grime=.1)
    cv.paint(cv.rect(6, h * .3, w - 6, h * .7, 2), (.02, .02, .022), h=-.4)
    for y in (h * .38, h * .62):
        cv.paint(cv.circle((w / 2, y), 5), (.75, .73, .7))
        cv.paint(cv.circle((w / 2, y), 2), (.02, .02, .02))
    cv.paint(cv.rect(2, 2, w - 2, 10), (.1, .1, .1), h=.2)
    return cv


def pack_cell(n=128):
    rng = S.RNG(32)
    yy, xx = np.mgrid[0:n, 0:n]
    rr = np.hypot(xx - n / 2 + .5, yy - n / 2 + .5) / (n / 2)
    rings = np.sin(rr * 160) * .5 + .5
    nz = c.noise(n, n, 12, rng, 3)
    v = .05 + .03 * rings * nz + .02 * c.noise(n, n, 3, rng, 3)
    cv = c.Canvas(n, n, rough=.25)
    cv.rgb = np.stack([v * 1.3, v * 1.0, v * .78], -1)
    hub = rr < .26
    cv.rgb[hub] = (.18, .17, .16)
    cv.hgt = rings * .3
    return cv


def alu_cell(w=128, h=96):
    """Brushed aluminium laminate for case panels: fine horizontal brushing, faint handling marks."""
    rng = S.RNG(170)
    cv = c.Canvas(w, h, bg=(.66, .67, .67), rough=.32, metal=.9)
    br = c.noise(h, w, 4, rng, 3, sx=.15, sy=8)
    fine = c.noise(h, w, 30, rng, 2, sx=.1, sy=6)
    cv.rgb *= (.9 + .12 * br[..., None] + .06 * fine[..., None])
    marks = c.smooth(c.noise(h, w, 3, rng, 4), .55, .8)
    cv.rgb *= (1 - .12 * marks[..., None])
    cv.rough = .3 + .12 * marks + .05 * fine
    cv.hgt = fine * .15
    return cv


def leather_cell(col, seed, w=96, h=48):
    """Leatherette sized for a can-shaped case side (u around, v up): fine pebble, soft wear, stitch line."""
    rng = S.RNG(seed)
    cv = c.Canvas(w, h, bg=col, rough=.6)
    peb = c.noise(h, w, 40, rng, 2)
    cv.rgb *= (.85 + .3 * peb[..., None])
    wear = c.smooth(c.noise(h, w, 4, rng, 4), .55, .8)
    cv.rgb = cv.rgb + np.array((.07, .055, .04)) * wear[..., None]
    cv.rough = .62 - .15 * wear
    cv.hgt = peb * .25
    for x in range(2, w, 6):
        cv.paint(cv.rect(x, 4, x + 3, 5.2), (.55, .5, .42), opacity=.5)
    return cv


def cap_cell(n=64, base=(.05, .05, .055)):
    cv = S.cell(n, n, base, .45, 0, 9, var=.1, grime=.1)
    cen = (n / 2, n / 2)
    for k in range(10):
        cv.paint(cv.ring(cen, n * .3 + k * 1.6, .8), (.12, .12, .12), h=.3)
    cv.paint(cv.ring(cen, n * .2, 1.2), (.15, .15, .15), h=-.3)
    return cv


def filter_cell(base, metal, number, seed, n=64):
    cv = S.cell(n, n, base, .35 if metal else .5, metal, seed, var=.08, grime=.15, scratches=10)
    cen = (n / 2, n / 2)
    cv.paint(cv.ring(cen, n * .44, 2), None, h=-.5)
    cv.rgb *= (1 - .2 * cv.ring(cen, n * .44, 2)[..., None])
    S.text(cv, number, cen[0], cen[1], n * .16, (.9, .88, .82) if not metal else (.12, .12, .12), bold=.02)
    return cv


def case_label_cell(number, seed, w=96, h=48):
    rng = S.RNG(seed)
    cv = S.cell(w, h, (.90, .88, .80), .8, 0, seed, var=.05, grime=.25)
    torn = c.noise(h, w, 10, rng, 3)
    edge = (cv.X < 3 + 4 * torn) | (cv.X > w - 3 - 4 * torn)
    cv.rgb[edge] = (.20, .20, .21)
    cv.rough[edge] = .5
    S.text(cv, number, w * .5, h * .52, h * .48, (.08, .08, .1), rot=rng.uniform(-.05, .05), bold=.05)
    return cv


def reel_face(kind, color, metal, rough, seed, n=128):
    rng = S.RNG(seed)
    cv = S.cell(n, n, color, rough, metal, seed, var=.07, grime=.18, scratches=25 if metal else 8)
    cen = (n / 2, n / 2)
    R = n / 2 - 1
    yy, xx = cv.Y - cen[1], cv.X - cen[0]
    rr = np.hypot(xx, yy)
    ang = np.arctan2(yy, xx) % TAU
    alpha = np.clip(R - rr + .5, 0, 1)
    if kind in ("sector4", "sector3"):
        k = 4 if kind == "sector4" else 3
        per = TAU / k
        ph = (ang % per) / per
        spoke = .30 if k == 4 else .22
        ins = np.clip(np.minimum(ph - spoke / 2, 1 - spoke / 2 - ph) * rr * per + .5, 0, 1)
        radial = np.clip(np.minimum(rr - R * .30, R * .84 - rr) + .5, 0, 1)
        hole = ins * radial
    else:
        k = 6 if kind == "holes6" else 5
        hole = np.zeros_like(rr)
        for i in range(k):
            a = TAU * i / k + .3
            hole = np.maximum(hole, cv.circle((cen[0] + R * .6 * math.cos(a), cen[1] + R * .6 * math.sin(a)), R * .22))
            a2 = a + PI / k
            hole = np.maximum(hole, cv.circle((cen[0] + R * .3 * math.cos(a2), cen[1] + R * .3 * math.sin(a2)), R * .07))
    alpha = alpha * (1 - hole)
    # spindle hole (square-ish) and hub ring, rolled rim
    sq = np.clip(np.minimum(R * .06 - np.abs(xx), R * .06 - np.abs(yy)) + .5, 0, 1)
    alpha = alpha * (1 - sq)
    rim = cv.ring(cen, R - 2.5, 3)
    cv.paint(rim, None, h=.8)
    cv.rgb *= (1 - .12 * rim[..., None])
    hub = cv.ring(cen, R * .15, 2.5)
    cv.paint(hub, None, h=.6)
    cv.rgb *= (1 - .2 * hub[..., None])
    # light number stamp near the hub
    cv.alpha = alpha
    cv.hgt -= .3 * c.smooth(c.noise(n, n, 20, rng, 2), .7, .8)
    return cv


# ---------------------------------------------------------------- materials

def materials():
    M = {}
    A = S.Atlas(P + "atlas", 512, 512, bg=(.2, .2, .2))
    tins = {"tin_silver": ("silver", (.62, .63, .62)), "tin_blue": ("paint", (.30, .37, .44)),
            "tin_grey": ("paint", (.24, .25, .26)), "tin_green": ("paint", (.22, .32, .26)),
            "tin_rust": ("rust", (.30, .29, .27))}
    tcv = {}
    for i, (k, (kind, col)) in enumerate(tins.items()):
        tcv[k] = tin_cell(kind, col, 40 + i)
        A.put(k, tcv[k])
    A.newrow()
    # only the top can of a stack shows its lid: two labelled lids, hidden lids reuse the tin cell
    for i, (k, num) in enumerate((("tin_silver", "35"), ("tin_blue", "16"))):
        A.put("lid" + k[3:], lid_cell(tcv[k], num, 60 + i))
    A.put("alu_panel", alu_cell())
    A.put("leather_black", leather_cell((.05, .046, .043), 92))
    A.put("leather_brown", leather_cell((.24, .13, .07), 93))
    # row: spines, cassette top, film pack, case labels
    A.newrow()
    spines = [((.07, .07, .075), "12", (.75, .2, .14)), ((.18, .19, .2), "47", (.2, .45, .7)),
              ((.07, .07, .075), "3", (.9, .72, .2)), ((.26, .31, .38), "120", (.75, .2, .14)),
              ((.40, .10, .09), "9", (.9, .9, .85)), ((.07, .07, .075), "60", (.25, .55, .3)),
              ((.80, .76, .66), "25", (.75, .2, .14)), ((.12, .12, .13), "180", (.9, .72, .2))]
    for i, (bg, num, st) in enumerate(spines):
        A.put(f"spine{i}", spine_cell(bg, num, st, 80 + i))
    A.put("cassette_top", cassette_top_cell())
    A.put("film_pack", pack_cell())
    A.put("case_label_a", case_label_cell("07", 91))
    # 64 px row
    A.newrow()
    A.put("cap_black", cap_cell())
    A.put("filter_a", filter_cell((.62, .62, .6), .9, "52", 94))
    A.put("filter_b", filter_cell((.05, .05, .05), 0, "58", 95))
    A.put("cardboard", preset_cell("cardboard", 64, (.52, .40, .27), 96))
    A.put("wood", preset_cell("wood", 64, (.30, .19, .11), 97))
    A.put("case_label_b", case_label_cell("12", 98, 64, 48))
    # 32 px solid cells
    A.newrow()
    solids = {
        "tape_red": ((.62, .12, .09), .6, 0), "tape_yellow": ((.85, .66, .16), .6, 0), "tape_white": ((.86, .84, .78), .7, 0),
        "tape_blue": ((.18, .32, .55), .6, 0), "sleeve_black": ((.055, .055, .06), .5, 0),
        "sleeve_grey": ((.18, .19, .2), .5, 0), "sleeve_blue": ((.26, .31, .38), .5, 0), "sleeve_red": ((.40, .10, .09), .5, 0),
        "sleeve_cream": ((.80, .76, .66), .7, 0), "rubber": ((.035, .035, .035), .75, 0), "chrome": ((.60, .60, .59), .3, 1),
        "strap_red": ((.55, .09, .07), .85, 0), "dark": ((.012, .012, .012), .9, 0), "film_edge": ((.07, .05, .04), .25, 0),
        "edge_black": ((.04, .04, .045), .55, 0), "alu_dot": ((.66, .67, .67), .4, 1),
    }
    for i, (k, (col, ro, me)) in enumerate(solids.items()):
        A.put(k, S.cell(32, 32, col, ro, me, 120 + i, var=.04, grime=.05))
    for i, (k, col, num, ink) in enumerate((("band_cream", (.87, .84, .74), "35", (.12, .1, .12)),
                                            ("band_red", (.62, .12, .09), "2", (.95, .93, .88)),
                                            ("band_yellow", (.85, .66, .16), "16", (.1, .08, .06)))):
        A.put(k, band_cell(col, num, ink, 140 + i))
    M["A"] = A
    M["atlas"] = A.material(normal=.45)
    R = S.Atlas(P + "reels", 256, 256, bg=(.1, .1, .1))
    R.put("reel_metal", reel_face("sector4", (.64, .65, .65), .9, .32, 150))
    R.put("reel_black", reel_face("holes6", (.05, .05, .055), 0, .4, 151))
    R.put("reel_blue", reel_face("sector3", (.30, .38, .46), .2, .45, 152))
    R.put("reel_red", reel_face("holes5", (.46, .09, .07), 0, .42, 153))
    M["R"] = R
    M["reels"] = R.material(normal=.4, alpha=True, clip=True)
    M["black"] = S.preset_mat(P + "case black", "leatherette", (.05, .05, .052), 256, 161, normal=.5)
    return M


# ---------------------------------------------------------------- shared parts

def film_can(r, name, M, loc, R, h, tin, lid, a0, bottom=False, band=None, segs=14):
    A, mat = M["A"], M["atlas"]
    x, y, z = loc
    th = h * .58
    S.cyl(name + " tray", R, th, mat, r, S.xf((x, y, z), (0, 0, a0)), segs, side=A.uv(tin),
          bottom=A.uv(tin) if bottom else None)
    S.cyl(name + " lid", R + .0022, h - th + .0015, mat, r, S.xf((x, y, z + th - .0015), (0, 0, a0)), segs,
          side=A.uv(tin), top=A.uv(lid if lid in A.rects else tin))
    if band:
        S.cyl(name + " tape", R + .0032, .012, mat, r, S.xf((x, y, z + th - .0065), (0, 0, a0)), segs,
              side=A.uv(band))


def reel(r, name, M, loc, R, w, face, pack_r, segs=14):
    """Reel standing on edge, faces looking -Y / +Y: alpha-cut flange quads + wound film pack + hub."""
    A, mat = M["A"], M["atlas"]
    x, y, z = loc
    fr = M["R"].uv(face, inset=.5)
    for s in (-1, 1):
        yy = y + s * w / 2
        cor = [(x - R, yy, z - R), (x + R, yy, z - R), (x + R, yy, z + R), (x - R, yy, z + R)]
        if s > 0:
            cor = [cor[1], cor[0], cor[3], cor[2]]
        S.quad(name + " flange", cor, M["reels"], r, fr)
    S.cyl(name + " film", pack_r, w - .002, mat, r, S.xf((x, y, z), (PI / 2, 0, 0)), segs, side=A.dot("film_edge"),
          top=A.uv("film_pack"), bottom=A.uv("film_pack"), z0=-(w - .002) / 2)
    S.cyl(name + " hub", R * .13, w - .001, mat, r, S.xf((x, y, z), (PI / 2, 0, 0)), 8, side=A.dot("alu_dot"),
          z0=-(w - .001) / 2)


def hard_case(r, name, M, size, loc, rotz, panel, trim, corner, latches=2, label=None, handle="front", seed=0):
    """Flight case: tiled panels, trim strips on the 12 edges, corner caps, latches, handle, tape label."""
    A, mat = M["A"], M["atlas"]
    W, D, H = size
    x, y, z = loc
    Mx = S.xf((x, y, z), (0, 0, rotz))
    if isinstance(panel, str):
        S.box(name + " shell", (W, D, H), mat, r, M=Mx @ S.xf((0, 0, H / 2)), rect=A.uv(panel, 3))
    else:
        S.box(name + " shell", (W, D, H), panel, r, M=Mx @ S.xf((0, 0, H / 2)), tile=.35)
    t = .016
    tr = A.dot(trim)
    for sx in (-1, 1):
        for sy in (-1, 1):
            S.box(name + " trim v", (t, t, H - .03), mat, r, M=Mx @ S.xf((sx * (W / 2 - t / 2 + .002), sy * (D / 2 - t / 2 + .002), H / 2)),
                  rect=tr, skip=("bottom", "top"))
    for zz in (t / 2, H - t / 2):
        for sy in (-1, 1):
            S.box(name + " trim x", (W - .03, t, t), mat, r, M=Mx @ S.xf((0, sy * (D / 2 - t / 2 + .002), zz)), rect=tr,
                  skip=("left", "right", "bottom"))
        for sx in (-1, 1):
            S.box(name + " trim y", (t, D - .03, t), mat, r, M=Mx @ S.xf((sx * (W / 2 - t / 2 + .002), 0, zz)), rect=tr,
                  skip=("front", "back", "bottom"))
    cc = .03
    for sx in (-1, 1):
        for sy in (-1, 1):
            for zz in (cc / 2 - .001, H - cc / 2 + .001):
                S.box(name + " corner", (cc, cc, cc), mat, r, M=Mx @ S.xf((sx * (W / 2 - cc / 2 + .004), sy * (D / 2 - cc / 2 + .004), zz)),
                      rect=A.dot(corner), skip=("bottom",) if zz < H / 2 else ())
    lx = [-W * .3, W * .3] if latches == 2 else [0]
    for xx in lx:
        S.box(name + " latch", (.04, .01, .024), mat, r, M=Mx @ S.xf((xx, -D / 2 - .003, H - .04)), rect=A.dot("chrome"),
              skip=("back", "bottom"))
        S.box(name + " latch plate", (.022, .005, .03), mat, r, M=Mx @ S.xf((xx, -D / 2 - .001, H - .068)),
              rect=A.dot("chrome"), skip=("back",))
    if handle == "front":
        S.box(name + " handle dish", (.13, .006, .05), mat, r, M=Mx @ S.xf((0, -D / 2 - .001, H * .45)), rect=A.dot("edge_black"),
              skip=("back",))
        S.sweep(name + " handle", [(-.045, -D / 2 - .004, H * .45 + .012), (-.03, -D / 2 - .02, H * .45 + .004),
                                   (.03, -D / 2 - .02, H * .45 + .004), (.045, -D / 2 - .004, H * .45 + .012)],
                .006, mat, r, A.dot("rubber"), sides=5, M=Mx)
    elif handle == "top":
        S.sweep(name + " handle", [(-.07, 0, H + .002), (-.06, 0, H + .03), (-.03, 0, H + .042), (.03, 0, H + .042),
                                   (.06, 0, H + .03), (.07, 0, H + .002)], .008, mat, r, A.dot("rubber"), sides=6, M=Mx)
        for xx in (-.07, .07):
            S.box(name + " handle clip", (.025, .03, .012), mat, r, M=Mx @ S.xf((xx, 0, H + .006)), rect=A.dot("chrome"))
    if label:
        lw, lh = (.12, .06) if label == "case_label_a" else (.08, .06)
        S.quad(name + " label", [(-lw / 2 + .08, -D / 2 - .0012, H * .2), (lw / 2 + .08, -D / 2 - .0012, H * .2),
                                 (lw / 2 + .08, -D / 2 - .0012, H * .2 + lh), (-lw / 2 + .08, -D / 2 - .0012, H * .2 + lh)],
               mat, r, A.uv(label), M=Mx)


# ---------------------------------------------------------------- modules

def film_cans(M):
    r = m.empty("STOCK.motion.film_cans")
    rng = random.Random(11)
    spec = [("tin_rust", "lid_rust", .092, None), ("tin_silver", "lid_silver", .093, "band_cream"),
            ("tin_blue", "lid_blue", .091, None), ("tin_grey", "lid_grey", .093, "band_red"),
            ("tin_silver", "lid_silver", .087, "band_yellow")]
    z = 0.0
    for k, (tin, lid, R, band) in enumerate(spec):
        h = .0235
        film_can(r, f"can {k}", M, (rng.uniform(-.005, .005), rng.uniform(-.005, .005), z), R, h, tin, lid,
                 rng.uniform(0, TAU), bottom=(k == 0), band=band, segs=16)
        z += h
    return r, {"label": "필름 깡통 더미", "display": ["shelf", "counter"]}


def reel_row(M):
    r = m.empty("STOCK.motion.reel_row")
    A, mat = M["A"], M["atlas"]
    wd = A.uv("wood")
    # stepped wooden riser: three treads rising toward the wall
    steps = [(-.085, -.032, .014), (-.032, .026, .048), (.026, .085, .088)]
    for (y0, y1, hh) in steps:
        S.box("riser", (.20, y1 - y0, hh), mat, r, M=S.xf((0, (y0 + y1) / 2, hh / 2)), rect=wd)
    reels = [((.004, -.058), .083, .032, "reel_metal", .066, 0), ((-.006, -.003), .098, .036, "reel_black", .052, 1),
             ((.003, .055), .106, .036, "reel_blue", .085, 2)]
    for (x, y), R, w, face, pack, si in reels:
        zb = steps[si][2]
        reel(r, f"reel {si}", M, (x, y, zb + R), R, w, face, pack)
    return r, {"label": "필름 릴 줄", "display": ["back", "shelf"]}


def tape_stack(M):
    r = m.empty("STOCK.motion.tape_stack")
    A, mat = M["A"], M["atlas"]
    rng = random.Random(23)
    sleeves = ["sleeve_black", "sleeve_grey", None, "sleeve_blue", "sleeve_red", "sleeve_black", "sleeve_cream", None]
    x = -.115
    last = None
    for i, sl in enumerate(sleeves):
        bare = sl is None
        w = .025 if bare else rng.uniform(.027, .029)
        d = .103 if bare else rng.uniform(.106, .11)
        h = .187 if bare else rng.uniform(.191, .197)
        side = A.dot("sleeve_black" if bare else sl)
        rects = {"front": A.uv(f"spine{i}"), "top": A.uv("cassette_top") if bare else side, "left": side,
                 "right": side, "back": side}
        y = rng.uniform(-.003, .003) + (d - .11) / 2
        if i == len(sleeves) - 1:
            # last tape leans its top onto the neighbour
            phi = math.radians(13)
            xb = x + h * math.sin(phi)
            Rm = Matrix.Rotation(-phi, 4, "Y")
            corner = Vector((-w / 2, 0, -h / 2))
            cen = Vector((xb, y, 0)) - (Rm @ corner)
            S.box(f"tape {i}", (w, d, h), mat, r, M=Matrix.Translation(cen) @ Rm, rects=rects, rect=side)
        else:
            S.box(f"tape {i}", (w, d, h), mat, r, M=S.xf((x + w / 2, y, h / 2)), rects=rects, rect=side)
        x += w + .0008
    return r, {"label": "비디오테이프 묶음", "display": ["back", "shelf"]}


def lens_cases(M):
    r = m.empty("STOCK.motion.lens_cases")
    A, mat = M["A"], M["atlas"]
    # upright leather lens cases with slip-on lids
    for (x, y, R, H, leather, a0) in ((-.066, .012, .032, .098, "leather_black", .3), (.0, .03, .027, .084, "leather_brown", 1.1)):
        S.cyl("case body", R, H - .026, mat, r, S.xf((x, y, 0), (0, 0, a0)), 14, side=A.uv(leather))
        S.cyl("case lid", R + .0018, .028, mat, r, S.xf((x, y, H - .028), (0, 0, a0)), 14, side=A.uv(leather),
              top=A.uv(leather))
        S.cyl("lid seam", R + .0026, .003, mat, r, S.xf((x, y, H - .027), (0, 0, a0)), 14,
              side=A.dot("chrome" if leather == "leather_black" else "edge_black"))
    # lens canister lying in front
    S.cyl("canister", .027, .062, mat, r, S.xf((-.036, -.036, .027), (0, PI / 2, .05)), 14, side=A.dot("sleeve_black"),
          bottom=A.uv("cap_black"), z0=-.031)
    S.cyl("canister ring", .0277, .004, mat, r, S.xf((-.036, -.036, .027), (0, PI / 2, .05)), 14, side=A.dot("chrome"),
          z0=.026)
    S.cyl("canister cap", .0285, .024, mat, r, S.xf((-.036, -.036, .027), (0, PI / 2, .05)), 14, side=A.dot("sleeve_black"),
          top=A.uv("cap_black"), z0=.031)
    # filter tins
    for k, (key, side) in enumerate((("filter_b", "sleeve_black"), ("filter_a", "alu_dot"), ("filter_b", "sleeve_black"),
                                     ("filter_a", "alu_dot"))):
        S.cyl("filter tin", .03, .0105, mat, r, S.xf((.068 + .002 * (k % 2), .018 - .003 * k, k * .0108), (0, 0, k * 1.7)), 14,
              side=A.dot(side), top=A.uv(key))
    S.cyl("filter tin loose", .03, .0105, mat, r, S.xf((.06, -.04, 0), (0, 0, .4)), 14, side=A.dot("alu_dot"), top=A.uv("filter_a"))
    return r, {"label": "렌즈 케이스", "display": ["shelf"]}


def cable_coil(M):
    r = m.empty("STOCK.motion.cable_coil")
    A, mat = M["A"], M["atlas"]
    rc = .0085
    turns = 3.4
    n = int(turns * 12)
    pts = []
    # tail from the connector lying at the right into the bottom loop
    pts += [(.118, -.052, rc), (.100, -.050, rc)]
    for i in range(n + 1):
        t = i / 12
        th = -.45 + TAU * t
        R = .080 + .007 * math.sin(th * 1.7 + 1) - .003 * t
        cx, cy = .004 * math.cos(t * 2.1), .005 * math.sin(t * 1.3)
        z = rc + .0095 * t + .002 * math.sin(th * 2)
        pts.append((cx + R * math.cos(th), cy + R * math.sin(th), z))
    # end climbs over the top of the coil toward the front
    ex, ey, ez = pts[-1]
    pts += [(ex * .7, ey * .6 - .01, ez + .012), (ex * .35 - .01, -.03, ez + .016)]
    S.sweep("cable", pts, rc, mat, r, A.dot("rubber"), sides=5)
    # connectors: metal barrel + rubber boot at each end
    for p0, p1, keyb in ((pts[0], pts[1], "chrome"), (pts[-1], pts[-2], "chrome")):
        a, b = Vector(p0), Vector(p1)
        d = (a - b).normalized()
        q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
        S.cyl("boot", rc * 1.15, .03, mat, r, Matrix.Translation(a) @ q, 10, side=A.dot("rubber"), z0=-.012)
        S.cyl("barrel", rc * 1.45, .042, mat, r, Matrix.Translation(a) @ q, 10, side=A.dot(keyb), top=A.dot("dark"),
              z0=.016)
    # velcro tie around the bundle
    phi = -.75
    rad = [(.066, .001), (.097, .001), (.099, .046), (.064, .046)]
    loop = []
    for k in range(9):
        p = rad[k % 4] if k < 8 else rad[0]
        loop.append((p[0] * math.cos(phi), p[0] * math.sin(phi), p[1]))
    loop = c.spline(loop, 2)
    S.sweep("tie", loop[:-1], .0065, mat, r, A.dot("strap_red"), sides=4, flat_b=.3)
    return r, {"label": "케이블 타래", "display": ["shelf", "counter"]}


def top_cases(M):
    r = m.empty("STOCK.motion.top_cases")
    A, mat = M["A"], M["atlas"]
    hard_case(r, "case a", M, (.52, .27, .2), (0, 0, 0), .0, "alu_panel", "edge_black", "chrome", 2, "case_label_a", "front")
    hard_case(r, "case b", M, (.30, .23, .17), (-.1, .012, .2), .04, M["black"], "alu_dot", "chrome", 2, None, "front")
    # small painted metal box on top
    bx = (-.12, .02, .37)
    S.box("small case", (.21, .16, .11), mat, r, M=S.xf((bx[0], bx[1], bx[2] + .055), (0, 0, -.05)), rect=A.uv("tin_blue"))
    S.box("small latch", (.03, .01, .02), mat, r, M=S.xf((bx[0] - .004, bx[1] - .085, bx[2] + .085), (0, 0, -.05)),
          rect=A.dot("chrome"))
    S.sweep("small handle", [(bx[0] - .04, bx[1], bx[2] + .11), (bx[0] - .03, bx[1], bx[2] + .13), (bx[0] + .03, bx[1], bx[2] + .13),
                             (bx[0] + .04, bx[1], bx[2] + .11)], .005, mat, r, A.dot("rubber"), sides=5)
    # two film cans on the small box, and a can stack on the alu case
    film_can(r, "box can a", M, (-.115, .02, .48), .082, .022, "tin_silver", "lid_silver", .4, band="band_red", segs=12)
    film_can(r, "box can b", M, (-.11, .016, .502), .078, .022, "tin_blue", "lid_blue", 2.2, segs=12)
    rng = random.Random(5)
    tins = ["tin_grey", "tin_silver", "tin_rust", "tin_silver", "tin_green", "tin_silver"]
    z = .2
    for k, tin in enumerate(tins):
        film_can(r, f"stack can {k}", M, (.155 + rng.uniform(-.006, .006), .01 + rng.uniform(-.006, .006), z), .102, .03,
                 tin, "lid" + tin[3:], rng.uniform(0, TAU), band="band_cream" if k in (1, 4) else None, segs=12)
        z += .03
    return r, {"label": "장비 케이스 더미", "display": ["top"]}


def floor_case(M):
    r = m.empty("STOCK.motion.floor_case")
    hard_case(r, "case low", M, (.58, .38, .34), (0, 0, 0), 0, M["black"], "alu_dot", "chrome", 2, "case_label_a", "front")
    hard_case(r, "case high", M, (.48, .32, .24), (-.035, .01, .34), .05, "alu_panel", "edge_black", "chrome", 2, "case_label_b",
              "top")
    return r, {"label": "하드 케이스 더미", "display": ["floor"]}


BUILD = [film_cans, reel_row, tape_stack, lens_cases, cable_coil, top_cases, floor_case]

if __name__ == "__main__":
    S.run(KIT, SHOP, BUILD, SPEC, materials)
