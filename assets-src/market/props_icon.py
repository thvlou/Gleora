"""ICON shop kit — signs, symbols & badges (props_icon).

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_icon.py                # build + export + previews
    ... -- dev badge_board stencil_kit f=30                       # quick look (frame 30 = toggles open)

All symbols are generic and drawn here (arrows, circles, simple figures, numbers). No national road-sign layout is
copied: the warning plate is cream/red with a plain exclamation mark, the exit plate uses an own stick figure.
Complements the representative ICON.sign (octagon on a post) of gleora-archive-3d.
"""
import sys, math
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402

KIT = "props_icon"
TAU = math.tau
RNG = lambda s: np.random.default_rng(s)  # noqa: E731


def lin(rgb):
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in rgb)


CREAM, BLACK, RED, BLUE, GREEN, YELLOW = (.90, .86, .74), (.07, .07, .07), (.72, .1, .08), (.1, .25, .55), (.05, .42, .25), (.95, .72, .1)
WHITE = (.94, .92, .86)
GOLD = (.86, .66, .3)


# ---------------------------------------------------------------- shapes

def shape(kind, r):
    if kind == "circle":
        return c.circle_pts(r, 40)
    if kind == "hex":
        return c.circle_pts(r, 6, a0=math.pi / 6)
    if kind == "star":
        return [((r if i % 2 == 0 else r * .48) * math.cos(math.pi / 2 + i * TAU / 10),
                 (r if i % 2 == 0 else r * .48) * math.sin(math.pi / 2 + i * TAU / 10)) for i in range(10)]
    if kind == "square":
        return c.rounded_rect(1.7 * r, 1.7 * r, .3 * r, 3)
    if kind == "diamond":
        return c.circle_pts(r, 4, a0=-math.pi / 2)
    if kind == "pent":
        return c.circle_pts(r, 5, a0=-math.pi / 2 + TAU / 10 * 0 + math.pi)
    if kind == "shield":
        pts = [(-r * .85, r * .8), (-r * .85, -r * .05)]
        pts += [(r * .85 * math.cos(a), -r * .05 + r * .95 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 11)[1:-1]]
        pts += [(r * .85, -r * .05), (r * .85, r * .8)]
        return ccw(pts)
    raise KeyError(kind)


def _area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2


def ccw(pts):
    return pts if _area(pts) > 0 else pts[::-1]


def to_px(pts, cell, pad=0.0):
    """Map an outline (bbox-normalised) into a canvas cell (x0,y0,x1,y1) in pixels, y down."""
    A = np.array(pts)
    lo, hi = A.min(0), A.max(0)
    x0, y0, x1, y1 = cell
    return [(x0 + pad + (a - lo[0]) / (hi[0] - lo[0]) * (x1 - x0 - 2 * pad),
             y1 - pad - (b - lo[1]) / (hi[1] - lo[1]) * (y1 - y0 - 2 * pad)) for a, b in pts]


def shrink(px, d):
    P = np.array(px)
    cen = P.mean(0)
    size = (P.max(0) - P.min(0)).mean() / 2
    return [tuple(cen + (p - cen) * (1 - d / size)) for p in P]


def cell_rect(i, cols, rows):
    """UV rect of atlas cell i (row-major from the top)."""
    cx, cy = i % cols, i // cols
    return (cx / cols, 1 - (cy + 1) / rows, (cx + 1) / cols, 1 - cy / rows)


# ---------------------------------------------------------------- symbol drawing (pixel space)

def sym_arrow(cv, cx, cy, s, ang=0.0):
    pts = [(-1, -.22), (.25, -.22), (.25, -.55), (1, 0), (.25, .55), (.25, .22), (-1, .22)]
    ca, sa = math.cos(ang), math.sin(ang)
    return cv.poly([(cx + s * (x * ca - y * sa), cy - s * (x * sa + y * ca)) for x, y in pts])


def sym_star(cv, cx, cy, s):
    return cv.poly([(cx + (s if i % 2 == 0 else s * .45) * math.cos(-math.pi / 2 + i * TAU / 10),
                     cy + (s if i % 2 == 0 else s * .45) * math.sin(-math.pi / 2 + i * TAU / 10)) for i in range(10)])


def sym_figure(cv, cx, cy, s, walk=1.0):
    """Own simple walking figure (head + capsule limbs)."""
    w = max(1.5, s * .13)
    head = cv.circle((cx + .12 * s, cy - .78 * s), .17 * s)
    hip = (cx - .02 * s, cy + .12 * s)
    sh = (cx + .1 * s, cy - .5 * s)
    body = cv.capsule(sh, hip, w * 1.15)
    legs = np.maximum(cv.polyline([hip, (cx + .3 * s * walk, cy + .48 * s), (cx + .5 * s * walk, cy + .85 * s)], w),
                      cv.polyline([hip, (cx - .22 * s, cy + .5 * s), (cx - .5 * s, cy + .75 * s)], w))
    arms = np.maximum(cv.polyline([sh, (cx + .38 * s, cy - .22 * s), (cx + .58 * s, cy - .3 * s)], w * .85),
                      cv.polyline([sh, (cx - .18 * s, cy - .2 * s), (cx - .4 * s, cy - .02 * s)], w * .85))
    return np.maximum.reduce([head, body, legs, arms])


def sym_bolt(cv, cx, cy, s):
    return cv.poly([(cx + .15 * s, cy - s), (cx - .45 * s, cy + .1 * s), (cx - .02 * s, cy + .1 * s), (cx - .2 * s, cy + s),
                    (cx + .45 * s, cy - .15 * s), (cx + .04 * s, cy - .15 * s)][::-1])


# ---------------------------------------------------------------- materials

def materials():
    M = {}
    M["galv"] = c.pmat("ic galvanized", "galvanized", (.6, .62, .62), 256, 301, metal=.8, normal=.4)
    M["iron"] = c.pmat("ic cast iron", "rust_iron", (.08, .08, .08), 512, 302, metal=.4, normal=.6)
    M["black_paint"] = c.pmat("ic black paint", "mci_worn_paint", (.04, .04, .045), 256, 303, normal=.5)
    M["olive"] = c.pmat("ic olive paint", "mci_worn_paint", (.27, .29, .17), 512, 304, normal=.5)
    M["brass"] = c.pmat("ic brass", "brass", None, 256, 305, metal=1, normal=.3)
    M["chrome"] = c.pmat("ic chrome", "chrome", None, 256, 306, metal=1, normal=.3)
    M["steel"] = c.pmat("ic steel", "chrome", (.5, .51, .52), 256, 307, metal=1, rough_scale=1.6, normal=.3)
    M["wood"] = c.pmat("ic wood", "wood", (.45, .28, .15), 256, 308, normal=.5)
    M["wood_dark"] = c.pmat("ic wood dark", "wood", (.22, .12, .07), 256, 309, normal=.5)
    M["velvet"] = c.pmat("ic velvet", "fabric", (.36, .06, .08), 512, 310, normal=.7)
    M["glass"] = c.glass("ic glass", lin((.62, .7, .68)), .12, .03)
    M["rust"] = c.pmat("ic rust", "rust_iron", (.25, .2, .17), 256, 311, metal=.3, normal=.6)
    M["paint_white"] = c.pmat("ic white paint", "mci_worn_paint", (.82, .8, .74), 256, 312, normal=.4)
    M["paint_blue"] = c.pmat("ic blue primer", "mci_worn_paint", (.2, .3, .42), 256, 313, normal=.4)
    M["paint_red"] = c.pmat("ic red paint", "mci_worn_paint", (.55, .1, .07), 256, 314, normal=.4)
    M["dark"] = c.flat("ic dark", (.01, .01, .01), 0, .9)
    M["bristle"] = c.flat("ic bristle", lin((.3, .22, .14)), 0, .8)
    return M


# ---------------------------------------------------------------- heroes

def blade_atlas():
    """Three arrow blades (front) + three backs, rows of 512x128 (blade aspect 4:1)."""
    rng = RNG(320)
    W, H = 512, 768
    cv = c.Canvas(W, H, bg=CREAM, rough=.18)
    out = blade_outline(4.0, 1.0)
    specs = [(CREAM, BLACK, "12"), (BLUE, WHITE, "3"), (RED, WHITE, "7")]
    for k, (bg, fg, num) in enumerate(specs):
        for side in (0, 1):
            row = k * 2 + side
            cell = (0, row * 128, W, row * 128 + 128)
            px = to_px(out, cell)
            cv.paint(cv.rect(0, row * 128, W, row * 128 + 128), bg)
            inner = shrink(px, 9)
            cv.paint(cv.poly(px) - cv.poly(inner), fg)
            y = row * 128 + 64
            if side == 0:
                cv.paint(sym_arrow(cv, 130, y, 46), fg)
                cv.paint(cv.text(num, 300, y, 54, bold=.04, condense=.85), fg)
                if k == 1:
                    cv.paint(cv.ring((400, y), 22, 7), fg)
                    cv.paint(cv.circle((400, y), 6), fg)
                elif k == 2:
                    cv.paint(sym_figure(cv, 395, y + 4, 34), fg)
                else:
                    cv.paint(cv.circle((395, y), 12), fg)
            else:
                cv.paint(cv.text(num, 250, y, 40, bold=.04), fg, opacity=.35)
    em = np.zeros((H, W))
    for row in range(6):
        em[row * 128:(row + 1) * 128] = c.edge_mask(128, W, 14)
    c.enamel_wear(cv, rng, .5, em, iron=True, cells=16)
    return c.canvas_mat("ic blade atlas", cv, normal=.5)


def blade_outline(L, H):
    return [(-L / 2, -H / 2), (L / 2 - H * .6, -H / 2), (L / 2, 0), (L / 2 - H * .6, H / 2), (-L / 2, H / 2)]


def direction_sign_post(M):
    name = "ICON.direction_sign_post"
    r = m.empty(name)
    c.lathe("cast base", [(0, 0), (.08, 0), (.081, .006), (.075, .011), (.06, .016), (.04, .02), (.03, .026), (.022, .032),
                          (.016, .045), (.013, .05), (0, .05)], M["black_paint"], r, segs=40, uvsize=.08)
    c.cyl("post", (0, 0, .25), .0115, .42, M["galv"], r, verts=20, bev=.001)
    c.lathe("finial", [(0, 0), (.014, 0), (.015, .004), (.012, .007), (.016, .016), (.012, .025), (.004, .03), (0, .031)],
            M["brass"], r, segs=20, loc=(0, 0, .46))
    atlas = M["blades"]
    L, H, T = .19, .0475, .004
    specs = [(.405, math.radians(0)), (.335, math.radians(160)), (.265, math.radians(-30))]
    clip = name + ":swivel"
    for k, (z, ang) in enumerate(specs):
        e = m.empty(f"{name}.blade{k}", (0, 0, z), r)
        e.rotation_euler = (0, 0, ang)
        out = [(a + L / 2 + .016, b) for a, b in blade_outline(L, H)]
        c.prism("arrow blade", out, T, [atlas, atlas, M["galv"]], e, plane="XZ", rect=c_rect(k * 2), back_rect=c_rect(k * 2 + 1),
                bev=.0008)
        c.cyl("clamp collar", (0, 0, 0), .016, .03, M["galv"], e, verts=20, bev=.001)
        c.blk("clamp tab", (.012, -.006, -.012), (.022, .006, .012), M["galv"], e, bev=.001)
        for zz in (-.008, .008):
            c.cyl("clamp bolt", (.019, -.008, zz), .0032, .004, M["steel"], e, axis="Y", verts=6, bev=0)
        f0 = 1 + k * 5
        m.anim(e, "rotation_euler", [(1, (0, 0, ang)), (f0, (0, 0, ang)), (f0 + 14, (0, 0, ang + math.radians(45))),
                                     (f0 + 22, (0, 0, ang + math.radians(45))), (f0 + 40, (0, 0, ang))], clip)
    return r, {"label": "탁상 방향 표지판", "role": "hero", "display": ["counter", "floor", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "날개 돌리기"}]}


def c_rect(row):
    return (0, 1 - (row + 1) / 6, 1, 1 - row / 6)


BADGES = [  # (shape, enamel bg, symbol, symbol colour)
    ("circle", RED, "star", WHITE), ("circle", BLUE, "arrow", WHITE), ("shield", GREEN, "dot", YELLOW),
    ("hex", BLACK, "bolt", GOLD), ("star", GOLD, "disc", RED), ("square", WHITE, "7", BLACK),
    ("circle", YELLOW, "plus", BLACK), ("circle", (.0, .45, .48), "waves", WHITE), ("diamond", (.92, .45, .08), "tri", WHITE),
    ("circle", (.45, .05, .08), "A", WHITE), ("pent", (.08, .14, .32), "chevron", WHITE), ("circle", WHITE, "target", BLUE),
    ("hex", RED, "squares", WHITE), ("circle", GREEN, "figure", WHITE), ("big", CREAM, "emblem", RED), ("back", None, None, None),
]


def badge_atlas():
    rng = RNG(330)
    S = 1024
    cv = c.Canvas(S, S, bg=GOLD, rough=.3, metal=1.0, height=.6)
    cs = S / 4
    for i, (kind, bg, sym, sc) in enumerate(BADGES):
        x0, y0 = (i % 4) * cs, (i // 4) * cs
        cell = (x0, y0, x0 + cs, y0 + cs)
        cx, cy = x0 + cs / 2, y0 + cs / 2
        if kind == "back":
            lines = (np.sin(np.arctan2(cv.Y - cy, cv.X - cx) * 90) * .5 + .5)
            m_ = cv.rect(*cell)
            cv.paint(m_, (.62, .48, .24), rough=.45, metal=1.0, h=.3)
            cv.rgb = cv.rgb * (1 - .1 * (lines * m_)[..., None])
            cv.paint(cv.text("23", cx, cy + 40, 30, bold=.03), (.4, .3, .14), h=0.0)
            cv.paint(cv.ring((cx, cy), 100, 6), (.5, .38, .18), h=.0)
            continue
        if kind == "big":
            px = to_px(c.circle_pts(1, 48), cell)
            cv.paint(cv.poly(px), GOLD, metal=1.0, rough=.28, h=.7)
            cv.paint(cv.circle((cx, cy), cs * .43), CREAM, metal=0.0, rough=.15, h=.1)
            cv.paint(cv.ring((cx, cy), cs * .36, 18), RED, metal=0.0, h=.1)
            cv.paint(cv.ring((cx, cy), cs * .3, 3), GOLD, metal=1.0, h=.5)
            cv.paint(cv.circle((cx, cy), cs * .26), BLUE, metal=0.0, h=.1)
            cv.paint(sym_star(cv, cx, cy - 4, cs * .17), WHITE, metal=0.0, h=.2)
            for k in range(12):
                a = TAU * k / 12
                cv.paint(cv.circle((cx + cs * .36 * math.cos(a), cy + cs * .36 * math.sin(a)), 3.5), CREAM, h=.2)
            cv.paint(cv.text("23", cx, cy + cs * .2, 16, bold=.03), WHITE, metal=0.0)
            continue
        px = to_px(shape(kind, 1), cell, 2)
        cv.paint(cv.poly(px), GOLD, metal=1.0, rough=.28, h=.7)
        inner = shrink(px, 12)
        cv.paint(cv.poly(inner), bg, metal=0.0, rough=.14, h=.1)
        s = cs * .26
        gold_line = None
        if sym == "star":
            cov = sym_star(cv, cx, cy + 6, s)
        elif sym == "arrow":
            cov = sym_arrow(cv, cx, cy, s * .9, math.pi / 2)
        elif sym == "dot":
            cov = cv.circle((cx, cy - 5), s * .5)
            gold_line = cv.ring((cx, cy - 5), s * .82, 6)
        elif sym == "bolt":
            cov = sym_bolt(cv, cx, cy, s * .95)
        elif sym == "disc":
            cov = cv.circle((cx, cy + 8), s * .42)
        elif sym in ("7", "A"):
            cov = cv.text(sym, cx, cy, s * 1.3, bold=.05)
        elif sym == "plus":
            cov = np.maximum(cv.rect(cx - s * .18, cy - s * .7, cx + s * .18, cy + s * .7), cv.rect(cx - s * .7, cy - s * .18, cx + s * .7, cy + s * .18))
        elif sym == "waves":
            cov = np.maximum.reduce([cv.polyline([(cx - s * .8 + t * s * 1.6 / 12, cy + dy + 7 * math.sin(t * 1.3)) for t in range(13)], 5)
                                     for dy in (-s * .4, 0, s * .4)])
        elif sym == "tri":
            cov = cv.poly([(cx, cy - s * .6), (cx - s * .6, cy + s * .45), (cx + s * .6, cy + s * .45)][::-1])
        elif sym == "chevron":
            cov = np.maximum.reduce([cv.polyline([(cx - s * .6, cy - s * .3 + d), (cx, cy + s * .25 + d), (cx + s * .6, cy - s * .3 + d)], 7)
                                     for d in (-s * .35, s * .15)])
        elif sym == "target":
            cov = np.maximum(cv.ring((cx, cy), s * .6, 12), cv.circle((cx, cy), s * .2))
            cv.paint(cv.circle((cx, cy), s * .2), RED, metal=0.0, h=.25)
        elif sym == "squares":
            cov = cv.rect(cx - s * .55, cy - s * .55, cx + s * .55, cy + s * .55) - cv.rect(cx - s * .3, cy - s * .3, cx + s * .3, cy + s * .3)
        elif sym == "figure":
            cov = sym_figure(cv, cx, cy, s * .75)
        else:
            cov = np.zeros((S, S))
        if gold_line is not None:
            cv.paint(gold_line, GOLD, metal=1.0, rough=.28, h=.5)
        cv.paint(np.clip(cov, 0, 1), sc, metal=0.0, rough=.14, h=.25)
    chipv = c.noise(S, S, 22, rng, 5)
    chip = c.smooth(chipv, .72, .735) * (cv.metal < .5)
    cv.paint(chip, (.12, .1, .08), rough=.7, metal=0.0, h=-.3)
    sc_ = m._scratches(S, rng, 120)
    cv.rough = np.clip(cv.rough + .2 * sc_, 0, 1)
    cv.rgb = cv.rgb * (1 - .25 * c.smooth(c.noise(S, S, 5, rng, 4), .55, .85)[..., None] * cv.metal[..., None])
    return c.canvas_mat("ic badge atlas", cv, normal=.6)


def badge(name, parent, idx, r_, M, loc=(0, 0, 0), T=.003, pin=True):
    kind = BADGES[idx][0]
    pts = ccw(shape(kind if kind not in ("big",) else "circle", r_))
    o = c.prism(name, pts, T, [M["badges"], M["badges"], M["brass"]], parent, plane="XZ", rect=cell_rect(idx, 4, 4),
                back_rect=cell_rect(15, 4, 4), loc=loc, bev=.0006)
    if pin:
        x, y, z = loc
        c.rod("badge pin", (x - r_ * .55, y + T / 2 + .0012, z + r_ * .1), (x + r_ * .55, y + T / 2 + .0012, z + r_ * .1),
              .0007, M["steel"], parent, verts=6)
        c.cyl("pin catch", (x + r_ * .55, y + T / 2 + .0015, z + r_ * .1), .0022, .003, M["brass"], parent, axis="Y", verts=8, bev=0)
        c.cyl("pin hinge", (x - r_ * .55, y + T / 2 + .0015, z + r_ * .1), .002, .003, M["brass"], parent, axis="Y", verts=8, bev=0)
    return o


def badge_board(M):
    name = "ICON.badge_board"
    r = m.empty(name)
    W, H, D = .34, .26, .02
    z0 = .004
    wd = M["wood_dark"]
    for lo, hi in (((-W / 2, -D / 2, z0), (W / 2, D / 2, z0 + .022)), ((-W / 2, -D / 2, z0 + H - .022), (W / 2, D / 2, z0 + H)),
                   ((-W / 2, -D / 2, z0 + .022), (-W / 2 + .022, D / 2, z0 + H - .022)),
                   ((W / 2 - .022, -D / 2, z0 + .022), (W / 2, D / 2, z0 + H - .022))):
        c.blk("frame", lo, hi, wd, r, bev=.003)
    c.blk("velvet panel", (-W / 2 + .02, -.002, z0 + .02), (W / 2 - .02, .008, z0 + H - .02), M["velvet"], r, bev=.002, uv=.12)
    c.blk("back board", (-W / 2 + .01, .008, z0 + .01), (W / 2 - .01, .011, z0 + H - .01), M["wood"], r, bev=.001)
    for x in (-.12, .12):
        c.blk("foot", (x - .02, -.03, 0), (x + .02, .03, z0 + .004), wd, r, bev=.002)
    c.rod("back strut", (0, .012, z0 + H * .7), (0, .11, 0), .004, M["brass"], r, verts=8)
    c.blk("name plate", (-.04, -D / 2 - .0012, z0 + .005), (.04, -D / 2, z0 + .017), M["brass"], r, bev=.0005)
    yb = -.002 - .0028
    rows = [z0 + H - .065, z0 + H / 2, z0 + .065]
    xs = [-.105, -.035, .035, .105]
    order = [[0, 3, 2, 5], [1, 4, 6, 7], [8, 9, 10, 11]]
    sizes = [[.024, .022, .024, .02], [.026, .022, .024, .022], [.022, .024, .022, .025]]
    clip = name + ":flip"
    k = 0
    for ri, z in enumerate(rows):
        for ci, x in enumerate(xs):
            idx = order[ri][ci]
            rr = sizes[ri][ci]
            if ri == 1:
                outer = m.empty(f"{name}.badge{ci}", (x, yb, z), r)
                inner = m.empty(f"{name}.badge{ci}.turn", (0, 0, 0), outer)
                badge("enamel badge", inner, idx, rr, M)
                f0 = 1 + ci * 5
                m.anim(outer, "location", [(1, (x, yb, z)), (f0, (x, yb, z)), (f0 + 6, (x, yb - .03, z)),
                                           (f0 + 14, (x, yb - .03, z)), (f0 + 20, (x, yb, z))], clip)
                m.anim(inner, "rotation_euler", [(1, (0, 0, 0)), (f0 + 5, (0, 0, 0)), (f0 + 15, (0, 0, math.pi))], clip)
            else:
                badge("enamel badge", r, idx, rr, M, loc=(x + .004 * ((k * 3) % 2), yb, z + .003 * ((k * 5) % 3 - 1)))
            k += 1
    return r, {"label": "에나멜 배지 판", "role": "hero", "display": ["shelf", "counter", "table", "wall"],
               "clips": [{"name": clip, "trigger": "toggle", "label": "배지 뒤집기"}]}


def build_stencil_mat():
    rng = RNG(341)
    W, H = 1024, 640
    cv = c.Canvas(W, H, bg=(.6, .47, .24), rough=.35, metal=1.0)
    cut = np.zeros((H, W))
    bridges = np.zeros((H, W))
    for p in range(4):
        x0, y0 = (p % 2) * 512, (p // 2) * 320
        if p % 2 == 1:
            cv.paint(cv.rect(x0, y0, x0 + 512, y0 + 320), (.55, .56, .57), metal=1.0, rough=.4)
        cx, cy = x0 + 256, y0 + 160
        if p == 0:
            cut = np.maximum(cut, sym_arrow(cv, x0 + 140, cy, 90))
            cut = np.maximum(cut, cv.ring((x0 + 380, cy), 70, 26))
            bridges = np.maximum(bridges, cv.rect(x0 + 374, cy - 100, x0 + 386, cy + 100))
        elif p == 1:
            cut = np.maximum(cut, sym_figure(cv, x0 + 140, cy + 10, 110))
            tri = [(x0 + 310, cy + 90), (x0 + 450, cy + 90), (x0 + 380, cy - 80)]
            cut = np.maximum(cut, np.clip(cv.poly(tri) - cv.poly(shrink(tri, 24)), 0, 1))
            bridges = np.maximum(bridges, cv.rect(x0 + 374, cy + 50, x0 + 386, cy + 100))
        elif p == 2:
            for k, ch in enumerate("0123"):
                cut = np.maximum(cut, cv.text(ch, x0 + 75 + k * 118, cy, 150, bold=.05, condense=.9))
            bridges = np.maximum(bridges, cv.rect(x0, cy - 5, x0 + 512, cy + 5))
        else:
            cut = np.maximum(cut, sym_star(cv, x0 + 130, cy + 8, 95))
            cut = np.maximum(cut, np.maximum(cv.rect(x0 + 330, cy - 90, x0 + 370, cy + 90), cv.rect(x0 + 260, cy - 20, x0 + 440, cy + 20)))
            bridges = np.maximum(bridges, cv.rect(x0 + 125, cy - 5, x0 + 135, cy + 5))
        for (hx, hy) in ((x0 + 22, y0 + 22), (x0 + 490, y0 + 22), (x0 + 22, y0 + 298), (x0 + 490, y0 + 298)):
            cut = np.maximum(cut, cv.circle((hx, hy), 7))
    cut = np.clip(cut - bridges, 0, 1)
    # paint residue: blurred halo of the cut-outs in black / red / white
    halo = cut.copy()
    for _ in range(6):
        halo = np.maximum.reduce([halo, np.roll(halo, 3, 0), np.roll(halo, -3, 0), np.roll(halo, 3, 1), np.roll(halo, -3, 1)])
    halo = np.clip(halo - cut, 0, 1) * c.smooth(c.noise(H, W, 14, rng, 4), .35, .7)
    for p, col in enumerate([(.05, .05, .05), (.7, .1, .07), (.92, .9, .84), (.05, .05, .05)]):
        x0, y0 = (p % 2) * 512, (p // 2) * 320
        reg = np.zeros((H, W)); reg[y0:y0 + 320, x0:x0 + 512] = 1
        cv.paint(halo * reg, col, rough=.75, metal=0.0, opacity=.85)
    cv.grime(rng, .3, 4)
    sc = m._scratches(W, rng, 80)[:H, :W]
    cv.rough = np.clip(cv.rough + .25 * sc, 0, 1)
    cv.alpha = 1 - cut
    cv.hgt = -sc * .2
    return c.canvas_mat("ic stencil plates", cv, normal=.3, alpha=True, clip=True)


def lid_print():
    rng = RNG(345)
    cv = c.Canvas(256, 160, bg=(.27, .29, .17), rough=.5)
    stencil = (.88, .86, .78)
    cv.paint(sym_arrow(cv, 70, 80, 40), stencil)
    cv.paint(cv.ring((180, 80), 38, 12) * (1 - cv.rect(174, 30, 186, 130)), stencil)
    cv.paint(cv.text("No 4", 128, 140, 13, bold=.03), stencil)
    cv.alpha = cv.alpha
    n = c.smooth(c.noise(160, 256, 20, rng, 3), .3, .6)
    cv.rgb = cv.rgb * (.9 + .1 * n[..., None])
    return c.canvas_mat("ic stencil lid print", cv, normal=0)


def stencil_kit(M):
    name = "ICON.stencil_kit"
    r = m.empty(name)
    W, D, Hb, Hl = .26, .175, .036, .012
    ol = M["olive"]
    c.blk("case floor", (-W / 2, -D / 2, 0), (W / 2, D / 2, .002), ol, r, bev=.0008)
    for lo, hi in (((-W / 2, -D / 2, 0), (W / 2, -D / 2 + .0015, Hb)), ((-W / 2, D / 2 - .0015, 0), (W / 2, D / 2, Hb)),
                   ((-W / 2, -D / 2, 0), (-W / 2 + .0015, D / 2, Hb)), ((W / 2 - .0015, -D / 2, 0), (W / 2, D / 2, Hb))):
        c.blk("case wall", lo, hi, ol, r, bev=.0006)
    c.rod("rolled rim", (-W / 2, -D / 2, Hb), (W / 2, -D / 2, Hb), .0016, ol, r, verts=8)
    c.blk("felt", (-W / 2 + .0015, -D / 2 + .0015, .002), (W / 2 - .0015, D / 2 - .0015, .004), M["velvet_dark"], r, bev=0)
    sm = M["stencils"]
    pw, ph = .2, .125
    for k, (dx, dy, dz, ang, cell) in enumerate([(-.018, .01, .005, -.05, 2), (-.012, .004, .0062, .03, 1), (-.02, -.006, .0074, -.02, 3),
                                                 (-.014, -.012, .0086, .06, 0)]):
        u0, v0 = (cell % 2) * .5, 1 - (cell // 2 + 1) * .5
        ca, sa = math.cos(ang), math.sin(ang)
        cor = [(-pw / 2, -ph / 2), (pw / 2, -ph / 2), (pw / 2, ph / 2), (-pw / 2, ph / 2)]
        cor = [(dx + x * ca - y * sa, dy + x * sa + y * ca, dz) for x, y in cor]
        o = c.quad("stencil plate", cor, sm, r, rect=(u0, v0, u0 + .5, v0 + .5))
        sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = .0007; sol.offset = 0
    # brush + paint tin in the right compartment
    c.blk("divider", (.095, -D / 2 + .0015, .002), (.098, D / 2 - .0015, .03), ol, r, bev=.0005)
    c.lathe("paint tin", [(0, .002), (.0135, .002), (.014, .004), (.014, .028), (.013, .029), (.0115, .029), (.0115, .027), (0, .027)],
            M["tin_print"], r, segs=24, loc=(.1135, .05, 0), uvsize=.1)
    c.cyl("stencil brush handle", (.116, -.03, .012), .0075, .05, M["wood"], r, axis="Y", verts=12, bev=.001)
    c.cyl("stencil brush ferrule", (.116, -.058, .012), .009, .012, M["chrome"], r, axis="Y", verts=16, bev=.0005)
    c.cyl("stencil brush bristles", (.116, -.071, .012), .0085, .014, M["bristle"], r, axis="Y", verts=16, bev=.002)
    c.cyl("bristle paint", (.116, -.0785, .012), .0083, .002, M["paint_red_flat"], r, axis="Y", verts=16, bev=0)
    lid = m.empty(name + ".lid", (0, D / 2, Hb), r)
    c.blk("lid shell", (-W / 2 - .001, -D - .001, 0), (W / 2 + .001, .001, Hl), ol, lid, bev=.0015)
    c.quad("lid stencil print", [(-.09, -D + .03, Hl + .0003), (.09, -D + .03, Hl + .0003), (.09, -.03, Hl + .0003),
                                 (-.09, -.03, Hl + .0003)], M["lidprint"], lid)
    c.rod("carry handle", (-.05, -D - .003, Hl * .5), (.05, -D - .003, Hl * .5), .003, M["steel"], lid, verts=8)
    for sx in (-.08, .08):
        c.cyl("hinge knuckle", (sx, .0018, 0), .003, .03, M["steel"], lid, axis="X", verts=10)
        c.blk("catch", (sx - .006, -D - .0025, -.008), (sx + .006, -D - .001, .004), M["steel"], lid, bev=.0005)
    clip = name + ":lid"
    m.anim(lid, "rotation_euler", [(1, (0, 0, 0)), (22, (math.radians(-110), 0, 0))], clip)
    return r, {"label": "스텐실 상자", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "toggle", "label": "뚜껑 열기"}]}


# ---------------------------------------------------------------- items

def enamel_badge_round(M):
    name = "ICON.enamel_badge_round"
    r = m.empty(name)
    R = .055
    zc = .03 + R
    c.prism("stand block", c.rounded_rect(.09, .05, .006), .03, [M["wood_dark"]], r, plane="XY", loc=(0, .006, .015), bev=.002,
            side_uv=.08)
    c.blk("stand slot", (-.03, -.004, .029), (.03, .004, .0302), M["dark"], r, bev=0)
    rr = cell_rect(14, 4, 4)
    u0, v0, u1, v1 = rr

    def uv(u, v):
        return (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)
    # domed face: lathe around Y, UV planar into the atlas cell
    prof = [(0, -.006), (R * .5, -.0055), (R * .85, -.0045), (R * .97, -.003), (R, -.0015), (R, .002), (R * .96, .003)]
    verts, uvs, faces = [], [], []
    segs = 48
    Wn = segs + 1
    for j, (rad, y) in enumerate(prof):
        for i in range(Wn):
            a = TAU * i / segs
            x, z = rad * math.cos(a), rad * math.sin(a)
            verts.append((x, y, zc + z))
            uvs.append(uv(.5 + x / (2 * R), .5 + z / (2 * R)))
    for j in range(len(prof) - 1):
        for i in range(segs):
            faces.append((j * Wn + i, (j + 1) * Wn + i, (j + 1) * Wn + i + 1, j * Wn + i + 1))
    c.mesh("domed badge", verts, faces, M["badges"], r, uvs=uvs, smooth=True, weld=True)
    c.cyl("badge back", (0, .0035, zc), R * .96, .002, M["brass"], r, axis="Y", verts=48, bev=0)
    c.blk("stand prop", (-.006, .004, .03), (.006, .01, zc - .01), M["brass"], r, bev=.001)
    return r, {"label": "둥근 에나멜 배지", "role": "item", "display": ["shelf", "counter", "table"]}


def arrow_paint():
    rng = RNG(350)
    cv = c.Canvas(512, 192, bg=(.86, .64, .1), rough=.4)
    out = arrow_outline(3.0, 1.0)
    px = to_px(out, (0, 0, 512, 192))
    cv.paint(cv.poly(px) - cv.poly(shrink(px, 10)), (.08, .07, .06))
    for hx in (40, 280):
        cv.paint(cv.circle((hx, 96), 7), (.03, .03, .03))
    rust = c.smooth(c.noise(192, 512, 6, rng, 6), .48, .6)
    cv.paint(rust, (.36, .17, .07), rough=.9, h=-.3)
    c.enamel_wear(cv, rng, 1.2, c.edge_mask(192, 512, 24), iron=True, cells=8, base_rough=.45)
    return c.canvas_mat("ic arrow paint", cv, normal=.7)


def arrow_outline(L, H):
    s, hh, xh = H * .3, H / 2, L / 2 - H * .55
    return [(-L / 2, -s), (xh, -s), (xh, -hh), (L / 2, 0), (xh, hh), (xh, s), (-L / 2, s)]


def metal_arrow(M):
    name = "ICON.metal_arrow"
    r = m.empty(name)
    L, H, T = .30, .1, .012
    out = arrow_outline(L, H)
    c.prism("cast arrow", out, T, [M["arrow_paint"], M["iron"], M["iron"]], r, plane="XZ", loc=(0, 0, .03 + H / 2), bev=.0025)
    for x in (-.11, .03):
        c.cyl("screw", (x, -T / 2 - .001, .03 + H / 2), .004, .003, M["steel"], r, axis="Y", verts=10, bev=.001)
    c.blk("foot plate", (-.07, -.035, 0), (.05, .035, .008), M["iron"], r, bev=.002)
    c.blk("bracket", (-.06, T / 2, .008), (.04, T / 2 + .006, .055), M["iron"], r, bev=.0015)
    return r, {"label": "주물 화살표", "role": "item", "display": ["shelf", "counter", "table", "wall"]}


def exit_plate_tex():
    rng = RNG(360)
    W, H = 512, 256
    cv = c.Canvas(W, H, bg=(.08, .45, .26), rough=.18)
    px = c.rounded_rect(W - 24, H - 24, 16)
    cv.paint(cv.rect(14, 14, W - 14, H - 14, 16) - cv.rect(22, 22, W - 22, H - 22, 12), WHITE)
    cv.paint(cv.rect(300, 50, 420, 210, 3) - cv.rect(312, 62, 408, 210), WHITE)
    cv.paint(sym_figure(cv, 200, 132, 78), WHITE)
    cv.paint(sym_arrow(cv, 90, 128, 42), WHITE)
    cv.paint(cv.rect(385, 120, 396, 140), WHITE)
    for hx, hy in ((30, 30), (482, 30), (30, 226), (482, 226)):
        cv.paint(cv.circle((hx, hy), 5), (.02, .02, .02))
    c.enamel_wear(cv, rng, .45, c.edge_mask(H, W, 20), iron=True, cells=16)
    return c.canvas_mat("ic exit plate", cv, normal=.5)


def pictogram_plate_exit(M):
    name = "ICON.pictogram_plate_exit"
    r = m.empty(name)
    W, H, T = .30, .15, .003
    lean = math.radians(8)
    o = c.prism("enamel plate", c.rounded_rect(W, H, .01), T, [M["exit"], M["iron"], M["iron"]], r, plane="XZ", bev=.0012)
    o.rotation_euler = (-lean, 0, 0)
    o.location = (0, H / 2 * math.sin(lean) + .002, .006 + H / 2 * math.cos(lean))
    for x in (-.13, .13):
        c.blk("foot", (x - .012, -.02, 0), (x + .012, .04, .006), M["iron"], r, bev=.001)
    c.rod("back strut", (0, .002 + H * .8 * math.sin(lean), .006 + H * .8 * math.cos(lean)), (0, .06, 0), .0025, M["steel"], r, verts=6)
    return r, {"label": "비상구 픽토그램 판", "role": "item", "display": ["shelf", "counter", "table", "wall"]}


def warning_tex():
    rng = RNG(370)
    S = 512
    cv = c.Canvas(S, S, bg=CREAM, rough=.18)
    tri = to_px(ccw([(0, 1), (-.866, -.5), (.866, -.5)]), (0, 0, S, S * .866))
    tri = [(x, y + S * .067) for x, y in tri]
    cv.paint(cv.poly(tri), RED)
    cv.paint(cv.poly(shrink(tri, 46)), CREAM)
    cx = S / 2
    cv.paint(cv.poly([(cx - 20, 210), (cx + 20, 210), (cx + 11, 360), (cx - 11, 360)]), BLACK)
    cv.paint(cv.circle((cx, 395), 16), BLACK)
    c.enamel_wear(cv, rng, .45, c.edge_mask(S, S, 30), iron=True, cells=16)
    return c.canvas_mat("ic warning plate", cv, normal=.5)


def warning_triangle(M):
    name = "ICON.warning_triangle"
    r = m.empty(name)
    side = .26
    Rr = side / math.sqrt(3)
    pts = [(0, Rr), (-side / 2, -Rr / 2), (side / 2, -Rr / 2)]
    rounded = []
    for i in range(3):
        p = Vector(pts[i]); a = Vector(pts[i - 1]); b = Vector(pts[(i + 1) % 3])
        rounded += [tuple(p + (a - p).normalized() * .012), tuple(p + ((a - p).normalized() + (b - p).normalized()) * .0035),
                    tuple(p + (b - p).normalized() * .012)]
    rounded = ccw(rounded)
    lean = math.radians(10)
    o = c.prism("warning plate", rounded, .003, [M["warning"], M["iron"], M["iron"]], r, plane="XZ", bev=.001)
    h = 1.5 * Rr
    o.rotation_euler = (-lean, 0, 0)
    o.location = (0, (Rr / 2) * math.sin(lean) + .003, .008 + (Rr / 2) * math.cos(lean))
    st = M["steel"]
    c.rod("stand leg", (-.07, -.012, 0), (-.05, .004, .02), .0022, st, r, verts=6)
    c.rod("stand leg", (.07, -.012, 0), (.05, .004, .02), .0022, st, r, verts=6)
    c.rod("stand rail", (-.09, -.006, .006), (.09, -.006, .006), .0025, st, r, verts=6)
    c.rod("stand back", (0, .004 + h * .5 * math.sin(lean), .02 + h * .5), (0, .08, 0), .0022, st, r, verts=6)
    return r, {"label": "경고 삼각판", "role": "item", "display": ["shelf", "counter", "table", "floor"]}


def number_plate(M):
    """Embossed tin house-number plate: real relief from a height map on a grid mesh."""
    name = "ICON.number_plate_tin"
    r = m.empty(name)
    rng = RNG(380)
    W, H = .2, .1
    S = (384, 192)
    cv = c.Canvas(S[0], S[1], bg=(.12, .25, .52), rough=.22, height=0.0)
    bead = cv.rect(10, 10, S[0] - 10, S[1] - 10, 14) - cv.rect(18, 18, S[0] - 18, S[1] - 18, 10)
    dig = cv.text("27", S[0] / 2, S[1] / 2 + 2, 110, bold=.06, condense=.9)
    cv.paint(bead, WHITE, h=1.0)
    cv.paint(dig, WHITE, h=1.0)
    for hx, hy in ((24, S[1] / 2), (S[0] - 24, S[1] / 2)):
        cv.paint(cv.circle((hx, hy), 6), (.03, .03, .03), h=-.5)
    hmap = cv.hgt.copy()
    c.enamel_wear(cv, rng, .55, c.edge_mask(S[1], S[0], 22), iron=True, cells=15)
    mt = c.canvas_mat("ic number plate", cv, normal=.6)
    nu, nv = 64, 32
    lean = math.radians(9)

    def blur(a):
        return (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5

    hb = blur(blur(hmap))

    def fn(u, v):
        px = min(S[0] - 1, int(u * (S[0] - 1)))
        py = min(S[1] - 1, int((1 - v) * (S[1] - 1)))
        x = (u - .5) * W
        z = (v - .5) * H
        d = -.0016 * hb[py, px]
        edge = max(abs(u - .5) * 2, abs(v - .5) * 2)
        d += .0012 * max(0, edge - .93) / .07
        zz = H / 2 + z
        return (x, d + zz * math.sin(lean) + .003, .006 + zz * math.cos(lean))
    o = c.grid_surface("embossed plate", nu, nv, fn, mt, r, uvfn=lambda u, v: (u, v), smooth=True)
    sm = o.modifiers.new("thick", "SOLIDIFY"); sm.thickness = .0008; sm.offset = 1
    for x in (-.075, .075):
        c.cyl("screw", (x, .0015 + (H / 2) * math.sin(lean) - .001, .006 + H / 2 * math.cos(lean)), .004, .0025, M["brass"], r,
              axis="Y", verts=10, bev=.0008, rot=(math.pi / 2 - lean, 0, 0))
    c.rod("back foot", (0, .003 + H * .7 * math.sin(lean), .006 + H * .7 * math.cos(lean)), (0, .05, 0), .002, M["steel"], r, verts=6)
    c.blk("bottom foot", (-.08, -.012, 0), (.08, .02, .006), M["wood_dark"], r, bev=.0015)
    return r, {"label": "양철 번지판", "role": "item", "display": ["shelf", "counter", "table", "wall"]}


def tile_atlas():
    rng = RNG(390)
    S = 512
    cv = c.Canvas(S, S, bg=(.9, .88, .8), rough=.2)
    cs = S / 4
    syms = ["arrow", "circle", "tri", "square", "plus", "star", "figure", "ring", "bolt", "dots", "arrow2", "half",
            "x", "wave", "diamond", "door"]
    for i, sname in enumerate(syms):
        x0, y0 = (i % 4) * cs, (i // 4) * cs
        cx, cy = x0 + cs / 2, y0 + cs / 2
        s = cs * .3
        col = BLACK if i % 3 else RED
        cv.paint(cv.rect(x0 + 2, y0 + 2, x0 + cs - 2, y0 + cs - 2, 8) - cv.rect(x0 + 8, y0 + 8, x0 + cs - 8, y0 + cs - 8, 6), (.7, .66, .56))
        if sname == "arrow":
            cov = sym_arrow(cv, cx, cy, s)
        elif sname == "arrow2":
            cov = sym_arrow(cv, cx, cy, s, math.pi / 2)
        elif sname == "circle":
            cov = cv.circle((cx, cy), s * .8)
        elif sname == "ring":
            cov = cv.ring((cx, cy), s * .7, s * .3)
        elif sname == "tri":
            cov = cv.poly([(cx, cy - s * .8), (cx + s * .8, cy + s * .6), (cx - s * .8, cy + s * .6)])
        elif sname == "square":
            cov = cv.rect(cx - s * .7, cy - s * .7, cx + s * .7, cy + s * .7)
        elif sname == "plus":
            cov = np.maximum(cv.rect(cx - s * .22, cy - s * .8, cx + s * .22, cy + s * .8), cv.rect(cx - s * .8, cy - s * .22, cx + s * .8, cy + s * .22))
        elif sname == "x":
            cov = np.maximum(cv.capsule((cx - s * .7, cy - s * .7), (cx + s * .7, cy + s * .7), s * .18),
                             cv.capsule((cx - s * .7, cy + s * .7), (cx + s * .7, cy - s * .7), s * .18))
        elif sname == "star":
            cov = sym_star(cv, cx, cy + 3, s * .9)
        elif sname == "figure":
            cov = sym_figure(cv, cx, cy + 4, s * .85)
        elif sname == "bolt":
            cov = sym_bolt(cv, cx, cy, s * .9)
        elif sname == "dots":
            cov = np.maximum.reduce([cv.circle((cx + dx * s * .5, cy + dy * s * .5), s * .2) for dx in (-1, 1) for dy in (-1, 1)])
        elif sname == "half":
            cov = cv.circle((cx, cy), s * .8) * (cv.X < cx)
            cov = np.maximum(cov, cv.ring((cx, cy), s * .8, 4))
        elif sname == "wave":
            cov = np.maximum.reduce([cv.polyline([(cx - s * .8 + t * s * 1.6 / 12, cy + dy + 8 * math.sin(t * 1.2)) for t in range(13)], 5)
                                     for dy in (-s * .35, s * .35)])
        elif sname == "diamond":
            cov = cv.poly([(cx, cy - s * .85), (cx + s * .6, cy), (cx, cy + s * .85), (cx - s * .6, cy)])
        else:
            cov = cv.rect(cx - s * .5, cy - s * .8, cx + s * .5, cy + s * .8) - cv.rect(cx - s * .35, cy - s * .65, cx + s * .35, cy + s * .8)
        cv.paint(np.clip(cov, 0, 1), col, h=-.4)
    alb, _, _ = m.PRESETS["crackle"](S, rng, (1, 1, 1))
    cv.rgb = cv.rgb * (.82 + .18 * alb.mean(-1)[..., None])
    cv.grime(rng, .25, 4)
    return c.canvas_mat("ic symbol tiles", cv, normal=.4)


def symbol_tiles_box(M):
    name = "ICON.symbol_tiles_box"
    r = m.empty(name)
    W, D, H = .2, .14, .022
    wd = M["wood"]
    c.blk("tray floor", (-W / 2, -D / 2, 0), (W / 2, D / 2, .008), wd, r, bev=.0015)
    for lo, hi in (((-W / 2, -D / 2, 0), (W / 2, -D / 2 + .007, H)), ((-W / 2, D / 2 - .007, 0), (W / 2, D / 2, H)),
                   ((-W / 2, -D / 2, 0), (-W / 2 + .007, D / 2, H)), ((W / 2 - .007, -D / 2, 0), (W / 2, D / 2, H))):
        c.blk("tray wall", lo, hi, wd, r, bev=.0015)
    ts, tt = .03, .008
    tile_out = c.rounded_rect(ts, ts, .0025, 2)
    k = 0
    missing = {(1, 0), (3, 2)}
    for i in range(5):
        for j in range(3):
            if (i, j) in missing:
                continue
            x = (i - 2) * .036
            y = (j - 1) * .04
            idx = (k * 7) % 16
            k += 1
            o = c.prism("symbol tile", tile_out, tt, [M["tiles"], M["tile_side"], M["tile_side"]], r, plane="XY",
                        rect=cell_rect(idx, 4, 4), loc=(0, 0, 0), bev=.0009)
            o.location = (x + .001 * ((k * 3) % 3 - 1), y + .001 * ((k * 5) % 3 - 1), .008 + tt / 2)
            o.rotation_euler = (0, 0, math.radians((k * 11) % 7 - 3))
    for (x, y, ang, idx) in ((.13, -.035, .4, 5), (.128, .015, -.3, 6), (.145, .055, .9, 11)):
        o = c.prism("loose tile", tile_out, tt, [M["tiles"], M["tile_side"], M["tile_side"]], r, plane="XY",
                    rect=cell_rect(idx, 4, 4), loc=(0, 0, 0), bev=.0009)
        o.location = (x, y, tt / 2)
        o.rotation_euler = (0, 0, ang)
    return r, {"label": "기호 타일 상자", "role": "item", "display": ["shelf", "counter", "table"]}


def hand_paint():
    rng = RNG(400)
    cv = c.Canvas(512, 256, bg=(.06, .06, .06), rough=.5)
    # finger creases + nail (UV = outline bbox of the hand)
    for (x0, y0, x1, y1) in ((300, 120, 302, 150), (330, 122, 332, 150), (175, 170, 200, 168), (175, 200, 205, 196)):
        cv.paint(cv.capsule((x0, y0), (x1, y1), 2.2), (.02, .02, .02), h=-.6)
    cv.paint(cv.rect(440, 98, 478, 122, 8) - cv.rect(444, 102, 474, 118, 6), (.02, .02, .02), h=-.5)
    c.enamel_wear(cv, rng, 1.4, c.edge_mask(256, 512, 30), iron=True, cells=6, base_rough=.45)
    return c.canvas_mat("ic hand paint", cv, normal=.7)


def hand_outline():
    pts = [(3, 1.6), (5, 1.0), (6.5, .9), (7.4, 1.3), (7.6, 2.0), (8.0, 2.3), (8.35, 2.9), (8.2, 3.4), (8.6, 3.7), (8.9, 4.25),
           (9.6, 4.4), (13.5, 4.4), (14.2, 4.55), (14.55, 5.0), (14.2, 5.45), (13.5, 5.6), (8.9, 5.6), (8.4, 5.85), (8.8, 6.25),
           (8.85, 6.65), (8.4, 6.95), (7.0, 6.85), (5.5, 6.7), (3, 6.4)]
    return [(x * .02 - .17, (y - 1) * .02) for x, y in pts]


def cast_iron_hand(M):
    name = "ICON.cast_iron_hand"
    r = m.empty(name)
    T = .014
    z0 = .03
    c.prism("pointing hand", ccw(hand_outline()), T, [M["hand"], M["iron"], M["iron"]], r, plane="XZ", loc=(0, 0, z0), bev=.003)
    cuff = c.rounded_rect(.05, .13, .006)
    c.prism("cuff", [(x - .135, y + .065) for x, y in cuff], T + .006, [M["paint_white"], M["iron"], M["iron"]], r, plane="XZ",
            loc=(0, 0, z0 - .006), bev=.003)
    for z in (.02, .055, .09):
        c.blk("cuff band", (-.161, -T / 2 - .004, z0 - .006 + z), (-.109, -T / 2 - .003, z0 - .006 + z + .006), M["black_paint"], r, bev=0)
    c.blk("cast base", (-.17, -.03, 0), (-.1, .03, .012), M["iron"], r, bev=.003)
    c.blk("base neck", (-.15, -.006, .012), (-.12, .006, z0), M["iron"], r, bev=.002)
    return r, {"label": "주철 손가락 표지", "role": "item", "display": ["shelf", "counter", "table", "wall"]}


# ---------------------------------------------------------------- props

def sign_blank_stack(M):
    name = "ICON.sign_blank_stack"
    r = m.empty(name)
    spec = [(.30, .2, M["rust"], 0, 0, .0), (.26, .18, M["paint_white"], .012, -.008, .15), (.22, .22, M["paint_blue"], -.02, .006, -.2),
            (.24, .12, M["paint_red"], .018, .01, .35)]
    z = 0
    for k, (w, h, mt, dx, dy, ang) in enumerate(spec):
        T = .002
        pts = c.circle_pts(w / 2, 40) if k == 2 else c.rounded_rect(w, h, .008)
        o = c.prism("blank plate", ccw(pts), T, [mt], r, plane="XY", loc=(0, 0, 0), bev=.0008)
        o.location = (dx, dy, z + T / 2)
        o.rotation_euler = (0, 0, ang)
        z += T + .0004
    return r, {"label": "빈 간판 더미", "role": "prop", "display": ["shelf", "counter", "table", "floor"]}


def screw_jar(M):
    name = "ICON.screw_jar"
    r = m.empty(name)
    R = .034
    c.lathe("jar glass", [(0, 0), (R - .004, 0), (R, .004), (R, .085), (R - .003, .09), (.027, .092), (.027, .1),
                          (.0255, .1), (.0255, .092), (R - .004, .089), (R - .0015, .085), (R - .0015, .004), (R - .004, .0015), (0, .0015)],
            M["glass"], r, segs=28, uvsize=.08)
    c.lathe("screw lid", [(0, .104), (.0285, .104), (.0295, .1025), (.0295, .093), (.0285, .092), (.0275, .092)], M["steel"], r,
            segs=24, loc=(0, 0, 0), uvsize=.05)
    rng = RNG(410)
    mats = [M["steel"], M["brass"], M["rust"]]
    for k in range(32):
        a = rng.random() * TAU
        rad = math.sqrt(rng.random()) * (R - .014)
        z = .006 + rng.random() * .045 * (1 - .4 * rad / R)
        p = Vector((rad * math.cos(a), rad * math.sin(a), z))
        eul = Euler((rng.random() * TAU, rng.random() * TAU, 0))
        mt = mats[k % 3]
        kind = k % 4
        if kind < 2:
            L = .008 + rng.random() * .007
            o1 = c.cyl("screw shank", (0, 0, L / 2), .0016, L, mt, None, verts=6, bev=0)
            o2 = c.cyl("screw head", (0, 0, L + .001), .0034, .002, mt, None, verts=8, bev=0)
            parts = [o1, o2]
        elif kind == 2:
            parts = [c.cyl("hex nut", (0, 0, 0), .0042, .0035, mt, None, verts=6, bev=0)]
        else:
            parts = [c.lathe("washer", [(.0022, -.0005), (.0055, -.0005), (.0055, .0005), (.0022, .0005), (.0022, -.0005)], mt, None, segs=10)]
        for o in parts:
            o.matrix_basis = Matrix.Translation(p) @ eul.to_matrix().to_4x4() @ o.matrix_basis
            o.parent = r
    return r, {"label": "나사 유리병", "role": "prop", "display": ["shelf", "counter", "table"]}


# ---------------------------------------------------------------- build

ORDER = [direction_sign_post, badge_board, stencil_kit, enamel_badge_round, metal_arrow, pictogram_plate_exit, warning_triangle,
         number_plate, symbol_tiles_box, cast_iron_hand, sign_blank_stack, screw_jar]
HEROES = ["ICON.direction_sign_post", "ICON.badge_board", "ICON.stencil_kit"]


def extra_materials(M):
    M["blades"] = blade_atlas()
    M["badges"] = badge_atlas()
    M["stencils"] = build_stencil_mat()
    M["lidprint"] = lid_print()
    M["velvet_dark"] = c.pmat("ic felt", "fabric", (.12, .12, .1), 256, 315, normal=.6)
    M["tin_print"] = c.pmat("ic paint tin", "painted_metal", (.6, .1, .07), 256, 316, normal=.4)
    M["paint_red_flat"] = c.flat("ic wet red", lin((.7, .08, .05)), 0, .3)
    M["arrow_paint"] = arrow_paint()
    M["exit"] = exit_plate_tex()
    M["warning"] = warning_tex()
    M["tiles"] = tile_atlas()
    M["tile_side"] = c.pmat("ic tile side", "plaster", (.86, .82, .72), 256, 317, normal=.3)
    M["hand"] = hand_paint()


def build(only=None):
    m.reset()
    import bpy
    bpy.context.scene.render.fps = 30
    M = materials()
    extra_materials(M)
    roots, man = [], {}
    for fn in ORDER:
        if only and fn.__name__ not in only:
            continue
        root, entry = fn(M)
        c.finalize(root)
        entry["tris"] = c.tris(root)
        roots.append(root)
        man[root.name] = entry
        print("VARIANT", root.name, entry["tris"], flush=True)
    return roots, man


def main():
    a = c.args()
    if a and a[0] == "dev":
        only = [s for s in a[1:] if not s.startswith("f=")]
        roots, man = build(only)
        c.studio_dev()
        x = 0
        for rt in roots:
            rt.location.x = x
            x += .7
        import bpy
        bpy.context.view_layer.update()
        frames = [int(s[2:]) for s in a if s.startswith("f=")]
        for rt in roots:
            c.shot_root(KIT, rt.name, suffix="_dev", frame=1, res=(700, 700), samples=16)
            for f in frames:
                if man[rt.name].get("clips"):
                    c.shot_root(KIT, rt.name, suffix=f"_dev_f{f}", frame=f, res=(700, 700), samples=16)
        return
    roots, man = build()
    meta = {"shop": "ICON", "notes": "signs, symbols & badges; see assets-src/market/MOTION_COLOR_ICON_NOTES.md"}
    snap = c.snapshot(roots)
    man_out, step, cols = m.export(KIT, roots, man, meta)
    c.restore(snap, KIT)
    c.threads(6)
    m.preview(KIT, step, cols, res=(1400, 900), samples=24)
    c.overview(KIT, roots)
    for h in HEROES:
        m.closeup(KIT, h, res=(900, 900), samples=24)
    c.shot_root(KIT, "ICON.badge_board", suffix="_open", frame=40, res=(800, 800), samples=20)
    c.shot_root(KIT, "ICON.stencil_kit", suffix="_open", frame=30, res=(800, 800), samples=20)


if __name__ == "__main__":
    main()
