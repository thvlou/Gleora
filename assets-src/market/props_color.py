"""COLOR shop kit — colour swatches, pigments & optics (props_color).

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_color.py               # build + export + previews
    ... -- dev swatch_fan prism_box f=25                          # quick look (frame 25 = toggles open)

Complements the representative COLOR.puzzle (3x3 puzzle cube) of gleora-archive-3d: the small cube here is an
RGB colour-solid model on a brass cradle, not a puzzle.
Colours given to tint()/flat() are sRGB and converted with lin(); canvas colours are sRGB (stored in sRGB images).
"""
import sys, math, colorsys
from pathlib import Path
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402

KIT = "props_color"
TAU = math.tau
RNG = lambda s: np.random.default_rng(s)  # noqa: E731


def lin(rgb):
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in rgb)


# true pigment colours (sRGB)
PIG = {
    "ultramarine": (.16, .22, .70), "cad_red": (.85, .14, .08), "cad_yellow": (.98, .76, .06),
    "viridian": (.0, .50, .40), "sienna": (.62, .27, .10), "cobalt_violet": (.55, .22, .60),
    "white": (.94, .93, .90), "orange": (.97, .45, .06), "lemon": (.98, .90, .25), "crimson": (.72, .05, .18),
    "rose": (.92, .30, .55), "cerulean": (.10, .55, .80), "sap": (.36, .55, .12), "umber": (.36, .22, .12),
    "black": (.08, .08, .08), "turquoise": (.0, .65, .68),
}


# ---------------------------------------------------------------- materials

def materials():
    M = {}
    M["wood"] = c.pmat("co wood", "wood", (.50, .32, .18), 256, 101, normal=.5)
    M["wood_dark"] = c.pmat("co wood dark", "wood", (.27, .14, .08), 256, 102, normal=.5)
    M["brass"] = c.pmat("co brass", "brass", None, 256, 103, metal=1, normal=.3)
    M["chrome"] = c.pmat("co chrome", "chrome", None, 256, 104, metal=1, normal=.3)
    M["alu"] = c.pmat("co alu", "chrome", (.66, .66, .65), 256, 105, metal=1, rough_scale=1.8, normal=.3)
    M["velvet"] = c.pmat("co velvet", "fabric", (.10, .14, .36), 256, 106, normal=.6)
    M["cardboard"] = c.pmat("co cardboard", "cardboard", (.58, .45, .30), 256, 107, normal=.3)
    M["paper"] = c.pmat("co paper", "paper", (.90, .87, .78), 256, 108, normal=.2)
    M["black_enamel"] = enamel_box_mat()
    M["white_enamel"] = white_enamel_mat()
    M["blackp"] = c.pmat("co black plastic", "black_plastic", None, 256, 110, normal=.3)
    M["rubber"] = c.flat("co rubber", lin((.06, .06, .06)), 0, .7)
    M["glass"] = c.glass("co glass", lin((.62, .7, .68)), .1, .03)
    M["lid_glass"] = c.glass("co lid glass", lin((.8, .86, .86)), .05, .02)
    M["glass_amber"] = c.glass("co glass amber", lin((.55, .28, .07)), .55, .05)
    M["prism_glass"] = prism_mat()
    M["white_plastic"] = c.flat("co white plastic", lin((.93, .92, .88)), 0, .4)
    M["cork"] = c.pmat("co cork", "cardboard", (.66, .48, .30), 256, 111, normal=.6)
    rng = RNG(112)
    n = 256
    g = .78 + .22 * c.noise(n, n, 40, rng, 3) - .18 * c.smooth(c.noise(n, n, 90, rng, 2), .6, .8)
    M["powder_detail"] = c.save_img("co_powder_detail", np.clip(g, 0, 1))
    M["powder_n"] = c.normal_img("co_powder", c.noise(n, n, 70, rng, 3), .8)
    alb, _, _ = m.PRESETS["crackle"](n, RNG(113), (1, 1, 1))
    M["cake_detail"] = c.save_img("co_cake_detail", np.clip(alb.mean(-1) * 1.05, 0, 1))
    chalk = .85 + .15 * c.noise(n, n, 30, RNG(114), 3)
    M["chalk_detail"] = c.save_img("co_chalk_detail", chalk)
    return M


_TINT = {}


def pigment(M, key, kind="powder"):
    k = (key, kind)
    if k in _TINT:
        return _TINT[k]
    col = lin(PIG[key])
    if kind == "powder":
        mt = c.tint(f"co powder {key}", col, .95, detail=M["powder_detail"], nrm=M["powder_n"])
    elif kind == "cake":
        mt = c.tint(f"co cake {key}", col, .55, detail=M["cake_detail"])
    elif kind == "chalk":
        mt = c.tint(f"co chalk {key}", col, .92, detail=M["chalk_detail"], nrm=M["powder_n"])
    elif kind == "liquid":
        mt = c.tint(f"co liquid {key}", tuple(v * .8 for v in col), .05, alpha=.9)
    elif kind == "gel":
        mt = c.tint(f"co gel {key}", col, .12, alpha=.5)
    elif kind == "lacquer":
        mt = c.tint(f"co lacquer {key}", col, .3, detail=M["chalk_detail"])
    else:
        mt = c.flat(f"co {kind} {key}", col, 0, .5)
    _TINT[k] = mt
    return mt


def prism_mat():
    """Optical glass with a faint baked dispersion sheen (alpha-blended; reads as a prism without refraction)."""
    rng = RNG(121)
    n = 256
    yy, xx = np.mgrid[0:n, 0:n] / n
    t = (xx * .8 + yy * .35 + .08 * c.noise(n, n, 3, rng, 3)) % 1
    rgb = np.stack([np.clip(1.5 - abs(t * 6 - 1) * 1.0, 0, 1), np.clip(1.5 - abs(t * 6 - 3) * 1.0, 0, 1),
                    np.clip(1.5 - abs(t * 6 - 5) * 1.0, 0, 1)], -1)
    band = c.smooth(np.sin(t * TAU * 1.5) * .5 + .5, .55, .95)
    base = np.array((.80, .88, .92))
    alb = base * (1 - .55 * band[..., None]) + rgb * .55 * band[..., None]
    alpha = .16 + .3 * band
    return c.arr_mat("co prism glass", alb, .03, None, alpha=alpha)


def white_enamel_mat():
    rng = RNG(122)
    cv = c.Canvas(256, 256, bg=(.93, .92, .87), rough=.18)
    c.enamel_wear(cv, rng, .45, None, iron=True, cells=16, base_rough=.18)
    return c.canvas_mat("co white enamel", cv, normal=.3)


def enamel_box_mat():
    rng = RNG(120)
    cv = c.Canvas(256, 256, bg=(.06, .06, .065), rough=.2)
    c.enamel_wear(cv, rng, .55, None, iron=True, cells=14, base_rough=.2)
    return c.canvas_mat("co black enamel", cv, normal=.4)


def hsl(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h % 1, l, s)
    return (r, g, b)


# ---------------------------------------------------------------- heroes

def swatch_atlas(N):
    rng = RNG(130)
    W, H = 1024, 256
    cv = c.Canvas(W, H, bg=(.95, .94, .90), rough=.7)
    cw = W / N
    for i in range(N):
        x0 = i * cw
        h = i / N
        for k in range(6):
            l = .62 - k * .082
            s = 1.0
            y0 = 8 + k * 34
            cv.paint(cv.rect(x0 + 3, y0, x0 + cw - 3, y0 + 31), hsl(h, s, l))
        cv.paint(cv.text(f"{(i * 37) % 90 + 10}", x0 + cw / 2, 222, 8, bold=.02), (.25, .24, .22))
        cv.paint(cv.ring((x0 + cw / 2, 243), 4.5, 1.2), (.6, .58, .52))
    fade = c.noise(H, W, 3, rng, 4)
    cv.rgb = cv.rgb * (1 - .12 * fade[..., None]) + np.array((.9, .86, .76)) * .12 * fade[..., None]
    top = np.clip(1 - cv.Y / 40, 0, 1)
    cv.rgb = cv.rgb * (1 - .25 * top[..., None] * fade[..., None])
    cv.grime(rng, .2, 5)
    return c.canvas_mat("co swatch atlas", cv, normal=0)


def swatch_fan(M):
    name = "COLOR.swatch_fan"
    r = m.empty(name)
    N = 24
    c.prism("stand base", c.rounded_rect(.09, .05, .008), .022, [M["wood_dark"]], r, plane="XY", loc=(0, 0, .011),
            bev=.002, side_uv=.08)
    c.blk("brass cheek", (-.008, -.012, .022), (.008, -.0095, .052), M["brass"], r, bev=.001)
    c.blk("brass cheek", (-.008, .0095, .022), (.008, .012, .052), M["brass"], r, bev=.001)
    c.cyl("rivet", (0, 0, .045), .0045, .028, M["brass"], r, axis="Y", verts=16)
    for s in (-1, 1):
        c.cyl("rivet head", (0, s * .0135, .045), .0065, .002, M["brass"], r, axis="Y", verts=16)
    atlas = M["swatch"]
    L, Wd = .20, .04
    outline = [(-Wd / 2, 0)] + [(-Wd / 2 * math.cos(a), -Wd / 2 * math.sin(a)) for a in np.linspace(0, math.pi, 9)[1:-1]]
    outline = [(Wd / 2 * math.cos(math.pi + a), Wd / 2 * math.sin(math.pi + a)) for a in np.linspace(0, math.pi, 9)]
    outline = outline + [(Wd / 2, L - .012), (Wd / 2 - .002, L - .012 + .0015), (-Wd / 2 + .002, L - .012 + .0015),
                         (-Wd / 2, L - .012)]
    outline = [(a, b) for a, b in outline]
    clip = name + ":fan"
    for i in range(N):
        y = (i - (N - 1) / 2) * .0008
        e = m.empty(f"{name}.strip{i:02d}", (0, y, .045), r)
        rect = (i / N, 0, (i + 1) / N, 1)
        c.prism("swatch strip", [(a, b + .0) for a, b in outline], .0005, [atlas, atlas, M["paper"]], e, plane="XZ",
                rect=rect, loc=(0, 0, 0), bev=0)
        closed = math.radians(-7 + 14 * i / (N - 1))
        opened = math.radians(-78 + 156 * i / (N - 1))
        e.rotation_euler = (0, closed, 0)
        m.anim(e, "rotation_euler", [(1, (0, closed, 0)), (24, (0, opened, 0))], clip)
    return r, {"label": "색 견본 부채", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "toggle", "label": "부채 펼치기"}]}


def jar_labels():
    rng = RNG(140)
    cv = c.Canvas(512, 128, bg=(.90, .86, .74), rough=.85)
    for k in range(8):
        x0 = k * 64
        cv.paint(cv.rect(x0 + 3, 6, x0 + 61, 122, 3) - cv.rect(x0 + 5, 8, x0 + 59, 120, 2), (.35, .25, .18))
        cv.paint(cv.text(f"No {11 + k * 7}", x0 + 32, 34, 11, bold=.02), (.15, .12, .1))
        cv.paint(cv.rect(x0 + 10, 56, x0 + 54, 58), (.4, .32, .24))
        cv.paint(cv.rect(x0 + 10, 70, x0 + 54, 104), list(PIG.values())[k], opacity=.85)
    cv.grime(rng, .45, 3)
    return c.canvas_mat("co jar labels", cv, normal=0)


def jar(name, parent, loc, M, pig, fill, lid_parent=None, label=None):
    x, y, z = loc
    R = .026
    c.lathe(f"{name} glass", [(0, 0), (R - .003, 0), (R, .003), (R, .056), (R - .002, .062), (.02, .066), (.02, .074),
                              (.0185, .0745), (.0185, .066), (R - .0035, .061), (R - .0015, .056), (R - .0015, .004),
                              (R - .004, .0015), (0, .0015)], M["glass"], parent, segs=32, loc=(x, y, z), uvsize=.06)
    c.lathe(f"{name} powder", [(0, .0018), (R - .0018, .0018), (R - .0018, fill), (R * .7, fill + .004),
                               (R * .35, fill + .0065), (0, fill + .007)], pigment(M, pig), parent, segs=28,
            loc=(x, y, z), uvsize=.04)
    lp = lid_parent or parent
    lz = (0, 0, 0) if lid_parent else (x, y, z + .066)
    c.lathe(f"{name} cork", [(0, -.002), (.0175, -.002), (.0185, .006), (.0205, .0065), (.021, .013), (.019, .014),
                             (0, .014)], M["cork"], lp, segs=24, loc=lz, uvsize=.05)
    if label is not None:
        a0, a1 = -math.pi / 2 - .75, -math.pi / 2 + .75
        Rl = R + .0006
        c.grid_surface(f"{name} label", 6, 1, lambda u, v: (x + Rl * math.cos(a0 + (a1 - a0) * u),
                                                             y + Rl * math.sin(a0 + (a1 - a0) * u), z + .012 + .03 * v),
                       M["jlabels"], parent, uvfn=lambda u, v: ((label + .06 + .88 * u) / 8, .06 + .88 * v))


def pigment_jar_set(M):
    name = "COLOR.pigment_jar_set"
    r = m.empty(name)
    wd = M["wood"]
    W, D = .30, .16
    c.blk("tray floor", (-W / 2, -D / 2, 0), (W / 2, D / 2, .012), wd, r, bev=.002)
    c.blk("tray front lip", (-W / 2, -D / 2, .012), (W / 2, -D / 2 + .008, .03), wd, r, bev=.002)
    c.blk("tray back", (-W / 2, D / 2 - .008, .012), (W / 2, D / 2, .085), wd, r, bev=.002)
    for sx in (-1, 1):
        c.blk("tray side", (sx * W / 2 - .008 * (sx > 0), -D / 2, .012), (sx * W / 2 + .008 * (sx < 0), D / 2, .07),
              wd, r, bev=.002)
    c.blk("back step", (-W / 2 + .008, .004, .012), (W / 2 - .008, D / 2 - .008, .045), wd, r, bev=.002)
    c.blk("step rail", (-W / 2 + .008, .002, .045), (W / 2 - .008, .008, .052), M["wood_dark"], r, bev=.0015)
    c.blk("name plate", (-.03, -D / 2 - .0012, .016), (.03, -D / 2, .026), M["brass"], r, bev=.0006)
    front = ["ultramarine", "cad_red", "cad_yellow", "viridian"]
    back = ["sienna", "cobalt_violet", "orange", "white"]
    xs = [-.105, -.035, .035, .105]
    lids = []
    clip = name + ":lids"
    for i, (px, pg) in enumerate(zip(xs, front)):
        lid = None
        if i in (1, 2):
            lid = m.empty(f"{name}.lid_{pg}", (px, -.038, .012 + .066), r)
            lids.append(lid)
        jar(f"jar {pg}", r, (px, -.038, .012), M, pg, .03 + .012 * ((i * 7) % 3), lid, label=i)
    for i, (px, pg) in enumerate(zip(xs, back)):
        jar(f"jar {pg}", r, (px + .01, .042, .045), M, pg, .035 + .01 * (i % 2), None, label=4 + i)
    for k, lid in enumerate(lids):
        f0 = 1 + k * 10
        z0 = lid.location.z
        m.anim(lid, "location", [(1, tuple(lid.location)), (f0, tuple(lid.location)),
                                 (f0 + 9, (lid.location.x, lid.location.y, z0 + .045)),
                                 (f0 + 20, (lid.location.x, lid.location.y, z0 + .045)),
                                 (f0 + 30, tuple(lid.location))], clip)
    # spilled powder and a brass scoop
    c.lathe("powder spill", [(0, .0122), (.022, .0121), (.012, .0135), (0, .0145)], pigment(M, "ultramarine"), r,
            segs=20, loc=(-.07, -.068, 0), squash=(1.4, .45))
    sc = c.lathe("scoop bowl", [(0, 0), (.006, .0005), (.008, .003), (.0082, .0035)], M["brass"], r, segs=16,
                 loc=(.07, -.066, .0125), squash=(1.5, 1))
    c.rod("scoop handle", (.082, -.066, .015), (.135, -.06, .019), .0015, M["brass"], r, verts=6)
    return r, {"label": "안료병 세트", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "뚜껑 들기"}]}


def spectrum_card():
    rng = RNG(150)
    cv = c.Canvas(256, 128, bg=(.93, .92, .88), rough=.8)
    x = (cv.X - 20) / 216
    band = (np.abs(cv.Y - 58) < 22).astype(float) * ((x > 0) & (x < 1))
    hue = np.clip(x, 0, 1) * .78
    rgb = np.stack([colorsys.hls_to_rgb(h, .5, 1) for h in np.linspace(0, .78, 256)])
    idx = np.clip((x * 255).astype(int), 0, 255)
    col = rgb[idx]
    soft = c.smooth(22 - np.abs(cv.Y - 58), 0, 6) * ((x > 0) & (x < 1))
    cv.rgb = cv.rgb * (1 - soft[..., None]) + col * soft[..., None]
    for k in range(9):
        xx = 20 + k * 27
        cv.paint(cv.rect(xx - .6, 86, xx + .6, 94), (.2, .2, .2))
        cv.paint(cv.text(str(400 + k * 40), xx, 104, 7), (.2, .2, .2))
    cv.grime(rng, .3, 3)
    return c.canvas_mat("co spectrum card", cv, normal=0)


def prism_box(M):
    name = "COLOR.prism_box"
    r = m.empty(name)
    W, D, Hb, Hl = .22, .13, .05, .022
    wd, t = M["wood_dark"], .008
    c.blk("case floor", (-W / 2, -D / 2, 0), (W / 2, D / 2, .008), wd, r, bev=.0015)
    for lo, hi in (((-W / 2, -D / 2, .008), (W / 2, -D / 2 + t, Hb)), ((-W / 2, D / 2 - t, .008), (W / 2, D / 2, Hb)),
                   ((-W / 2, -D / 2 + t, .008), (-W / 2 + t, D / 2 - t, Hb)), ((W / 2 - t, -D / 2 + t, .008), (W / 2, D / 2 - t, Hb))):
        c.blk("case wall", lo, hi, wd, r, bev=.0015)
    c.blk("velvet lining", (-W / 2 + t, -D / 2 + t, .008), (W / 2 - t, D / 2 - t, .014), M["velvet"], r, bev=.002, uv=.08)
    c.blk("velvet divider", (.045, -D / 2 + t, .014), (.051, D / 2 - t, .034), M["velvet"], r, bev=.0015, uv=.08)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.blk("corner guard", (sx * W / 2 - .012 * (sx > 0) - .0008 * (sx < 0), sy * D / 2 - .012 * (sy > 0) - .0008 * (sy < 0), -.0005),
                  (sx * W / 2 + .0008 * (sx > 0) + .012 * (sx < 0), sy * D / 2 + .0008 * (sy > 0) + .012 * (sy < 0), .012),
                  M["brass"], r, bev=.0006)
    # brass stand + prism
    sx0 = -.02
    c.cyl("stand foot", (sx0, 0, .016), .022, .004, M["brass"], r, verts=32, bev=.001)
    c.cyl("stand column", (sx0, 0, .022), .004, .01, M["brass"], r, verts=12)
    c.blk("yoke bar", (sx0 - .058, -.003, .026), (sx0 + .058, .003, .029), M["brass"], r, bev=.0008)
    for s in (-1, 1):
        c.blk("yoke arm", (sx0 + s * .056 - .0025, -.003, .026), (sx0 + s * .056 + .0025, .003, .04), M["brass"], r, bev=.0008)
        c.cyl("pivot screw", (sx0 + s * .0585, 0, .037), .003, .004, M["brass"], r, axis="X", verts=12)
    side = .036
    tri = [(0, side / math.sqrt(3)), (-side / 2, -side / (2 * math.sqrt(3))), (side / 2, -side / (2 * math.sqrt(3)))]
    tri = [(math.cos(.25) * a - math.sin(.25) * b, math.sin(.25) * a + math.cos(.25) * b) for a, b in tri]
    verts, faces = [], []
    for xx in (-.052, .052):
        verts += [(sx0 + xx, a, .039 + b) for a, b in tri]
    faces = [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]
    c.mesh("glass prism", verts, faces, M["prism_glass"], r, uv=.05, bev=.0012)
    c.quad("spectrum card", [(.058, -.045, .0142), (.1, -.045, .0142), (.1, .03, .0142), (.058, .03, .0142)], M["spectrum"],
           r, rect=(0, 0, 1, 1))
    c.lathe("loose lens", [(0, .0145), (.016, .0145), (.017, .0155), (.016, .0165), (.008, .0185), (0, .019)],
            M["prism_glass"], r, segs=28, loc=(.078, .042, 0))
    # lid: wooden frame with glass pane, hinged at the back
    lid = m.empty(name + ".lid", (0, D / 2, Hb), r)
    for lo, hi in (((-W / 2, -D, 0), (W / 2, -D + .014, Hl)), ((-W / 2, -.014, 0), (W / 2, 0, Hl)),
                   ((-W / 2, -D + .014, 0), (-W / 2 + .014, -.014, Hl)), ((W / 2 - .014, -D + .014, 0), (W / 2, -.014, Hl))):
        c.blk("lid frame", lo, hi, wd, lid, bev=.0015)
    c.blk("lid glass", (-W / 2 + .012, -D + .012, Hl - .006), (W / 2 - .012, -.012, Hl - .004), M["lid_glass"], lid, bev=0)
    c.blk("lid velvet seal", (-W / 2 + .014, -D + .014, 0), (W / 2 - .014, -D + .016, .002), M["velvet"], lid, bev=0)
    for sx in (-.07, .07):
        c.cyl("hinge barrel", (sx, .0015, 0), .0028, .028, M["brass"], lid, axis="X", verts=12)
        c.blk("hinge leaf", (sx - .014, -.012, Hl - .0004), (sx + .014, .0, Hl + .0004), M["brass"], lid, bev=0)
    c.blk("hook latch", (-.006, -D - .0012, .004), (.006, -D, .018), M["brass"], lid, bev=.0005)
    c.blk("latch staple", (-.004, -D / 2 - .0014, Hb - .014), (.004, -D / 2, Hb - .004), M["brass"], r, bev=.0005)
    clip = name + ":lid"
    m.anim(lid, "rotation_euler", [(1, (0, 0, 0)), (22, (math.radians(-105), 0, 0))], clip)
    return r, {"label": "프리즘 상자", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "toggle", "label": "뚜껑 열기"}]}


# ---------------------------------------------------------------- items

def colour_cube_small(M):
    name = "COLOR.colour_cube_small"
    r = m.empty(name)
    rng = RNG(160)
    # palette texture: 8x8 blocks of 16 px, one block per cubelet colour (faded, slightly uneven)
    n4 = 4
    pal = np.zeros((128, 128, 3))
    cols = {}
    k = 0
    for i in range(n4):
        for j in range(n4):
            for l in range(n4):
                if 0 < i < 3 and 0 < j < 3 and 0 < l < 3:
                    continue
                rgb = np.array([i, j, l]) / 3.0
                rgb = rgb * .82 + .1
                rgb = rgb * .78 + np.array((.80, .76, .66)) * .22
                rgb = rgb * (.9 + .12 * rng.random())
                bx, by = k % 8, k // 8
                pal[by * 16:(by + 1) * 16, bx * 16:(bx + 1) * 16] = rgb
                cols[(i, j, l)] = ((bx + .5) / 8, 1 - (by + .5) / 8)
                k += 1
    mt = c.arr_mat("co colour solid palette", pal, .45, None)
    # base + brass cradle
    c.lathe("wooden base", [(0, 0), (.046, 0), (.047, .004), (.044, .008), (.04, .01), (.032, .014), (0, .014)],
            M["wood_dark"], r, segs=40, uvsize=.06)
    c.cyl("pin", (0, 0, .022), .0025, .016, M["brass"], r, verts=10)
    s = .022
    up = Vector((1, 1, 1)).normalized()
    q = up.rotation_difference(Vector((0, 0, 1)))
    Rm = q.to_matrix()
    eul = q.to_euler()
    base_z = .03
    for (i, j, l), uvc in cols.items():
        p = Vector(((i + .5) * s, (j + .5) * s, (l + .5) * s))
        w = Rm @ p
        o = m.box("cubelet", (w.x, w.y, w.z + base_z), (s * .985, s * .985, s * .985), mt, r, bev=.0018, rot=eul, uv=None)
        lay = o.data.uv_layers.new(name="UVMap") if not o.data.uv_layers else o.data.uv_layers[0]
        for d in lay.data:
            d.uv = uvc
    for k3 in range(3):
        a = TAU * k3 / 3 + math.pi / 6
        tip = Rm @ Vector((s * .9 if k3 == 0 else s * .2, s * .9 if k3 == 1 else s * .2, s * .9 if k3 == 2 else s * .2))
        tip = Vector((tip.x * .0, tip.y * .0, 0)) + Vector((.018 * math.cos(a), .018 * math.sin(a), base_z + .012))
        c.rod("cradle prong", (0, 0, .029), tuple(tip), .0016, M["brass"], r, verts=6)
    return r, {"label": "색 입체 모형", "role": "item", "display": ["shelf", "counter", "table"]}


def wallet_cover():
    rng = RNG(170)
    cv = c.Canvas(256, 192, bg=(.16, .16, .18), rough=.7)
    cols = [(.9, .2, .5), (.98, .62, .1), (.2, .45, .85), (.15, .7, .35), (.85, .12, .1), (.6, .45, .85)]
    for k, col in enumerate(cols):
        cv.paint(cv.rect(18 + k * 37, 120, 50 + k * 37, 168, 3), col)
    cv.paint(cv.circle((128, 60), 34), (.92, .9, .84))
    cv.paint(cv.circle((128, 60), 26), (.16, .16, .18))
    cv.paint(cv.circle((116, 54), 12), (.9, .2, .5), opacity=.8)
    cv.paint(cv.circle((138, 54), 12), (.2, .45, .85), opacity=.8)
    cv.paint(cv.circle((127, 72), 12), (.98, .72, .1), opacity=.8)
    cv.paint(cv.text("FILTERS 6", 128, 104, 10, bold=.02), (.92, .9, .84))
    c.enamel_wear(cv, rng, .5, c.edge_mask(192, 256, 8), iron=False, under=(.6, .55, .45), base_rough=.6)
    return c.canvas_mat("co wallet cover", cv, normal=.2)


def filter_wallet(M):
    name = "COLOR.filter_wallet"
    r = m.empty(name)
    W, D = .105, .08
    c.prism("back cover", c.rounded_rect(W, D, .004), .0016, [M["cardboard"]], r, plane="XY", loc=(0, 0, .0008), bev=0)
    gels = ["rose", "orange", "cerulean", "sap", "cad_red", "cobalt_violet"]
    for k, g in enumerate(gels):
        ang = math.radians(-14 + k * 6.5)
        piv = Vector((-.04, -.03, 0))
        pts = []
        for a, b in c.rounded_rect(.1, .075, .003):
            v = Vector((a, b, 0)) - piv
            v.rotate(__import__("mathutils").Euler((0, 0, ang)))
            pts.append(((v + piv).x + .002 * k, (v + piv).y))
        c.prism("gel sheet", pts, .0005, [pigment(M, g, "gel")], r, plane="XY", loc=(0, 0, .0022 + k * .0007), bev=0)
        tab = pts[3]
        c.quad("gel tab", [(tab[0] - .004, tab[1] - .012, .0024 + k * .0007), (tab[0] + .006, tab[1] - .012, .0024 + k * .0007),
                           (tab[0] + .006, tab[1] - .002, .0024 + k * .0007), (tab[0] - .004, tab[1] - .002, .0024 + k * .0007)],
               M["paper"], r)
    cov = m.empty  # noqa
    o = c.prism("front cover", c.rounded_rect(W, D, .004), .0016, [M["wcover"], M["cardboard"], M["cardboard"]], r,
                plane="XY", loc=(0, 0, 0), bev=0)
    o.location = (-W - .0035, 0, .0008)
    c.blk("spine", (-W / 2 - .0035, -D / 2, 0), (-W / 2 + .0005, D / 2, .0045), M["cardboard"], r, bev=.0008)
    return r, {"label": "젤 필터 지갑", "role": "item", "display": ["shelf", "counter", "table"]}


def tube_atlas():
    rng = RNG(180)
    keys = ["cad_red", "cad_yellow", "ultramarine", "viridian", "orange", "crimson", "white", "sienna"]
    W, H = 512, 256
    cv = c.Canvas(W, H, bg=(.72, .72, .70), rough=.35, metal=1.0)
    cw = W / 8
    for k, key in enumerate(keys):
        x0 = k * cw
        cv.paint(cv.rect(x0, 70, x0 + cw, 200), (.93, .91, .85), rough=.6, metal=0.0)
        cv.paint(cv.rect(x0, 80, x0 + cw, 150), PIG[key], rough=.5, metal=0.0)
        cv.paint(cv.rect(x0, 156, x0 + cw, 160), (.1, .1, .1), metal=0.0)
        cv.paint(cv.text(str(100 + k * 13), x0 + cw / 2, 178, 10, bold=.02), (.15, .15, .15), metal=0.0)
        smear = c.smooth(c.noise(H, W, 12, rng, 3), .62, .7) * (cv.Y < 40) * (cv.X > x0) * (cv.X < x0 + cw)
        cv.paint(smear, PIG[key], rough=.4, metal=0.0)
    cv.rgb = cv.rgb * (1 - .2 * c.noise(H, W, 30, rng, 3)[..., None])
    cv.hgt = -c.noise(H, W, 40, rng, 3) * .5
    return c.canvas_mat("co tube atlas", cv, normal=.4)


def paint_tube(name, parent, loc, rotz, L, R, col, M, cap_key):
    """Crimped metal paint tube along +X from the crimp (x=0) to the cap; explicit UVs into the atlas column."""
    nu, nv = 16, 14
    verts, uvs, faces = [], [], []
    for j in range(nv + 1):
        t = j / nv
        x = t * L
        flat = (1 - t) ** 3
        a_r = R * (1 + .35 * flat)
        b_r = R * max(.08, 1 - .95 * flat) * (1 - .12 * math.sin(t * 9 + col))
        if t > .9:
            k = (t - .9) / .1
            a_r = b_r = R * (1 - .55 * k)
        for i in range(nu + 1):
            a = TAU * i / nu
            verts.append((x, a_r * math.cos(a), R + b_r * math.sin(a)))
            uvs.append(((col + i / nu) / 8, t))
    W = nu + 1
    for j in range(nv):
        for i in range(nu):
            faces.append((j * W + i, (j + 1) * W + i, (j + 1) * W + i + 1, j * W + i + 1))
    o = c.mesh(name, verts, faces, M["tubes"], None, uvs=uvs, smooth=True)
    cap = c.cyl("tube cap", (L + .006, 0, R), R * .62, .014, pigment(M, cap_key, "flat") if cap_key else M["blackp"],
                None, axis="X", verts=12)
    for ob in (o, cap):
        ob.parent = parent
        ob.matrix_basis = __import__("mathutils").Matrix.Translation(loc) @ __import__("mathutils").Matrix.Rotation(rotz, 4, "Z") @ ob.matrix_basis


def tin_lid_print():
    rng = RNG(185)
    cv = c.Canvas(256, 160, bg=(.86, .82, .70), rough=.3)
    for k, key in enumerate(["cad_red", "cad_yellow", "ultramarine", "viridian", "orange", "crimson"]):
        cv.paint(cv.circle((40 + k * 35, 62), 15), PIG[key])
    cv.paint(cv.rect(14, 96, 242, 99), (.2, .15, .12))
    cv.paint(cv.text("COLOURS 12", 128, 120, 14, bold=.03, condense=.85), (.2, .15, .12))
    cv.paint(1 - cv.rect(6, 6, 250, 154, 6), (.55, .1, .07))
    c.enamel_wear(cv, rng, .7, c.edge_mask(160, 256, 14))
    return c.canvas_mat("co tin lid print", cv, normal=.3)


def chart_tex():
    rng = RNG(186)
    cv = c.Canvas(256, 160, bg=(.93, .91, .84), rough=.8)
    keys = list(PIG.keys())
    for k in range(16):
        x0, y0 = 14 + (k % 8) * 29, 22 + (k // 8) * 62
        cv.paint(cv.rect(x0, y0, x0 + 24, y0 + 36, 2), PIG[keys[k]])
        cv.paint(cv.text(str(100 + k * 13), x0 + 12, y0 + 46, 6), (.25, .22, .2))
    cv.paint(cv.rect(10, 8, 246, 10), (.3, .25, .2))
    cv.grime(rng, .3, 3)
    return c.canvas_mat("co colour chart", cv, normal=0)


def paint_tube_tin(M):
    name = "COLOR.paint_tube_tin"
    r = m.empty(name)
    W, D, H = .17, .11, .022
    tin = M["tin"]
    c.blk("tin floor", (-W / 2, -D / 2, 0), (W / 2, D / 2, .002), tin, r, bev=.0008)
    for lo, hi in (((-W / 2, -D / 2, 0), (W / 2, -D / 2 + .0012, H)), ((-W / 2, D / 2 - .0012, 0), (W / 2, D / 2, H)),
                   ((-W / 2, -D / 2, 0), (-W / 2 + .0012, D / 2, H)), ((W / 2 - .0012, -D / 2, 0), (W / 2, D / 2, H))):
        c.blk("tin wall", lo, hi, tin, r, bev=.0005)
    c.blk("paper liner", (-W / 2 + .002, -D / 2 + .002, .002), (W / 2 - .002, D / 2 - .002, .0026), M["paper"], r, bev=0)
    for lo, hi in (((-W / 2 + .0012, -D / 2 + .0012, .002), (W / 2 - .0012, -D / 2 + .0016, H - .001)),
                   ((-W / 2 + .0012, D / 2 - .0016, .002), (W / 2 - .0012, D / 2 - .0012, H - .001))):
        c.blk("inner wall", lo, hi, M["tin_inner"], r, bev=0)
    keys = ["white", "black", "white", "black", "white", "white", "black", "white"]
    for k in range(8):
        y = -D / 2 + .01 + k * .0122
        paint_tube(f"tube {k}", r, Vector((-.068 + .004 * ((k * 5) % 3), y, .0026)), math.radians((k * 7) % 5 - 2), .118,
                   .0056, k, M, keys[k])
    lid = m.empty(name + ".lid", (0, D / 2, H), r)
    lid.rotation_euler = (math.radians(-100), 0, 0)
    c.blk("lid", (-W / 2 - .001, -D - .001, 0), (W / 2 + .001, .001, .006), tin, lid, bev=.0008)
    c.quad("lid print", [(-W / 2 + .006, -D + .006, .0062), (W / 2 - .006, -D + .006, .0062), (W / 2 - .006, -.006, .0062),
                         (-W / 2 + .006, -.006, .0062)], M["lidprint"], lid)
    c.quad("colour chart", [(W / 2 - .008, -D + .008, -.0003), (-W / 2 + .008, -D + .008, -.0003), (-W / 2 + .008, -.008, -.0003),
                            (W / 2 - .008, -.008, -.0003)], M["chart"], lid)
    return r, {"label": "물감 튜브 깡통", "role": "item", "display": ["shelf", "counter", "table"]}


def wheel_textures():
    rng = RNG(190)
    S = 512
    cv = c.Canvas(S, S, bg=(.92, .9, .84), rough=.75)
    cx = cy = S / 2
    ang = (np.arctan2(cv.Y - cy, cv.X - cx) / TAU) % 1
    rad = np.hypot(cv.X - cx, cv.Y - cy) / (S / 2)
    seg = np.floor(ang * 24) / 24
    hue = np.vectorize(lambda h: 0)(seg) if False else seg
    rgb = np.zeros((S, S, 3))
    for k in range(24):
        msk = (np.abs(seg - k / 24) < 1e-6)
        rgb[msk] = hsl(k / 24, .9, .5)
    ring = ((rad > .80) & (rad < .96)).astype(float)
    cv.rgb = cv.rgb * (1 - ring[..., None]) + rgb * ring[..., None]
    for k in range(24):
        a = TAU * k / 24
        cv.paint(cv.capsule((cx + .8 * S / 2 * math.cos(a), cy + .8 * S / 2 * math.sin(a)),
                            (cx + .96 * S / 2 * math.cos(a), cy + .96 * S / 2 * math.sin(a)), .8), (.92, .9, .84))
    cv.paint(cv.ring((cx, cy), .97 * S / 2, 2), (.2, .2, .2))
    disc = c.Canvas(S, S, bg=(.92, .9, .84), rough=.75)
    for k in range(12):
        a0 = TAU * k / 12
        for j, (rr, l) in enumerate(((.7, .72), (.52, .5), (.34, .3))):
            pts = [(cx, cy)] + [(cx + rr * S / 2 * math.cos(a0 + TAU / 12 * t), cy + rr * S / 2 * math.sin(a0 + TAU / 12 * t))
                                for t in np.linspace(.04, .96, 8)]
            disc.paint(disc.poly(pts), hsl(k / 12, .85, l))
    disc.paint(disc.circle((cx, cy), .16 * S / 2), (.92, .9, .84))
    tri = [(cx + .62 * S / 2 * math.cos(a), cy + .62 * S / 2 * math.sin(a)) for a in (-math.pi / 2, math.pi / 6, 5 * math.pi / 6)]
    disc.paint(disc.polyline(tri + [tri[0]], 2.5), (.1, .1, .1))
    for cvx in (cv, disc):
        cvx.grime(rng, .3, 3)
    return c.canvas_mat("co wheel card", cv, normal=0), c.canvas_mat("co wheel disc", disc, normal=0)


def colour_wheel_card(M):
    name = "COLOR.colour_wheel_card"
    r = m.empty(name)
    tilt = math.radians(12)
    S = .2
    card = c.prism("wheel card", c.rounded_rect(S, S, .008), .0016, [M["wheel"], M["cardboard"], M["paper"]], r,
                   plane="XZ", loc=(0, 0, 0), bev=0)
    zc = .018 + S / 2 * math.cos(tilt)
    yc = S / 2 * math.sin(tilt)
    card.location = (0, yc, zc)
    card.rotation_euler = (-tilt, 0, 0)
    disc = m.empty(name + ".disc", (0, yc - .0016 * math.cos(tilt), zc - .0016 * math.sin(tilt) * -1), r)
    disc.rotation_mode = "YXZ"
    disc.rotation_euler = (-tilt, 0, 0)
    c.prism("volvelle disc", c.circle_pts(.0765, 64), .0012, [M["wdisc"], M["cardboard"], M["paper"]], disc,
            plane="XZ", loc=(0, 0, 0), bev=0)
    c.cyl("rivet", (0, -.001, 0), .005, .006, M["brass"], disc, axis="Y", verts=14)
    # wire easel
    br = M["brass"]
    c.rod("easel leg", (-.07, -.012, 0), (-.06, .0, .03), .0018, br, r, verts=6)
    c.rod("easel leg", (.07, -.012, 0), (.06, .0, .03), .0018, br, r, verts=6)
    c.rod("easel ledge", (-.075, -.014, .018), (.075, -.014, .018), .002, br, r, verts=6)
    c.rod("easel back", (0, .0, .17), (0, .085, 0), .0018, br, r, verts=6)
    c.rod("easel ledge lip", (-.075, -.014, .018), (-.075, -.016, .026), .0018, br, r, verts=6)
    c.rod("easel ledge lip", (.075, -.014, .018), (.075, -.016, .026), .0018, br, r, verts=6)
    clip = name + ":turn"
    m.anim(disc, "rotation_euler", [(1, (-tilt, 0, 0)), (46, (-tilt, -TAU, 0))], clip)
    return r, {"label": "색상환 카드", "role": "item", "display": ["shelf", "counter", "table", "wall"],
               "clips": [{"name": clip, "trigger": "click", "label": "원판 돌리기"}]}


def dye_bottles(M):
    name = "COLOR.dye_bottles"
    r = m.empty(name)
    cb = M["cardboard"]
    W, D = .15, .05
    c.blk("carrier floor", (-W / 2, -D / 2, 0), (W / 2, D / 2, .003), cb, r, bev=.0006)
    for lo, hi in (((-W / 2, -D / 2, 0), (W / 2, -D / 2 + .0018, .028)), ((-W / 2, D / 2 - .0018, 0), (W / 2, D / 2, .028)),
                   ((-W / 2, -D / 2, 0), (-W / 2 + .0018, D / 2, .028)), ((W / 2 - .0018, -D / 2, 0), (W / 2, D / 2, .028))):
        c.blk("carrier wall", lo, hi, cb, r, bev=.0004)
    for x in (-.0375, 0, .0375):
        c.blk("carrier divider", (x - .0009, -D / 2, 0), (x + .0009, D / 2, .024), cb, r, bev=.0003)
    c.quad("carrier label", [(-.05, -D / 2 - .0003, .006), (.05, -D / 2 - .0003, .006), (.05, -D / 2 - .0003, .022),
                             (-.05, -D / 2 - .0003, .022)], M["dlabel"], r, rect=(0, .5, 1, 1))
    spec = [("rose", M["glass_amber"], .062), ("turquoise", M["glass"], .074), ("lemon", M["glass"], .074),
            ("viridian", M["glass_amber"], .062)]
    for k, (key, gl, h) in enumerate(spec):
        x = -.056 + k * .0375
        R = .0145
        c.lathe("bottle glass", [(0, .003), (R - .002, .003), (R, .005), (R, h * .7), (R * .55, h * .8), (.006, h * .84),
                                 (.006, h * .9)], gl, r, segs=24, loc=(x, 0, 0), uvsize=.05)
        lvl = h * (.45 + .12 * ((k * 3) % 2))
        c.lathe("dye", [(0, .004), (R - .0012, .004), (R - .0012, lvl), (0, lvl)], pigment(M, key, "liquid"), r, segs=20,
                loc=(x, 0, 0), uvsize=.05)
        c.lathe("dropper cap", [(.0065, h * .86), (.0085, h * .86), (.0085, h * .95), (.007, h * .96)], M["blackp"], r,
                segs=16, loc=(x, 0, 0))
        c.lathe("dropper bulb", [(.0, h * .96), (.007, h * .96), (.0072, h * 1.02), (.0062, h * 1.1), (.004, h * 1.16),
                                 (0, h * 1.18)], M["rubber"], r, segs=16, loc=(x, 0, 0))
        a0, a1 = -math.pi / 2 - .7, -math.pi / 2 + .7
        Rl = R + .0005
        c.grid_surface("bottle label", 5, 1, lambda u, v, x=x: (x + Rl * math.cos(a0 + (a1 - a0) * u), Rl * math.sin(a0 + (a1 - a0) * u),
                                                              .03 + .016 * v), M["dlabel"], r,
                       uvfn=lambda u, v, k=k: ((k + u) / 4, .5 * v))
    return r, {"label": "염료 병", "role": "item", "display": ["shelf", "counter", "table"]}


def dye_label():
    rng = RNG(200)
    cv = c.Canvas(256, 128, bg=(.93, .9, .8), rough=.8)
    cv.paint(cv.rect(0, 0, 256, 12), (.2, .3, .55))
    for k, key in enumerate(["rose", "turquoise", "lemon", "viridian"]):
        cv.paint(cv.rect(20 + k * 56, 22, 60 + k * 56, 40, 3), PIG[key])
        x0 = k * 64
        cv.paint(cv.rect(x0 + 4, 70, x0 + 60, 92), PIG[key])
        cv.paint(cv.text(f"{3 + k * 4}", x0 + 32, 108, 12, bold=.03), (.15, .15, .2))
        cv.paint(cv.rect(x0, 64, x0 + 1.5, 128), (.6, .55, .45))
    cv.paint(cv.text("DYES 4", 128, 52, 8, bold=.02), (.15, .15, .2))
    cv.grime(rng, .4, 3)
    return c.canvas_mat("co dye label", cv, normal=0)


def watercolour_box(M):
    name = "COLOR.watercolour_box"
    r = m.empty(name)
    W, D, H = .17, .085, .016
    be = M["black_enamel"]
    fl = .007
    c.blk("box floor", (-W / 2, -D / 2, 0), (W / 2, D / 2, fl), be, r, bev=.0012)
    for lo, hi in (((-W / 2, -D / 2, 0), (W / 2, -D / 2 + .002, H)), ((-W / 2, D / 2 - .002, 0), (W / 2, D / 2, H)),
                   ((-W / 2, -D / 2, 0), (-W / 2 + .002, D / 2, H)), ((W / 2 - .002, -D / 2, 0), (W / 2, D / 2, H))):
        c.blk("box wall", lo, hi, be, r, bev=.0008)
    c.blk("tray inner", (-W / 2 + .002, -D / 2 + .002, fl - .0008), (W / 2 - .002, D / 2 - .002, fl + .0004), M["white_enamel"],
          r, bev=0)
    keys = ["lemon", "cad_yellow", "orange", "cad_red", "crimson", "rose", "cobalt_violet", "ultramarine", "cerulean",
            "viridian", "sap", "umber"]
    z0 = fl + .0004
    for k, key in enumerate(keys):
        col, row = k % 6, k // 6
        x = -.06 + col * .021
        y = .006 + (.5 - row) * .028 - .012
        for lo, hi in (((x - .0088, y - .0112, z0), (x + .0088, y - .0102, z0 + .005)),
                       ((x - .0088, y + .0102, z0), (x + .0088, y + .0112, z0 + .005)),
                       ((x - .0088, y - .0112, z0), (x - .0078, y + .0112, z0 + .005)),
                       ((x + .0078, y - .0112, z0), (x + .0088, y + .0112, z0 + .005))):
            c.blk("half pan", lo, hi, M["white_plastic"], r, bev=0)
        dip = .0012 * ((k * 5) % 3)
        c.blk("colour cake", (x - .0078, y - .0102, z0), (x + .0078, y + .0102, z0 + .0046 - dip), pigment(M, key, "cake"), r,
              bev=.0008)
    c.blk("brush well", (-.075, -D / 2 + .004, z0), (.075, -D / 2 + .014, z0 + .0008), M["white_enamel"], r, bev=0)
    c.rod("brush handle", (-.06, -D / 2 + .009, fl + .004), (.05, -D / 2 + .009, fl + .004), .0022,
          pigment(M, "black", "lacquer"), r)
    c.rod("brush ferrule", (.05, -D / 2 + .009, fl + .004), (.06, -D / 2 + .009, fl + .004), .0024, M["chrome"], r, verts=10)
    c.lathe("brush tip", [(0, 0), (.0024, 0), (.002, .007), (0, .011)], pigment(M, "umber", "flat"), r, segs=8,
            loc=(.06, -D / 2 + .009, fl + .004), axis="X")
    lid = m.empty(name + ".lid", (0, D / 2, H), r)
    c.blk("lid shell", (-W / 2, -D, 0), (W / 2, 0, .005), be, lid, bev=.0012)
    c.quad("palette face", [(W / 2 - .003, -D + .003, -.0003), (-W / 2 + .003, -D + .003, -.0003),
                            (-W / 2 + .003, -.003, -.0003), (W / 2 - .003, -.003, -.0003)], M["palette"], lid)
    clip = name + ":lid"
    m.anim(lid, "rotation_euler", [(1, (0, 0, 0)), (24, (math.radians(-172), 0, 0))], clip)
    return r, {"label": "수채화 물감 상자", "role": "item", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "toggle", "label": "뚜껑 열기"}]}


def palette_tex():
    rng = RNG(210)
    cv = c.Canvas(256, 128, bg=(.93, .92, .88), rough=.25)
    for k in range(3):
        x0 = 16 + k * 80
        cv.paint(cv.rect(x0, 18, x0 + 66, 110, 8), (.86, .85, .8), h=-.6)
    for k, key in enumerate(["ultramarine", "cad_red", "sap", "orange", "cobalt_violet"]):
        cx, cy = 30 + rng.random() * 200, 25 + rng.random() * 80
        blob = cv.poly([(cx + (8 + 10 * rng.random()) * math.cos(a), cy + (6 + 8 * rng.random()) * math.sin(a))
                        for a in np.linspace(0, TAU, 14, endpoint=False)])
        cv.paint(blob, PIG[key], opacity=.55, rough=.4)
    cv.grime(rng, .35, 4)
    c.enamel_wear(cv, rng, .3, c.edge_mask(128, 256, 8), iron=False, cells=16, under=(.25, .22, .2))
    return c.canvas_mat("co palette face", cv, normal=.5)


def chalk_box(M):
    name = "COLOR.chalk_box"
    r = m.empty(name)
    W, D, H = .14, .095, .026
    cb = M["cardboard"]
    c.blk("lid under", (-W / 2 - .002, -D / 2 - .002 + .006, 0), (W / 2 + .002, D / 2 + .002 + .006, .006), cb, r, bev=.0006)
    c.blk("box floor", (-W / 2, -D / 2, .006), (W / 2, D / 2, .0075), cb, r, bev=.0004)
    for lo, hi in (((-W / 2, -D / 2, .006), (W / 2, -D / 2 + .0015, .006 + H)), ((-W / 2, D / 2 - .0015, .006), (W / 2, D / 2, .006 + H)),
                   ((-W / 2, -D / 2, .006), (-W / 2 + .0015, D / 2, .006 + H)), ((W / 2 - .0015, -D / 2, .006), (W / 2, D / 2, .006 + H))):
        c.blk("box wall", lo, hi, cb, r, bev=.0004)
    c.blk("box divider", (-W / 2, -.0008, .006), (W / 2, .0008, .006 + H * .7), cb, r, bev=.0003)
    c.quad("end label", [(-.055, -D / 2 - .0003, .009), (.055, -D / 2 - .0003, .009), (.055, -D / 2 - .0003, .03),
                         (-.055, -D / 2 - .0003, .03)], M["clabel"], r)
    keys = ["cad_red", "orange", "cad_yellow", "lemon", "sap", "viridian", "turquoise", "cerulean", "ultramarine",
            "cobalt_violet", "rose", "umber"]
    k = 0
    for row, y in enumerate((-.024, .024)):
        for i in range(6):
            key = keys[k]
            k += 1
            x = -.052 + i * .0205 + .002 * ((k * 3) % 2)
            if (row, i) in ((0, 2), (1, 4)):
                continue
            L = .085 if (row + i) % 3 else .06
            z = .0075 + .0065 + .004 * ((i + row) % 2)
            if row == 0:
                c.cyl("round pastel", (x, y, z), .0062, L, pigment(M, key, "chalk"), r, axis="Y", verts=12, bev=.001)
                c.cyl("wrapper", (x, y + .008, z), .0064, L * .55, M["paper"], r, axis="Y", verts=12, bev=0)
            else:
                c.blk("square pastel", (x - .0058, y - L / 2, z - .0058), (x + .0058, y + L / 2, z + .0058),
                      pigment(M, key, "chalk"), r, bev=.0012)
    # broken pieces outside
    c.cyl("broken pastel", (.088, -.03, .0062), .0062, .028, pigment(M, "cad_yellow", "chalk"), r, axis="X", verts=12,
          bev=.0015, rot=(0, math.pi / 2, .5))
    c.blk("broken square", (.08, .02, .0), (.092, .045, .0116), pigment(M, "rose", "chalk"), r, bev=.0015)
    c.lathe("chalk dust", [(0, .0004), (.011, .0002), (0, .0009)], pigment(M, "cad_yellow", "chalk"), r, segs=16,
            loc=(.09, -.047, 0), squash=(1.5, .7))
    return r, {"label": "파스텔 상자", "role": "item", "display": ["shelf", "counter", "table"]}


def chalk_label():
    rng = RNG(220)
    cv = c.Canvas(256, 48, bg=(.9, .86, .74), rough=.85)
    for k in range(12):
        cv.paint(cv.rect(10 + k * 12, 8, 20 + k * 12, 40), hsl(k / 12, .75, .55))
    cv.paint(cv.text("PASTELS 12", 200, 24, 10, bold=.02, condense=.8), (.2, .15, .1))
    cv.grime(rng, .4, 3)
    return c.canvas_mat("co chalk label", cv, normal=0)


# ---------------------------------------------------------------- props

def rag_tex():
    rng = RNG(230)
    a, rough, h = m.PRESETS["fabric"](256, rng, (.86, .84, .78))
    cv = c.Canvas(256, 256)
    cv.rgb, cv.rough, cv.hgt = a, rough, h
    for key in ["ultramarine", "cad_red", "cad_yellow", "viridian", "ultramarine", "umber", "rose"]:
        cx, cy = rng.random() * 256, rng.random() * 256
        rr = 10 + rng.random() * 28
        pts = [(cx + rr * (.6 + .5 * rng.random()) * math.cos(t), cy + rr * (.6 + .5 * rng.random()) * math.sin(t))
               for t in np.linspace(0, TAU, 18, endpoint=False)]
        cov = cv.poly(pts)
        halo = np.clip(cv.poly([(cx + (p[0] - cx) * 1.25, cy + (p[1] - cy) * 1.25) for p in pts]) - cov, 0, 1)
        cv.paint(halo, PIG[key], opacity=.25)
        cv.paint(cov * (.6 + .4 * c.noise(256, 256, 20, rng, 3)), PIG[key], rough=.6, opacity=.9)
    return c.canvas_mat("co rag stained", cv, normal=.5)


def rag_stained(M):
    name = "COLOR.rag_stained"
    r = m.empty(name)
    rng = RNG(231)
    ph = rng.random(6) * TAU

    def fn(u, v):
        x = (u - .5) * .26
        y = (v - .5) * .2
        z = .006 + .012 * (math.sin(u * 7 + ph[0]) * math.sin(v * 5 + ph[1])) ** 2 + .008 * math.sin(u * 13 + v * 4 + ph[2]) ** 2
        fold = max(0, u - .74) * .09
        z += fold * (1 + math.sin(v * 9 + ph[3]))
        x -= fold * .3
        z += .015 * math.exp(-((u - .3) ** 2 + (v - .6) ** 2) * 30)
        return (x + .006 * math.sin(v * 11 + ph[4]), y + .006 * math.sin(u * 9 + ph[5]), z)
    o = c.grid_surface("rag cloth", 26, 20, fn, M["rag"], r)
    sm = o.modifiers.new("thick", "SOLIDIFY"); sm.thickness = .0015; sm.offset = 0
    return r, {"label": "물감 묻은 천", "role": "prop", "display": ["shelf", "counter", "table"]}


def brush_jar(M):
    name = "COLOR.brush_jar"
    r = m.empty(name)
    R = .036
    c.lathe("jar glass", [(0, 0), (R - .004, 0), (R, .004), (R, .09), (R - .002, .095), (R - .002, .1), (R - .0035, .1),
                          (R - .0035, .095), (R - .0015, .09), (R - .0015, .004), (R - .004, .0015), (0, .0015)],
            M["glass"], r, segs=28, uvsize=.08)
    c.lathe("murky water", [(0, .002), (R - .0018, .002), (R - .0018, .055), (0, .055)],
            c.tint("co murky water", lin((.35, .42, .5)), .05, alpha=.55), r, segs=24)
    spec = [(.24, (.62, .1, .07), .02, .35), (.22, (.08, .08, .08), -.01, -.25), (.2, (.62, .45, .25), .0, .05),
            (.21, (.1, .32, .2), -.02, .5), (.19, (.9, .75, .2), .015, -.6)]
    for k, (L, col, off, ang) in enumerate(spec):
        base = Vector((off, (k - 2) * .006, .004))
        d = Vector((math.sin(ang) * .22, math.cos(ang) * .1 * (1 if k % 2 else -1), 1)).normalized()
        top = base + d * L
        hm = c.tint(f"co brush handle {k}", lin(col), .3)
        c.rod("brush handle", tuple(base), tuple(base + d * (L - .03)), .0032 - .0004 * (k % 2), hm, r, verts=8)
        c.rod("ferrule", tuple(base + d * (L - .032)), tuple(base + d * (L - .016)), .0038, M["chrome"] if k % 2 else M["brass"],
              r, verts=10)
        tip = c.lathe("bristles", [(0, 0), (.0036, 0), (.0042, .006), (.0025, .014), (0, .02)],
                      pigment(M, ["umber", "black", "umber", "sienna", "umber"][k], "flat"), r, segs=8)
        q = Vector((0, 0, 1)).rotation_difference(d)
        tip.matrix_basis = __import__("mathutils").Matrix.Translation(base + d * (L - .016)) @ q.to_matrix().to_4x4()
    return r, {"label": "붓 꽂은 유리병", "role": "prop", "display": ["shelf", "counter", "table"]}


# ---------------------------------------------------------------- build

ORDER = [swatch_fan, pigment_jar_set, prism_box, colour_cube_small, filter_wallet, paint_tube_tin, colour_wheel_card,
         dye_bottles, watercolour_box, chalk_box, rag_stained, brush_jar]
HEROES = ["COLOR.swatch_fan", "COLOR.pigment_jar_set", "COLOR.prism_box"]


def extra_materials(M):
    M["swatch"] = swatch_atlas(24)
    M["jlabels"] = jar_labels()
    M["spectrum"] = spectrum_card()
    M["wcover"] = wallet_cover()
    M["tubes"] = tube_atlas()
    M["tin"] = c.pmat("co tin red", "mci_worn_paint", (.52, .09, .06), 256, 115, normal=.4)
    M["tin_inner"] = c.pmat("co tin inner", "chrome", (.7, .7, .68), 256, 116, metal=.9, rough_scale=1.8, normal=.3)
    M["chart"] = chart_tex()
    M["lidprint"] = tin_lid_print()
    M["wheel"], M["wdisc"] = wheel_textures()
    M["dlabel"] = dye_label()
    M["palette"] = palette_tex()
    M["clabel"] = chalk_label()
    M["rag"] = rag_tex()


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
            x += .6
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
    meta = {"shop": "COLOR", "notes": "colour swatches, pigments & optics; see assets-src/market/MOTION_COLOR_ICON_NOTES.md"}
    snap = c.snapshot(roots)
    man_out, step, cols = m.export(KIT, roots, man, meta)
    c.restore(snap, KIT)
    c.threads(6)
    m.preview(KIT, step, cols, res=(1400, 900), samples=24)
    c.overview(KIT, roots)
    for h in HEROES:
        m.closeup(KIT, h, res=(900, 900), samples=24)
    c.shot_root(KIT, "COLOR.swatch_fan", suffix="_open", frame=30, res=(800, 800), samples=20)
    c.shot_root(KIT, "COLOR.prism_box", suffix="_open", frame=30, res=(800, 800), samples=20)
    c.shot_root(KIT, "COLOR.watercolour_box", suffix="_open", frame=30, res=(800, 800), samples=20)


if __name__ == "__main__":
    main()
