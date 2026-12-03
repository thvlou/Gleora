"""MOTION shop kit — projection & video equipment (props_motion).

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_motion.py            # build + export + previews
    ... --python assets-src/market/props_motion.py -- dev zoetrope projector_8mm   # quick look, no export

Complements (does not duplicate) the representative MOTION.movie_camera of gleora-archive-3d.
"""
import sys, math
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402

KIT = "props_motion"
TAU = math.tau
RNG = lambda s: np.random.default_rng(s)  # noqa: E731


# ---------------------------------------------------------------- materials

def materials():
    M = {}
    M["gg"] = c.pmat("mo paint greygreen", "mci_worn_paint", (.27, .31, .28), 512, 11, normal=.5)
    M["ch"] = c.pmat("mo paint charcoal", "mci_worn_paint", (.075, .078, .082), 256, 12, normal=.4)
    M["beige"] = c.pmat("mo paint beige", "mci_worn_paint", (.58, .54, .45), 256, 13, normal=.4)
    M["oxblood"] = c.pmat("mo paint oxblood", "painted_metal", (.40, .055, .04), 512, 14, normal=.4)
    M["chrome"] = c.pmat("mo chrome", "chrome", None, 256, 15, metal=1, normal=.3)
    M["alu"] = c.pmat("mo alu", "chrome", (.60, .61, .61), 256, 16, metal=1, rough_scale=1.7, normal=.3)
    M["brass"] = c.pmat("mo brass", "brass", None, 256, 17, metal=1, normal=.3)
    M["blackp"] = c.pmat("mo black plastic", "black_plastic", None, 256, 18, normal=.3)
    M["silver"] = c.flat("mo silver paint", (.50, .51, .52), .8, .36)
    M["bluegrey"] = c.pmat("mo paint bluegrey", "mci_worn_paint", (.20, .24, .28), 256, 34, normal=.4)
    M["wood"] = c.pmat("mo wood", "wood", (.40, .24, .13), 256, 20, normal=.5)
    M["wood_dark"] = c.pmat("mo wood dark", "wood", (.20, .12, .07), 256, 21, normal=.5)
    M["tin"] = c.pmat("mo tin", "galvanized", (.56, .57, .56), 512, 22, metal=.85, normal=.4)
    M["rust"] = c.pmat("mo rusty tin", "rust_iron", (.30, .29, .27), 256, 23, metal=.3, normal=.5)
    M["green_can"] = c.pmat("mo paint can green", "mci_worn_paint", (.13, .25, .17), 256, 24, normal=.4)
    M["red_plastic"] = c.pmat("mo plastic red", "plastic", (.55, .07, .05), 256, 25, normal=.25)
    M["blue_plastic"] = c.pmat("mo plastic blue", "plastic", (.12, .24, .48), 256, 26, normal=.25)
    M["rubber"] = c.flat("mo rubber", (.025, .025, .025), 0, .8)
    M["lens"] = c.flat("mo lens glass", (.015, .03, .04), 0, .03)
    M["dark"] = c.flat("mo dark cavity", (.012, .011, .01), 0, .9)
    M["clear"] = c.glass("mo clear plastic", (.80, .84, .82), .18, .04)
    M["film"] = film_mat()
    M["pack"] = pack_mat()
    return M


def film_mat():
    """Developed film strip: dark base, frames with soft scenes, perforations cut out (alpha mask)."""
    rng = RNG(31)
    cv = c.Canvas(128, 256, bg=(.07, .045, .03), rough=.22)
    for k in range(4):
        y0 = k * 64
        x0, x1, ya, yb = 24, 104, y0 + 5, y0 + 59
        sky = .55 + .3 * rng.random()
        img = np.zeros((cv.h, cv.w))
        yy = (cv.Y - ya) / (yb - ya)
        img = sky - .25 * yy + .08 * c.noise(cv.h, cv.w, 6, rng, 3)
        hor = ya + (yb - ya) * (.45 + .2 * rng.random())
        img = np.where(cv.Y > hor + 6 * np.sin(cv.X * .08 + k), img * .45, img)
        for _ in range(2):
            cx, cy = x0 + rng.random() * (x1 - x0), ya + rng.random() * (yb - ya)
            img = img - .35 * cv.circle((cx, cy), 4 + rng.random() * 8)
        col = np.stack([img * .95, img * .82, img * .62], -1)
        mask = cv.rect(x0, ya, x1, yb, 3)
        cv.rgb = cv.rgb * (1 - mask[..., None]) + col * mask[..., None]
        for j in range(4):
            yy0 = y0 + 4 + j * 16
            for xh in (6, 110):
                cv.paint(cv.rect(xh, yy0, xh + 12, yy0 + 9, 2), alpha=0.0)
    cv.grime(rng, .15)
    return c.canvas_mat("mo film strip", cv, normal=0, alpha=True, clip=True)


def pack_mat():
    """Wound film seen from the side: tight concentric rings."""
    rng = RNG(32)
    n = 256
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot(xx - n / 2, yy - n / 2) / (n / 2)
    rings = np.sin(r * 420) * .5 + .5
    nz = c.noise(n, n, 20, rng, 3)
    v = .035 + .025 * rings * nz + .02 * c.noise(n, n, 4, rng, 3)
    alb = np.stack([v * 1.35, v * 1.0, v * .75], -1)
    edge = c.smooth(r, .9, .99)
    alb = alb * (1 - edge[..., None]) + np.array((.16, .12, .09)) * edge[..., None]
    return c.arr_mat("mo film pack", alb, .22 + .12 * nz, rings * .25 + nz * .2, normal=.4)


# ---------------------------------------------------------------- shared parts

def reel(name, parent, R, width, mat, windows=4, spoke=.42, win=(.34, .80), hub_mat=None, pack=None, M=None,
         nang=72, loc=(0, 0, 0), flange=.0012):
    """Film reel centred at loc (local), axis Y: two flanges with sector windows, rolled rims, hub, film pack."""
    period = TAU / windows
    angles = [i * TAU / nang for i in range(nang)]

    def hole(rr, a):
        if not (win[0] * R < rr < win[1] * R):
            return False
        ph = (a % period) / period
        return spoke / 2 < ph < 1 - spoke / 2
    radii = sorted({R * .12, R * .22, win[0] * R, R * (win[0] + win[1]) / 2, win[1] * R, R * .9, R * .975})
    for s in (-1, 1):
        y = loc[1] + s * width / 2
        c.polar_disc(f"{name} flange", radii, angles, hole, flange, mat, parent, loc=(loc[0], y, loc[2]), axis="Y",
                     uvsize=.09)
        c.rim(f"{name} rim", R * .975, max(.0018, R * .02), mat, parent, loc=(loc[0], y, loc[2]), axis="Y",
              segs=48 if R > .1 else 36, sides=5)
    c.cyl(f"{name} hub", loc, R * .13, width, hub_mat or mat, parent, axis="Y", verts=20, bev=.0006)
    c.cyl(f"{name} spindle hole", loc, R * .045, width + .002, M["dark"], parent, axis="Y", verts=4, bev=0)
    if pack:
        w = width / 2 - flange
        c.lathe(f"{name} film", [(R * .13, -w), (pack, -w), (pack, w), (R * .13, w)], M["pack"], parent,
                segs=48, loc=loc, axis="Y", cap_uv=2 * pack, smooth=False)


def strip(name, pts, width, M, parent=None, y=None, n=6):
    """Film strip through XZ points (y fixed), width along Y."""
    pp = c.spline([(p[0], y if y is not None else p[1], p[-1]) for p in pts], n)
    return c.ribbon(name, pp, [(0, 1, 0)] * len(pp), width, M["film"], parent, tile=width * 2.0)


# ---------------------------------------------------------------- heroes

def projector_8mm(M):
    name = "MOTION.projector_8mm"
    r = m.empty(name)
    gg, ch, chrome = M["gg"], M["ch"], M["chrome"]
    for x in (-.125, .125):
        for y in (-.042, .042):
            c.cyl("rubber foot", (x, y, .002), .009, .004, M["rubber"], r, verts=12, bev=0)
    c.blk("base plate", (-.15, -.058, .004), (.15, .056, .016), ch, r, bev=.004)
    c.blk("housing", (-.10, -.055, .016), (.14, .05, .132), gg, r, bev=.013)
    c.cyl("motor hump", (.075, -.002, .128), .052, .098, gg, r, axis="Y", verts=40, bev=.006)
    # lamp house with vented cap
    c.cyl("lamp house", (.115, .022, .17), .03, .07, gg, r, verts=32, bev=.004)
    for i in range(4):
        c.cyl("lamp vent ring", (.115, .022, .208 + i * .007), .032 - i * .003, .004, chrome, r, verts=32, bev=.001)
    c.lathe("lamp cap", [(.022, 0), (.02, .006), (.012, .011), (0, .012)], gg, r, segs=24, loc=(.115, .022, .232))
    # rear louvres
    for i in range(6):
        c.blk("louvre", (.139, -.04, .03 + i * .014), (.146, .035, .036 + i * .014), ch, r, bev=.0015)
    # lens nose
    c.blk("lens mount", (-.126, -.042, .046), (-.096, .03, .122), gg, r, bev=.006)
    c.cyl("lens barrel", (-.158, -.006, .085), .019, .066, chrome, r, axis="X", verts=32)
    c.cyl("focus ring", (-.148, -.006, .085), .0215, .02, M["blackp"], r, axis="X", verts=40, bev=.001)
    for k in range(20):
        a = TAU * k / 20
        c.blk("knurl", (-.157, -.006 + .0222 * math.cos(a) - .0012, .085 + .0222 * math.sin(a) - .0012),
              (-.139, -.006 + .0222 * math.cos(a) + .0012, .085 + .0222 * math.sin(a) + .0012), M["blackp"], r, bev=0)
    c.cyl("lens front ring", (-.189, -.006, .085), .0215, .006, chrome, r, axis="X", verts=32)
    c.cyl("lens glass", (-.192, -.006, .085), .0165, .002, M["lens"], r, axis="X", verts=32, bev=0)
    # threading side (front, -Y)
    c.blk("gate plate", (-.078, -.063, .058), (-.042, -.054, .116), chrome, r, bev=.002)
    c.blk("gate window", (-.07, -.066, .078), (-.05, -.062, .094), M["dark"], r, bev=0)
    for z in (.123, .044):
        c.cyl("sprocket", (-.025, -.062, z), .0095, .012, chrome, r, axis="Y", verts=24)
        c.cyl("sprocket cap", (-.025, -.069, z), .006, .003, M["blackp"], r, axis="Y", verts=16)
    c.cyl("framing knob", (.03, -.061, .095), .011, .014, M["blackp"], r, axis="Y", verts=24)
    c.cyl("speed dial", (.08, -.059, .052), .018, .01, M["blackp"], r, axis="Y", verts=32)
    c.blk("dial index", (.079, -.065, .06), (.081, -.0635, .068), M["chrome"], r, bev=0)
    c.rod("switch lever", (.115, -.056, .042), (.123, -.074, .05), .0028, chrome, r)
    c.lathe("lever ball", [(0, -.005), (.004, -.003), (.005, 0), (.004, .003), (0, .005)], M["blackp"], r, segs=12,
            loc=(.123, -.075, .05))
    # reel arms
    c.rod("supply arm", (-.03, -.04, .124), (-.075, -.042, .265), .0075, gg, r, verts=10)
    c.rod("takeup arm", (.055, -.04, .158), (.095, -.042, .245), .0075, gg, r, verts=10)
    for x, z in ((-.075, .265), (.095, .245)):
        c.cyl("arm boss", (x, -.044, z), .011, .012, gg, r, axis="Y", verts=20)
        c.cyl("spindle", (x, -.058, z), .0035, .03, chrome, r, axis="Y", verts=10, bev=0)
    sup = m.empty(name + ".reel_supply", (-.075, -.068, .265), r)
    reel("supply reel", sup, .065, .012, M["alu"], 4, M=M, pack=.052)
    tak = m.empty(name + ".reel_takeup", (.095, -.068, .245), r)
    reel("takeup reel", tak, .065, .012, M["red_plastic"], 3, spoke=.32, M=M, pack=.03)
    # film path: supply -> upper sprocket -> loop -> gate -> lower sprocket -> takeup
    strip("film path", [(-.042, .229), (-.031, .19), (-.033, .136), (-.045, .118), (-.058, .1), (-.057, .07),
                        (-.044, .05), (-.03, .036), (-.005, .05), (.03, .11), (.064, .212)], .008, M, r, y=-.068, n=5)
    m.tube("power cord", [(.142, .03, .03), (.17, .04, .02), (.185, .06, .006), (.2, .09, .004)], .003, M["rubber"], r,
           res=4)
    clip = name + ":run"
    m.anim(sup, "rotation_euler", [(1, (0, 0, 0)), (61, (0, -2 * TAU, 0))], clip)
    m.anim(tak, "rotation_euler", [(1, (0, 0, 0)), (61, (0, -2 * TAU, 0))], clip)
    return r, {"label": "8mm 영사기", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "릴 돌리기"}]}


def zoetrope_strip():
    rng = RNG(41)
    W, H = 1040, 64
    cv = c.Canvas(W, H, bg=(.87, .81, .66), rough=.85)
    cv.paint(cv.rect(0, 0, W, 6), (.62, .12, .08))
    cv.paint(cv.rect(0, H - 6, W, H), (.62, .12, .08))
    n = 13
    fw = W / n
    ink = (.07, .06, .05)
    for k in range(n):
        ph = TAU * k / n
        cx = fw * (k + .5)
        cv.paint(cv.rect(fw * k - .6, 6, fw * k + .6, H - 6), (.45, .38, .28))
        bob = 2.5 * abs(math.sin(ph))
        hip = (cx, 36 - bob)
        sh = (cx + 3, 21 - bob)
        cv.paint(cv.circle((cx + 4.5, 14 - bob), 4.6), ink)
        cv.paint(cv.capsule(hip, sh, 2.2), ink)
        for side, off in ((1, 0), (-1, math.pi)):
            a = .65 * math.sin(ph + off)
            knee = (hip[0] + 9 * math.sin(a), hip[1] + 9 * math.cos(a))
            b = a - .9 * max(0, math.sin(ph + off + 1.2)) - .2
            foot = (knee[0] + 9 * math.sin(b), knee[1] + 9 * math.cos(b))
            cv.paint(cv.polyline([hip, knee, foot], 1.8), ink)
            aa = -.7 * math.sin(ph + off)
            elb = (sh[0] + 7 * math.sin(aa), sh[1] + 7 * math.cos(aa))
            hand = (elb[0] + 6 * math.sin(aa + .9), elb[1] + 6 * math.cos(aa + .9) - 3)
            cv.paint(cv.polyline([sh, elb, hand], 1.5), ink)
        cv.paint(cv.rect(fw * k + 4, 55, fw * (k + 1) - 4, 56.5), (.35, .3, .22))
    cv.grime(rng, .35, 3)
    return c.canvas_mat("mo zoetrope strip", cv, normal=.2)


def zoetrope(M):
    name = "MOTION.zoetrope"
    r = m.empty(name)
    prof = [(0, 0), (.072, 0), (.073, .006), (.07, .01), (.062, .012), (.06, .017), (.05, .021), (.03, .024),
            (.018, .03), (.014, .038), (.019, .046), (.019, .05), (.013, .056), (.011, .08), (.015, .084),
            (.017, .088), (.012, .094), (.009, .1), (.0, .101)]
    c.lathe("turned stand", prof, M["wood_dark"], r, segs=36, uvsize=.06)
    c.cyl("spindle", (0, 0, .106), .004, .012, M["brass"], r, verts=12)
    drum = m.empty(name + ".drum", (0, 0, .11), r)
    R, H = .14, .11
    red = M["oxblood"]
    c.cyl("drum floor", (0, 0, .0015), R, .003, red, drum, verts=64, bev=0)
    c.lathe("hub boss", [(.022, .003), (.022, .008), (.015, .012), (.006, .014), (.005, .03), (.009, .034),
                         (.007, .04), (0, .041)], M["brass"], drum, segs=24)
    ns = 13
    sw = TAU / ns * .2
    angs = []
    for k in range(ns):
        a0 = TAU * k / ns
        angs += [a0, a0 + sw] + [a0 + sw + (TAU / ns - sw) * t / 3 for t in (1, 2)]
    zs = [0.003, .058, .1, H]
    verts = [(R * math.cos(a), R * math.sin(a), z) for z in zs for a in angs]
    na = len(angs)
    faces = []
    for j in range(3):
        for i in range(na):
            if j == 1 and i % 4 == 0:
                continue
            i2 = (i + 1) % na
            faces.append((j * na + i, j * na + i2, (j + 1) * na + i2, (j + 1) * na + i))
    wall = c.mesh("slotted wall", verts, faces, red, drum, uv=.12, smooth=True)
    sm = wall.modifiers.new("thick", "SOLIDIFY"); sm.thickness = .0016; sm.offset = 0
    c.rim("top bead", R, .0022, M["brass"], drum, loc=(0, 0, H), segs=64, sides=5)
    for z in (.02, .045):
        c.lathe("gilt band", [(R + .0008, z - .003), (R + .0014, z - .002), (R + .0014, z + .002), (R + .0008, z + .003)],
                M["brass"], drum, segs=64)
    pts = [((R - .0012) * math.cos(-TAU * i / 104), (R - .0012) * math.sin(-TAU * i / 104), .031) for i in range(105)]
    c.ribbon("animation strip", pts, [(0, 0, 1)] * len(pts), .05, M["strip"], drum, tile=TAU * (R - .0012),
             along_u=True)
    clip = name + ":spin"
    m.anim(drum, "rotation_euler", [(1, (0, 0, 0)), (91, (0, 0, -3 * TAU))], clip)
    return r, {"label": "조이트로프", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "돌리기"}]}


def viewer_screen():
    rng = RNG(51)
    cv = c.Canvas(256, 192, bg=(.55, .6, .6), rough=.3)
    yy = cv.Y / cv.h
    cv.rgb = cv.rgb * (1.05 - .25 * yy[..., None])
    hill = 120 + 18 * np.sin(cv.X * .03) + 8 * np.sin(cv.X * .09 + 1)
    cv.paint((cv.Y > hill).astype(float), (.18, .2, .2))
    cv.paint(cv.circle((185, 60), 18), (.85, .86, .8))
    cv.paint(cv.capsule((80, 140), (80, 104), 3), (.08, .09, .09))
    cv.paint(cv.circle((80, 98), 6), (.08, .09, .09))
    cv.paint(cv.capsule((80, 115), (70, 128), 2), (.08, .09, .09))
    vig = np.hypot((cv.X / cv.w - .5) * 1.3, yy - .5)
    cv.rgb = cv.rgb * (1 - .7 * c.smooth(vig, .35, .75)[..., None])
    cv.rgb = cv.rgb * (.9 + .15 * c.noise(cv.h, cv.w, 60, rng, 2)[..., None])
    cv.paint(1 - cv.rect(10, 8, 246, 184, 4), (.02, .02, .02))
    return c.canvas_mat("mo viewer screen", cv, normal=0, emission=.9)


def counter_face():
    cv = c.Canvas(64, 64, bg=(.9, .88, .8), rough=.3)
    cv.paint(cv.ring((32, 32), 28, 3), (.1, .1, .1))
    for k in range(12):
        a = TAU * k / 12
        cv.paint(cv.capsule((32 + 22 * math.cos(a), 32 + 22 * math.sin(a)), (32 + 26 * math.cos(a), 32 + 26 * math.sin(a)), 1), (.1, .1, .1))
    cv.paint(cv.capsule((32, 32), (44, 20), 1.6), (.7, .1, .05))
    return c.canvas_mat("mo counter face", cv, normal=0)


def film_viewer(M):
    name = "MOTION.film_viewer"
    r = m.empty(name)
    c.prism("base board", c.rounded_rect(.47, .14, .012), .018, [M["wood_dark"]], r, plane="XY", loc=(0, 0, .009),
            bev=.002, side_uv=.1)
    for x in (-.2, .2):
        for y in (-.05, .05):
            c.cyl("base screw", (x, y, .0185), .004, .002, M["chrome"], r, verts=10, bev=0)
    body = M["bluegrey"]
    # sloped-front viewer housing: profile in (y, z) extruded along X
    prof = [(-.042, .018), (.058, .018), (.058, .118), (.03, .132), (-.004, .132), (-.042, .05)]
    hx = .068
    verts = [(-hx, y, z) for y, z in prof] + [(hx, y, z) for y, z in prof]
    n = len(prof)
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    c.mesh("viewer housing", verts, faces, body, r, uv=.12, bev=.006)
    # screen on the slanted face
    tilt = math.atan2(.132 - .05, .042 - .004)
    cz, cy = .091, -.0235

    def P(x, z, d=0.0):
        ca, sa = math.cos(tilt), math.sin(tilt)
        return (x, cy + z * ca - d * sa, cz + z * sa + d * ca)
    c.quad("ground glass", [P(-.05, -.034, .0012), P(.05, -.034, .0012), P(.05, .034, .0012), P(-.05, .034, .0012)], M["screen"], r)
    bez = c.mesh("screen bezel", [P(-.056, -.04, .001), P(.056, -.04, .001), P(.056, .04, .001), P(-.056, .04, .001),
                                  P(-.05, -.034, .001), P(.05, -.034, .001), P(.05, .034, .001), P(-.05, .034, .001)],
                 [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], M["blackp"], r, uv=.08)
    sm = bez.modifiers.new("thick", "SOLIDIFY"); sm.thickness = .004; sm.offset = 1
    hood = c.mesh("screen hood", [P(-.056, .04, .004), P(.056, .04, .004), P(.06, .046, .03), P(-.06, .046, .03)],
                  [(0, 1, 2, 3)], M["blackp"], r, uv=.08)
    sm = hood.modifiers.new("thick", "SOLIDIFY"); sm.thickness = .002; sm.offset = 0
    for sx in (-1, 1):
        sh = c.mesh("hood side", [P(sx * .056, -.04, .004), P(sx * .056, .04, .004), P(sx * .06, .046, .03), P(sx * .06, -.03, .02)],
                    [(0, 1, 2, 3)], M["blackp"], r, uv=.08)
        sm = sh.modifiers.new("thick", "SOLIDIFY"); sm.thickness = .002; sm.offset = 0
    # lamp housing on top with vent rings, frame counter on the side
    c.cyl("lamp housing", (0, .03, .147), .02, .1, body, r, axis="X", verts=28, bev=.003)
    for k in range(5):
        c.cyl("vent ring", (-.03 + k * .015, .03, .147), .0215, .004, M["chrome"], r, axis="X", verts=28, bev=.0005)
    c.cyl("lamp end cap", (.052, .03, .147), .017, .006, M["chrome"], r, axis="X", verts=24)
    c.cyl("frame counter", (.069, .01, .1), .012, .006, M["chrome"], r, axis="X", verts=24)
    c.quad("counter face", [(.0725, .001, .091), (.0725, .019, .091), (.0725, .019, .109), (.0725, .001, .109)], M["counter"], r)
    c.cyl("focus knob", (-.069, .03, .1), .009, .01, M["blackp"], r, axis="X", verts=20)
    for x in (-.069, .069):
        c.blk("film slot", (x - .002, -.006, .066), (x + .002, .006, .076), M["dark"], r, bev=0)
        c.blk("film guide", (x - .004 * (x > 0) - .006 * (x < 0), -.009, .062), (x + .006 * (x > 0) + .004 * (x < 0), -.007, .08), M["chrome"], r, bev=.0005)
    c.blk("lamp switch", (-.05, .045, .118), (-.04, .052, .124), M["blackp"], r, bev=.001)
    m.tube("lamp cord", [(0, .058, .04), (0, .085, .03), (.03, .11, .02), (.08, .12, .019)], .0028, M["rubber"], r, res=3)
    # rewinds
    for sx in (-1, 1):
        x = .18 * sx
        c.blk("rewind foot", (x - .03, -.02, .018), (x + .03, .04, .026), M["alu"], r, bev=.003)
        c.blk("rewind bracket", (x - .012, .018, .026), (x + .012, .028, .15), M["alu"], r, bev=.003)
        c.cyl("gear housing", (x, .036, .14), .022, .02, M["alu"], r, axis="Y", verts=28)
        c.cyl("spindle", (x, .0, .14), .004, .036, M["chrome"], r, axis="Y", verts=10, bev=0)
    left = m.empty(name + ".reel_left", (-.18, -.005, .14), r)
    reel("left reel", left, .055, .012, M["alu"], 4, M=M, pack=.045)
    crank = m.empty(name + ".crank", (.18, -.005, .14), r)
    reel("right reel", crank, .055, .012, M["blue_plastic"], 3, spoke=.34, M=M, pack=.024)
    c.cyl("crank hub", (0, -.016, 0), .009, .008, M["chrome"], crank, axis="Y", verts=16)
    c.blk("crank arm", (-.005, -.023, -.004), (.005, -.018, .05), M["chrome"], crank, bev=.002)
    c.cyl("crank handle", (0, -.036, .046), .0065, .026, M["wood"], crank, axis="Y", verts=14, bev=.002)
    strip("film in", [(-.158, .101), (-.13, .085), (-.095, .075), (-.066, .071)], .008, M, r, y=-.005)
    strip("film out", [(.066, .071), (.095, .076), (.13, .095), (.1675, .118)], .008, M, r, y=-.005)
    clip = name + ":crank"
    m.anim(crank, "rotation_euler", [(1, (0, 0, 0)), (76, (0, -3 * TAU, 0))], clip)
    m.anim(left, "rotation_euler", [(1, (0, 0, 0)), (76, (0, -2 * TAU, 0))], clip)
    return r, {"label": "필름 편집 뷰어", "role": "hero", "display": ["counter", "table", "shelf"],
               "clips": [{"name": clip, "trigger": "click", "label": "손잡이 돌리기"}]}


def slate_face():
    rng = RNG(61)
    W, H = 560, 430
    cv = c.Canvas(W, H, bg=(.04, .042, .045), rough=.9)
    haze = c.noise(H, W, 3, rng, 5)
    cv.rgb = cv.rgb + np.array((.16, .16, .16)) * c.smooth(haze, .45, .85)[..., None] * .7
    wipe = c.noise(H, W, 2, rng, 4, sx=4, sy=.6)
    cv.rgb = cv.rgb + .06 * c.smooth(wipe, .5, .8)[..., None]
    paint = (.86, .85, .8)
    L = np.zeros((H, W))
    L = np.maximum(L, cv.rect(14, 14, W - 14, 18))
    for y in (150, 270, 360):
        L = np.maximum(L, cv.rect(14, y - 2, W - 14, y + 2))
    for x in (186, 373):
        L = np.maximum(L, cv.rect(x - 2, 150, x + 2, 270))
    L = np.maximum(L, cv.rect(278, 270, 282, 360))
    cv.paint(L, paint, rough=.6)
    for txt, x, y in (("PROD.", 30, 36), ("ROLL", 30, 168), ("SCENE", 202, 168), ("TAKE", 389, 168),
                      ("DIRECTOR", 30, 288), ("CAMERA", 296, 288), ("DATE", 30, 378), ("SOUND", 296, 378)):
        cv.paint(cv.text(txt, x, y, 13, "left", bold=.02), paint, rough=.6)
    chalk = c.smooth(c.noise(H, W, 90, rng, 2), .3, .55)

    def ch(cov):
        cv.paint(cov * (.55 + .45 * chalk), (.9, .9, .88), rough=.95)
    ch(cv.text("A12", 95, 222, 62, bold=.035, rot=-.03))
    ch(cv.text("24", 280, 222, 62, bold=.035, rot=.02))
    ch(cv.text("3", 466, 220, 66, bold=.035, rot=-.05))
    ch(cv.text("11 05", 170, 398, 30, bold=.03))
    ch(cv.text("B", 420, 316, 34, bold=.03))
    for k in range(3):
        y = 92 + k * 4
        pts = [(60 + i * 6, y + 6 * math.sin(i * .9 + k) + 3 * math.sin(i * 2.7)) for i in range(int(50 + 20 * k))]
        ch(cv.polyline(pts, 2.2) * (1 if k == 0 else 0))
    pts = [(80 + i * 6, 322 + 5 * math.sin(i * 1.1) + 3 * math.sin(i * 3.1)) for i in range(28)]
    ch(cv.polyline(pts, 2.0))
    edge = c.edge_mask(H, W, 18)
    v = c.noise(H, W, 9, rng, 5) + .25 * edge
    chip = c.smooth(v, .78, .8)
    cv.paint(chip, (.42, .29, .17), rough=.8, h=-.6)
    cv.rgb = cv.rgb * (1 - .15 * m._scratches(W, rng, 50)[:H, :W, None])
    return c.canvas_mat("mo slate face", cv, normal=.4)


def clap_stripes():
    rng = RNG(62)
    W, H = 512, 52
    cv = c.Canvas(W, H, bg=(.05, .05, .05), rough=.35)
    s = ((cv.X + cv.Y) / 46.0) % 2.0
    white = c.smooth(np.abs(s - 1.0), .48, .52)
    cv.paint(1 - white, (.88, .87, .82))
    c.enamel_wear(cv, rng, .3, c.edge_mask(H, W, 5), iron=False, cells=16, base_rough=.3, under=(.42, .3, .18))
    cv.grime(rng, .25)
    return c.canvas_mat("mo clap stripes", cv, normal=.3)


def clapperboard(M):
    name = "MOTION.clapperboard"
    r = m.empty(name)
    W, Hs, T = .28, .215, .012
    c.prism("slate", c.rounded_rect(W, Hs, .006), T, [M["slate"], M["ch"], M["ch"]], r, loc=(0, 0, Hs / 2), bev=.0015)
    c.prism("fixed stick", c.rounded_rect(W, .028, .002), T, [M["stripes"], M["ch"], M["ch"]], r,
            loc=(0, 0, Hs + .015), bev=.001)
    piv = (-W / 2 + .008, 0, Hs + .03)
    stick = m.empty(name + ".stick", piv, r)
    pts = [(a + W / 2 - .008 - .0, b) for a, b in c.rounded_rect(W - .002, .028, .002)]
    c.prism("clap stick", pts, T, [M["stripes"], M["ch"], M["ch"]], stick, loc=(0, 0, .015), bev=.001)
    c.cyl("hinge pin", (0, 0, 0), .005, T + .006, M["brass"], stick, axis="Y", verts=16)
    c.blk("hinge plate", (piv[0] - .006, -T / 2 - .0012, Hs + .002), (piv[0] + .016, -T / 2 - .0002, Hs + .028),
          M["brass"], r, bev=.0006)
    for z in (Hs + .008, Hs + .022):
        c.cyl("hinge rivet", (piv[0] + .01, -T / 2 - .0014, z), .0018, .001, M["brass"], r, axis="Y", verts=8, bev=0)
    clip = name + ":clap"
    m.anim(stick, "rotation_euler", [(1, (0, 0, 0)), (10, (0, -.55, 0)), (18, (0, -.55, 0)), (21, (0, 0, 0)),
                                     (23, (0, -.035, 0)), (25, (0, 0, 0))], clip)
    return r, {"label": "슬레이트", "role": "hero", "display": ["shelf", "counter", "table", "wall"],
               "clips": [{"name": clip, "trigger": "click", "label": "치기"}]}


# ---------------------------------------------------------------- items

def film_reel_large(M):
    name = "MOTION.film_reel_large"
    r = m.empty(name)
    R = .15
    reel("large reel", r, R, .042, M["tin"], 4, spoke=.36, win=(.3, .82), M=M, pack=.112, loc=(0, 0, R + .003),
         nang=96, flange=.0016)
    c.blk("drive key", (-.004, -.024, R + .003 - .007), (.004, .024, R + .003 + .007), M["dark"], r, bev=0)
    return r, {"label": "35mm 필름 릴", "role": "item", "display": ["shelf", "counter", "floor", "table"]}


def can_labels():
    rng = RNG(71)
    cv = c.Canvas(256, 192, bg=(.84, .77, .58), rough=.85)
    for k, txt in enumerate(("REEL 2", "35  B", "REEL 7")):
        y0 = k * 64
        cv.paint(cv.rect(0, y0 + 62, 256, y0 + 64), (.55, .48, .32))
        cv.paint(cv.text(txt, 128, y0 + 32, 26, bold=.03, rot=.02 * (k - 1)), (.12, .1, .14) if k != 1 else (.55, .08, .05))
    cv.grime(rng, .5, 3)
    return c.canvas_mat("mo can labels", cv, normal=0)


def film_can(name, parent, loc, R, H, body, lid):
    x, y, z = loc
    c.lathe(f"{name} tray", [(0, 0), (R - .006, 0), (R - .002, .002), (R, .006), (R, H - .008), (R - .0008, H - .007)],
            body, parent, segs=48, loc=(x, y, z), uvsize=.12, smooth=True)
    c.lathe(f"{name} lid", [(R + .0028, H - .013), (R + .0034, H - .012), (R + .0034, H - .0015), (R + .002, H),
                            (R - .008, H), (R - .009, H + .0015), (R - .03, H + .0015), (R - .031, H),
                            (.046, H), (.045, H + .0012), (.0, H + .0012)], lid, parent, segs=48, loc=(x, y, z),
            uvsize=.12, smooth=False)


def film_can_stack(M):
    name = "MOTION.film_can_stack"
    r = m.empty(name)
    film_can("bottom can", r, (0, 0, 0), .13, .03, M["rust"], M["rust"])
    film_can("middle can", r, (.016, -.012, .0312), .124, .028, M["tin"], M["tin"])
    film_can("top can", r, (-.012, .008, .0605), .13, .03, M["green_can"], M["green_can"])
    lm = M["labels"]
    for (cx, cy, z, ang, w, row) in ((-.012, .008, .0605 + .0316, .3, .11, 0), (-.02, -.045, .0605 + .0316, -.2, .06, 1)):
        ca, sa = math.cos(ang), math.sin(ang)
        hw, hh = w / 2, .014
        pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
        cor = [(cx + px * ca - py * sa, cy + px * sa + py * ca, z) for px, py in pts]
        c.quad("tape label", cor, lm, r, rect=(0, 1 - (row + 1) / 3, 1, 1 - row / 3))
    # side tape on the middle can
    return r, {"label": "필름 캔 더미", "role": "item", "display": ["shelf", "counter", "table", "floor"]}


def camcorder_compact(M):
    name = "MOTION.camcorder_compact"
    r = m.empty(name)
    sil = M["silver"]
    c.blk("body", (-.055, -.028, .0), (.06, .028, .066), sil, r, bev=.011)
    c.blk("grip side", (-.03, .022, .008), (.05, .036, .058), M["blackp"], r, bev=.008)
    c.blk("top deck", (-.02, -.02, .062), (.05, .02, .072), sil, r, bev=.005)
    c.cyl("lens barrel", (-.07, -.004, .036), .02, .032, M["blackp"], r, axis="X", verts=32, bev=.002)
    c.cyl("lens ring", (-.084, -.004, .036), .0212, .006, M["chrome"], r, axis="X", verts=32, bev=.001)
    c.cyl("lens glass", (-.0875, -.004, .036), .0155, .002, M["lens"], r, axis="X", verts=32, bev=0)
    c.lathe("lens hood", [(.021, 0), (.0225, .0), (.024, .008), (.0228, .009)], M["blackp"], r, segs=32,
            loc=(-.0865, -.004, .036), axis="X")
    c.cyl("mic grille", (-.028, 0, .074), .008, .016, M["dark"], r, axis="X", verts=16)
    c.blk("zoom rocker", (.02, .012, .072), (.034, .02, .076), M["blackp"], r, bev=.0015)
    c.blk("viewfinder", (.035, -.012, .072), (.075, .012, .09), M["blackp"], r, bev=.005)
    c.cyl("eyecup", (.078, 0, .081), .009, .01, M["rubber"], r, axis="X", verts=16)
    c.blk("battery", (.06, -.022, .006), (.074, .022, .05), M["blackp"], r, bev=.003)
    c.cyl("record button", (.068, .018, .058), .004, .004, M["red_plastic"], r, axis="X", verts=12)
    for i in range(3):
        c.blk("panel button", (-.01 + i * .012, -.0295, .052), (-.002 + i * .012, -.0275, .056), M["blackp"], r, bev=0)
    scr = m.empty(name + ".screen", (-.032, -.03, .033), r)
    c.blk("lcd panel", (0, -.006, -.021), (.062, 0, .021), sil, scr, bev=.003)
    c.blk("lcd glass", (.006, -.0003, -.016), (.056, .0006, .016), M["lens"], scr, bev=0)
    c.blk("hinge", (-.004, -.006, -.012), (.002, .0, .012), M["blackp"], scr, bev=.001)
    pts = c.spline([(-.02, .036, .012), (-.012, .05, .036), (.02, .052, .05), (.045, .044, .03), (.05, .036, .012)], 6)
    c.ribbon("hand strap", pts, [(0, 0, 1)] * len(pts), .02, M["strap"], r, tile=.04)
    clip = name + ":screen"
    m.anim(scr, "rotation_euler", [(1, (0, 0, 0)), (16, (0, 0, -math.radians(95)))], clip)
    return r, {"label": "소형 캠코더", "role": "item", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "toggle", "label": "화면 열기"}]}


def flip_atlas():
    rng = RNG(81)
    S = 512
    cv = c.Canvas(S, S, bg=(.9, .86, .74), rough=.85)
    cw = S / 3
    for k in range(9):
        x0, y0 = (k % 3) * cw, (k // 3) * cw
        if k == 0:
            cv.paint(cv.rect(x0, y0, x0 + cw, y0 + cw), (.62, .12, .07))
            cv.paint(cv.rect(x0 + 10, y0 + 100, x0 + cw - 10, y0 + 130), (.92, .86, .7))
            cv.paint(cv.circle((x0 + cw / 2, y0 + 55), 26), (.95, .78, .2))
            cv.paint(cv.ring((x0 + cw / 2, y0 + 55), 34, 3), (.95, .86, .7))
            cv.paint(cv.text("No 4", x0 + cw / 2, y0 + 115, 16, bold=.03), (.15, .08, .06))
            continue
        t = (k - 1) / 7
        bx = x0 + 28 + t * (cw - 56)
        hgt = abs(math.cos(t * TAU * 1.0))
        by = y0 + cw - 34 - hgt * 80
        sq = 1 - .35 * max(0, .25 - hgt) * 4
        cv.paint(cv.rect(x0 + 8, y0 + cw - 24, x0 + cw - 8, y0 + cw - 21), (.3, .26, .2))
        cv.paint(cv.poly(c.circle_pts(12, 24, bx, y0 + cw - 25)) * .25, (.2, .18, .14))
        pts = [(bx + 14 / sq * math.cos(a), by + 14 * sq * math.sin(a) + (1 - sq) * 10) for a in np.linspace(0, TAU, 28, endpoint=False)]
        cv.paint(cv.poly(pts), (.12, .3, .62))
        cv.paint(cv.circle((bx - 4, by - 5), 3.5), (.75, .85, .95))
        cv.paint(cv.text(str(k), x0 + cw - 16, y0 + 14, 9), (.3, .26, .2))
        cv.paint(cv.rect(x0, y0, x0 + 1.5, y0 + cw), (.6, .55, .45))
    cv.grime(rng, .3, 3)
    return c.canvas_mat("mo flipbook atlas", cv, normal=0)


def flipbook(M):
    name = "MOTION.flipbook"
    r = m.empty(name)
    L, Wd = .12, .08
    c.blk("page block", (-L / 2 + .003, -Wd / 2 + .001, .0015), (L / 2 - .001, Wd / 2 - .001, .0165), M["pages"], r,
          bev=.0008, uv=.02)
    c.blk("back cover", (-L / 2, -Wd / 2, 0), (L / 2, Wd / 2, .0015), M["cover_back"], r, bev=.0005)
    c.blk("spine tape", (-L / 2 - .001, -Wd / 2 - .0005, -.0003), (-L / 2 + .012, Wd / 2 + .0005, .0212), M["tape"], r,
          bev=.0008)
    leaves = []
    for k in range(9):
        z = .0165 + .00035 * (8 - k) if k else .0195
        e = m.empty(f"{name}.leaf{k}", (-L / 2 + .006, 0, z), r)
        cell = k
        cx, cy = cell % 3, cell // 3
        rect = (cx / 3, 1 - (cy + 1) / 3, (cx + 1) / 3, 1 - cy / 3)
        thick = .0012 if k == 0 else .0003
        c.prism("cover" if k == 0 else "leaf", [(0, -Wd / 2), (L - .007, -Wd / 2), (L - .007, Wd / 2), (0, Wd / 2)],
                thick, [M["flip"], M["pages"], M["pages"]], e, plane="XY", rect=rect, loc=(0, 0, thick / 2), bev=0)
        leaves.append(e)
    clip = name + ":flip"
    for k, e in enumerate(leaves):
        f0 = 1 + k * 3
        m.anim(e, "rotation_euler", [(1, (0, 0, 0)), (f0, (0, 0, 0)), (f0 + 7, (0, -math.radians(150 - k * 2), 0)),
                                     (34 + k * 2, (0, -math.radians(150 - k * 2), 0)), (44 + k * 2, (0, 0, 0))], clip)
    return r, {"label": "플립북", "role": "item", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "넘기기"}]}


def splicer(M):
    name = "MOTION.splicer"
    r = m.empty(name)
    c.prism("mount board", c.rounded_rect(.2, .085, .008), .012, [M["wood"]], r, plane="XY", loc=(0, 0, .006),
            bev=.0015, side_uv=.1)
    for x in (-.088, .088):
        c.cyl("board screw", (x, .03, .0125), .0035, .0016, M["chrome"], r, verts=10, bev=0)
    ch = M["ch"]
    c.blk("cast base", (-.08, -.026, .012), (.08, .026, .034), ch, r, bev=.004)
    c.blk("film channel", (-.078, -.006, .034), (.078, .006, .0355), M["chrome"], r, bev=0)
    for x in np.linspace(-.07, .07, 12):
        c.cyl("register pin", (x, -.0035, .036), .0011, .0028, M["chrome"], r, verts=6, bev=0)
    for sx in (-1, 1):
        c.blk("side clamp", (sx * .07 - .009, -.022, .034), (sx * .07 + .009, .022, .04), ch, r, bev=.002)
    for sy in (-1, 1):
        c.cyl("hinge lug", (0, .022 * sy, .04), .006, .006, ch, r, axis="Y", verts=16)
    lever = m.empty(name + ".lever", (0, .022, .042), r)
    rest = math.radians(28)
    c.blk("blade arm", (-.03, -.05, -.004), (.03, .004, .004), M["chrome"], lever, bev=.002)
    c.blk("cutter blade", (-.026, -.05, -.007), (.026, -.046, -.003), M["alu"], lever, bev=0)
    c.rod("lever handle", (0, -.048, .0), (0, -.075, .012), .004, M["chrome"], lever)
    c.lathe("knob", [(0, -.009), (.007, -.007), (.009, 0), (.007, .009), (0, .011)], M["blackp"], lever, segs=16,
            loc=(0, -.08, .016))
    lever.rotation_euler = (-rest, 0, 0)
    strip("film scrap", [(-.11, .036), (-.05, .0362), (.04, .0362), (.115, .0365)], .016, M, r, y=0, n=2)
    c.cyl("tape roll", (.072, .05, .018), .016, .012, M["tape"], r, verts=24)
    c.cyl("tape core", (.072, .05, .0185), .008, .0125, M["cardboard"], r, verts=16, bev=0)
    clip = name + ":press"
    m.anim(lever, "rotation_euler", [(1, (-rest, 0, 0)), (9, (math.radians(3), 0, 0)), (12, (math.radians(3), 0, 0)),
                                     (24, (-rest, 0, 0))], clip)
    return r, {"label": "필름 스플라이서", "role": "item", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "누르기"}]}


def lens_turret(M):
    name = "MOTION.lens_turret"
    r = m.empty(name)
    c.prism("plinth", c.rounded_rect(.14, .09, .006), .02, [M["wood_dark"]], r, plane="XY", loc=(0, .005, .01), bev=.002,
            side_uv=.1)
    c.blk("camera front plate", (-.062, .022, .02), (.062, .036, .138), M["ch"], r, bev=.005)
    c.cyl("turret spindle", (0, .014, .079), .008, .016, M["chrome"], r, axis="Y", verts=16)
    tur = m.empty(name + ".turret", (0, .008, .079), r)
    c.cyl("turret plate", (0, 0, 0), .052, .007, M["ch"], tur, axis="Y", verts=48, bev=.0015)
    c.cyl("turret centre", (0, -.005, 0), .011, .004, M["chrome"], tur, axis="Y", verts=20)
    specs = [(.0115, .018), (.014, .042), (.017, .078)]
    for k, (lr, ln) in enumerate(specs):
        a = math.radians(90 + 120 * k)
        x, z = .03 * math.cos(a), .03 * math.sin(a)
        e = (x, 0, z)
        c.cyl("lens mount", (x, -.005, z), lr + .002, .006, M["chrome"], tur, axis="Y", verts=28)
        c.cyl("lens body", (x, -.008 - ln / 2, z), lr, ln, M["blackp"], tur, axis="Y", verts=28, bev=.0008)
        for t in (.3, .7):
            c.cyl("lens band", (x, -.008 - ln * t, z), lr + .0008, .003, M["chrome"], tur, axis="Y", verts=28, bev=.0004)
        c.cyl("lens glass", (x, -.008 - ln - .0005, z), lr * .78, .0015, M["lens"], tur, axis="Y", verts=28, bev=0)
        c.lathe("lens front", [(lr * .8, 0), (lr + .0006, 0), (lr + .0006, .003), (lr * .82, .0035)], M["chrome"], tur,
                segs=28, loc=(x, -.008 - ln, z), axis="Y")
    clip = name + ":turn"
    keys = [(1, (0, 0, 0))]
    for k in range(1, 4):
        keys += [(1 + k * 14 - 6, (0, -math.radians(120 * (k - 1)), 0)), (1 + k * 14, (0, -math.radians(120 * k), 0))]
    m.anim(tur, "rotation_euler", keys, clip)
    return r, {"label": "렌즈 터릿", "role": "item", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "렌즈 돌리기"}]}


def tape_label():
    rng = RNG(91)
    cv = c.Canvas(256, 128, bg=(.88, .85, .76), rough=.85)
    for y in (46, 72, 98):
        cv.paint(cv.rect(14, y, 242, y + 1.3), (.55, .62, .75))
    cv.paint(cv.rect(0, 0, 256, 26), (.78, .18, .12))
    cv.paint(cv.rect(0, 26, 256, 29), (.2, .2, .2))
    cv.paint(cv.text("T-120", 220, 13, 11, "right", bold=.02), (.95, .92, .85))
    cv.grime(rng, .35, 3)
    return c.canvas_mat("mo tape label", cv, normal=0)


def video_tape(M):
    name = "MOTION.video_tape"
    r = m.empty(name)
    W, D, H = .187, .025, .103
    bp = M["blackp"]
    c.blk("shell back", (-W / 2, .002, 0), (W / 2, D / 2, H), bp, r, bev=.0025)
    # front shell built around the window, side walls close the cavity that holds the tape packs
    wx0, wx1, wz0, wz1 = -.045, .045, .028, .06
    y0, y1 = -D / 2, -D / 2 + .0045
    for lo, hi in (((-W / 2, y1 - .001, 0), (W / 2, .003, .006)), ((-W / 2, y1 - .001, H - .006), (W / 2, .003, H)),
                   ((-W / 2, y1 - .001, 0), (-W / 2 + .006, .003, H)), ((W / 2 - .006, y1 - .001, 0), (W / 2, .003, H))):
        c.blk("shell wall", lo, hi, bp, r, bev=.001)
    for lo, hi in (((-W / 2, y0, 0), (W / 2, y1, wz0)), ((-W / 2, y0, wz1), (W / 2, y1, H)),
                   ((-W / 2, y0, wz0), (wx0, y1, wz1)), ((wx1, y0, wz0), (W / 2, y1, wz1))):
        c.blk("shell front", lo, hi, bp, r, bev=.0012)
    c.blk("window pane", (wx0, y0 + .0012, wz0), (wx1, y0 + .0022, wz1), M["clear"], r, bev=0)
    for x, pr in ((-.047, .036), (.047, .02)):
        c.lathe("tape pack", [(.012, -.004), (pr, -.004), (pr, .004), (.012, .004)], M["pack"], r, segs=40,
                loc=(x, -.003, .044), axis="Y", cap_uv=2 * pr, smooth=False)
        c.cyl("reel hub", (x, -.002, .044), .012, .009, M["white_plastic"], r, axis="Y", verts=24, bev=0)
        for k in range(6):
            a = TAU * k / 6
            c.blk("hub tooth", (x + .007 * math.cos(a) - .0012, -.0075, .044 + .007 * math.sin(a) - .0012),
                  (x + .007 * math.cos(a) + .0012, -.006, .044 + .007 * math.sin(a) + .0012), M["white_plastic"], r, bev=0)
    c.quad("front label", [(-.088, y0 - .0003, .066), (.088, y0 - .0003, .066), (.088, y0 - .0003, .098),
                           (-.088, y0 - .0003, .098)], M["tlabel"], r, rect=(0, 0, 1, .5))
    c.quad("spine label", [(-.085, -D / 2 + .002, H + .0003), (.085, -D / 2 + .002, H + .0003),
                           (.085, D / 2 - .002, H + .0003), (-.085, D / 2 - .002, H + .0003)], M["tlabel"], r,
           rect=(0, .5, 1, .78))
    for x in (-.085, .085):
        for z in (.006, .094):
            c.cyl("shell screw", (x, -D / 2 - .0004, z), .0022, .001, M["chrome"], r, axis="Y", verts=8, bev=0)
    c.blk("tape door", (-W / 2 + .004, -D / 2 - .0006, .002), (W / 2 - .004, -D / 2 + .002, .014), bp, r, bev=.001)
    return r, {"label": "비디오테이프", "role": "item", "display": ["shelf", "counter", "table"]}


# ---------------------------------------------------------------- props

def film_strip_loop(M):
    name = "MOTION.film_strip_loop"
    r = m.empty(name)
    pts = [(.17, -.01, .0005), (.12, -.012, .0008), (.06, -.01, .0012), (0, -.005, .0015)]
    n = 60
    for i in range(1, n + 1):
        t = i / n
        th = -math.pi / 2 + t * 1.7 * TAU
        R = .065 - .02 * t
        pts.append((R * math.cos(th) * .95, -.005 + .045 * t, .0015 + R + R * math.sin(th)))
    pp = c.spline(pts, 3)
    c.ribbon("film loop", pp, [(0, 1, 0)] * len(pp), .035, M["film"], r, tile=.07)
    pts2 = [(-.11, .06, .001), (-.07, .07, .001), (-.03, .09, .0012), (.01, .085, .001)]
    pp2 = c.spline(pts2, 4)
    c.ribbon("film offcut", pp2, [(-.2, 1, 0)] * len(pp2), .035, M["film"], r, tile=.07)
    c.quad("tape tab", [(-.02, .081, .0022), (.0, .081, .0022), (.0, .096, .0022), (-.02, .096, .0022)], M["tape"], r)
    return r, {"label": "필름 조각", "role": "prop", "display": ["shelf", "counter", "table"]}


def reel_spokes_empty(M):
    name = "MOTION.reel_spokes_empty"
    r = m.empty(name)
    R = .09
    reel("empty reel", r, R, .014, M["blue_plastic"], 3, spoke=.2, win=(.24, .86), M=M, loc=(0, 0, R + .002),
         flange=.0016, nang=36)
    return r, {"label": "빈 릴", "role": "prop", "display": ["shelf", "counter", "table", "floor"]}


# ---------------------------------------------------------------- build

ORDER = [projector_8mm, zoetrope, film_viewer, clapperboard, film_reel_large, film_can_stack, camcorder_compact,
         flipbook, splicer, lens_turret, video_tape, film_strip_loop, reel_spokes_empty]
HEROES = ["MOTION.projector_8mm", "MOTION.zoetrope", "MOTION.film_viewer", "MOTION.clapperboard"]


def extra_materials(M):
    M["strip"] = zoetrope_strip()
    M["screen"] = viewer_screen()
    M["slate"] = slate_face()
    M["stripes"] = clap_stripes()
    M["labels"] = can_labels()
    M["flip"] = flip_atlas()
    M["tlabel"] = tape_label()
    M["counter"] = counter_face()
    M["pages"] = c.pmat("mo page edges", "paper", (.88, .85, .76), 256, 27, normal=.3)
    M["cover_back"] = c.pmat("mo cover board", "cardboard", (.5, .12, .08), 256, 28, normal=.3)
    M["tape"] = c.pmat("mo cloth tape", "fabric", (.55, .1, .07), 256, 29, normal=.4)
    M["strap"] = c.pmat("mo strap", "fabric", (.05, .05, .055), 256, 30, normal=.5)
    M["cardboard"] = c.pmat("mo cardboard", "cardboard", None, 256, 33, normal=.3)
    M["white_plastic"] = c.flat("mo white plastic", (.82, .8, .76), 0, .45)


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
        only = a[1:]
        roots, man = build(only)
        c.studio_dev()
        x = 0
        for rt in roots:
            rt.location.x = x
            x += .6
        import bpy
        bpy.context.view_layer.update()
        frame = int([s for s in a if s.startswith("f=")][0][2:]) if any(s.startswith("f=") for s in a) else 1
        for rt in roots:
            c.shot_root(KIT, rt.name, suffix="_dev", frame=1, res=(800, 800), samples=16)
            if frame != 1:
                c.shot_root(KIT, rt.name, suffix=f"_dev_f{frame}", frame=frame, res=(800, 800), samples=16)
        return
    roots, man = build()
    meta = {"shop": "MOTION", "notes": "projection & video equipment; see assets-src/market/MOTION_COLOR_ICON_NOTES.md"}
    snap = c.snapshot(roots)
    man_out, step, cols = m.export(KIT, roots, man, meta)
    c.restore(snap, KIT)
    c.threads(6)
    m.preview(KIT, step, cols, res=(1400, 900), samples=24)
    c.overview(KIT, roots)
    for h in HEROES:
        m.closeup(KIT, h, res=(900, 900), samples=24)
    c.shot_root(KIT, "MOTION.camcorder_compact", suffix="_open", frame=20, res=(800, 800), samples=20)
    c.shot_root(KIT, "MOTION.clapperboard", suffix="_open", frame=12, res=(800, 800), samples=20)


if __name__ == "__main__":
    main()
