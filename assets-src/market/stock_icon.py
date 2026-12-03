"""ICON background stock (stock_icon) — bulk goods for the sign & symbol workshop shelves.

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_icon.py                 # build + export + previews
    ... --python assets-src/market/stock_icon.py -- dev sign_lean badge_tray   # quick look, no export

Modules follow STOCK.md (ICON table). Sign faces are generic shapes and symbols only (arrows, chevrons, stars,
rings, bolts, squares) — no words, no national road-sign layouts, and different plate/symbol pairings from
DECOR.sign_plates_a/b (which hang on the wall on battens; these lean loose on shelves and the floor).
Textures: enamel sign atlas, misc atlas (vinyl, badges, tins), alpha-clip stencil atlas, tiled sheet steel.
"""
import sys, math, random
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402
import stock_common_mci as S  # noqa: E402

KIT = "stock_icon"
SHOP = "icon"
TAU = math.tau
PI = math.pi
P = "stock icon "

SPEC = {
    "sign_lean": (.30, .30, .08), "vinyl_rolls": (.30, .12, .15), "stencil_stack": (.28, .04, .20),
    "badge_tray": (.24, .04, .16), "paint_tins": (.20, .08, .10), "top_signs": (.60, .60, .20),
    "floor_signs": (.60, .80, .25),
}

BLUE, WHITE, RED, YELLOW = (.12, .27, .55), (.92, .90, .84), (.68, .12, .09), (.92, .70, .12)
GREEN, ORANGE, BLACK, CREAM = (.08, .42, .26), (.90, .42, .10), (.07, .07, .07), (.90, .85, .72)
TEAL, GOLD = (.05, .45, .48), (.80, .62, .28)


# ---------------------------------------------------------------- 2D outlines (shared by geometry and paint)

def o_rect(w, h, rc=.012):
    return S.rounded_rect(w, h, rc, 3)


def o_disc(d, n=28):
    return S.circle(d / 2, n)


def o_tri(s, rc=.02):
    return S.ngon(s / math.sqrt(3), 3, PI / 2, rc, 3)


def o_dia(s, rc=.012):
    return S.ngon(s / 2, 4, PI / 2, rc, 2)


def norm(pts):
    A = np.array(pts, float)
    lo, hi = A.min(0), A.max(0)
    return [((p[0] - lo[0]) / (hi[0] - lo[0]), (p[1] - lo[1]) / (hi[1] - lo[1])) for p in A]


def to_px(npts, w, h, pad=0.0):
    return [(pad + u * (w - 2 * pad), h - pad - v * (h - 2 * pad)) for u, v in npts]


def shrink(px, d):
    P_ = np.array(px)
    cen = (P_.min(0) + P_.max(0)) / 2
    half = (P_.max(0) - P_.min(0)) / 2
    return [tuple(cen + (p - cen) * (1 - d / half)) for p in P_]


def edge_of(cov, px=10):
    """Approximate 'distance to shape edge' mask by repeated erosion (1 at the edge, 0 deep inside)."""
    e = cov.copy()
    acc = np.zeros_like(cov)
    for _ in range(px):
        e = np.minimum.reduce([e, np.roll(e, 1, 0), np.roll(e, -1, 0), np.roll(e, 1, 1), np.roll(e, -1, 1)])
        acc += e
    return np.clip(1 - acc / px, 0, 1) * (cov > .02)


# ---------------------------------------------------------------- symbols (pixel space, y down)

def sym_star(cv, cx, cy, s, k=.45):
    return cv.poly([(cx + (s if i % 2 == 0 else s * k) * math.cos(-PI / 2 + i * TAU / 10),
                     cy + (s if i % 2 == 0 else s * k) * math.sin(-PI / 2 + i * TAU / 10)) for i in range(10)])


def sym_arrow(cv, cx, cy, s, ang=0.0, shaft=.22, head=.55, hl=.75):
    pts = [(-1, -shaft), (1 - hl, -shaft), (1 - hl, -head), (1, 0), (1 - hl, head), (1 - hl, shaft), (-1, shaft)]
    ca, sa = math.cos(ang), math.sin(ang)
    return cv.poly([(cx + s * (x * ca - y * sa), cy - s * (x * sa + y * ca)) for x, y in pts])


def sym_bolt(cv, cx, cy, s):
    return cv.poly([(cx + .15 * s, cy - s), (cx - .45 * s, cy + .1 * s), (cx - .02 * s, cy + .1 * s), (cx - .2 * s, cy + s),
                    (cx + .45 * s, cy - .15 * s), (cx + .04 * s, cy - .15 * s)][::-1])


def sym_chev(cv, cx, cy, s, n=3):
    cov = np.zeros((cv.h, cv.w))
    for k in range(n):
        x = cx + (k - (n - 1) / 2) * s * .8
        cov = np.maximum(cov, cv.polyline([(x - s * .3, cy - s * .55), (x + s * .25, cy), (x - s * .3, cy + s * .55)], s * .13))
    return cov


# ---------------------------------------------------------------- enamel sign faces

def enamel_face(key, outline, w, h, bg, draw, seed, wear=.2, border=None, bw=6):
    rng = S.RNG(seed)
    cv = c.Canvas(w, h, bg=(.1, .09, .08), rough=.5)
    px = to_px(norm(outline), w, h)
    shape = cv.poly(px)
    cv.paint(shape, bg, rough=.16, h=.5)
    if border is not None:
        ring = np.clip(shape - cv.poly(shrink(px, bw)), 0, 1)
        cv.paint(ring, border, rough=.16)
    inner = cv.poly(shrink(px, bw + 3))
    draw(cv, inner)
    c.enamel_wear(cv, rng, wear, edge_of(shape, 8), iron=True, cells=16, base_rough=.16)
    cv.grime(rng, .22, 3)
    # rolled edge: darken the outermost 2 px of the plate
    rim = np.clip(shape - cv.poly(shrink(px, 2)), 0, 1)
    cv.rgb *= (1 - .25 * rim[..., None])
    return cv


def designs():
    """(key, outline (metres, only the aspect matters), cell w, h, bg, border, painter)"""
    def sq_arrow(cv, inner):
        w, h = cv.w, cv.h
        bent = np.maximum(cv.capsule((w * .32, h * .78), (w * .32, h * .42), w * .075),
                          cv.capsule((w * .32, h * .42), (w * .56, h * .42), w * .075))
        cv.paint(np.maximum(bent, sym_arrow(cv, w * .63, h * .42, w * .17, 0, .0, .9, 1.0)) * inner, WHITE, rough=.16)

    def disc_star(cv, inner):
        cv.paint(sym_star(cv, cv.w / 2, cv.h / 2 + 3, cv.w * .26), BLACK, rough=.16)

    def disc_target(cv, inner):
        w = cv.w
        cv.paint(cv.ring((w / 2, w / 2), w * .26, w * .07), BLACK, rough=.16)
        cv.paint(cv.circle((w / 2, w / 2), w * .09), BLACK, rough=.16)

    def chev(cv, inner):
        cv.paint(sym_chev(cv, cv.w / 2, cv.h / 2, cv.h * .42) * inner, BLACK, rough=.16)

    def plus(cv, inner):
        w = cv.w
        cov = np.maximum(cv.rect(w * .42, w * .26, w * .58, w * .74), cv.rect(w * .26, w * .42, w * .74, w * .58))
        cv.paint(cov, WHITE, rough=.16)

    def bolt(cv, inner):
        cv.paint(sym_bolt(cv, cv.w / 2, cv.h * .64, cv.h * .25), BLACK, rough=.16)

    def long_arrow(cv, inner):
        cv.paint(sym_arrow(cv, cv.w / 2, cv.h / 2, cv.w * .36, PI, .16, .62, .3), BLACK, rough=.16)
        for x in (cv.w * .06, cv.w * .94):
            cv.paint(cv.rect(x - 4, cv.h * .2, x + 4, cv.h * .8) * inner, RED)

    def squares(cv, inner):
        w, h = cv.w, cv.h
        cov = cv.rect(w / 2 - h * .3, h * .2, w / 2 + h * .3, h * .8) - cv.rect(w / 2 - h * .19, h * .31, w / 2 + h * .19, h * .69)
        cov = np.maximum(np.clip(cov, 0, 1), cv.rect(w / 2 - h * .08, h * .42, w / 2 + h * .08, h * .58))
        cv.paint(cov, WHITE, rough=.16)

    def double_arrow(cv, inner):
        cv.paint(np.maximum(sym_arrow(cv, cv.w * .62, cv.h / 2, cv.w * .2, 0, .14, .5, .6),
                            sym_arrow(cv, cv.w * .38, cv.h / 2, cv.w * .2, PI, .14, .5, .6)) * inner, YELLOW, rough=.16)

    def dots(cv, inner):
        w = cv.w
        for i in range(3):
            for j in range(3):
                cv.paint(cv.circle((w * (.34 + .16 * i), w * (.34 + .16 * j)), w * .05), WHITE, rough=.16)

    return [
        ("sq_blue_arrow", o_rect(.28, .28), 128, 128, BLUE, WHITE, sq_arrow),
        ("disc_white_star", o_disc(.22), 128, 128, WHITE, RED, disc_star),
        ("disc_orange_target", o_disc(.22), 128, 128, ORANGE, BLACK, disc_target),
        ("rect_red_squares", o_rect(.4, .3), 192, 144, RED, WHITE, squares),
        ("tri_cream_bolt", o_tri(.3), 144, 126, CREAM, RED, bolt),
        ("rect_yellow_chev", o_rect(.24, .16), 168, 112, YELLOW, BLACK, chev),
        ("dia_green_plus", o_dia(.16), 96, 96, GREEN, WHITE, plus),
        ("rect_white_arrow", o_rect(.5, .2), 192, 80, WHITE, BLACK, long_arrow),
        ("rect_black_arrows", o_rect(.4, .25), 128, 80, BLACK, YELLOW, double_arrow),
        ("disc_teal_dots", o_disc(.22), 96, 96, TEAL, WHITE, dots),
    ]


def primer_cell(col, seed, w=96, h=128):
    rng = S.RNG(seed)
    cv = S.cell(w, h, col, .7, 0, seed, var=.08, grime=.2)
    strokes = c.noise(h, w, 3, rng, 3, sx=.15, sy=6)
    cv.rgb *= (.92 + .12 * strokes[..., None])
    cv.hgt = strokes * .4
    bare = c.smooth(c.noise(h, w, 6, rng, 5), .66, .7)
    cv.paint(bare, (.30, .28, .26), rough=.5, metal=.3, h=-.3)
    return cv


def back_cell(seed, n=128):
    alb, rough, hh = m.PRESETS["rust_iron"](n, S.RNG(seed), (.16, .16, .16))
    cv = c.Canvas(n, n, metal=.25)
    cv.rgb, cv.rough, cv.hgt = alb, rough, hh
    return cv


# ---------------------------------------------------------------- misc atlas cells

VINYL = {"red": (.75, .12, .10), "yellow": (.95, .76, .10), "blue": (.10, .30, .65), "white": (.93, .93, .91),
         "black": (.05, .05, .055), "green": (.08, .50, .30)}


def vinyl_side(col, seed, w=48, h=80):
    """Roll body, u around / v along the roll: glossy film, faint wrinkles, the outer sheet edge line."""
    rng = S.RNG(seed)
    cv = c.Canvas(w, h, bg=col, rough=.22)
    wr = c.noise(h, w, 4, rng, 4, sx=3, sy=.4)
    cv.rgb *= (.92 + .14 * wr[..., None])
    cv.hgt = wr * .4
    cv.paint(cv.rect(w * .7, 0, w * .7 + 1.2, h), np.array(col) * .6)
    cv.paint(cv.rect(0, 0, w, 3), (.9, .9, .88), rough=.6)
    cv.paint(cv.rect(0, h - 3, w, h), (.9, .9, .88), rough=.6)
    return cv


def roll_end(col, seed, n=64):
    cv = c.Canvas(n, n, bg=col, rough=.3)
    yy, xx = cv.Y - n / 2, cv.X - n / 2
    rr = np.hypot(xx, yy) / (n / 2)
    layers = (np.sin(rr * 70) * .5 + .5)
    lw = np.array((.94, .93, .9))
    cv.rgb = np.array(col) * (1 - .35 * layers[..., None]) + lw * .35 * layers[..., None]
    core = (rr < .46).astype(float)
    cv.paint(core, (.55, .42, .27), rough=.85)
    cv.paint(cv.ring((n / 2, n / 2), n * .23 * .95, 1.5), (.35, .26, .16))
    cv.paint((rr < .36).astype(float), (.08, .07, .06), rough=.95, h=-.5)
    return cv


BADGES = [("circle", RED, "star", WHITE), ("circle", BLUE, "arrow", WHITE), ("shield", GREEN, "plus", WHITE),
          ("hex", BLACK, "bolt", YELLOW), ("circle", CREAM, "7", BLACK), ("star", GOLD, None, None),
          ("square", TEAL, "dot", WHITE), ("circle", WHITE, "ring", RED), ("diamond", ORANGE, "dot", WHITE),
          ("pent", BLUE, "3", WHITE), ("circle", BLACK, "chev", YELLOW), ("shield", RED, "star", CREAM)]


def badge_outline(kind, r=1.0):
    if kind == "circle":
        return S.circle(r, 10)
    if kind == "hex":
        return S.ngon(r, 6, PI / 6)
    if kind == "star":
        return [((r if i % 2 == 0 else r * .5) * math.cos(PI / 2 + i * TAU / 10),
                 (r if i % 2 == 0 else r * .5) * math.sin(PI / 2 + i * TAU / 10)) for i in range(10)]
    if kind == "square":
        return S.rounded_rect(1.7 * r, 1.7 * r, .3 * r, 1)
    if kind == "diamond":
        return S.ngon(r, 4, PI / 2)
    if kind == "pent":
        return S.ngon(r, 5, PI / 2)
    if kind == "shield":
        pts = [(-r * .85, r * .8), (-r * .85, -r * .05)]
        pts += [(r * .85 * math.cos(a), -r * .05 + r * .95 * math.sin(a)) for a in np.linspace(PI, TAU, 7)[1:-1]]
        pts += [(r * .85, -r * .05), (r * .85, r * .8)]
        return pts
    raise KeyError(kind)


def badge_symbol(cv, sym, cx, cy, s):
    if sym == "star":
        return sym_star(cv, cx, cy, s)
    if sym == "arrow":
        return sym_arrow(cv, cx, cy, s, PI / 2, .25, .6, .8)
    if sym == "plus":
        return np.maximum(cv.rect(cx - s * .2, cy - s * .7, cx + s * .2, cy + s * .7), cv.rect(cx - s * .7, cy - s * .2, cx + s * .7, cy + s * .2))
    if sym == "bolt":
        return sym_bolt(cv, cx, cy, s)
    if sym == "dot":
        return cv.circle((cx, cy), s * .45)
    if sym == "ring":
        return cv.ring((cx, cy), s * .55, s * .25)
    if sym == "chev":
        return sym_chev(cv, cx, cy, s * .8, 2)
    if sym in ("7", "3"):
        return cv.text(sym, cx, cy, s * 1.3, bold=.05)
    return np.zeros((cv.h, cv.w))


def badge_face(kind, bg, sym, sc, seed, n=48):
    cv = c.Canvas(n, n, bg=GOLD, rough=.28, metal=1.0, height=.5)
    px = to_px(norm(badge_outline(kind)), n, n, 1)
    cv.paint(cv.poly(px), GOLD, metal=1.0, rough=.28, h=.7)
    if bg != GOLD:
        cv.paint(cv.poly(shrink(px, 4)), bg, metal=0.0, rough=.14, h=.4)
    if sym:
        cv.paint(np.clip(badge_symbol(cv, sym, n / 2, n / 2 + (3 if kind == "shield" else 0), n * .2), 0, 1), sc,
                 metal=0.0, rough=.14, h=.55)
    else:
        cv.paint(sym_star(cv, n / 2, n / 2 + 2, n * .25), (.95, .78, .4), metal=1.0, h=.9)
    return cv


def badge_bed(seed, w=192, h=128):
    """Felt tray bottom densely packed with small badges (the bulk below the loose 3D badges)."""
    rng = S.RNG(seed)
    r = random.Random(seed)
    cv = c.Canvas(w, h, bg=(.10, .10, .09), rough=.95)
    cv.rgb *= (.85 + .3 * c.noise(h, w, 30, rng, 2)[..., None])
    for _ in range(95):
        x, y, rad = r.uniform(4, w - 4), r.uniform(4, h - 4), r.uniform(4.5, 8)
        kind, bg, sym, sc = BADGES[r.randrange(len(BADGES))]
        cv.paint(cv.circle((x + 1, y + 1.5), rad + .5), (.03, .03, .03), opacity=.6)
        cv.paint(cv.circle((x, y), rad), GOLD, metal=1.0, rough=.3, h=.6)
        if bg != GOLD:
            cv.paint(cv.circle((x, y), rad - 1.6), bg, metal=0.0, rough=.15, h=.5)
        if sym:
            cv.paint(cv.circle((x, y), rad * .35), sc, metal=0.0, h=.6)
    return cv


def tin_wrap(col, number, seed, w=96, h=40):
    """Small sign-writer's enamel tin, u around / v up: tin chimes, colour label, number, runs of enamel."""
    rng = S.RNG(seed)
    cv = c.Canvas(w, h, bg=(.70, .70, .68), rough=.3, metal=.85)
    cv.paint(cv.rect(0, 4, w, h - 4), (.88, .86, .80), rough=.5, metal=0.0)
    cv.paint(cv.rect(0, 7, w, h * .55), col, rough=.3)
    for x in (w * .25, w * .75):
        S.text(cv, number, x, h * .72, 6.5, (.15, .14, .13), bold=.02)
    for _ in range(4):
        x = rng.uniform(0, w)
        L = rng.uniform(4, h * .6)
        cv.paint(np.maximum(cv.capsule((x, 2), (x, L), 1.4), cv.circle((x, L), 1.9)), col, rough=.2, metal=0.0, h=.3)
    cv.paint(cv.rect(0, 0, w, 3), col, rough=.2, metal=0.0)
    cv.grime(rng, .2, 3)
    return cv


def tin_lid(col, seed, n=48):
    rng = S.RNG(seed)
    cv = c.Canvas(n, n, bg=(.72, .72, .70), rough=.3, metal=.85)
    cv.rgb *= (.9 + .1 * c.noise(n, n, 5, rng, 3)[..., None])
    cen = (n / 2, n / 2)
    cv.paint(cv.ring(cen, n * .44, 1.5), None, h=.6)
    dab = cv.circle((cen[0] + rng.uniform(-4, 4), cen[1] + rng.uniform(-4, 4)), n * .2)
    ring = cv.ring(cen, n * .45, 3) * c.smooth(c.noise(n, n, 5, rng, 3), .35, .55)
    cv.paint(np.maximum(dab, ring), col, rough=.18, metal=0.0, h=.4)
    return cv


def stencil_plate(kind, seed, w=128, h=88):
    rng = S.RNG(seed)
    zinc = kind == "zinc"
    base = (.62, .64, .64) if zinc else ((.72, .52, .26) if kind != "dark" else (.55, .38, .2))
    cv = c.Canvas(w, h, bg=base, rough=.35 if zinc else .55, metal=.8 if zinc else 0.0)
    cv.rgb *= (.9 + .15 * c.noise(h, w, 6, rng, 4)[..., None])
    cut = np.zeros((h, w))
    br = np.zeros((h, w))
    if kind == "manila":
        cut = np.maximum(cut, sym_arrow(cv, w * .32, h * .5, w * .2, 0, .22, .55, .75))
        cut = np.maximum(cut, cv.ring((w * .74, h * .5), h * .24, h * .1))
        br = np.maximum(br, cv.rect(w * .74 - 1.5, 0, w * .74 + 1.5, h))
    elif kind == "digits":
        cut = np.maximum(cut, sym_star(cv, w * .24, h * .52, h * .3))
        for k, ch in enumerate("37"):
            cut = np.maximum(cut, cv.text(ch, w * (.55 + k * .2), h * .5, h * .42, bold=.05))
        br = np.maximum(br, cv.rect(0, h * .5 - 1.2, w, h * .5 + 1.2))
    elif kind == "zinc":
        tri = [(w * .28, h * .2), (w * .12, h * .8), (w * .44, h * .8)]
        cut = np.maximum(cut, np.clip(cv.poly(tri[::-1]) - cv.poly(shrink(tri[::-1], 7)), 0, 1))
        cut = np.maximum(cut, cv.rect(w * .58, h * .25, w * .86, h * .75) - cv.rect(w * .64, h * .34, w * .8, h * .66))
        br = np.maximum(br, cv.rect(w * .28 - 1.2, h * .7, w * .28 + 1.2, h * .85))
    else:
        for k in range(3):
            cut = np.maximum(cut, cv.circle((w * (.18 + k * .2), h * .5), h * .14))
        cut = np.maximum(cut, np.maximum(cv.rect(w * .76, h * .25, w * .84, h * .75), cv.rect(w * .68, h * .45, w * .92, h * .55)))
    for hx, hy in ((5, 5), (w - 5, 5), (5, h - 5), (w - 5, h - 5)):
        cut = np.maximum(cut, cv.circle((hx, hy), 2.2))
    cut = np.clip(cut - br, 0, 1)
    halo = cut.copy()
    for _ in range(3):
        halo = np.maximum.reduce([halo, np.roll(halo, 2, 0), np.roll(halo, -2, 0), np.roll(halo, 2, 1), np.roll(halo, -2, 1)])
    halo = np.clip(halo - cut, 0, 1) * c.smooth(c.noise(h, w, 10, rng, 4), .3, .65)
    cv.paint(halo, [(.05, .05, .05), (.65, .1, .07), (.9, .88, .82)][seed % 3], rough=.7, metal=0.0, opacity=.85)
    cv.grime(rng, .25, 4)
    cv.alpha = 1 - cut
    return cv


# ---------------------------------------------------------------- materials

def materials():
    M = {}
    E = S.Atlas(P + "enamel", 512, 512, bg=(.1, .09, .08))
    D = {}
    for i, (key, outline, w, h, bg, border, draw) in enumerate(designs()):
        D[key] = outline
        cv = enamel_face(key, outline, w, h, bg, draw, 400 + i, border=border, bw=max(5, int(min(w, h) * .055)))
        if key == "rect_red_squares":
            E.newrow()
        E.put(key, cv)
        if key == "disc_orange_target":
            E.put("back", back_cell(420))
    E.put("primer_red", primer_cell((.50, .20, .13), 421, 80, 96))
    E.put("primer_grey", primer_cell((.52, .54, .52), 422, 80, 96))
    M["E"], M["outlines"] = E, D
    M["enamel"] = E.material(normal=.5)

    A = S.Atlas(P + "atlas", 512, 512, bg=(.3, .3, .3))
    for i, (k, col) in enumerate(VINYL.items()):
        A.put(f"vinyl_{k}", vinyl_side(col, 430 + i))
    for i, col in enumerate((RED, BLUE, YELLOW, BLACK)):
        A.put(f"tinlid{i}", tin_lid(col, 440 + i))
    A.newrow()
    for i, (k, col) in enumerate(VINYL.items()):
        A.put(f"rollend_{k}", roll_end(col, 450 + i))
    A.put("wood", S.cell(64, 64, (.42, .27, .15), .6, 0, 460, var=.12, grime=.2))
    A.put("felt", S.cell(64, 64, (.10, .10, .09), .95, 0, 461, var=.1, grime=0))
    A.newrow()
    A.put("badge_bed", badge_bed(462))
    for i, (kind, bg, sym, sc) in enumerate(BADGES):
        A.put(f"badge{i}", badge_face(kind, bg, sym, sc, 470 + i))
        if i == 5:
            A.newrow()
    A.newrow()
    for i, (col, num) in enumerate(((RED, "15"), (BLUE, "22"), (YELLOW, "08"), (BLACK, "31"))):
        A.put(f"tin{i}", tin_wrap(col, num, 490 + i))
    A.newrow()
    solids = {"steel": ((.62, .62, .6), .35, .9), "dark": ((.03, .03, .03), .8, 0), "edge_iron": ((.12, .11, .10), .6, .3),
              "twine": ((.70, .58, .38), .9, 0), "gold": (GOLD, .3, 1.0), "core": ((.55, .42, .27), .85, 0),
              "wood_end": ((.35, .22, .12), .7, 0)}
    for i, (k, (col, ro, me)) in enumerate(solids.items()):
        A.put(k, S.cell(32, 32, col, ro, me, 500 + i, var=.04, grime=.05))
    for k, col in VINYL.items():
        A.put(f"v_{k}", S.cell(32, 32, col, .25, 0, 510, var=.03, grime=0))
    M["A"] = A
    M["atlas"] = A.material(normal=.45)

    T = S.Atlas(P + "stencils", 256, 256, bg=(.72, .52, .26))
    for i, kind in enumerate(("manila", "digits", "zinc", "dark")):
        T.put(f"st_{kind}", stencil_plate(kind, 520 + i))
    T.newrow()
    T.put("edge_manila", S.cell(32, 32, (.62, .44, .22), .6, 0, 530, var=.05, grime=.1))
    T.put("edge_zinc", S.cell(32, 32, (.55, .57, .57), .35, .8, 531, var=.05, grime=.1))
    M["T"] = T
    M["stencils"] = T.material(normal=.3, alpha=True, clip=True)
    M["sheet"] = S.preset_mat(P + "sheet steel", "galvanized", (.60, .62, .62), 256, 540, metal=.8, normal=.4)
    return M


# ---------------------------------------------------------------- parts

def lean_on(y_f, h_f, back, gap=.0035):
    """Lean angle (deg) at which a plate standing at y_f with height h_f rests its top on the plate `back`
    (y_b, lean_b in degrees)."""
    y_b, lb = back
    tb = math.tan(math.radians(lb))
    for th in np.linspace(0, math.radians(40), 801):
        if y_f + h_f * math.sin(th) >= y_b + h_f * math.cos(th) * tb - gap:
            return math.degrees(th)
    return 40.0


def sign(r, name, M, key, size, loc, lean, rotz=0.0, thick=.002, outline=None, face=None):
    """Enamel plate standing on its bottom edge at loc, leaning back toward the wall by `lean` degrees
    (lean may be a (y_back, lean_back) tuple: then the plate rests on that plate). Returns (y, lean)."""
    E = M["E"]
    if isinstance(lean, tuple):
        lean = lean_on(loc[1], size[1], lean)
    src = outline or M["outlines"].get(key)
    pts = np.array(src, float)
    lo, hi = pts.min(0), pts.max(0)
    sx, sz = size[0] / (hi[0] - lo[0]), size[1] / (hi[1] - lo[1])
    pts = [((p[0] - (lo[0] + hi[0]) / 2) * sx, (p[1] - lo[1]) * sz) for p in pts]
    Mx = S.xf(loc, (0, 0, rotz)) @ S.xf((0, 0, 0), (-math.radians(lean), 0, 0))
    S.plate(name, pts, thick, M["enamel"], r, face or E.uv(key, 1), E.uv("back", 2), E.dot("back"), M=Mx)
    return (loc[1], lean)


# ---------------------------------------------------------------- modules

def sign_lean(M):
    r = m.empty("STOCK.icon.sign_lean")
    a = sign(r, "plate a", M, "sq_blue_arrow", (.27, .27), (.012, .018, 0), 7, .03)
    b = sign(r, "plate b", M, "disc_white_star", (.21, .21), (-.045, .01, 0), a, -.05)
    c_ = sign(r, "plate c", M, "rect_yellow_chev", (.23, .155), (.03, -.006, 0), b, .06)
    sign(r, "plate d", M, "dia_green_plus", (.15, .15), (-.075, -.022, 0), c_, -.04)
    return r, {"label": "작은 표지판", "display": ["back", "shelf"]}


def vinyl_rolls(M):
    r = m.empty("STOCK.icon.vinyl_rolls")
    A, mat = M["A"], M["atlas"]
    L = .275
    rb, rt = .025, .031
    dz = math.sqrt((rb + rt) ** 2 - .025 ** 2)
    rolls = [(-.006, -.05, rb, rb, "blue"), (.008, 0, rb, rb, "white"), (-.004, .05, rb, rb, "black"),
             (.01, -.025, rb + dz, rt, "red"), (-.009, .025, rb + dz, rt, "yellow")]
    for k, (x, y, z, R, col) in enumerate(rolls):
        Mx = S.xf((x, y, z), (0, PI / 2, (0, .02, -.03, .035, -.02)[k]))
        S.cyl(f"roll {k}", R, L, mat, r, Mx, 14, side=A.uv(f"vinyl_{col}", 1), top=A.uv(f"rollend_{col}", 1),
              bottom=A.uv(f"rollend_{col}", 1), z0=-L / 2, a0=k * .9)
    # loose tail of the red roll, curling down over the front roll
    x0, y0, z0, R, col = rolls[3]
    yb, zb = rolls[0][1], rolls[0][2]
    Rr = rb + .0022
    pts = [(yb - Rr * math.sin(a), zb + Rr * math.cos(a)) for a in np.radians([-12, 25, 60, 95, 130, 160])]
    pts += [(pts[-1][0] - .012, .0012), (pts[-1][0] - .026, .0012)]
    verts, faces, fuvs = [], [], []
    for j, (yy, zz) in enumerate(pts):
        verts += [(x0 + .02, yy, zz), (x0 + .13, yy, zz)]
    for j in range(len(pts) - 1):
        faces.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
        fuvs.append([S._map(A.dot(f"v_{col}"), 0, 0)] * 4)
    S.mk("roll tail", verts, faces, fuvs, mat, r, smooth_faces=True)
    return r, {"label": "시트지 두루마리", "display": ["shelf", "counter"]}


def stencil_stack(M):
    r = m.empty("STOCK.icon.stencil_stack")
    A, mat, T = M["A"], M["atlas"], M["T"]
    rng = random.Random(17)
    kinds = ["manila", "dark", "digits", "manila", "zinc", "digits", "dark", "manila", "zinc", "manila", "digits", "manila"]
    W, D, t = .26, .18, .0022
    z = 0.0
    for k, kind in enumerate(kinds):
        edge = T.dot("edge_zinc" if kind == "zinc" else "edge_manila")
        Mx = S.xf((rng.uniform(-.006, .006), rng.uniform(-.005, .005), z + t / 2), (0, 0, rng.uniform(-.05, .05)))
        S.box(f"stencil {k}", (W, D, t), M["stencils"], r, M=Mx, rect=edge, rects={"top": T.uv(f"st_{kind}", .5)})
        z += t + .0004
    # twine tied round the bundle both ways, knot on top
    H = z + .0012
    tw = A.dot("twine")
    for (ax, half) in (("x", W / 2 + .002), ("y", D / 2 + .002)):
        pts = []
        for (a, b) in ((-half, 0.004), (-half, H - .002), (-half * .8, H), (0, H + .0012), (half * .8, H), (half, H - .002),
                       (half, .004)):
            pts.append((a, .03, b) if ax == "x" else (.05, a, b))
        S.sweep(f"twine {ax}", pts, .0016, mat, r, tw, sides=4)
    S.box("knot", (.012, .01, .006), mat, r, M=S.xf((.05, .03, H + .003), (0, 0, .5)), rect=tw)
    S.sweep("twine end", [(.054, .032, H + .003), (.07, .02, H + .002), (.085, .026, H + .0015)], .0014, mat, r, tw, sides=4)
    return r, {"label": "스텐실 판 묶음", "display": ["shelf", "counter"]}


def badge_tray(M):
    r = m.empty("STOCK.icon.badge_tray")
    A, mat = M["A"], M["atlas"]
    W, D, Hw, t = .24, .16, .024, .007
    wd = A.uv("wood", 2)
    S.box("tray floor", (W, D, .006), mat, r, M=S.xf((0, 0, .003)), rect=wd, rects={"top": A.uv("badge_bed", 1)})
    for s in (-1, 1):
        S.box("tray rail", (W, t, Hw), mat, r, M=S.xf((0, s * (D / 2 - t / 2), Hw / 2)), rect=wd)
        S.box("tray end", (t, D - 2 * t, Hw), mat, r, M=S.xf((s * (W / 2 - t / 2), 0, Hw / 2)), rect=wd)
    rng = random.Random(29)
    z0 = .006
    spots = [(-.08, -.04), (-.05, .03), (-.02, -.02), (.01, .035), (.04, -.035), (.07, .02), (-.09, .045), (.085, -.045),
             (-.03, .0), (.025, .005), (.055, .045), (-.065, -.01), (.0, -.045), (.095, .0)]
    for k, (x, y) in enumerate(spots):
        idx = k % len(BADGES)
        kind = BADGES[idx][0]
        rad = rng.uniform(.012, .017)
        heap = abs(x) < .05 and abs(y) < .03
        zz = z0 + (.006 + .01 * rng.random() if heap else 0)
        tilt = (rng.uniform(-.35, .35), rng.uniform(-.35, .35)) if heap else (rng.uniform(-.06, .06), rng.uniform(-.06, .06))
        Mx = S.xf((x, y, zz + .0016), (tilt[0], tilt[1], rng.uniform(0, TAU)))
        if kind == "circle":
            S.cyl(f"badge {k}", rad, .003, mat, r, Mx @ S.xf((0, 0, -.0015)), 10, side=A.dot("gold"), top=A.uv(f"badge{idx}", .5))
        else:
            pts = [(p[0] * rad, p[1] * rad) for p in badge_outline(kind)]
            S.plate(f"badge {k}", pts, .003, mat, r, A.uv(f"badge{idx}", .5), A.dot("gold"), A.dot("gold"),
                    M=Mx @ S.xf((0, 0, 0), (-PI / 2, 0, 0)))
    # a few big badges propped against the back rail
    for k, (x, idx, rad) in enumerate(((-.06, 0, .019), (.005, 7, .018), (.07, 4, .02))):
        ang = math.radians(58 + 6 * k)
        Mx = S.xf((x, D / 2 - t - .0035 - rad * math.cos(ang), .006 + rad * math.sin(ang)), (ang, 0, .1 * k))
        S.cyl(f"propped badge {k}", rad, .003, mat, r, Mx @ S.xf((0, 0, -.0015)), 10,
              side=A.dot("gold"), top=A.uv(f"badge{idx}", .5))
    return r, {"label": "배지 쟁반", "display": ["shelf", "counter"]}


def enamel_tin(r, name, M, loc, R, H, k, a0):
    A, mat = M["A"], M["atlas"]
    Mx = S.xf(loc, (0, 0, a0))
    S.cyl(name + " body", R, H, mat, r, Mx, 14, side=A.uv(f"tin{k}", 1))
    S.cyl(name + " chime", R + .0015, .004, mat, r, Mx @ S.xf((0, 0, H - .003)), 14, side=A.dot("steel"))
    S.cyl(name + " lid", R, .001, mat, r, Mx @ S.xf((0, 0, H - .0015)), 14, top=A.uv(f"tinlid{k}", 1))


def paint_tins(M):
    r = m.empty("STOCK.icon.paint_tins")
    enamel_tin(r, "tin a", M, (-.07, -.024, 0), .023, .043, 0, .4)
    enamel_tin(r, "tin b", M, (.012, -.027, 0), .023, .043, 3, 2.1)
    enamel_tin(r, "tin c", M, (-.03, .024, 0), .027, .074, 1, 4.0)
    enamel_tin(r, "tin d", M, (.064, .022, 0), .027, .074, 2, 5.4)
    return r, {"label": "에나멜 페인트 깡통", "display": ["shelf"]}


def top_signs(M):
    r = m.empty("STOCK.icon.top_signs")
    E = M["E"]
    a = sign(r, "big a", M, "sq_blue_arrow", (.55, .55), (.0, .045, 0), 8, .02)
    b = sign(r, "big b", M, "disc_orange_target", (.46, .46), (-.07, .02, 0), a, -.04)
    c_ = sign(r, "big c", M, "tri_cream_bolt", (.44, .39), (.10, -.004, 0), b, .05)
    d = sign(r, "big d", M, "rect_white_arrow", (.5, .2), (-.02, -.03, 0), c_, -.02)
    sign(r, "blank e", M, None, (.26, .2), (.16, -.052, 0), d, .06, outline=o_rect(.26, .2), face=E.uv("primer_grey", 2))
    return r, {"label": "큰 표지판 더미", "display": ["top"]}


def floor_signs(M):
    r = m.empty("STOCK.icon.floor_signs")
    E, A = M["E"], M["A"]
    # raw steel sheet at the back, a rusted blank, then enamel signs leaning in front
    pts = [(-.29, 0), (.29, 0), (.29, .78), (-.29, .78)]
    sh = np.array(pts)
    S.plate("steel sheet", pts, .003, M["sheet"], r, (0, 0, .58 / .4, .78 / .4), (0, 0, .58 / .4, .78 / .4),
            (0, 0, .01, .01), M=S.xf((.0, .07, 0), (-math.radians(7), 0, .01)))
    a = sign(r, "rusty blank", M, None, (.48, .64), (-.04, .05, 0), (.07, 7), -.03, thick=.003,
             outline=o_rect(.48, .64, .006), face=E.uv("back", 2))
    b = sign(r, "sign a", M, "rect_red_squares", (.54, .4), (.02, .028, 0), a, .02)
    c_ = sign(r, "sign b", M, "disc_teal_dots", (.42, .42), (.09, .006, 0), b, .05)
    d = sign(r, "sign c", M, "rect_black_arrows", (.42, .26), (-.1, -.016, 0), c_, -.05)
    sign(r, "blank d", M, None, (.3, .38), (-.14, -.036, 0), d, .08, outline=o_rect(.3, .38), face=E.uv("primer_red", 2))
    # timber offcut on the floor keeping the plates from sliding
    S.box("chock", (.5, .045, .04), M["atlas"], r, M=S.xf((.0, -.075, .02), (0, 0, .03)), rect=A.uv("wood", 2))
    return r, {"label": "표지판·철판 더미", "display": ["floor"]}


BUILD = [sign_lean, vinyl_rolls, stencil_stack, badge_tray, paint_tins, top_signs, floor_signs]

if __name__ == "__main__":
    S.run(KIT, SHOP, BUILD, SPEC, materials)
