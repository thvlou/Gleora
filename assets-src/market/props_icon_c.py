"""ICON image-reference items (props_icon_c) — reference sheet cells 1-4.

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_icon_c.py                  # build + export + previews
    ... -- dev neon_arrow sign_bracket                               # quick look, no export

Cells (design/asset-refs/icon/prop-reference-sheet.png):
 1 ICON.neon_arrow         — red neon arrow sample on a rusty galvanised plate, hinged foot, toggle box (toggle: switch)
 2 ICON.pictogram_lightbox — small light box with a white walking figure, hinged glazed cover     (toggle: cover)
 3 ICON.sign_bracket       — wrought-iron scroll bracket with a swivel hook and ring              (click: swing)
 4 ICON.door_number_set    — hinged enamel number plate + loose plates + loose hinge strip        (click: flip plate)
Only pictograms / arrows / plain digits (28, 3, 7 as in the image). No letters, logos or brands.
"""
import sys, math
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402
import stock_common_mci as S  # noqa: E402
import ci_c_common as ci  # noqa: E402

KIT = "props_icon_c"
TAU = math.tau
PI = math.pi
P = "icon c "
lin = ci.lin
RNG = ci.RNG
smooth = m._smooth

BLUE = (.11, .19, .50)
YELLOW = (.90, .70, .12)
WHITE = (.90, .88, .82)


# ---------------------------------------------------------------- textures

def plate_tex():
    rng = RNG(601)
    w, h = 512, 256
    alb, rough, hh = m.PRESETS["galvanized"](512, rng, (.46, .47, .47))
    cv = c.Canvas(w, h, rough=.5, metal=.7)
    cv.rgb, cv.rough, cv.hgt = alb[:h, :w], rough[:h, :w], hh[:h, :w]
    v = c.noise(h, w, 9, rng, 6) + .20 * c.edge_mask(h, w, 30)
    rust = smooth(v, .63, .74) * .85
    rc = np.stack([.30 + .14 * c.noise(h, w, 30, rng, 3), .16 + .07 * c.noise(h, w, 25, rng, 3), .08 + 0 * v], -1)
    cv.rgb = cv.rgb * (1 - rust[..., None]) + rc * rust[..., None]
    cv.rough = np.clip(cv.rough + .4 * rust, 0, 1)
    cv.metal = cv.metal * (1 - rust)
    cv.hgt = cv.hgt + .4 * rust
    cv.grime(rng, .3, 3)
    return c.canvas_mat(P + "neon plate", cv, normal=.6)


def box_paint_tex():
    rng = RNG(602)
    n = 512
    cv = c.Canvas(n, n, bg=(.86, .85, .79), rough=.4)
    cv.rgb = cv.rgb * (.90 + .14 * c.noise(n, n, 5, rng, 4))[..., None]
    v = c.noise(n, n, 10, rng, 6)
    chip = smooth(v, .68, .695)
    halo = np.clip(smooth(v, .63, .68) - chip, 0, 1)
    cv.paint(halo, (.62, .44, .26), opacity=.6)
    cv.paint(chip, (.30, .16, .08), h=-.6, rough=.85)
    ci.splatter(cv, rng, [(.34, .20, .10), (.20, .14, .10)], 120, .7, 2.2, rough=.8, h=-.3)
    drip = smooth(c.noise(n, n, 3, rng, 4, sx=8, sy=.3), .6, .8)
    cv.paint(drip, (.55, .42, .28), opacity=.25)
    cv.grime(rng, .3, 3)
    return c.canvas_mat(P + "box paint", cv, normal=.5)


def pictogram_tex():
    rng = RNG(603)
    n = 256
    cv = c.Canvas(n, n, bg=(.13, .10, .08), rough=.25)
    d = np.hypot(cv.X - 70, cv.Y - 150) / n
    glow = np.clip(1 - d / .55, 0, 1) ** 2
    cv.rgb = cv.rgb + np.array((.55, .30, .10)) * glow[..., None] * .55
    hot = np.clip(1 - np.hypot(cv.X - 38, cv.Y - 160) / 26, 0, 1) ** 2
    cv.rgb = cv.rgb + np.array((1.0, .75, .40)) * hot[..., None]
    fig = cv.circle((128, 50), 17)
    for a, b, r in (((128, 84), (124, 148), 15),          # torso
                    ((122, 88), (96, 124), 7.5), ((96, 124), (90, 146), 7),      # leading arm
                    ((134, 88), (158, 120), 7.5), ((158, 120), (172, 132), 7),   # trailing arm
                    ((120, 150), (100, 190), 10), ((100, 190), (86, 224), 9), ((86, 224), (72, 228), 7),      # front leg
                    ((128, 150), (148, 188), 10), ((148, 188), (170, 216), 9), ((170, 216), (182, 208), 7)):  # back leg
        fig = np.maximum(fig, cv.capsule(a, b, r))
    cv.paint(fig, (1.0, .97, .88))
    cv.rgb = cv.rgb * (.92 + .1 * c.noise(n, n, 6, rng, 3))[..., None]
    sc = m._scratches(n, rng, 25)
    cv.rgb = cv.rgb * (1 - .2 * sc[..., None])
    return c.canvas_mat(P + "pictogram panel", cv, normal=0, emission=2.2)


def iron_tex():
    rng = RNG(607)
    n = 512
    cv = c.Canvas(n, n, bg=(.15, .13, .115), rough=.55, metal=.6)
    cv.rgb = cv.rgb * (.75 + .5 * c.noise(n, n, 10, rng, 4))[..., None]
    rust = smooth(c.noise(n, n, 6, rng, 6), .56, .72)
    rc = np.stack([.30 + .10 * c.noise(n, n, 30, rng, 3), .18 + .05 * c.noise(n, n, 25, rng, 3), .10 + 0 * rust], -1)
    cv.rgb = cv.rgb * (1 - .75 * rust[..., None]) + rc * .75 * rust[..., None]
    cv.rough = np.clip(cv.rough + .35 * rust, 0, 1)
    cv.metal = cv.metal * (1 - .8 * rust)
    pit = smooth(c.noise(n, n, 50, rng, 2), .68, .78)
    cv.hgt = .5 * rust - .5 * pit + .3 * c.noise(n, n, 20, rng, 3)
    shine = smooth(c.noise(n, n, 4, rng, 4), .6, .8)
    cv.paint(shine, (.26, .24, .22), opacity=.5, rough=.35)
    return c.canvas_mat(P + "wrought iron", cv, normal=.7)


def number_plate(name, w, h, bg, fg, txt, cap, seed, border=None):
    rng = RNG(seed)
    cv = c.Canvas(w, h, bg=bg, rough=.18)
    cv.rgb = cv.rgb * (.94 + .08 * c.noise(h, w, 4, rng, 3))[..., None]
    if border:
        cv.paint(cv.rect(9, 9, w - 9, h - 9, 14) - cv.rect(13, 13, w - 13, h - 13, 11), border, h=.2)
    cv.paint(cv.text(txt, w / 2, h / 2 + 2, cap, bold=.035), fg, h=.25)
    for (x, y) in ((16, 16), (w - 16, 16), (16, h - 16), (w - 16, h - 16)):
        cv.paint(cv.circle((x, y), 4.5), (.07, .06, .05), h=-.8, rough=.8)
        cv.paint(cv.ring((x, y), 6.5, 3), (.40, .22, .10), opacity=.7)
    c.enamel_wear(cv, rng, -1.5, iron=True, cells=11)
    v = c.noise(h, w, 14, rng, 5) + .55 * c.edge_mask(h, w, 9)
    chip = smooth(v, .84, .87)
    halo = np.clip(smooth(v, .76, .84) - chip, 0, 1)
    cv.paint(halo, (.46, .24, .10), opacity=.7, rough=.6)
    cv.paint(chip, (.16, .10, .07), h=-.6, rough=.8, metal=0)
    cv.grime(rng, .2, 3)
    return c.canvas_mat(P + name, cv, normal=.5)


def materials():
    M = {}
    M["plate"] = plate_tex()
    M["rusty"] = c.pmat(P + "rusty steel", "galvanized", (.36, .36, .35), 256, 604, metal=.6, normal=.6)
    M["steel"] = c.pmat(P + "steel", "chrome", (.60, .60, .58), 256, 605, metal=1, rough_scale=1.7, normal=.3)
    M["galv"] = c.pmat(P + "hinge galvanised", "galvanized", (.60, .61, .60), 256, 606, metal=.7, normal=.4)
    M["neon_lit"] = c.flat(P + "neon lit", lin((.95, .16, .12)), 0, .3, emission=((1.0, .05, .03), 1.3))
    M["neon_glass"] = c.flat(P + "neon glass", lin((.50, .10, .09)), 0, .08, alpha=.75)
    M["rubber"] = c.flat(P + "cable rubber", lin((.045, .045, .045)), 0, .7)
    M["dark"] = c.flat(P + "dark", lin((.05, .045, .04)), 0, .8)
    M["boxpaint"] = box_paint_tex()
    M["picto"] = pictogram_tex()
    M["glass"] = c.glass(P + "cover glass", lin((.74, .82, .80)), .16, .04)
    M["iron"] = iron_tex()
    M["p28"] = number_plate("plate blue", 256, 176, BLUE, WHITE, "28", 92, 608, border=WHITE)
    M["p3"] = number_plate("plate yellow", 128, 128, YELLOW, BLUE, "3", 70, 609)
    M["p7"] = number_plate("plate white", 128, 128, WHITE, BLUE, "7", 70, 610)
    M["enback"] = c.pmat(P + "enamel back", "enamel", (.16, .17, .20), 256, 611, normal=.4)
    return M


# ---------------------------------------------------------------- helpers

def fillet(pts, r, n=5):
    """Round the interior corners of a polyline (quadratic blend of radius r)."""
    P_ = [Vector(p) for p in pts]
    out = [P_[0]]
    for i in range(1, len(P_) - 1):
        a, b, cc = P_[i - 1], P_[i], P_[i + 1]
        d1, d2 = (a - b), (cc - b)
        rr = min(r, d1.length * .45, d2.length * .45)
        p1, p2 = b + d1.normalized() * rr, b + d2.normalized() * rr
        for k in range(n + 1):
            t = k / n
            out.append((1 - t) ** 2 * p1 + 2 * t * (1 - t) * b + t * t * p2)
    out.append(P_[-1])
    return [tuple(v) for v in out]


def tube(name, pts, r, mat, parent, sides=8):
    return S.sweep(name, pts, r, mat, parent, (0, 0, 1, 1), sides=sides, caps=True)


def spiral(cx, cz, r0, r1, a0, a1, n=28):
    """Points (x, z) from radius r0 at angle a0 to r1 at a1 (degrees)."""
    out = []
    for k in range(n + 1):
        t = k / n
        a = math.radians(a0 + (a1 - a0) * t)
        r = r0 + (r1 - r0) * t
        out.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return out


def bar_sweep(name, pts2, w, t, mat, parent, y=0.0, taper=None):
    """Flat bar stock (width w along Y, thickness t in the XZ plane) swept along a 2D curve in XZ."""
    n = len(pts2)
    verts, faces = [], []
    for i, (x, z) in enumerate(pts2):
        a = Vector(pts2[max(i - 1, 0)]); b = Vector(pts2[min(i + 1, n - 1)])
        d = (b - a).normalized()
        nx, nz = -d.y, d.x
        k = 1.0 if taper is None else taper(i / (n - 1))
        tt, ww = t * k / 2, w * (.6 + .4 * k) / 2
        verts += [(x + nx * tt, y - ww, z + nz * tt), (x + nx * tt, y + ww, z + nz * tt),
                  (x - nx * tt, y + ww, z - nz * tt), (x - nx * tt, y - ww, z - nz * tt)]
    for i in range(n - 1):
        for j in range(4):
            a0, a1 = i * 4 + j, i * 4 + (j + 1) % 4
            faces.append((a0, a1, a1 + 4, a0 + 4))
    faces.append((3, 2, 1, 0))
    e = (n - 1) * 4
    faces.append((e, e + 1, e + 2, e + 3))
    o = c.mesh(name, verts, faces, mat, parent, uv=.08)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    try:
        o.data.set_sharp_from_angle(angle=math.radians(50))
    except Exception:
        for p in o.data.polygons:
            p.use_smooth = False
    return o


def recenter_xy(root):
    import bpy
    bpy.context.view_layer.update()
    lo, hi = m.bounds(root)
    off = Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    for o in root.children:
        o.location = o.location + off
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- 1 neon arrow

def neon_arrow(M):
    R = m.empty("ICON.neon_arrow")
    clip = "ICON.neon_arrow:switch"
    PW, PH, zc = .300, .125, .137
    pts = c.rounded_rect(PW, PH, .014, 4, 0, zc)
    c.prism("plate", pts, .005, [M["plate"]], R, plane="XZ", bev=.001, loc=(0, -.003, 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            c.screw("plate screw", (sx * (PW / 2 - .014), -.0065, zc + sz * (PH / 2 - .014)), .0045, M["rusty"], R)
    # neon tubes (y = stand-off in front of the plate)
    yt = -.024
    main = fillet([(-.112, yt + .016, .096), (-.112, yt, .104), (-.112, yt, .150), (.092, yt, .150)], .012)
    head = fillet([(.058, yt, .180), (.110, yt, .150), (.058, yt, .120)], .006)
    low = fillet([(-.086, yt + .016, .096), (-.086, yt, .104), (-.086, yt, .128), (.066, yt, .128), (.066, yt + .016, .128)], .010)
    glow = m.empty("ICON.neon_arrow.glow", (0, yt, zc), R)
    for nm, pp in (("main", main), ("head", head), ("low", low)):
        tube("tube " + nm, pp, .0050, M["neon_glass"], R)
        loc = [(p[0], p[1] - yt, p[2] - zc) for p in pp]
        tube("lit " + nm, loc, .0060, M["neon_lit"], glow)
    for (x, z) in ((-.112, .096), (-.086, .096)):
        c.cyl("electrode", (x, -.011, z), .0075, .012, M["dark"], R, axis="Y", verts=12)
    for (x, z) in ((-.112, .128), (-.045, .150), (.035, .150), (.085, .150), (-.020, .128), (.045, .128), (.084, .166), (.084, .134)):
        c.rod("standoff", (x, -.006, z), (x, yt + .004, z), .0022, M["steel"], R, verts=8)
        c.cyl("clip", (x, yt + .001, z), .0036, .014, M["steel"], R, axis="Y", verts=8)
    # hinged mounting foot
    fx = -.050
    c.blk("foot base", (fx - .040, -.034, 0), (fx + .040, .040, .005), M["rusty"], R, bev=.0015)
    for sx in (-1, 1):
        c.blk("foot cheek", (fx + sx * .016 - .002, -.012, .004), (fx + sx * .016 + .002, .034, .060), M["rusty"], R, bev=.0015)
        c.screw("foot bolt", (fx + sx * .028, -.022, .0055), .005, M["steel"], R, axis="Z")
    c.rod("pivot bolt", (fx - .024, .012, .050), (fx + .024, .012, .050), .0045, M["steel"], R, verts=10)
    for sx in (-1, 1):
        c.cyl("pivot nut", (fx + sx * .0225, .012, .050), .0075, .005, M["steel"], R, axis="X", verts=6)
    c.blk("arm", (fx - .011, .0005, .040), (fx + .011, .0065, .105), M["rusty"], R, bev=.001)
    c.blk("arm knuckle", (fx - .011, .002, .040), (fx + .011, .022, .060), M["rusty"], R, bev=.003)
    # toggle box + cable
    bx, by = .112, -.046
    c.blk("switch box", (bx - .022, by - .022, 0), (bx + .022, by + .022, .034), M["rusty"], R, bev=.003)
    c.cyl("switch collar", (bx, by, .037), .0075, .006, M["steel"], R, verts=6)
    c.cyl("gland", (bx - .024, by, .014), .006, .008, M["steel"], R, axis="X", verts=10)
    tg = m.empty("ICON.neon_arrow.toggle", (bx, by, .040), R)
    c.rod("lever", (0, 0, 0), (0, 0, .020), .0027, M["steel"], tg, verts=8)
    m.sphere("lever tip", (0, 0, .021), .0042, M["steel"], tg, seg=10)
    cable = [(-.094, .002, .092), (-.100, .016, .050), (-.090, .034, .008), (-.040, .050, .004), (.020, .030, .004),
             (.060, -.020, .004), (bx - .040, by - .004, .008), (bx - .026, by, .014)]
    m.tube("cable", cable, .0030, M["rubber"], R, res=4)
    a = math.radians(24)
    m.anim(tg, "rotation_euler", [(1, (0, -a, 0)), (5, (0, a, 0)), (16, (0, a, 0))], clip)
    z = (.001, .001, .001)
    m.anim(glow, "scale", [(1, (1, 1, 1)), (4, (1, 1, 1)), (5, z), (16, z)], clip)
    recenter_xy(R)
    return R, {"label": "네온 화살표 견본", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "toggle", "label": "네온 스위치"}]}


# ---------------------------------------------------------------- 2 pictogram light box

def pictogram_lightbox(M):
    R = m.empty("ICON.pictogram_lightbox")
    clip = "ICON.pictogram_lightbox:cover"
    W, H, yb, yf = .190, .190, .065, -.045
    hw = W / 2
    c.blk("body", (-hw, yf, 0), (hw, yb, H), M["boxpaint"], R, bev=.009, uv=.2)
    fw = .019
    y0, y1 = -.062, yf + .004
    c.blk("frame top", (-hw, y0, H - fw), (hw, y1, H), M["boxpaint"], R, bev=.004, uv=.2)
    c.blk("frame bottom", (-hw, y0, 0), (hw, y1, fw), M["boxpaint"], R, bev=.004, uv=.2)
    c.blk("frame left", (-hw, y0, fw - .002), (-hw + fw, y1, H - fw + .002), M["boxpaint"], R, bev=.004, uv=.2)
    c.blk("frame right", (hw - fw, y0, fw - .002), (hw, y1, H - fw + .002), M["boxpaint"], R, bev=.004, uv=.2)
    pw = W - 2 * fw + .004
    c.quad("pictogram", [(-pw / 2, yf - .0015, H / 2 - pw / 2), (pw / 2, yf - .0015, H / 2 - pw / 2),
                         (pw / 2, yf - .0015, H / 2 + pw / 2), (-pw / 2, yf - .0015, H / 2 + pw / 2)], M["picto"], R)
    for sx in (-1, 1):
        for sz in (-1, 1):
            c.screw("rivet", (sx * (hw - .0095), y0 - .001, H / 2 + sz * (H / 2 - .0095)), .0042, M["rusty"], R)
        for k in range(3):
            c.screw("side rivet", (sx * (hw + .0005), -.02 + k * .035, H - .012), .0036, M["rusty"], R, axis="X")
            c.screw("side rivet", (sx * (hw + .0005), -.02 + k * .035, .012), .0036, M["rusty"], R, axis="X")
    # wall tab with two keyholes
    c.blk("tab", (-.046, yb - .005, H - .006), (.046, yb, H + .040), M["boxpaint"], R, bev=.004, uv=.2)
    for sx in (-1, 1):
        c.cyl("keyhole", (sx * .026, yb - .0025, H + .022), .0048, .0056, M["dark"], R, axis="Y", verts=12, bev=0)
        c.blk("keyslot", (sx * .026 - .0022, yb - .0053, H + .010), (sx * .026 + .0022, yb + .0003, H + .022), M["dark"], R, bev=0)
    # latch on the left side
    c.blk("latch", (-hw - .006, -.060, H / 2 - .010), (-hw + .002, -.044, H / 2 + .010), M["rusty"], R, bev=.002)
    # hinged glazed cover (pivot on the right front edge)
    hx, hy = hw + .002, -.064
    cov = m.empty("ICON.pictogram_lightbox.cover", (hx, hy, 0), R)
    cw, ct, cf = W + .002, .012, .017
    z0, z1 = .004, H - .004
    c.blk("cover top", (-cw, -ct, z1 - cf), (0, 0, z1), M["boxpaint"], cov, bev=.003, uv=.2)
    c.blk("cover bottom", (-cw, -ct, z0), (0, 0, z0 + cf), M["boxpaint"], cov, bev=.003, uv=.2)
    c.blk("cover left", (-cw, -ct, z0 + cf - .002), (-cw + cf, 0, z1 - cf + .002), M["boxpaint"], cov, bev=.003, uv=.2)
    c.blk("cover right", (-cf, -ct, z0 + cf - .002), (0, 0, z1 - cf + .002), M["boxpaint"], cov, bev=.003, uv=.2)
    c.blk("cover glass", (-cw + cf - .003, -ct * .62, z0 + cf - .003), (-cf + .003, -ct * .42, z1 - cf + .003), M["glass"], cov,
          bev=0, uv=.3)
    c.blk("cover catch", (-cw - .006, -ct + .002, H / 2 - .008), (-cw + .003, -.001, H / 2 + .008), M["rusty"], cov, bev=.002)
    for sx in (-1, 1):
        for sz in (-1, 1):
            c.screw("cover rivet", (-cw / 2 + sx * (cw / 2 - .0085), -ct - .0008, H / 2 + sz * (H / 2 - .0125)), .0036,
                    M["rusty"], cov)
    for z in (.045, H - .045):
        c.cyl("hinge barrel", (hx, hy, z), .0052, .034, M["steel"], R, verts=12)
        c.blk("hinge leaf", (hw - .001, -.058, z - .015), (hw + .003, -.030, z + .015), M["steel"], R, bev=.001)
    m.anim(cov, "rotation_euler", [(1, (0, 0, 0)), (24, (0, 0, math.radians(128)))], clip)
    recenter_xy(R)
    return R, {"label": "보행자 그림 표시등", "role": "hero", "display": ["shelf", "counter", "table", "wall"],
               "clips": [{"name": clip, "trigger": "toggle", "label": "덮개 열기"}], "ref_frame": 24}


# ---------------------------------------------------------------- 3 wrought-iron bracket

def sign_bracket(M):
    R = m.empty("ICON.sign_bracket")
    clip = "ICON.sign_bracket:swing"
    I = M["iron"]
    xw, zb = -.160, .218                        # wall plate x, bar centre z
    c.blk("wall plate", (xw - .006, -.020, 0), (xw, .020, .300), I, R, bev=.002, uv=.1)
    for z in (.022, .150, .278):
        c.cyl("plate screw", (xw + .002, 0, z), .0065, .005, I, R, axis="X", verts=10, bev=.0015)
    c.blk("bar", (xw, -.0065, zb - .0065), (.150, .0065, zb + .0065), I, R, bev=.0015, uv=.1)
    w, t = .013, .0055
    tp = lambda u: .45 + .55 * min(1, (1 - u) * 4)            # noqa: E731  thin toward the inner curl
    tp2 = lambda u: .45 + .55 * min(1, u * 4, (1 - u) * 4)   # noqa: E731  thin at both ends
    # big S brace: curl at the wall foot -> sweep up -> curl under the bar
    s1 = spiral(-.118, .078, .009, .038, 420, 115, 30)
    s2 = spiral(.030, .170, .042, .008, 150, -330, 34)
    mid = c.spline([s1[-1], (-.100, .146), (-.050, .172), s2[0]], 6)
    path = s1 + [(p[0], p[1]) for p in mid[1:-1]] + s2
    bar_sweep("brace", path, w, t, I, R, taper=tp2)
    # upper scroll above the bar at the wall
    s3 = spiral(-.120, .262, .034, .007, 250, -260, 32)
    bar_sweep("top scroll", s3, w, t, I, R, taper=tp)
    # small scroll under the bar near the end
    s4 = spiral(.118, .190, .0215, .006, 90, 560, 26)
    bar_sweep("small scroll", s4, w * .9, t * .9, I, R, taper=tp)
    # end scroll: the bar tip curls up and back
    s5 = spiral(.150, .246, .0215, .006, -90, 400, 28)
    bar_sweep("end scroll", s5, w, t, I, R, taper=tp)
    for x in (-.118, -.010, .118):
        c.blk("collar", (x - .006, -.0085, zb - .0085), (x + .006, .0085, zb + .0085), I, R, bev=.002)
    c.blk("collar low", (xw - .001, -.0085, .070), (xw + .008, .0085, .086), I, R, bev=.002)
    # swivel hook + ring (pivot under the bar)
    hx = .070
    hk = m.empty("ICON.sign_bracket.hook", (hx, 0, zb - .0065), R)
    c.cyl("nut", (hx, 0, zb + .011), .0095, .009, I, R, verts=6, bev=.0015)
    c.cyl("washer", (hx, 0, zb + .0072), .0115, .002, I, R, verts=14, bev=0)
    c.cyl("shank", (0, 0, -.010), .0042, .022, I, hk, verts=10)
    c.cyl("swivel body", (0, 0, -.028), .0085, .016, I, hk, verts=12, bev=.003)
    m.torus("swivel eye", (0, 0, -.045), .0095, .0030, I, hk, axis="Y", seg=20)
    m.torus("link", (0, 0, -.064), .0105, .0030, I, hk, axis="X", seg=20)
    m.torus("ring", (0, 0, -.100), .0235, .0036, I, hk, axis="Y", seg=28)
    d = math.radians
    m.anim(hk, "rotation_euler", [(1, (0, 0, 0)), (8, (0, d(20), 0)), (18, (0, d(-15), 0)), (28, (0, d(9), 0)),
                                  (38, (0, d(-4), 0)), (46, (0, 0, 0))], clip)
    recenter_xy(R)
    return R, {"label": "연철 간판 걸이", "role": "hero", "display": ["shelf", "counter", "table", "wall"],
               "clips": [{"name": clip, "trigger": "click", "label": "고리 흔들기"}]}


# ---------------------------------------------------------------- 4 door-number set

def hinge_strip(name, parent, M, mtx, L=.075, wl=.016):
    """Small loose butt hinge lying flat (local XY), barrel along X."""
    parts = [c.blk(name + " leaf a", (-L / 2, .0015, 0), (L / 2, wl, .002), M["galv"], None, bev=.0006, uv=.08),
             c.blk(name + " leaf b", (-L / 2, -wl, 0), (L / 2, -.0015, .002), M["galv"], None, bev=.0006, uv=.08),
             c.cyl(name + " barrel", (0, 0, .0028), .0032, L, M["galv"], None, axis="X", verts=10)]
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            parts.append(c.cyl(name + " hole", (sx * L * .34, sy * wl * .58, .0021), .0022, .0006, M["dark"], None, verts=8, bev=0))
    for o in parts:
        o.matrix_basis = mtx @ o.matrix_basis
        o.parent = parent
    return parts


def door_number_set(M):
    R = m.empty("ICON.door_number_set")
    clip = "ICON.door_number_set:flip"
    PW, PH, th = .160, .110, .0032
    zh = PH + .008                                         # hinge axis height
    # fixed mounting leaf above the hinge (piano-hinge style strip)
    c.blk("leaf", (-PW / 2 + .004, .0005, zh + .002), (PW / 2 - .004, .0035, zh + .040), M["galv"], R, bev=.001, uv=.1)
    for k in range(5):
        x = -PW / 2 + .012 + k * (PW - .024) / 4
        c.cyl("knuckle", (x, 0, zh), .0052, (PW - .03) / 5 - .002, M["galv"], R, axis="X", verts=12, bev=.0008)
    for sx in (-1, 0, 1):
        c.screw("leaf screw", (sx * .055, -.0002, zh + .024), .0045, M["rusty"], R)
    c.rod("hinge pin", (-PW / 2 + .002, 0, zh), (PW / 2 - .002, 0, zh), .002, M["steel"], R, verts=8)
    # swinging plate
    pl = m.empty("ICON.door_number_set.plate", (0, 0, zh), R)
    pts = c.rounded_rect(PW, PH, .010, 4, 0, -zh + PH / 2)
    c.prism("plate 28", pts, th, [M["p28"], M["enback"], M["enback"]], pl, plane="XZ", bev=.0008, loc=(0, -.001, 0))
    c.blk("plate leaf", (-PW / 2 + .010, .0008, -.030), (PW / 2 - .010, .0030, -.004), M["galv"], pl, bev=.0008, uv=.1)
    # loose plates lying in front
    s = .078
    for nm, mat, loc, rot in (("plate 3", M["p3"], (-.050, -.082, .0022), (math.radians(4), 0, math.radians(-10))),
                              ("plate 7", M["p7"], (.030, -.094, .0048), (math.radians(-3), math.radians(-5), math.radians(7)))):
        o = c.prism(nm, c.rounded_rect(s, s, .008, 4), th, [mat, M["enback"], M["enback"]], None, plane="XY", bev=.0008)
        o.matrix_basis = Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        o.parent = R
    hinge_strip("loose hinge", R, M, Matrix.Translation(Vector((.118, -.050, 0))) @ Euler((0, 0, math.radians(-38)), "XYZ").to_matrix().to_4x4())
    a = math.radians(-58)
    m.anim(pl, "rotation_euler", [(1, (0, 0, 0)), (14, (a, 0, 0)), (26, (a, 0, 0)), (40, (0, 0, 0))], clip)
    recenter_xy(R)
    return R, {"label": "경첩 달린 번지판 묶음", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "번지판 젖히기"}]}


ORDER = [neon_arrow, pictogram_lightbox, sign_bracket, door_number_set]


def build(only=None):
    m.reset()
    import bpy
    bpy.context.scene.render.fps = 30
    M = materials()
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


def ref_renders(roots, frames, suffix="_ref"):
    for rt in roots:
        back = ci.isolate(roots, rt.name)
        ci.ref_shot(KIT, rt.name, frame=frames.get(rt.name, 1), suffix=suffix)
        back()


def main():
    a = c.args()
    dev = bool(a and a[0] == "dev")
    roots, man = build([s for s in a[1:]] or None if dev else None)
    frames = {k: v.pop("ref_frame", 1) for k, v in man.items()}
    if dev:
        c.studio_dev()
        import bpy
        for i, rt in enumerate(roots):
            rt.location.x = i * .8
        bpy.context.view_layer.update()
        ref_renders(roots, frames, "_dev")
        return
    meta = {"shop": "ICON", "notes": "image-reference items (cells 1-4) — see assets-src/market/IMAGE_ASSETS.md"}
    snap = c.snapshot(roots)
    man_out, step, cols = m.export(KIT, roots, man, meta)
    c.restore(snap, KIT)
    c.threads(8)
    m.preview(KIT, step, cols, res=(1400, 900), samples=20)
    ref_renders(roots, frames)
    for v in man_out["variants"]:
        print("SUMMARY", v["node"], v["size"], v["tris"], v["display"], v["clips"], flush=True)


if __name__ == "__main__":
    main()
