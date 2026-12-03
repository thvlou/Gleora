"""env_alley — 동묘 골목 환경 키트 (바닥, 가게 전면 3종, 간판, 차양 3종, 전봇대, 전구줄, 골목 소품).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/env_alley.py [-- --no-render]

좌표(Blender): Z-up, 정면 -Y. 각 모듈 루트 원점 = 바닥 중앙(예외는 ENV_NOTES.md).
가게 전면: x∈[-2.5,2.5], y∈[-1.2(골목쪽 전면), +1.2(뒷벽)], 뒷벽 가운데 폭 1.4 m 문, 문 뒤 어두운 실내 상자 1 m.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import bpy
from mathutils import Vector
import market_core as m
import env_common as E

KIT = "env_alley"
RENDER = "--no-render" not in sys.argv
m.reset()

W, Y0, Y1 = 5.0, -1.2, 1.2          # stall width, front line, back-wall line
DOOR_W, DOOR_H = 1.4, 2.15
OPEN_TOP = 2.3                       # clear opening height under header
SIGN_LOC = (0.0, Y0 - .16, 2.42)     # bottom-centre of the signboard

# ---------------------------------------------------------------- materials
M = {}
M["rust"] = E.mat("rust iron", "rust_iron", (.11, .09, .08), 512, 11, metallic=.3, normal=.6)
M["rust_red"] = E.mat("rust heavy", "rust_iron", (.30, .14, .07), 512, 12, metallic=.2, normal=.7)
M["wood"] = E.mat("weathered board", "wood_weathered", (.50, .46, .40), 512, 21, normal=.8)
M["wood_dark"] = E.mat("dark board", "wood_weathered", (.31, .24, .18), 512, 22, normal=.8)
M["teal"] = E.mat("teal paint wood", "paint_worn", (.22, .36, .33), 512, 23, normal=.7)
M["redwood"] = E.mat("red paint wood", "paint_worn", (.50, .14, .10), 512, 24, normal=.7)
M["creamwood"] = E.mat("cream paint wood", "paint_worn", (.78, .72, .58), 512, 25, normal=.7)
M["plaster"] = E.mat("plaster wall", "plaster_old", (.80, .75, .64), 512, 31, normal=.6)
M["sheet_blue"] = E.mat("blue sheet", "sheet_paint", (.32, .41, .44), 512, 41)
M["sheet_green"] = E.mat("green sheet", "sheet_paint", (.33, .42, .31), 512, 42)
M["sheet_oxide"] = E.mat("oxide sheet", "sheet_paint", (.30, .115, .075), 512, 43)
M["galv"] = E.mat("galvanised", "galvanized", None, 512, 51, metallic=.6)
M["concrete"] = E.mat("concrete slab", "concrete_worn", (.56, .54, .50), 512, 61, normal=.7)
M["asphalt"] = E.mat("asphalt", "asphalt", (.40, .39, .37), 1024, 71, normal=.8)
M["asphalt_patch"] = E.mat("asphalt patch", "asphalt", (.31, .31, .30), 512, 72, normal=.8)
M["grey_metal"] = E.mat("grey paint metal", "painted_metal", (.55, .56, .52), 256, 81)
M["cream_metal"] = E.mat("cream paint metal", "painted_metal", (.80, .76, .64), 256, 82)
M["paper"] = E.mat("poster paper", "paper", (.84, .80, .70), 256, 91, normal=.3)


def sign_face_mat():
    """Cream enamel face, UV 0..1: clean centre for runtime lettering, worn rim, rust run-off from the top."""
    n = 512
    rng = np.random.default_rng(93)
    worn, wrough, wh = E.preset_arrays("enamel", n, 94, (.87, .83, .71))
    ii, jj = np.mgrid[0:n, 0:n]
    u, vv = jj / n, 1 - ii / n
    e = np.minimum(np.minimum(u, 1 - u) * 1.4, np.minimum(vv, 1 - vv) * .65)
    # chips only toward the rim; the centre stays clean cream for the runtime lettering
    wmask = 1 - m._smooth(e, .03, .11)
    clean = np.array((.87, .83, .71)) * (.94 + .08 * m.fbm(n, 4, rng, 4)[..., None])
    alb = clean * (1 - wmask[..., None]) + worn * wmask[..., None]
    rough = .2 * (1 - wmask) + wrough * wmask
    h = wh * wmask
    noise = m.fbm(n, 14, rng, 4)
    edge = 1 - m._smooth(e + (noise - .5) * .035, .006, .022)
    rust = np.array((.36, .17, .07)) * (.7 + .6 * m.fbm(n, 30, rng, 3)[..., None])
    streak = m._smooth(m.fbm(n, 2, rng, 4, sx=14, sy=.3), .55, .8) * np.exp(-(1 - vv) / .3)
    grime = m._smooth(1 - vv, .7, 1.0) * m.fbm(n, 4, rng, 4)
    alb = alb * (1 - .35 * grime[..., None]) * (1 - .45 * streak[..., None]) + \
        np.array((.20, .09, .03)) * streak[..., None] * .35
    alb = alb * (1 - edge[..., None]) + rust * edge[..., None]
    return E.mat_arrays("sign face", alb, np.clip(rough + .5 * edge + .2 * streak, 0, 1), h - edge * .6, normal=.6)


M["enamel_sign"] = sign_face_mat()
M["dark"] = E.flat("interior dark", (.028, .024, .02), 0, .95)
M["dark2"] = E.flat("interior shelf", (.07, .055, .045), 0, .9)
M["black"] = E.flat("black rubber", (.025, .025, .025), 0, .7)
M["ceramic"] = E.flat("insulator glaze", (.83, .81, .74), 0, .2)
M["glass_bulb"] = E.flat("bulb glass", (1.0, .92, .78), 0, .05, alpha=.35, emission=((1.0, .78, .5), 1.5))
M["filament"] = E.flat("bulb filament", (1.0, .6, .25), 0, .5, emission=((1.0, .58, .22), 30))
M["pvc"] = E.flat("pvc strip", (.74, .82, .78), 0, .25, alpha=.42)
M["rope"] = E.flat("rope", (.62, .55, .42), 0, .9)


def canvas_mat(name, color, stripe=None, size=512, seed=1, n_stripes=8, normal=.5):
    alb, rough, h = E.preset_arrays("canvas", size, seed, color)
    if stripe:
        alb2, _, _ = E.preset_arrays("canvas", size, seed, stripe)
        u = (np.arange(size) / size)[None, :]
        mask = (((u * n_stripes) % 1) < .5).astype(float)
        mask = np.broadcast_to(mask, (size, size))
        alb = alb * (1 - mask[..., None]) + alb2 * mask[..., None]
    return E.mat_arrays(name, alb, rough, h, normal=normal)


M["canvas_red"] = canvas_mat("canvas red", (.62, .16, .13), size=512, seed=101)
M["canvas_cream"] = canvas_mat("canvas cream stripe", (.80, .76, .66), stripe=(.55, .55, .53), size=512, seed=102)
M["canvas_plain"] = canvas_mat("canvas cream", (.78, .72, .60), size=512, seed=103)
M["tarp_yellow"] = E.mat("tarp yellow", "tarp", (.80, .63, .22), 512, 104, normal=.6)
M["tarp_grey"] = canvas_mat("canvas grey stripe", (.80, .78, .72), stripe=(.62, .63, .62), size=512, seed=105,
                            n_stripes=6)


def bead_mat():
    a = np.zeros((32, 32, 3))
    cols = [(.50, .30, .13), (.70, .16, .09), (.86, .78, .58), (.24, .16, .10)]
    for i, c in enumerate(cols):
        a[:, i * 8:(i + 1) * 8] = c
    return E.mat_arrays("bead palette", a, np.full((32, 32), .35), None)


M["beads"] = bead_mat()


# ---------------------------------------------------------------- stall-front building blocks

def door_casing(r, mat_, y, depth=.06, w=.1):
    x = DOOR_W / 2
    E.blk("jamb L", (-x - w, y - depth, 0.05), (-x, y + .02, DOOR_H + w), mat_, r, bev=.006)
    E.blk("jamb R", (x, y - depth, 0.05), (x + w, y + .02, DOOR_H + w), mat_, r, bev=.006)
    E.blk("head", (-x - w - .03, y - depth - .01, DOOR_H), (x + w + .03, y + .02, DOOR_H + w + .02), mat_, r,
          bev=.006)
    E.blk("threshold", (-x - .05, y - depth - .03, 0), (x + .05, y + .1, .075), M["wood_dark"], r, bev=.008)


def interior_box(r, yb, rng):
    """Dark room behind the doorway (1 m deep) with faint shelf silhouettes."""
    x = 1.15
    d = M["dark"]
    E.blk("in floor", (-x, yb, 0), (x, yb + 1.05, .05), d, r, bev=0)
    E.blk("in back", (-x, yb + 1.0, 0), (x, yb + 1.1, 2.6), d, r, bev=0)
    E.blk("in side L", (-x - .1, yb, 0), (-x, yb + 1.1, 2.6), d, r, bev=0)
    E.blk("in side R", (x, yb, 0), (x + .1, yb + 1.1, 2.6), d, r, bev=0)
    E.blk("in ceil", (-x - .1, yb, 2.5), (x + .1, yb + 1.1, 2.6), d, r, bev=0)
    # a bare bulb hanging inside so the doorway reads as an occupied entrance
    E.rod("in cord", (0, yb + .5, 2.5), (0, yb + .5, 2.05), .003, M["black"], r, verts=5)
    E.m.cyl("in socket", (0, yb + .5, 2.03), .015, .045, M["black"], r, verts=8, bev=0)
    E.lathe("in bulb", [(.012, 0), (.022, -.015), (.03, -.04), (.026, -.06), (.012, -.072), (0, -.074)],
            M["glass_bulb"], r, segs=10, loc=(0, yb + .5, 2.008))
    for z in (.55, 1.05, 1.55):
        E.blk("in shelf", (-x + .05, yb + .62, z), (x - .05, yb + .98, z + .03), M["dark2"], r, bev=0)
        xx = -x + .15
        while xx < x - .3:
            w = rng.uniform(.12, .3)
            hgt = rng.uniform(.1, .3)
            if rng.random() < .7:
                E.blk("in box", (xx, yb + .68, z + .03), (xx + w, yb + .95, z + .03 + hgt), M["dark2"], r, bev=0)
            xx += w + rng.uniform(.03, .15)


def bead_curtain(r, y, rng, strands=21):
    """Strands of elongated wooden beads (octahedra) as one mesh; UVs index a colour palette."""
    verts, faces, uvs = [], [], []
    x0 = -DOOR_W / 2 + .05
    for s in range(strands):
        x = x0 + (DOOR_W - .1) * (s + .5) / strands
        bottom = .12 + rng.uniform(0, .18)
        pattern = rng.integers(0, 4, 3)
        z = DOOR_H - .02
        k = 0
        sway = rng.uniform(-.015, .015)
        while z > bottom:
            t = (DOOR_H - z) / DOOR_H
            cx = x + sway * t * t * 3
            cy = y + .015 * math.sin(s * 1.7) * t
            hl, rr = .016, .0085
            col = pattern[k % 3] if k % 7 else 1
            u = (col + .5) / 4
            b = len(verts)
            ang = rng.random() * math.pi
            ca, sa = math.cos(ang) * rr, math.sin(ang) * rr
            verts += [(cx, cy, z + hl), (cx + ca, cy + sa, z), (cx - sa, cy + ca, z), (cx - ca, cy - sa, z),
                      (cx + sa, cy - ca, z), (cx, cy, z - hl)]
            uvs += [(u, .5)] * 6
            faces += [(b, b + 1, b + 2), (b, b + 2, b + 3), (b, b + 3, b + 4), (b, b + 4, b + 1),
                      (b + 5, b + 2, b + 1), (b + 5, b + 3, b + 2), (b + 5, b + 4, b + 3), (b + 5, b + 1, b + 4)]
            z -= .033
            k += 1
    E.mesh("bead curtain", verts, faces, M["beads"], r, uvs=uvs, smooth=True)
    E.rod("bead rail", (-DOOR_W / 2, y, DOOR_H - .01), (DOOR_W / 2, y, DOOR_H - .01), .008, M["rust"], r, verts=8)


def strip_curtain(r, y, rng):
    """Translucent PVC strip curtain, one strip pushed aside."""
    n = 8
    sw = .2
    for i in range(n):
        x = -DOOR_W / 2 + .1 + i * (DOOR_W - .2) / (n - 1)
        push = .18 if i == 5 else 0
        ph = rng.random() * 6

        def fn(u, v, x=x, push=push, ph=ph):
            z = DOOR_H - .03 - v * (DOOR_H - .06)
            xx = x + (u - .5) * sw * (1 - .25 * v * (push > 0)) + push * v * v * .6
            yy = y - .004 * i % 2 + .012 * math.sin(v * 3 + ph) * v + .01 * math.sin(u * math.pi) - push * v * .35
            return (xx, yy, z)
        E.surface("pvc strip", 2, 8, fn, M["pvc"], r, uvscale=(.2, 2))
    E.blk("strip rail", (-DOOR_W / 2, y - .02, DOOR_H - .03), (DOOR_W / 2, y + .02, DOOR_H + .02), M["galv"], r,
          bev=.003)


def canvas_flap(r, y, rng):
    """Canvas door flap gathered to the right and tied at ~1.2 m."""
    top, tie_z, bot = DOOR_H - .02, 1.15, .1

    def fn(u, v):
        # v: 0 top → 1 bottom. x path: rod position → gathered at tie → flares at hem.
        x_top = -DOOR_W / 2 + .03 + u * (DOOR_W - .06)
        x_tie = .38 + u * .2
        x_bot = .22 + u * .42
        tv = (top - tie_z) / (top - bot)
        if v <= tv:
            t = v / tv
            s = t * t * (3 - 2 * t)
            x = x_top + (x_tie - x_top) * (s ** 1.3)
            z = top - (top - tie_z) * t
            comp = s
        else:
            t = (v - tv) / (1 - tv)
            x = x_tie + (x_bot - x_tie) * t
            z = tie_z - (tie_z - bot) * t - .05 * math.sin(u * math.pi) * t
            comp = 1 - .5 * t
        fold = (.012 + .05 * comp) * math.sin(u * math.pi * 2 * (4 + 3 * comp))
        return (x, y - .03 + fold - .04 * comp * math.sin(u * math.pi), z)
    E.surface("canvas flap", 40, 22, fn, M["canvas_plain"], r, uvscale=(1.4, 2.1))
    E.rod("flap rod", (-DOOR_W / 2 - .05, y - .03, top + .02), (DOOR_W / 2 + .05, y - .03, top + .02), .012,
          M["rust"], r)
    # tie band
    E.lathe("flap tie", [(.10, -.015), (.115, 0), (.10, .015)], M["rope"], r, segs=12, loc=(.48, y - .05, tie_z),
            squash=(1.15, .5))


def plank_side(r, xs, ztop, rng, paint_p=.25):
    """Vertical weathered boards forming a side wall at x=xs (sign gives side), ztop(y) gives top."""
    y = Y0 + .03
    sgn = 1 if xs > 0 else -1
    while y < Y1 - .02:
        w = rng.uniform(.12, .17)
        w = min(w, Y1 - .02 - y)
        if w < .05:
            break
        mat_ = M["teal"] if rng.random() < paint_p else (M["wood"] if rng.random() < .7 else M["wood_dark"])
        z1 = ztop(y + w / 2) - rng.uniform(0, .06)
        z0 = .06 + rng.uniform(0, .04)
        if rng.random() < .06:          # missing / broken board
            z0 = rng.uniform(.6, 1.4)
        E.board("side board", (xs, y + w / 2, z0), (xs, y + w / 2, z1), w - .008, .022, (sgn, 0, 0), mat_, r,
                bev=.004)
        y += w + rng.uniform(.004, .012)
    for z in (.35, 1.3, 2.2):
        E.board("side batten", (xs - sgn * .022, Y0 + .05, z), (xs - sgn * .022, Y1 - .05, z), .07, .022,
                (sgn, 0, 0), M["wood_dark"], r)


def corrugated_side(r, xs, zr, mat_, rng):
    sgn = 1 if xs > 0 else -1
    for i, (yc, wid) in enumerate(((-.62, 1.3), (.6, 1.3))):
        # local x -> world +Y (left wall) or -Y (right wall); top follows the roof slope
        top = (lambda xl, yc=yc: zr(yc + xl) - .07) if sgn < 0 else (lambda xl, yc=yc: zr(yc - xl) - .07)
        o = E.corrugated("side sheet", wid, 3.0, mat_, r, wobble=.006, seed=int(rng.integers(999)),
                         ragged=.01, top=top)
        o.rotation_euler = (0, 0, math.radians(-90 * sgn))
        o.location = (xs + sgn * .005 * i, yc, .06)
    # steel frame inside
    for z in (.4, 1.4, 2.25):
        E.blk("side rail", (xs - sgn * .055 - .02, Y0 + .04, z), (xs - sgn * .055 + .02, Y1 - .04, z + .04),
              M["rust"], r, bev=.003)
        for yy in np.linspace(Y0 + .15, Y1 - .15, 6):
            E.bolt("sheet bolt", (xs - sgn * .016, yy, z + .02), .009, M["rust"], r, axis="X")


def ledge(r, side, kind, rng):
    """Low display ledge along a side wall (inner), y from -0.95 to 0.95."""
    sgn = 1 if side > 0 else -1
    xo, xi = sgn * 2.42, sgn * 2.05
    lo_x, hi_x = min(xo, xi), max(xo, xi)
    if kind == "A":
        for k in range(2):
            y_a, y_b = -.95, .95
            xx0 = lo_x + k * .18
            E.board("ledge board", (xx0 + .09, y_a, .58), (xx0 + .09, y_b, .58), .17, .03, (0, 0, 1), M["wood"], r)
        for yy in (-.85, 0, .85):
            E.blk("ledge leg", (xi - .025, yy - .025, .05), (xi + .025, yy + .025, .565), M["rust"], r, bev=.003)
            E.board("ledge brace", (xi, yy, .3), (xo, yy, .55), .04, .006, (0, 1, 0), M["rust"], r, bev=0)
        top = .595
    elif kind == "B":
        E.blk("ledge cab", (lo_x, -.95, .06), (hi_x, .95, .52), M["creamwood"], r, bev=.01)
        for yy in (-.48, .48):
            E.blk("cab door", (xi - .012, yy - .44, .12),
                  (xi + .012, yy + .44, .48), M["redwood"], r, bev=.006)
            E.blk("cab knob", (xi - .03, yy + sgn * .3 - .015, .40), (xi + .03, yy + sgn * .3 + .015, .43),
                  M["rust"], r, bev=.003)
        E.board("ledge top", ((lo_x + hi_x) / 2, -1.0, .54), ((lo_x + hi_x) / 2, 1.0, .54), .42, .035, (0, 0, 1),
                M["wood_dark"], r, bev=.008)
        top = .5575
    else:
        for z in (.22, .6):
            E.blk("shelf sheet", (lo_x, -.95, z), (hi_x, .95, z + .02), M["galv"], r, bev=.002)
        for yy in (-.95, .95):
            for xx in (lo_x, hi_x - .035):
                E.blk("shelf angle", (xx, yy - .0175, .05), (xx + .035, yy + .0175, .62), M["rust"], r, bev=.002)
        top = .62
    e = m.empty(f"{r.name}.ledge_{'r' if side > 0 else 'l'}", ((lo_x + hi_x) / 2, 0, top), r)
    return e


def wall_shelf(r, side, mat_, z=1.55):
    sgn = 1 if side > 0 else -1
    xw = sgn * 2.44
    xi = sgn * 2.18
    E.board("wall shelf", ((xw + xi) / 2, -.9, z), ((xw + xi) / 2, .9, z), .26, .028, (0, 0, 1), mat_, r)
    for yy in (-.7, .7):
        E.board("shelf bracket", (xw - sgn * .01, yy, z - .2), (xi + sgn * .03, yy, z - .02), .035, .008,
                (0, 1, 0), M["rust"], r, bev=0)
    m.empty(f"{r.name}.shelf_{'r' if side > 0 else 'l'}", ((xw + xi) / 2, 0, z + .014), r)


def corr_roof(r, y_front, y_back, z_front, z_back, mat_, rng, sheets=4):
    """Corrugated roof: ridges run down-slope (along Y). Built as sheets laid across X."""
    run = Vector((0, y_back - y_front, z_back - z_front))
    L = run.length
    slope = math.atan2(z_back - z_front, y_back - y_front)
    sw = (W + .3) / sheets
    for i in range(sheets):
        xc = -(W + .3) / 2 + sw * (i + .5)
        o = E.corrugated("roof sheet", sw + .08, L, mat_, r, pitch=.076, amp=.011, wobble=.008,
                         seed=int(rng.integers(999)), ragged=.012)
        # sheet local: X across, Z along its length, normal -Y. Rotate so length → run, normal → up.
        o.rotation_euler = (math.radians(-90) + slope, 0, 0)
        o.location = (xc, y_front, z_front + .006 * (i % 2))
    return slope


def purlins(r, ys, zf, mat_, size=.05):
    for y in ys:
        z = zf(y)
        E.blk("purlin", (-W / 2, y - size / 2, z - size - .012), (W / 2, y + size / 2, z - .012), mat_, r, bev=.003)


# ---------------------------------------------------------------- stall variants

def stall_a():
    """Rusted iron frame + weathered boards; corrugated galvanised shed roof with striped canvas valance."""
    rng = np.random.default_rng(101)
    r = m.empty("ENV.stall_front_a")
    zf, zb = 3.25, 2.95
    ztop = lambda y: zf + (zb - zf) * (y - Y0) / (Y1 - Y0)
    # floor: plank deck on a concrete plinth
    E.blk("plinth", (-W / 2, Y0, -.05), (W / 2, Y1 + .1, .045), M["concrete"], r, bev=.012, uv=2.0)
    y = Y0 + .01
    while y < Y1:
        w = rng.uniform(.13, .16)
        E.board("deck board", (-W / 2 + .06, y + w / 2, .06), (W / 2 - .06, y + w / 2, .06), w - .008, .03,
                (0, 0, 1), M["wood"] if rng.random() < .8 else M["wood_dark"], r, bev=.004)
        y += w
    # iron frame
    s = .07
    for x in (-W / 2 + s / 2, W / 2 - s / 2):
        for yy in (Y0 + s / 2, Y1 - s / 2):
            E.blk("post", (x - s / 2, yy - s / 2, .045), (x + s / 2, yy + s / 2, ztop(yy)), M["rust"], r, bev=.004)
    E.blk("header beam", (-W / 2, Y0, OPEN_TOP), (W / 2, Y0 + .08, OPEN_TOP + .14), M["rust"], r, bev=.004)
    E.blk("top beam", (-W / 2, Y0, zf - .1), (W / 2, Y0 + .08, zf - .02), M["rust"], r, bev=.004)
    E.blk("back beam", (-W / 2, Y1 - .08, zb - .1), (W / 2, Y1, zb - .02), M["rust"], r, bev=.004)
    for x in (-1.3, 1.3):     # header hangers
        E.blk("hanger", (x - .02, Y0, OPEN_TOP + .14), (x + .02, Y0 + .04, zf - .1), M["rust"], r, bev=.002)
    # front fascia boards between header and top beam
    for i, z in enumerate(np.arange(OPEN_TOP + .15, zf - .12, .16)):
        E.board("fascia board", (-W / 2 + .05, Y0 + .1, z + .07), (W / 2 - .05, Y0 + .1, z + .07), .15, .022,
                (0, -1, 0), M["wood"] if i % 3 else M["teal"], r)
    # side walls
    plank_side(r, -W / 2 + .03, ztop, rng)
    plank_side(r, W / 2 - .03, ztop, rng)
    # back wall: dark horizontal boards around the door
    yb = Y1 - .03
    E.blk("back backing L", (-W / 2, yb + .02, 0), (-DOOR_W / 2 - .1, yb + .06, zb), M["dark"], r, bev=0)
    E.blk("back backing R", (DOOR_W / 2 + .1, yb + .02, 0), (W / 2, yb + .06, zb), M["dark"], r, bev=0)
    E.blk("back backing T", (-DOOR_W / 2 - .1, yb + .02, DOOR_H + .1), (DOOR_W / 2 + .1, yb + .06, zb), M["dark"], r,
          bev=0)
    z = .07
    while z < zb - .05:
        w = rng.uniform(.13, .16)
        for (xa, xb) in ((-W / 2 + .08, -DOOR_W / 2 - .1), (DOOR_W / 2 + .1, W / 2 - .08)) if z < DOOR_H + .1 else \
                ((-W / 2 + .08, W / 2 - .08),):
            if rng.random() < .04:
                continue
            E.board("back board", (xa, yb, z + w / 2), (xb, yb, z + w / 2), w - .01, .022, (0, -1, 0),
                    M["wood_dark"] if rng.random() < .75 else M["wood"], r)
        z += w
    door_casing(r, M["wood_dark"], yb - .01)
    interior_box(r, yb + .06, rng)
    bead_curtain(r, yb - .04, rng)
    # display ledges + wall shelves
    ledge(r, -1, "A", rng); ledge(r, 1, "A", rng)
    wall_shelf(r, -1, M["wood"]); wall_shelf(r, 1, M["wood"])
    # roof: purlins + corrugated galvanised sheets (overhang .35 front, .15 back)
    yf_, yb_ = Y0 - .35, Y1 + .15
    zr = lambda y: zf + (zb - zf) * (y - Y0) / (Y1 - Y0)
    purlins(r, (Y0 + .04, -.4, .4, Y1 - .04), zr, M["rust"])
    corr_roof(r, yf_, yb_, zr(yf_) + .01, zr(yb_) + .01, M["galv"], rng)
    # striped canvas thrown over the front of the roof, hanging as a sagging valance
    def fn(u, v):
        x = -W / 2 - .12 + u * (W + .24)
        sag = .05 * abs(math.sin(u * math.pi * 3))
        wav = .015 * math.sin(u * 37) + .01 * math.sin(u * 91)
        if v < .55:               # lying on the roof
            t = v / .55
            yy = -.5 + (yf_ - .02 + .5) * t
            zz = zr(yy) + .03 + .01 * math.sin(u * 23)
        else:                     # draping down the front
            t = (v - .55) / .45
            yy = yf_ - .04 - .06 * t - .03 * math.sin(t * math.pi)
            ragged = .05 * (math.sin(u * 61) * .5 + .5) * t * t
            zz = zr(yf_) + .03 - t * (.62 + sag) - ragged + wav * t
        return (x, yy, zz)
    E.surface("roof canvas", 60, 12, fn, M["tarp_grey"], r, uvscale=((W + .24) / 1.6, 1.6 / 1.6))
    # hooks rail across the front for hanging goods
    E.rod("hook rail", (-2.2, Y0 + .25, 2.2), (2.2, Y0 + .25, 2.2), .011, M["rust"], r)
    for x in np.linspace(-2.0, 2.0, 9):
        E.m.tube("s hook", [(x, Y0 + .25, 2.215), (x + .012, Y0 + .25, 2.17), (x, Y0 + .25, 2.12)], .003,
                 M["rust"], r, res=3)
    # electric conduit + junction box
    E.rod("conduit", (-2.4, Y0 + .1, OPEN_TOP + .2), (2.4, Y0 + .1, OPEN_TOP + .2), .012, M["grey_metal"], r)
    E.blk("junction box", (-2.25, Y0 + .1, OPEN_TOP + .12), (-2.05, Y0 + .18, OPEN_TOP + .32), M["grey_metal"], r,
          bev=.005)
    m.empty(f"{r.name}.sign", SIGN_LOC, r)
    m.empty(f"{r.name}.lamp", (0, -.3, zr(-.3) - .07), r)
    m.empty(f"{r.name}.door", (0, Y1, 0), r)
    return r


def stall_b():
    """Plaster walls + painted wood front, flat roof with fascia and a rolled canvas blind, glazed doors."""
    rng = np.random.default_rng(202)
    r = m.empty("ENV.stall_front_b")
    H = 3.0
    E.blk("slab", (-W / 2, Y0 - .02, -.05), (W / 2, Y1 + .1, .06), M["concrete"], r, bev=.015, uv=2.0)
    # plaster side walls with painted pilasters, skirting, conduit
    for sgn in (-1, 1):
        x_out, x_in = sgn * W / 2, sgn * (W / 2 - .16)
        lo, hi = min(x_out, x_in), max(x_out, x_in)
        E.blk("plaster side", (lo, Y0 + .14, .06), (hi, Y1, H), M["plaster"], r, bev=.01, uv=1.6)
        E.blk("pilaster", (lo - .01, Y0, .06), (hi + .01, Y0 + .16, OPEN_TOP), M["redwood"], r, bev=.008)
        E.blk("skirting", (x_in - sgn * .015 - .01, Y0 + .16, .06), (x_in - sgn * .015 + .01, Y1 - .02, .2),
              M["redwood"], r, bev=.004)
        E.rod("wall conduit", (x_in - sgn * .03, Y0 + .3, 2.5), (x_in - sgn * .03, Y1 - .1, 2.5), .011,
              M["grey_metal"], r)
        for yy in np.linspace(Y0 + .4, Y1 - .2, 5):
            E.blk("clip", (x_in - sgn * .03 - .015, yy - .01, 2.48), (x_in - sgn * .03 + .015, yy + .01, 2.52),
                  M["rust"], r, bev=0)
        # glazed door leaf folded back against the side wall (inside, front)
        xd = x_in - sgn * .05
        dw = .72
        frame = M["redwood"]
        E.blk("door stile a", (xd - .02, Y0 + .2, .1), (xd + .02, Y0 + .27, 2.2), frame, r, bev=.005)
        E.blk("door stile b", (xd - .02, Y0 + .2 + dw - .07, .1), (xd + .02, Y0 + .2 + dw, 2.2), frame, r, bev=.005)
        for zz in (.1, .8, 1.5, 2.13):
            E.blk("door rail", (xd - .02, Y0 + .2, zz), (xd + .02, Y0 + .2 + dw, zz + .08), frame, r, bev=.005)
        E.blk("door panel", (xd - .012, Y0 + .25, .18), (xd + .012, Y0 + .2 + dw - .05, .8), M["creamwood"], r,
              bev=.004)
        for zz in ((.88, 1.5), (1.58, 2.13)):
            E.m.plane("door glass", (xd, Y0 + .2 + dw / 2, (zz[0] + zz[1]) / 2), (zz[1] - zz[0], dw - .14),
                      M["pvc"], r, rot=(0, math.radians(90), 0))
        E.rod("door bar", (xd, Y0 + .2 + dw / 2, .88), (xd, Y0 + .2 + dw / 2, 2.13), .006, frame, r)
    # header + fascia
    E.blk("header", (-W / 2, Y0, OPEN_TOP), (W / 2, Y0 + .16, OPEN_TOP + .18), M["redwood"], r, bev=.008)
    E.blk("fascia", (-W / 2 - .03, Y0 - .03, OPEN_TOP + .18), (W / 2 + .03, Y0 + .03, H + .08), M["creamwood"], r,
          bev=.008)
    for z in (OPEN_TOP + .2, H + .02):
        E.blk("fascia trim", (-W / 2 - .05, Y0 - .06, z), (W / 2 + .05, Y0 - .02, z + .05), M["redwood"], r,
              bev=.006)
    # roof slab (felt) with parapet lip
    E.blk("roof slab", (-W / 2 - .05, Y0 - .03, H), (W / 2 + .05, Y1 + .12, H + .1), M["concrete"], r, bev=.01, uv=2.0)
    E.blk("parapet", (-W / 2 - .05, Y0 - .03, H + .1), (W / 2 + .05, Y0 + .08, H + .2), M["concrete"], r, bev=.01, uv=2.0)
    # ceiling boards under the roof
    y = Y0 + .17
    while y < Y1 - .05:
        E.board("ceiling board", (-W / 2 + .16, y + .07, H - .015), (W / 2 - .16, y + .07, H - .015), .135, .02,
                (0, 0, -1), M["wood"], r)
        y += .14
    for yy in (Y0 + .5, .2, Y1 - .4):
        E.blk("ceiling joist", (-W / 2 + .16, yy - .04, H - .14), (W / 2 - .16, yy + .04, H - .025), M["wood_dark"],
              r, bev=.006)
    # rolled canvas blind under the header
    E.m.cyl("blind roll", (0, Y0 - .1, OPEN_TOP + .05), .075, W - .5, M["canvas_plain"], r, axis="X", verts=16)
    for x in (-1.6, 0, 1.6):
        E.m.torus("blind strap", (x, Y0 - .1, OPEN_TOP + .05), .082, .006, M["rope"], r, axis="X", seg=12)
        E.rod("blind hook", (x, Y0 - .02, OPEN_TOP + .18), (x, Y0 - .1, OPEN_TOP + .14), .005, M["rust"], r)
    # gutter + downpipe on the left front corner
    E.m.cyl("gutter", (0, Y0 - .1, H + .02), .05, W + .1, M["galv"], r, axis="X", verts=12)
    E.rod("downpipe", (-W / 2 - .02, Y0 - .1, H), (-W / 2 - .02, Y0 - .1, .3), .035, M["galv"], r, verts=10)
    E.rod("downpipe shoe", (-W / 2 - .02, Y0 - .1, .3), (-W / 2 - .02, Y0 - .3, .1), .035, M["galv"], r, verts=10)
    # back wall plaster around the door + meter box
    yb = Y1
    E.blk("back L", (-W / 2, yb, 0.06), (-DOOR_W / 2 - .1, yb + .15, H), M["plaster"], r, bev=.01, uv=1.6)
    E.blk("back R", (DOOR_W / 2 + .1, yb, .06), (W / 2, yb + .15, H), M["plaster"], r, bev=.01, uv=1.6)
    E.blk("back T", (-DOOR_W / 2 - .1, yb, DOOR_H + .1), (DOOR_W / 2 + .1, yb + .15, H), M["plaster"], r, bev=.01,
          uv=1.0)
    E.blk("back skirting", (-W / 2 + .16, yb - .02, .06), (-DOOR_W / 2 - .1, yb, .2), M["redwood"], r, bev=.004)
    E.blk("back skirting", (DOOR_W / 2 + .1, yb - .02, .06), (W / 2 - .16, yb, .2), M["redwood"], r, bev=.004)
    E.blk("meter box", (-2.0, yb - .12, 1.7), (-1.6, yb, 2.15), M["grey_metal"], r, bev=.008)
    E.blk("meter window", (-1.92, yb - .125, 1.9), (-1.68, yb - .11, 2.05), M["black"], r, bev=.002)
    E.rod("meter cable", (-1.8, yb - .06, 2.15), (-1.8, yb - .06, H - .02), .012, M["black"], r)
    door_casing(r, M["redwood"], yb)
    E.blk("door step", (-DOOR_W / 2 - .1, yb - .3, 0), (DOOR_W / 2 + .1, yb, .1), M["concrete"], r, bev=.012)
    interior_box(r, yb + .15, rng)
    canvas_flap(r, yb - .01, rng)
    ledge(r, -1, "B", rng); ledge(r, 1, "B", rng)
    wall_shelf(r, -1, M["creamwood"], 1.6); wall_shelf(r, 1, M["creamwood"], 1.6)
    m.empty(f"{r.name}.sign", SIGN_LOC, r)
    m.empty(f"{r.name}.lamp", (0, -.2, H - .14), r)
    m.empty(f"{r.name}.door", (0, Y1, 0), r)
    return r


def stall_c():
    """Corrugated sheet metal on a steel frame, rolling-shutter box, rusty shed roof, PVC strip curtain."""
    rng = np.random.default_rng(303)
    r = m.empty("ENV.stall_front_c")
    zf, zb = 3.4, 3.1
    zr = lambda y: zf + (zb - zf) * (y - Y0) / (Y1 - Y0)
    E.blk("slab", (-W / 2, Y0 - .02, -.05), (W / 2, Y1 + .1, .05), M["concrete"], r, bev=.015, uv=2.0)
    E.blk("shutter sill", (-W / 2 + .1, Y0 - .02, .05), (W / 2 - .1, Y0 + .04, .062), M["rust"], r, bev=.002)
    s = .08
    for x in (-W / 2 + s / 2, W / 2 - s / 2):
        for yy in (Y0 + s / 2, Y1 - s / 2):
            E.blk("post", (x - s / 2, yy - s / 2, .05), (x + s / 2, yy + s / 2, zr(yy)), M["rust"], r, bev=.004)
        # shutter guide channel on the front posts
        E.blk("guide", (x - .03, Y0 - .03, .05), (x + .03, Y0, 2.22), M["galv"], r, bev=.002)
    corrugated_side(r, -W / 2 + .01, zr, M["sheet_blue"], rng)
    corrugated_side(r, W / 2 - .01, zr, M["sheet_blue"], rng)
    # shutter housing (rounded box) + exposed bottom bar of the raised shutter
    E.blk("shutter box", (-W / 2 + .02, Y0 - .32, 2.22), (W / 2 - .02, Y0 + .02, 2.5), M["sheet_oxide"], r, bev=.03)
    E.m.cyl("shutter drum", (0, Y0 - .15, 2.36), .15, W - .06, M["sheet_oxide"], r, axis="X", verts=24)
    for k in range(3):
        E.blk("shutter slat", (-W / 2 + .1, Y0 - .02, 2.17 - k * .05), (W / 2 - .1, Y0 + .0, 2.21 - k * .05),
              M["galv"], r, bev=.006)
    E.blk("shutter bar", (-W / 2 + .1, Y0 - .03, 2.04), (W / 2 - .1, Y0 + .01, 2.075), M["rust"], r, bev=.004)
    for x in (-1.2, 1.2):
        E.m.tube("shutter handle", [(x - .06, Y0 - .03, 2.06), (x, Y0 - .07, 2.03), (x + .06, Y0 - .03, 2.06)],
                 .007, M["rust"], r, res=4)
    # fascia above the shutter: horizontal corrugated sheet
    o = E.corrugated("fascia sheet", zf - 2.5, W + .04, M["sheet_oxide"], r, wobble=.004, seed=7)
    o.rotation_euler = (0, math.radians(90), 0)      # ridges run horizontally
    o.location = (-W / 2 - .02, Y0 - .06, (2.5 + zf) / 2)
    # back wall: green corrugated with a steel door frame
    yb = Y1
    for (xc, wd, z0, ht) in ((-1.6, 1.8, .05, zb - .1), (1.6, 1.8, .05, zb - .1),
                             (0, DOOR_W + .25, DOOR_H + .08, zb - DOOR_H - .15)):
        o = E.corrugated("back sheet", wd, ht, M["sheet_green"], r, wobble=.005, seed=int(rng.integers(999)))
        o.location = (xc, yb, z0)
    for z in (.4, 1.4, 2.3):
        E.blk("back rail", (-W / 2, yb + .03, z), (W / 2, yb + .07, z + .05), M["rust"], r, bev=.003)
    door_casing(r, M["rust"], yb - .02, depth=.05, w=.07)
    interior_box(r, yb + .06, rng)
    strip_curtain(r, yb - .05, rng)
    # roof
    yf_, yb_ = Y0 - .3, Y1 + .15
    purlins(r, (Y0 + .04, -.4, .4, Y1 - .04), zr, M["rust"], .06)
    corr_roof(r, yf_, yb_, zr(yf_) + .01, zr(yb_) + .01, M["sheet_oxide"], rng, sheets=5)
    ledge(r, -1, "C", rng); ledge(r, 1, "C", rng)
    wall_shelf(r, -1, M["galv"], 1.5); wall_shelf(r, 1, M["galv"], 1.5)
    # cable run + switch box down the right post, hanging loose loop
    E.m.tube("cable run", [(2.3, Y0 + .05, 2.6), (1.0, Y0 + .08, 2.55), (-.5, Y0 + .08, 2.62), (-2.3, Y0 + .05, 2.6)],
             .009, M["black"], r, res=4)
    E.m.tube("cable drop", [(2.4, Y0 + .05, 2.6), (2.38, Y0 + .1, 1.8), (2.37, Y0 + .1, 1.35)], .009, M["black"], r,
             res=4)
    E.blk("switch box", (2.3, Y0 + .08, 1.15), (2.44, Y0 + .16, 1.35), M["grey_metal"], r, bev=.006)
    m.empty(f"{r.name}.sign", SIGN_LOC, r)
    m.empty(f"{r.name}.lamp", (0, -.3, zr(-.3) - .08), r)
    m.empty(f"{r.name}.door", (0, Y1, 0), r)
    return r


# ---------------------------------------------------------------- signboard

def signboard():
    r = m.empty("ENV.signboard")
    w, h = 1.5, .75
    E.blk("sign back", (-w / 2, .0, 0), (w / 2, .03, h), M["wood_dark"], r, bev=.006)
    fw = .055
    for (a, b) in (((-w / 2, 0), (w / 2, 0)), ((-w / 2, h), (w / 2, h))):
        E.board("sign frame h", (a[0], -.012, a[1] + (fw / 2 if a[1] == 0 else -fw / 2)),
                (b[0], -.012, b[1] + (fw / 2 if b[1] == 0 else -fw / 2)), fw, .03, (0, -1, 0), M["redwood"], r,
                bev=.006)
    for x in (-w / 2 + fw / 2, w / 2 - fw / 2):
        E.board("sign frame v", (x, -.013, fw), (x, -.013, h - fw), fw, .028, (0, -1, 0), M["redwood"], r, bev=.006)
    face = E.m.plane("ENV.signboard.face", (0, -.004, h / 2), (w - 2 * fw + .01, h - 2 * fw + .01), M["enamel_sign"],
                     r, rot=(math.radians(90), 0, 0))
    face.name = "ENV.signboard.face"
    for x in (-w / 2 + .03, w / 2 - .03):
        for z in (.03, h - .03):
            E.bolt("sign screw", (x, -.03, z), .007, M["rust"], r)
    # hanging hardware: eye bolts on top, chains to a wall bar with two brackets
    for x in (-.55, .55):
        E.lathe("eye", [(.012, -.004), (.018, 0), (.012, .004)], M["rust"], r, segs=10, loc=(x, .015, h + .02),
                squash=(1, .4))
        E.rod("eye shank", (x, .015, h), (x, .015, h + .008), .004, M["rust"], r)
        E.chain("sign chain", (x, .015, h + .03), (x * .95, .05, h + .24), M["rust"], r)
        E.board("wall bracket", (x * .95, .05, h + .25), (x * .95, .2, h + .25), .03, .006, (0, 0, 1), M["rust"], r,
                bev=0)
        E.board("bracket brace", (x * .95, .19, h + .12), (x * .95, .1, h + .245), .02, .005, (1, 0, 0), M["rust"], r,
                bev=0)
    E.rod("hang bar", (-.62, .05, h + .25), (.62, .05, h + .25), .009, M["rust"], r)
    return r


# ---------------------------------------------------------------- awnings

def awning(name, mat_, style, seed):
    """Origin = centre of the wall-mount line. Projects to -Y, droops down (z<0)."""
    rng = np.random.default_rng(seed)
    r = m.empty(name)
    w, proj, drop = 5.0, 1.6, .5
    val = .26 if style != "tarp" else .32
    nsc = 12

    def top(u, t):
        x = -w / 2 + u * w
        sag = (.07 * abs(math.sin(u * math.pi * 2)) + .025) * math.sin(math.pi * min(t, 1)) ** .8
        if style == "tarp":
            sag = (.12 * abs(math.sin(u * math.pi * 2 + .3)) + .05) * math.sin(math.pi * min(t, 1)) ** .7
        wr = .006 * math.sin(u * 47 + t * 5) + .004 * math.sin(u * 113)
        return (x, -proj * t, -drop * t - sag + wr)

    def fn(u, v):
        if v <= .8:
            return top(u, v / .8)
        t = (v - .8) / .2
        x, y, z = top(u, 1.0)
        if style == "tarp":
            edge = val * (.7 + .3 * math.sin(u * 9 + 1) * math.sin(u * 23)) + (.15 if u > .93 else 0) * (u - .93) / .07
        else:
            s = (u * nsc) % 1
            edge = val - .09 + .09 * math.sqrt(max(0, 1 - (2 * s - 1) ** 2))
        flare = .04 * t * t
        return (x + .005 * math.sin(t * 9 + u * 30), y - flare - .01 * math.sin(u * 60) * t, z - edge * t)
    nu = nsc * 10
    # UV: u along width (m / 2.0), v ≈ arc length
    E.surface(f"{name} fabric", nu, 22, fn, mat_, r,
              uvfn=lambda u, v: (u * w / 2.0, (min(v, .8) / .8 * 1.7 + max(0, v - .8) / .2 * val) / 2.0))
    # binding hem along the front edge + frame
    E.m.tube("hem cord", [top(u, 1.0) for u in np.linspace(0, 1, 13)], .008, mat_, r, res=3)
    E.rod("wall rail", (-w / 2, .0, -.03), (w / 2, .0, -.03), .022, M["rust"], r, verts=10)
    E.rod("front bar", (-w / 2 + .05, -proj + .02, -drop - .06), (w / 2 - .05, -proj + .02, -drop - .06), .016,
          M["rust"], r, verts=8)
    for x in (-w / 2 + .1, 0, w / 2 - .1):
        E.rod("arm", (x, .0, -.85), (x, -proj + .03, -drop - .07), .014, M["rust"], r, verts=8)
        E.blk("arm plate", (x - .04, 0, -.92), (x + .04, .015, -.78), M["rust"], r, bev=.002)
        E.blk("rail bracket", (x - .03, 0, -.08), (x + .03, .02, .02), M["rust"], r, bev=.002)
    if style == "tarp":
        for x in (-w / 2 + .05, w / 2 - .05):
            E.m.tube("tie rope", [(x, -proj - .02, -drop - .25), (x + .02, -proj - .1, -drop - .5),
                                  (x - .03, -proj - .12, -drop - .8)], .006, M["rope"], r, res=3)
        for u in np.linspace(.05, .95, 7):
            x, y, z = top(u, 1)
            E.lathe("eyelet", [(.008, -.002), (.012, 0), (.008, .002)], M["galv"], r, segs=8, loc=(x, y - .005, z - .03),
                    squash=(1, .3))
    return r


# ---------------------------------------------------------------- utility pole

def pole_wires():
    rng = np.random.default_rng(404)
    r = m.empty("ENV.pole_wires")
    E.lathe("pole shaft", [(.135, 0), (.13, .4), (.105, 6.0), (.06, 6.04), (0, 6.06)], M["rust_red"], r, segs=14,
            uvsize=.7)
    E.lathe("pole collar", [(0, 0), (.24, 0), (.24, .18), (.16, .26), (.13, .27)], M["concrete"], r, segs=14)
    for z in (1.85, 2.6):
        rz = .131 - (z - .4) * .0045
        E.lathe("band", [(rz, -.018), (rz + .003, 0), (rz, .018)], M["galv"], r, segs=14, loc=(0, 0, z))
    # torn poster scraps (blank, faded) wrapped on the pole
    for (z0, hgt, a0, span) in ((1.45, .42, -1.9, 1.3), (2.0, .3, -1.0, .9), (2.35, .25, -2.6, .8)):
        rad = .128 - (z0 - .4) * .0045 + .003

        def fn(u, v, z0=z0, hgt=hgt, a0=a0, span=span, rad=rad):
            a = a0 + u * span
            tear = .05 * (math.sin(u * 27) * .5 + .5) * (v < .2)
            return (rad * math.cos(a), rad * math.sin(a), z0 + v * hgt + tear)
        E.surface("poster scrap", 8, 3, fn, M["paper"], r, uvscale=(.4, .4))
    for i, z in enumerate(np.arange(2.3, 5.1, .38)):
        sgn = 1 if i % 2 else -1
        E.rod("step bolt", (0, 0, z), (sgn * .3, 0, z), .011, M["rust"], r, verts=6)
        E.rod("step tip", (sgn * .3, 0, z), (sgn * .3, 0, z + .05), .011, M["rust"], r, verts=6)
    # cross-arm (angle iron) + braces + insulators
    za = 5.55
    E.blk("crossarm v", (-.95, -.15, za - .065), (.95, -.143, za), M["rust"], r, bev=.002)
    E.blk("crossarm h", (-.95, -.15, za - .007), (.95, -.085, za), M["rust"], r, bev=.002)
    E.blk("arm clamp", (-.16, -.15, za - .12), (.16, -.085, za + .03), M["rust"], r, bev=.004)
    for sgn in (-1, 1):
        E.board("brace", (sgn * .1, -.11, za - .55), (sgn * .7, -.13, za - .06), .045, .006, (0, 1, 0), M["rust"], r,
                bev=0)
    ins_x = (-.82, -.38, .38, .82)
    prof = [(.0, 0), (.018, 0), (.018, .03), (.055, .045), (.02, .06), (.05, .075), (.02, .09), (.04, .105),
            (.022, .125), (.0, .13)]
    tops = []
    for x in ins_x:
        E.rod("pin", (x, -.118, za), (x, -.118, za + .03), .01, M["galv"], r)
        E.lathe("insulator", prof, M["ceramic"], r, segs=12, loc=(x, -.118, za + .02))
        tops.append((x, -.118, za + .14))
    # transformer can on a bracket
    E.blk("tx bracket", (-.05, -.33, 4.55), (.05, -.12, 4.62), M["rust"], r, bev=.003)
    tprof = [(0, 0), (.2, 0), (.21, .02), (.21, .62), (.19, .66), (.12, .7), (0, .71)]
    E.lathe("transformer", tprof, M["grey_metal"], r, segs=20, loc=(0, -.42, 4.0))
    for k in range(6):
        a = k / 6 * 2 * math.pi
        E.blk("tx fin", (math.cos(a) * .21 - .01, -.42 + math.sin(a) * .21 - .01, 4.08),
              (math.cos(a) * .21 + .01, -.42 + math.sin(a) * .21 + .01, 4.55), M["grey_metal"], r, bev=0)
    for x in (-.08, .08):
        E.lathe("bushing", prof, M["ceramic"], r, segs=10, loc=(x, -.42, 4.7))
        E.m.tube("tx lead", [(x, -.42, 4.83), (x * 2, -.3, 5.2), (x * 3, -.12, 5.67)], .006, M["black"], r, res=4)

    def half_span(p, sgn, sag, rad, matx, ylat=0.0):
        p = Vector(p)
        pts = []
        for i in range(7):
            t = i / 6
            pts.append((p.x + (sgn * 5.0 - p.x) * t, p.y + ylat * t, p.z - sag * (1 - (1 - t) ** 2)))
        E.m.tube("line", pts, rad, matx, r, res=3)
    for x, y, z in tops:
        for sgn in (-1, 1):
            half_span((x, y, z), sgn, .32, .0065, M["black"])
    # telecom bundle (lower, thicker, saggier) + coil + service drop toward a stall
    E.blk("cable clamp", (-.06, .1, 4.68), (.06, .17, 4.78), M["galv"], r, bev=.004)
    for k, dy in enumerate((.14, .17)):
        for sgn in (-1, 1):
            half_span((0, dy, 4.72 - k * .05), sgn, .55 + .1 * k, .011, M["black"], ylat=.05 * k)
    for k in range(3):
        E.m.torus("cable coil", (.02 * k, .2, 4.2 - k * .02), .2 - k * .015, .007, M["black"], r, axis="Y", seg=14)
    E.m.tube("service drop", [(0, .16, 4.6), (.1, -.6, 3.9), (.3, -1.6, 3.55), (.4, -2.4, 3.5)], .008, M["black"], r,
             res=5)
    E.blk("junction", (-.09, .12, 3.0), (.09, .22, 3.25), M["grey_metal"], r, bev=.008)
    E.m.tube("junction lead", [(0, .17, 3.25), (.02, .2, 3.8), (0, .16, 4.6)], .008, M["black"], r, res=3)
    return r


# ---------------------------------------------------------------- bulb string

def bulb_string():
    r = m.empty("ENV.bulb_string")
    pts = E.catenary((-2.5, 0, 0), (2.5, 0, 0), .32, 12)
    E.m.tube("bulb cable", pts, .0045, M["black"], r, res=4)
    gprof = [(.012, 0), (.013, -.008), (.022, -.02), (.031, -.04), (.032, -.055), (.026, -.07), (.014, -.08), (0, -.083)]
    for i in range(10):
        t = (i + .5) / 10
        x = -2.5 + 5 * t
        z = -.32 * 4 * t * (1 - t)
        drop = .05 + .02 * (i % 3)
        E.rod("drop cord", (x, 0, z), (x, 0, z - drop), .003, M["black"], r, verts=6)
        zs = z - drop
        E.m.cyl("socket", (x, 0, zs - .025), .016, .05, M["black"], r, verts=10, bev=0)
        E.lathe("bulb glass", gprof, M["glass_bulb"], r, segs=10, loc=(x, 0, zs - .05))
        E.rod("filament stem", (x, 0, zs - .055), (x, 0, zs - .085), .0015, M["filament"], r, verts=4)
        E.m.tube("filament coil", [(x - .008, 0, zs - .09), (x - .004, .002, zs - .1), (x + .004, -.002, zs - .1),
                                   (x + .008, 0, zs - .09)], .0012, M["filament"], r, res=3)
    return r


# ---------------------------------------------------------------- props

def umbrella():
    r = m.empty("ENV.umbrella_market")
    cm = M["canvas_red"]
    E.lathe("umb base", [(0, 0), (.26, 0), (.26, .03), (.2, .07), (.06, .1), (.05, .16), (.0, .16)], M["rust"], r,
            segs=20)
    E.rod("umb pole", (0, 0, .1), (0, 0, 2.15), .019, M["cream_metal"], r, verts=10)
    R, zr_, za = 1.12, 1.82, 2.12
    ribs = 8

    def fn(u, v):
        a = u * 2 * math.pi
        k = (u * ribs) % 1
        bil = math.sin(math.pi * k)
        rad = R * v
        z = za - (za - zr_) * (v ** 1.25) - .06 * bil * v
        rad *= 1 - .03 * bil
        return (rad * math.cos(a), rad * math.sin(a), z)
    E.surface("umb canopy", ribs * 6, 8, fn, cm, r, uvfn=lambda u, v: (u * 3.4, v * 1.1))

    def val(u, v):
        a = u * 2 * math.pi
        k = (u * ribs) % 1
        bil = math.sin(math.pi * k)
        s = (u * ribs * 2) % 1
        edge = .16 - .06 * (1 - math.sqrt(max(0, 1 - (2 * s - 1) ** 2)))
        z0 = zr_ - .06 * bil
        rad = R * (1 - .03 * bil) + .01 * v
        return (rad * math.cos(a), rad * math.sin(a), z0 - edge * v)
    E.surface("umb valance", ribs * 12, 2, val, cm, r, uvfn=lambda u, v: (u * 3.4, v * .2))
    for k in range(ribs):
        a = (k + .0) / ribs * 2 * math.pi
        tip = (R * .98 * math.cos(a), R * .98 * math.sin(a), zr_ - .015)
        E.rod("rib", (0, 0, za - .02), tip, .006, M["rust"], r, verts=5)
        E.rod("stretcher", (0, 0, 1.55), (R * .5 * math.cos(a), R * .5 * math.sin(a), za - .19), .005, M["rust"], r,
              verts=5)
    E.m.cyl("runner", (0, 0, 1.56), .028, .09, M["rust"], r, verts=10)
    E.lathe("finial", [(.0, 0), (.03, 0), (.035, .03), (.02, .06), (0, .08)], M["rust"], r, segs=10, loc=(0, 0, za))
    return r


def table_round():
    r = m.empty("ENV.table_round")
    E.lathe("table top", [(0, .715), (.30, .715), (.32, .72), (.325, .735), (.315, .745), (0, .745)], M["rust_red"], r,
            segs=36, uvsize=.3)
    E.lathe("pedestal", [(.055, .05), (.04, .1), (.028, .2), (.026, .62), (.04, .67), (.09, .71), (0, .713)],
            M["rust"], r, segs=14)
    for k in range(3):
        a = k / 3 * 2 * math.pi + .3
        c, s = math.cos(a), math.sin(a)
        E.m.tube("foot", [(c * .03, s * .03, .1), (c * .14, s * .14, .07), (c * .27, s * .27, .025)], .016, M["rust"],
                 r, res=4)
        E.m.cyl("foot pad", (c * .27, s * .27, .012), .022, .024, M["black"], r, verts=8)
    return r


def chair_folding():
    r = m.empty("ENV.chair_folding")
    fm = M["cream_metal"]
    tr = .011
    # rear legs/back uprights (tilted)
    for x in (-.2, .2):
        E.rod("back leg", (x, .2, 0), (x, .1, .86), tr, fm, r, verts=8)
        E.rod("front leg", (x, -.22, 0), (x, .12, .44), tr, fm, r, verts=8)
        E.rod("seat rail", (x, -.2, .44), (x, .17, .45), tr, fm, r, verts=8)
        E.m.cyl("foot cap", (x, .2, .01), .014, .02, M["black"], r, verts=8)
        E.m.cyl("foot cap", (x, -.22, .01), .014, .02, M["black"], r, verts=8)
        E.bolt("pivot", (x + (.014 if x > 0 else -.014), .1, .3), .012, M["rust"], r, axis="X")
    E.rod("front stretcher", (-.2, -.2, .1), (.2, -.2, .1), tr * .8, fm, r, verts=8)
    E.rod("rear stretcher", (-.2, .18, .2), (.2, .18, .2), tr * .8, fm, r, verts=8)
    for i in range(5):
        y = -.19 + i * .084
        E.board("seat slat", (-.215, y, .462), (.215, y, .466), .07, .016, (0, 0, 1), M["wood"], r, bev=.004)
    for i in range(3):
        z = .62 + i * .09
        y = .2 - (z / .86) * .1 - .012
        E.board("back slat", (-.215, y, z), (.215, y, z), .07, .016, (0, -1, -.12), M["wood"], r, bev=.004)
    return r


def crate_wood(name="ENV.crate_wood", seed=5, size=(.56, .38, .3), parent=None, loc=(0, 0, 0), rotz=0.0):
    rng = np.random.default_rng(seed)
    r = m.empty(name, loc, parent, rot=(0, 0, rotz))
    w, d, h = size
    t = .014
    mats = [M["wood"], M["wood"], M["wood_dark"]]
    for k, zc in enumerate((h * .22, h * .62)):
        for sgn in (-1, 1):
            E.board("crate side", (-w / 2 + .02, sgn * (d / 2 - t / 2), zc), (w / 2 - .02, sgn * (d / 2 - t / 2), zc),
                    h * .32, t, (0, sgn, 0), mats[int(rng.integers(3))], r, bev=.003)
    for sgn in (-1, 1):
        E.board("crate end", (sgn * (w / 2 - t / 2), -d / 2 + .01, h * .28), (sgn * (w / 2 - t / 2), d / 2 - .01, h * .28),
                h * .5, t, (sgn, 0, 0), M["wood"], r, bev=.003)
        E.board("crate end top", (sgn * (w / 2 - t / 2), -d / 2 + .01, h * .86), (sgn * (w / 2 - t / 2), d / 2 - .01,
                                                                                  h * .86),
                h * .2, t, (sgn, 0, 0), M["wood"], r, bev=.003)
        for s2 in (-1, 1):
            E.blk("crate post", (sgn * (w / 2 - t) - .012, s2 * (d / 2 - t) - .012, .0),
                  (sgn * (w / 2 - t) + .012, s2 * (d / 2 - t) + .012, h), M["wood_dark"], r, bev=.003)
    for i in range(3):
        y = -d / 2 + .05 + i * (d - .1) / 2
        E.board("crate bottom", (-w / 2 + .01, y, .008), (w / 2 - .01, y, .008), .08, .012, (0, 0, 1), M["wood"], r)
    for k in range(4):
        E.bolt("nail", (-w / 2 + .03 + k * .16, -d / 2 - .001, h * .22), .003, M["rust"], r)
    return r


def crate_metal():
    r = m.empty("ENV.crate_metal")
    w, d, h = .6, .4, .32
    g = M["galv"]
    t = .006
    E.blk("cm bottom", (-w / 2, -d / 2, .015), (w / 2, d / 2, .022), g, r, bev=.002)
    for sgn in (-1, 1):
        E.blk("cm side", (-w / 2, sgn * d / 2 - t / 2, .015), (w / 2, sgn * d / 2 + t / 2, h), g, r, bev=.002)
        E.blk("cm end", (sgn * w / 2 - t / 2, -d / 2, .015), (sgn * w / 2 + t / 2, d / 2, h), g, r, bev=.002)
        for z in (.09, .17):
            E.blk("cm rib", (-w / 2 + .04, sgn * (d / 2 + .004) - .004, z), (w / 2 - .04, sgn * (d / 2 + .004) + .004,
                                                                             z + .018), g, r, bev=.003)
        E.blk("cm handle slot", (sgn * (w / 2 + .002) - .002, -.07, h - .07), (sgn * (w / 2 + .002) + .002, .07,
                                                                                h - .035), M["black"], r, bev=.004)
    pts = [(-w / 2, -d / 2, h), (w / 2, -d / 2, h), (w / 2, d / 2, h), (-w / 2, d / 2, h), (-w / 2, -d / 2, h)]
    for a, b in zip(pts, pts[1:]):
        E.rod("cm rim", a, b, .008, g, r, verts=6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            E.blk("cm foot", (sx * (w / 2 - .04) - .025, sy * (d / 2 - .03) - .015, 0),
                  (sx * (w / 2 - .04) + .025, sy * (d / 2 - .03) + .015, .016), M["rust"], r, bev=.002)
    return r


def bucket_flowers():
    rng = np.random.default_rng(9)
    r = m.empty("ENV.bucket_flowers")
    g = M["galv"]
    prof = [(0, .005), (.125, .005), (.13, .02), (.128, .03), (.155, .27), (.163, .28), (.165, .29), (.158, .292),
            (.15, .28), (.12, .03), (.0, .03)]
    E.lathe("bucket", prof, g, r, segs=28, uvsize=.3)
    for z in (.1, .2):
        rr = .13 + (z - .03) / .24 * .025
        E.lathe("bucket rib", [(rr, z - .008), (rr + .005, z), (rr, z + .008)], g, r, segs=28)
    for sgn in (-1, 1):
        E.blk("ear", (sgn * .158 - .006, -.02, .24), (sgn * .158 + .006, .02, .28), g, r, bev=.002)
    E.m.tube("bail", [(-.165, 0, .26), (-.17, -.1, .33), (-.08, -.2, .36), (.1, -.19, .35), (.17, -.1, .32),
                      (.165, 0, .26)], .004, M["rust"], r, res=4)
    E.m.cyl("water", (0, 0, .24), .15, .004, E.flat("water dark", (.05, .06, .05), 0, .05), r, verts=24, bev=0)
    stem_m = E.flat("stem green", (.24, .32, .12), 0, .8)
    leaf_m = E.flat("leaf green", (.23, .34, .11), 0, .7)
    flw = [E.flat("blossom yellow", (.88, .66, .07), 0, .65), E.flat("blossom deep", (.80, .52, .05), 0, .65)]
    cen = E.flat("blossom centre", (.45, .25, .05), 0, .7)
    def cluster(c, count, spread, rng):
        for b in range(count):
            off = Vector((rng.normal(0, spread), rng.normal(0, spread), rng.normal(0, spread * .7)))
            cc = c + off
            rad = rng.uniform(.009, .016)
            tilt = Vector((rng.normal(0, .3), rng.normal(0, .3), 1)).normalized()
            t1 = tilt.orthogonal().normalized()
            t2 = tilt.cross(t1)
            vs = [tuple(cc + tilt * .003)]
            for p in range(10):
                aa = p / 10 * 2 * math.pi
                rr = rad if p % 2 == 0 else rad * .45
                vs.append(tuple(cc + (t1 * math.cos(aa) + t2 * math.sin(aa)) * rr - tilt * .002 * (p % 2)))
            E.mesh("blossom", vs, [(0, p + 1, (p + 1) % 10 + 1) for p in range(10)], flw[b % 2], r, uv=.05)
    for k in range(10):
        a = k / 10 * 2 * math.pi + rng.uniform(-.25, .25)
        lean = rng.uniform(.06, .26)
        top = Vector((math.cos(a) * lean, math.sin(a) * lean, rng.uniform(.5, .72)))
        base = Vector((math.cos(a) * .04, math.sin(a) * .04, .1))
        mid = base.lerp(top, .5) + Vector((0, 0, .02))
        E.m.tube("stem", [tuple(base), tuple(mid), tuple(top)], .003, stem_m, r, res=3)
        for j in range(3):   # leaves (two-segment, slightly folded)
            p = base.lerp(top, .3 + .15 * j)
            la = a + rng.uniform(-1.8, 1.8)
            d = Vector((math.cos(la), math.sin(la), .25 + .2 * rng.random())) * rng.uniform(.06, .09)
            n = Vector((-math.sin(la), math.cos(la), 0)) * .016
            E.mesh("leaf", [tuple(p), tuple(p + d * .45 + n), tuple(p + d * .45 - n), tuple(p + d)],
                   [(0, 1, 3), (0, 3, 2)], leaf_m, r, uv=.1)
        cluster(top, int(rng.integers(13, 17)), .03, rng)
        for sb in range(1):     # side sprig
            p = base.lerp(top, .7 + .1 * sb)
            sa = a + rng.uniform(-1.2, 1.2)
            q = p + Vector((math.cos(sa) * .06, math.sin(sa) * .06, .05))
            E.m.tube("sprig", [tuple(p), tuple(q)], .002, stem_m, r, res=2)
            cluster(q, 6, .018, rng)
    return r


def garment(name, parent, x, top, length, width, depth, mat_, rng):
    ph = rng.random() * 6

    def fn(u, v):
        a = u * 2 * math.pi
        sh = min(1, v / .07)
        rx = .065 + (width / 2 - .065) * sh ** .5 + .03 * v
        ry = depth / 2 * (.35 + .45 * sh) * (1 + .2 * v)
        fold = .012 * math.sin(a * 6 + v * 4 + ph) * v
        z = top - v * length - .05 * abs(math.cos(a)) * (1 - sh)
        return (x + (ry + fold) * math.sin(a), (rx + fold) * math.cos(a), z)
    # garments hang across the rack (shoulders along Y)
    E.surface(name, 20, 10, fn, mat_, parent, uvfn=lambda u, v: (u * 1.6 / .35, v * length / .35), weld=True)
    for sgn in (-1, 1):
        c0 = Vector((x, sgn * (width / 2 + .01), top - .06))
        c1 = Vector((x + rng.uniform(-.02, .03), sgn * (width / 2 + .03), top - .06 - length * .62))

        def sl(u, v, c0=c0, c1=c1):
            a = u * 2 * math.pi
            c = c0.lerp(c1, v)
            rr = .05 - .01 * v
            return (c.x + rr * math.cos(a), c.y + rr * .8 * math.sin(a), c.z)
        E.surface(name + " sleeve", 8, 5, sl, mat_, parent, uvscale=(1, 2), weld=True)
    E.lathe("collar", [(.07, -.02), (.075, .0), (.06, .02)], mat_, parent, segs=12, loc=(x, 0, top - .005),
            squash=(.6, 1))


def clothes_rack():
    rng = np.random.default_rng(12)
    r = m.empty("ENV.clothes_rack")
    ch = E.mat("rack chrome", "chrome", (.62, .62, .6), 256, 13, metallic=1.0, normal=.3)
    L, H = 1.25, 1.62
    for sgn in (-1, 1):
        x = sgn * L / 2
        E.rod("upright", (x, 0, .08), (x, 0, H), .014, ch, r, verts=10)
        E.rod("base bar", (x, -.24, .08), (x, .24, .08), .014, ch, r, verts=10)
        for sy in (-1, 1):
            E.m.cyl("caster", (x, sy * .22, .035), .03, .025, M["black"], r, axis="X", verts=12, bev=0)
            E.blk("caster fork", (x - .02, sy * .22 - .01, .04), (x + .02, sy * .22 + .01, .075), ch, r, bev=0)
    E.rod("top bar", (-L / 2 - .03, 0, H), (L / 2 + .03, 0, H), .013, ch, r, verts=10)
    E.rod("low bar", (-L / 2, 0, .3), (L / 2, 0, .3), .011, ch, r, verts=8)
    cols = [(.62, .52, .38), (.36, .26, .18), (.44, .44, .42), (.78, .72, .60), (.36, .38, .26), (.22, .25, .32)]
    for i, xc in enumerate(np.linspace(-.48, .48, 6)):
        xc += rng.uniform(-.03, .03)
        gm = E.mat(f"garment {i}", "cloth", cols[i], 256, 200 + i, normal=.4)
        top = H - .09
        E.m.tube("hanger hook", [(xc, 0, top + .02), (xc, 0, H + .045), (xc, .02, H + .03)], .0025, M["galv"], r, res=3)
        E.m.tube("hanger", [(xc, -.2, top - .04), (xc, 0, top + .02), (xc, .2, top - .04)], .004, M["galv"], r, res=3)
        garment(f"garment {i}", r, xc, top, rng.uniform(.7, 1.05), rng.uniform(.4, .46), rng.uniform(.09, .13), gm, rng)
    return r


def stool():
    r = m.empty("ENV.stool")
    E.lathe("stool seat", [(0, .58), (.165, .58), (.17, .595), (.165, .615), (0, .617)], M["wood"], r, segs=24)
    E.lathe("seat ring", [(.12, .55), (.13, .565), (.12, .58)], M["rust"], r, segs=16)
    for k in range(4):
        a = k / 4 * 2 * math.pi + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        E.rod("stool leg", (c * .12, s * .12, .575), (c * .2, s * .2, 0), .011, M["rust"], r, verts=8)
        E.m.cyl("leg cap", (c * .2, s * .2, .008), .014, .016, M["black"], r, verts=8, bev=0)
    E.lathe("foot ring", [(.172, .2), (.18, .21), (.172, .22)], M["rust"], r, segs=20)
    return r


# ---------------------------------------------------------------- ground tile

def ground_tile():
    rng = np.random.default_rng(55)
    r = m.empty("ENV.ground_tile")
    S = 4.0
    ph = rng.random(6) * 6

    def hgt(x, y):
        f = (1 - (abs(x) / 2) ** 6) * (1 - (abs(y) / 2) ** 6)
        b = .004 * math.sin(x * 1.3 + ph[0]) * math.sin(y * 1.1 + ph[1]) + .002 * math.sin(x * 4.1 + ph[2]) * \
            math.sin(y * 3.7 + ph[3])
        dip = -.012 * math.exp(-((x - .7) ** 2 + (y + .9) ** 2) / .35)
        return (b + dip) * f
    E.surface("asphalt", 28, 28, lambda u, v: (-2 + 4 * u, -2 + 4 * v, hgt(-2 + 4 * u, -2 + 4 * v)), M["asphalt"], r,
              uvscale=(1, 1), smooth=True)

    def slab(name, pts, zt, mat_, uvs=1.0):
        n = len(pts)
        verts = [(x, y, zt) for x, y in pts] + [(x, y, -.03) for x, y in pts]
        cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
        verts.append((cx, cy, zt))
        faces = [(2 * n, i, (i + 1) % n) for i in range(n)]
        faces += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        return E.mesh(name, verts, faces, mat_, r, uv=uvs)

    def ragged_rect(x0, y0, x1, y1, step, amp, chip=.0):
        pts = []
        for (a, b) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            k = max(2, int(L / step))
            for i in range(k):
                t = i / k
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                nx, ny = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
                j = rng.normal(0, amp)
                if chip and rng.random() < .12:
                    j -= chip
                pts.append((x + nx * j, y + ny * j))
        return pts
    for (a, b) in (((-2, -2), (2, -2)), ((2, -2), (2, 2)), ((2, 2), (-2, 2)), ((-2, 2), (-2, -2))):
        E.mesh("tile skirt", [(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], -.05), (a[0], a[1], -.05)],
               [(0, 3, 2, 1)], M["asphalt"], r, uv=4.0)
    # utility-cut asphalt patch (darker, newer) and a concrete repair slab with chipped edges
    slab("asphalt patch", ragged_rect(-1.6, .9, .4, 1.45, .12, .012, .03), .005, M["asphalt_patch"], 4.0)
    # crack-seal strip
    pts = [(-1.8, -.4), (-1.1, -.3), (-.6, -.5), (.1, -.2), (.5, -.35)]
    E.m.tube("crack seal", [(x, y, .0) for x, y in pts], .012, E.flat("seal tar", (.05, .05, .05), 0, .3), r, res=3)
    for i in range(14):
        x, y = rng.uniform(-1.9, 1.9), rng.uniform(-1.9, 1.9)
        o = E.m.sphere("pebble", (x, y, .004), rng.uniform(.008, .02), M["concrete"], r, scale=(1, rng.uniform(.6, 1), .5),
                       seg=6, uv=.1)
    # tie the crack-seal tube flat
    return r


# ---------------------------------------------------------------- build all

roots = [
    ground_tile(), stall_a(), stall_b(), stall_c(), signboard(),
    awning("ENV.awning_cloth_red", M["canvas_red"], "scallop", 1),
    awning("ENV.awning_cloth_cream", M["canvas_cream"], "scallop", 2),
    awning("ENV.awning_tarp_yellow", M["tarp_yellow"], "tarp", 3),
    pole_wires(), bulb_string(), umbrella(), table_round(), chair_folding(), crate_wood(), crate_metal(),
    bucket_flowers(), clothes_rack(), stool(),
]
for rt in roots:
    E.finalize(rt, keep={"ENV.signboard.face"})

LABELS = {
    "ENV.ground_tile": ("골목 바닥 4×4 m", ["floor"]),
    "ENV.stall_front_a": ("가게 전면 A — 녹슨 철골·판자", ["floor"]),
    "ENV.stall_front_b": ("가게 전면 B — 회벽·칠한 나무", ["floor"]),
    "ENV.stall_front_c": ("가게 전면 C — 골함석·셔터", ["floor"]),
    "ENV.signboard": ("간판", ["wall"]),
    "ENV.awning_cloth_red": ("빨간 천 차양", ["wall"]),
    "ENV.awning_cloth_cream": ("줄무늬 크림 천 차양", ["wall"]),
    "ENV.awning_tarp_yellow": ("노란 방수포 차양", ["wall"]),
    "ENV.pole_wires": ("전봇대와 전선", ["floor"]),
    "ENV.bulb_string": ("백열전구 줄", ["hang"]),
    "ENV.umbrella_market": ("시장 파라솔", ["floor"]),
    "ENV.table_round": ("녹슨 원형 탁자", ["floor"]),
    "ENV.chair_folding": ("접이식 의자", ["floor"]),
    "ENV.crate_wood": ("나무 상자", ["floor"]),
    "ENV.crate_metal": ("함석 상자", ["floor"]),
    "ENV.bucket_flowers": ("꽃 양동이", ["floor"]),
    "ENV.clothes_rack": ("옷걸이 행거", ["floor"]),
    "ENV.stool": ("둥근 의자", ["floor"]),
}
man_v = {}
for rt in roots:
    lab, disp = LABELS[rt.name]
    extra = {}
    if rt.name.startswith("ENV.stall_front"):
        extra = {"sign": f"{rt.name}.sign", "door": f"{rt.name}.door", "lamp": f"{rt.name}.lamp",
                 "slots": [f"{rt.name}.ledge_l", f"{rt.name}.ledge_r", f"{rt.name}.shelf_l", f"{rt.name}.shelf_r"],
                 "doorway": {"centre_web": [0, 0, -1.2], "width": DOOR_W, "height": DOOR_H}}
    if rt.name == "ENV.signboard":
        extra = {"face": "ENV.signboard.face", "face_size": [1.4, .65]}
    if rt.name.startswith("ENV.awning") or rt.name == "ENV.bulb_string":
        extra = {"origin": "mount line (top), hangs below / in front"}
    man_v[rt.name] = E.manifest_entry(rt, lab, disp, **extra)
    print("TRIS", rt.name, man_v[rt.name]["tris"], flush=True)

man, step, cols = m.export(KIT, roots, man_v, meta={"notes": "see assets-src/market/ENV_NOTES.md"})
print("GLB bytes", man["bytes"], flush=True)

if RENDER:
    m.preview(KIT, step, cols, res=(1600, 1000), samples=16)
    s = E.studio(samples=24)
    views = {
        "ENV.stall_front_a": ((.35, -1.0, .32), 1.0), "ENV.stall_front_b": ((-.35, -1.0, .3), 1.0),
        "ENV.stall_front_c": ((.4, -1.0, .3), 1.0), "ENV.signboard": ((.3, -1.0, .2), .9),
        "ENV.awning_cloth_red": ((.4, -1.0, .5), 1.0), "ENV.awning_tarp_yellow": ((.4, -1.0, .5), 1.0),
        "ENV.pole_wires": ((.3, -1.0, .1), .8), "ENV.ground_tile": ((.2, -.8, .6), .9),
        "ENV.bucket_flowers": ((.4, -1.0, .5), 1.0), "ENV.clothes_rack": ((.5, -1.0, .3), 1.0),
        "ENV.umbrella_market": ((.4, -1.0, .3), 1.0), "ENV.chair_folding": ((.6, -1.0, .45), 1.0),
        "ENV.bulb_string": ((.2, -1.0, .2), .7),
    }
    for name, (d, dist) in views.items():
        E.shot_root(KIT, name, d, dist, res=(900, 650))
