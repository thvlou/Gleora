"""UI shop kit — switches, gauges & control devices store (props_ui).

Run headless:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_ui.py [-- --no-render]

Roots UI.<variant>, origin bottom centre, front -Y (glTF +Z). See WEB_UI_NOTES.md.
"""
import sys, math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import webui_common as w  # noqa: E402

KIT = "props_ui"
RENDER = "--no-render" not in sys.argv
m.reset()
bpy.context.scene.render.fps = 30          # clips are authored at 30 fps (reset() leaves 24)
bpy.context.scene.render.fps_base = 1.0
pi = math.pi

# ---------------------------------------------------------------- materials
SLATE = w.PBR("ui slate", "slate", (.17, .19, .20), seed=31, size=512, normal=.5)
OAK = w.PBR("ui oak", "wood", (.45, .31, .18), seed=32, size=256, normal=.4)
COPPER = w.PBR("ui copper", "copper", metallic=1.0, seed=33, size=256, normal=.3)
BRASS = w.PBR("ui brass", "brass", metallic=1.0, seed=34, size=256, normal=.3)
BROWNB = w.PBR("ui brown bakelite", "bakelite", (.11, .05, .028), seed=35, size=256, normal=.3)
BLACKB = w.PBR("ui black bakelite", "bakelite", (.03, .028, .026), seed=36, size=256, normal=.3)
CRINK = w.PBR("ui black crinkle", "crinkle", (.045, .045, .045), seed=37, size=256, normal=.6)
HAMMER = w.PBR("ui green hammertone", "hammertone", (.33, .40, .36), seed=38, size=256, normal=.6)
YELLOW = w.PBR("ui safety yellow", "enamel_steel", (.80, .58, .07), seed=39, size=256, normal=.5)
GREYST = w.PBR("ui grey enamel", "enamel_steel", (.52, .54, .52), seed=40, size=256, normal=.5)
BLUEST = w.PBR("ui blue-grey enamel", "enamel_steel", (.24, .31, .37), seed=47, size=256, normal=.5)
BRUSHED = w.PBR("ui brushed aluminium", "brushed", (.72, .72, .70), metallic=1.0, seed=41, size=256, normal=.3)
CHROME = w.PBR("ui chrome", "chrome", metallic=1.0, seed=42, size=256, normal=.3)
PORC = w.PBR("ui porcelain", "porcelain", (.90, .88, .82), seed=43, size=256, normal=.3)
RUBBER = w.PBR("ui rubber", "rubber", seed=44, size=256, normal=.5)
WALNUT = w.PBR("ui walnut", "wood", (.28, .16, .09), seed=45, size=256, normal=.4)
IRON = w.PBR("ui black iron", "enamel_steel", (.07, .07, .068), seed=46, size=256, normal=.6)
FIBRE = w.FLAT("ui red fibre", (.36, .10, .05), 0, .55)
RED = w.FLAT("ui signal red", (.62, .05, .03), 0, .3)
GREEN = w.FLAT("ui signal green", (.05, .38, .1), 0, .3)
WHITE = w.FLAT("ui white fill", (.9, .88, .82), 0, .5)
NEEDLE = w.FLAT("ui needle red", (.75, .06, .03), 0, .4)
GLASS = w.FLAT("ui glass", (.85, .88, .86), 0, .03, alpha=.12)
WIRE_RED = w.FLAT("ui red cloth wire", (.30, .05, .03), 0, .8)
WIRE_RED2 = w.FLAT("ui red wire", (.42, .045, .03), 0, .32)
CABLE = w.FLAT("ui grey cable", (.30, .30, .29), 0, .55)
JEWEL = {c: w.FLAT(f"ui jewel {c}", col, 0, .08, emission=(col, 1.2)) for c, col in
         (("red", (.9, .08, .04)), ("amber", (.95, .5, .05)), ("green", (.1, .8, .15)), ("blue", (.15, .35, .95)),
          ("white", (.95, .92, .8)))}
TAPE = {c: w.FLAT(f"ui tape {c}", col, 0, .25) for c, col in
        (("red", (.6, .06, .05)), ("black", (.03, .03, .03)), ("blue", (.08, .18, .5)))}

AT = w.Atlas("ui print atlas", 1024, bg=(.5, .5, .5), rough=.5, normal=.6)
INK_W = (.88, .86, .80)
INK_K = (.06, .06, .06)


def B(name, c, s, mat, parent, bev=.002, rot=(0, 0, 0), uv=.15):
    return m.box(name, c, s, mat, parent, bev, rot, uv)


def C(name, c, r, d, mat, parent, axis="Z", verts=16, bev=.001, uv=.12):
    return m.cyl(name, c, r, d, mat, parent, axis=axis, verts=verts, bev=bev, uv=uv)


def root(v):
    return m.empty(f"UI.{v}")


def part(v, p, loc, parent, rot=(0, 0, 0)):
    return m.empty(f"UI.{v}.{p}", loc, parent, rot)


def fmap(W, H, wpx, hpx):
    """face coords (x right, z up; centre 0) → pixel coords in a region of wpx×hpx covering W×H metres."""
    return lambda x, z: ((x + W / 2) / W * wpx, (H / 2 - z) / H * hpx)


def crinkle_bg(cv, rng, col=(.045, .045, .045)):
    n = max(cv.H, cv.W)
    g = m.fbm(n, 60, rng, 3)[:cv.H, :cv.W]
    cv.alb[:] = np.asarray(col) * (.75 + .5 * g[..., None])
    cv.rough[:] = .6 + .2 * g
    cv.h[:] = g * .6


def satin_bg(cv, rng, col=(.62, .62, .60)):
    n = max(cv.H, cv.W)
    br = m.fbm(n, 6, rng, 4, sx=.02, sy=40)[:cv.H, :cv.W]
    cv.alb[:] = np.asarray(col) * (.88 + .18 * br[..., None])
    cv.rough[:] = .32 + .12 * br
    cv.h[:] = br * .2


rng = np.random.default_rng(17)
# ---------------------------------------------------------------- atlas regions (allocation order = packing)
MF_W, MF_H = .29, .20
cv_meterface, UV_METERFACE = AT.region("meter face", 512, 352)
MX_W, MX_H = .31, .18
cv_mixface, UV_MIXFACE = AT.region("mixer face", 500, 290)
cv_scaleA, UV_SCALE_A = AT.region("meter scale A", 240, 200)
cv_scaleV, UV_SCALE_V = AT.region("meter scale V", 240, 200)
cv_gauge, UV_GAUGE = AT.region("gauge face", 256, 256)
cv_rot, UV_ROT = AT.region("rotary plate", 256, 256)
cv_tog, UV_TOG = AT.region("toggle plate", 256, 160)
cv_knobs, UV_KNOBS = AT.region("knob plate", 384, 150)
cv_keyface, UV_KEYFACE = AT.region("keypad face", 160, 200)
cv_keys, UV_KEYS = AT.region("key legends", 96, 128)
cv_lamps, UV_LAMPS = AT.region("lamp labels", 300, 24)
cv_knife, UV_KNIFE = AT.region("knife plate", 128, 40)
cv_warn, UV_WARN = AT.region("warning", 64, 64)
cv_pb, UV_PB = AT.region("pushbutton labels", 128, 32)
cv_name, UV_NAME = AT.region("selector plate", 160, 40)


def sub_uv(uv, i, n, j=0, m_=1):
    """i-th of n columns, j-th of m_ rows (row 0 = top) inside a uv rect."""
    u0, v0, u1, v1 = uv
    du, dv = (u1 - u0) / n, (v1 - v0) / m_
    return (u0 + i * du, v1 - (j + 1) * dv, u0 + (i + 1) * du, v1 - j * dv)


# ---- meter scales (cream, arc of ticks, pivot near the bottom)
def meter_scale(cv, unit, red_from=.8):
    cv.fill((.90, .87, .76), rough=.55, height=0)
    px, py, R = 120, 190, 150
    cv.arc(px, py, R, -45, 45, 2.0, INK_K)
    cv.arc(px, py, R + 4, -45 + 90 * red_from, 45, 5, (.7, .08, .04))
    cv.ticks(px, py, R - 9, R, -45, 45, 51, 1.1, INK_K, major=5, r_major=R - 18, wmaj=2.2)
    for k in range(6):
        a = math.radians(-45 + 18 * k)
        cv.ctext(str(2 * k), px + math.sin(a) * (R - 32), py - math.cos(a) * (R - 32), 2.2, INK_K)
    cv.ctext(unit, px, py - 52, 2.2, INK_K)
    cv.ctext("DC", px, py - 32, 1.6, INK_K)
    cv.rect(0, 0, 240, 3, (.3, .28, .24))
    cv.grime(np.random.default_rng(len(unit)), .12)


meter_scale(cv_scaleA, "AMPERES")
meter_scale(cv_scaleV, "VOLTS", .7)

# ---- pressure gauge face
cv_gauge.fill((.92, .9, .82), rough=.5)
cv_gauge.disk(128, 128, 127, (.92, .9, .82))
cv_gauge.arc(128, 128, 104, -135, 135, 2, INK_K)
cv_gauge.arc(128, 128, 110, 81, 135, 7, (.72, .08, .04))
cv_gauge.ticks(128, 128, 98, 104, -135, 135, 51, 1.2, INK_K, major=5, r_major=90, wmaj=2.4)
for k in range(11):
    a = math.radians(-135 + 27 * k)
    cv_gauge.ctext(str(k), 128 + math.sin(a) * 76, 128 - math.cos(a) * 76, 2.4, INK_K)
cv_gauge.ctext("BAR", 128, 172, 2.4, INK_K)
cv_gauge.ctext("CL 1.6", 128, 192, 1.5, INK_K)
cv_gauge.grime(np.random.default_rng(3), .15)

# ---- rotary selector plate (satin aluminium, engraved)
satin_bg(cv_rot, rng, (.70, .70, .67))
cv_rot.disk(128, 128, 126, None, height=0)
cv_rot.arc(128, 128, 120, -150, 150, 1.6, INK_K, height=-1)
for k in range(11):
    ang = -135 + 27 * k
    a = math.radians(ang)
    cv_rot.line(128 + math.sin(a) * 100, 128 - math.cos(a) * 100, 128 + math.sin(a) * 118, 128 - math.cos(a) * 118,
                3, INK_K, height=-1)
    lab = "OFF" if k == 0 else str(k)
    cv_rot.ctext(lab, 128 + math.sin(a) * 86, 128 - math.cos(a) * 86, 2.2, INK_K, height=-1)
cv_rot.grime(np.random.default_rng(5), .15)

# ---- selector name plate, knife plate, warning, pushbutton labels, lamp labels
cv_name.fill((.08, .08, .08), rough=.5)
cv_name.ctext("SELECTOR  380 V", 80, 20, 1.6, INK_W, height=.6)
cv_knife.fill((.85, .83, .76), rough=.4)
cv_knife.rect(2, 2, 126, 38, None)
cv_knife.ctext("250 V  30 A", 64, 20, 1.5, INK_K)
cv_warn.fill((.08, .08, .08))
cv_warn.line(32, 6, 6, 56, 4, (.85, .65, .05))
cv_warn.line(32, 6, 58, 56, 4, (.85, .65, .05))
cv_warn.line(6, 56, 58, 56, 4, (.85, .65, .05))
for yy in range(10, 55):
    half = (yy - 6) * 26 / 50
    cv_warn.rect(32 - half, yy, 32 + half, yy + 1, (.86, .66, .06))
for a_, b_ in (((36, 18), (26, 36)), ((26, 36), (38, 36)), ((38, 36), (28, 52))):
    cv_warn.line(a_[0], a_[1], b_[0], b_[1], 3, INK_K)
cv_pb.fill((.06, .06, .06))
cv_pb.ctext("ON", 32, 16, 2.4, INK_W, height=.5)
cv_pb.ctext("OFF", 96, 16, 2.4, INK_W, height=.5)
cv_lamps.fill((.06, .06, .06))
for i, t in enumerate(("FAULT", "WARN", "RUN", "AUX", "MAINS")):
    cv_lamps.ctext(t, 30 + i * 60, 12, 1.4, INK_W, height=.5)

# ---- key legends 3x4
satin_bg(cv_keys, rng, (.66, .67, .66))
for j, row in enumerate(("123", "456", "789", "*0#")):
    for i, ch in enumerate(row):
        cv_keys.ctext(ch, 16 + i * 32, 16 + j * 32, 2.4, INK_K, height=-1)
satin_bg(cv_keyface, rng, (.60, .61, .60))
cv_keyface.rect(2, 2, 158, 198, None)
cv_keyface.ctext("ENTER CODE", 80, 14, 1.4, INK_K, height=-1)


# ================================================================ HERO: knife switch on slate
def knife_switch_panel():
    v = "knife_switch_panel"
    r = root(v)
    B("oak plinth", (0, -.02, .0125), (.30, .16, .025), OAK, r, .004, uv=.45)
    B("slate panel", (0, .035, .165), (.25, .022, .28), SLATE, r, .004)
    for x in (-.09, .09):
        w.extrude("brace", [(.046, .025), (.072, .025), (.046, .17)], "X", x - .008, x + .008, OAK, r, bev=.002)
    F = .024
    w.screws("panel screw", [(sx * .108, F, z) for sx in (-1, 1) for z in (.045, .285)], .0055, BRASS, r, axis="-Y", h=.003)
    q = w.quad("rating plate", (0, -.1003, .0125), .07, .018, AT.mat(), r, uvrect=UV_KNIFE)
    zh, zj, L = .118, .248, .13
    for x in (-.045, .045):
        # hinge
        B("hinge plate", (x, F - .002, zh - .004), (.032, .004, .04), BRASS, r, .001)
        B("hinge cheek", (x - .006, F - .013, zh), (.004, .022, .022), BRASS, r, .001)
        B("hinge cheek", (x + .006, F - .013, zh), (.004, .022, .022), BRASS, r, .001)
        w.screws("hinge screw", [(x, F - .004, zh - .019)], .003, BRASS, r, axis="-Y")
        # jaw (line side)
        B("jaw base", (x, F - .003, zj), (.028, .006, .028), COPPER, r, .001)
        B("jaw spring", (x - .0058, F - .015, zj + .002), (.0035, .022, .03), COPPER, r, .0008)
        B("jaw spring", (x + .0058, F - .015, zj + .002), (.0035, .022, .03), COPPER, r, .0008)
        B("line strap", (x, F - .002, zj + .022), (.012, .004, .02), COPPER, r, .0008)
        C("terminal nut", (x, F - .006, .276), .0075, .007, BRASS, r, axis="Y", verts=6)
        C("terminal screw", (x, F - .011, .276), .0045, .004, BRASS, r, axis="Y", verts=12)
        pts = w.bezier_pts([(x, F - .012, .279), (x, F - .014, .3), (x, .03, .318), (x, .06, .306), (x, .07, .25),
                            (x * 1.3, .085, .03)], 20)
        w.sweep("cloth wire", pts, .0042, WIRE_RED, r, segs=8)
        # fuse below the hinge (load side)
        B("fuse strap", (x, F - .002, .1), (.01, .004, .03), COPPER, r, .0008)
        for zc in (.05, .088):
            B("fuse clip base", (x, F - .004, zc), (.026, .008, .012), COPPER, r, .0008)
            B("fuse clip", (x - .0105, F - .016, zc), (.003, .018, .012), COPPER, r, .0006)
            B("fuse clip", (x + .0105, F - .016, zc), (.003, .018, .012), COPPER, r, .0006)
        C("fuse tube", (x, F - .018, .069), .0085, .028, FIBRE, r, verts=18)
        for zc in (.05, .088):
            C("fuse ferrule", (x, F - .018, zc), .0093, .012, BRASS, r, verts=18)
        w.lathe("porcelain bushing", [(.009, 0), (.009, .006), (.006, .009), (.004, .009)], PORC, r,
                loc=(x, F - .03, .025), segs=14)
        pts = w.bezier_pts([(x, F - .012, .045), (x, F - .02, .037), (x, F - .03, .03)], 8)
        w.sweep("load wire", pts, .0035, WIRE_RED, r, segs=8)
    # moving blades + insulated handle, pivot on the hinge pin
    piv = part(v, "lever", (0, F - .016, zh), r)
    C("hinge pin", (0, 0, 0), .0028, .112, BRASS, piv, axis="X", verts=10)
    for x in (-.045, .045):
        B("copper blade", (x, 0, L / 2 + .006), (.0036, .013, L + .012), COPPER, piv, .0008)
        C("blade rivet", (x, 0, .1), .0035, .012, BRASS, piv, axis="X", verts=10)
    B("insulated crossbar", (0, -.003, .1), (.124, .014, .016), BLACKB, piv, .003)
    w.lathe("handle", [(.0075, 0), (.0075, .012), (.0095, .016), (.0085, .028), (.0115, .04), (.0125, .05),
                       (.0095, .058), (.004, .061), (0, .0612)], BLACKB, piv, loc=(0, -.01, .1), axis="-Y", segs=18)
    m.anim(piv, "rotation_euler", [(1, (0, 0, 0)), (5, (.12, 0, 0)), (18, (1.42, 0, 0))], f"UI.{v}:lever")
    return r, {"label": "나이프 스위치 판", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": f"UI.{v}:lever", "trigger": "toggle", "label": "레버"}]}


# ================================================================ HERO: meter panel
def meter_panel():
    v = "meter_panel"
    r = root(v)
    W = .30
    prof = [(-.085, .006), (.09, .006), (.09, .2), (.062, .216), (-.03, .216), (-.085, .012)]
    w.extrude("case", prof, "X", -W / 2, W / 2, HAMMER, r, bev=.004)
    for x in (-.12, .12):
        for y in (-.06, .07):
            C("foot", (x, y, .003), .009, .006, RUBBER, r, verts=10)
    tilt = math.atan2(.055, .204)
    face = part(v, "face", (0, -.0575 - .0015, .114), r, rot=(-tilt, 0, 0))
    w.quad("panel face", (0, -.0026, 0), MF_W, MF_H, AT.mat(), face, uvrect=UV_METERFACE)
    B("panel plate", (0, -.0008, 0), (MF_W + .004, .003, MF_H + .004), CRINK, face, .001)
    fm = fmap(MF_W, MF_H, 512, 352)
    crinkle_bg(cv_meterface, rng)
    # meters
    for k, (x, uvs, nm) in enumerate(((-.07, UV_SCALE_A, "needle_l"), (.07, UV_SCALE_V, "needle_r"))):
        cz = .035
        w.bezel("meter body", w.rrect(.09, .09, .008, 3, x, cz), w.rrect(.074, .062, .005, 3, x, cz + .007),
                -.016, -.002, BLACKB, face, inner_y=-.013, bev=.0012)
        w.quad("meter scale", (x, -.0045, cz + .007), .074, .062, AT.mat(), face, uvrect=uvs)
        w.quad("meter glass", (x, -.0135, cz + .007), .074, .062, GLASS, face)
        w.screws("meter screw", [(x + sx * .036, -.016, cz + sz * .036) for sx in (-1, 1) for sz in (-1, 1)], .0025,
                 CHROME, face, axis="-Y", h=.0015)
        C("zero adjust", (x, -.016, cz - .033), .004, .002, BLACKB, face, axis="Y", verts=12)
        pz = cz + .007 - (190 - 100) * .074 / 240
        nd = part(v, nm, (x, -.0075, pz), face)
        B("needle", (0, 0, .022), (.0011, .0006, .044), NEEDLE, nd, 0)
        B("needle tail", (0, 0, -.004), (.004, .0006, .006), BLACKB, nd, 0)
        C("pivot cap", (x, -.008, pz), .003, .002, BLACKB, face, axis="Y", verts=10)
        rest = -.78
        peak = .45 if k == 0 else .62
        m.anim(nd, "rotation_euler", [(1, (0, rest, 0)), (9 + k, (0, peak + .12, 0)), (13 + k, (0, peak - .06, 0)),
                                      (17 + k, (0, peak, 0)), (30, (0, peak, 0)), (44, (0, rest, 0))],
               f"UI.{v}:needles")
    # toggles, pilot lamp, binding posts
    zt = -.05
    togs = []
    for i, x in enumerate((-.105, -.065, -.025)):
        C("toggle bushing", (x, -.004, zt), .0045, .008, CHROME, face, axis="Y", verts=14)
        C("toggle nut", (x, -.0035, zt), .0075, .003, CHROME, face, axis="Y", verts=6)
        tg = part(v, f"toggle{i + 1}", (x, -.008, zt), face)
        w.sweep("toggle bat", [(0, 0, 0), (0, -.022, 0)], lambda t: .0021 + .0012 * t, CHROME, tg, segs=10)
        m.sphere("bat tip", (0, -.0225, 0), .0034, CHROME, tg, seg=10)
        togs.append(tg)
    for i, tg in enumerate(togs):
        m.anim(tg, "rotation_euler", [(1, (.45, 0, 0)), (4 + 3 * i, (.45, 0, 0)), (8 + 3 * i, (-.45, 0, 0))],
               f"UI.{v}:toggles")
    w.lathe("lamp bezel", [(.009, 0), (.009, .005), (.0075, .007), (.006, .007)], CHROME, face, loc=(.025, 0, zt), axis="-Y", segs=16)
    w.lathe("lamp jewel", [(.0062, 0), (.0062, .006), (.004, .011), (0, .012)], JEWEL["red"], face, loc=(.025, -.006, zt),
            axis="-Y", segs=8, smooth=False)
    for x, mt in ((.07, RED), (.105, BLACKB)):
        C("post stem", (x, -.004, zt), .0035, .008, BRASS, face, axis="Y", verts=10)
        w.lathe("post cap", [(.0065, 0), (.0068, .004), (.0068, .012), (.0045, .015), (0, .0155)], mt, face,
                loc=(x, -.006, zt), axis="-Y", segs=14)
    # rack handles
    for x in (-.132, .132):
        pts = w.bezier_pts([(x, -.002, .07), (x, -.024, .064), (x, -.026, 0), (x, -.024, -.064), (x, -.002, -.07)], 16)
        w.sweep("rack handle", pts, .0038, CHROME, face, segs=8)
        for zz in (.07, -.07):
            C("handle boss", (x, -.002, zz), .006, .004, CHROME, face, axis="Y", verts=10)
    w.screws("panel screw", [(sx * .136, -.0025, sz * .092) for sx in (-1, 1) for sz in (-1, 1)], .004, CHROME, face,
             axis="-Y", h=.002)
    # printed legends on the crinkle face
    for x, t in ((-.07, "LINE"), (.07, "LOAD")):
        cv_meterface.ctext(t, *fm(x, -.022), 2.2, INK_W, height=.4)
    for x, t in ((-.105, "A"), (-.065, "B"), (-.025, "C"), (.025, "PILOT"), (.07, "+"), (.105, "-")):
        cv_meterface.ctext(t, *fm(x, zt - .022), 1.8, INK_W, height=.4)
        if t in "ABC":
            cv_meterface.ctext("ON", *fm(x, zt + .02), 1.3, INK_W, height=.4)
    cv_meterface.ctext("CONTROL  3", *fm(0, .088), 2.0, INK_W, height=.4)
    cv_meterface.rect(*fm(-.115, -.035), *fm(-.015, -.0365), INK_W, height=.4)
    return r, {"label": "계기 패널", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": f"UI.{v}:needles", "trigger": "click", "label": "바늘"},
                         {"name": f"UI.{v}:toggles", "trigger": "toggle", "label": "스위치"}]}


# ================================================================ HERO: rotary selector box
def rotary_dial_box():
    v = "rotary_dial_box"
    r = root(v)
    B("box", (0, 0, .085), (.18, .12, .162), HAMMER, r, .006)
    B("front cover", (0, -.0625, .085), (.172, .006, .154), HAMMER, r, .003)
    w.screws("cover screw", [(sx * .077, -.0655, .085 + sz * .068) for sx in (-1, 1) for sz in (-1, 1)], .0045, CHROME, r,
             axis="-Y", h=.002)
    cz = .095
    w.lathe("scale rim", [(.064, 0), (.064, .0025), (.0615, .0025), (.0615, 0)], BRUSHED, r, loc=(0, -.0655, cz),
            axis="-Y", segs=40, cap=False)
    w.disk("scale plate", .062, AT.mat(), r, loc=(0, -.0672, cz), axis="-Y", segs=40, uvrect=UV_ROT)
    w.quad("name plate", (0, -.0662, .024), .075, .019, AT.mat(), r, uvrect=UV_NAME)
    w.screws("plate screw", [(sx * .042, -.0656, .024) for sx in (-1, 1)], .0025, CHROME, r, axis="-Y", h=.0012)
    for x, col in ((-.065, "red"), (.065, "amber")):
        w.lathe("lamp bezel", [(.008, 0), (.008, .005), (.0065, .007), (.005, .007)], CHROME, r, loc=(x, -.0655, .148),
                axis="-Y", segs=14)
        w.lathe("lamp jewel", [(.0052, 0), (.0052, .005), (.0034, .009), (0, .01)], JEWEL[col], r,
                loc=(x, -.0705, .148), axis="-Y", segs=8, smooth=False)
    knob = part(v, "knob", (0, -.0675, cz), r, rot=(0, -2.356, 0))
    w.lathe("knob body", [(.033, 0), (.033, .005), (.028, .009), (.022, .0105), (.0212, .03), (.019, .036),
                          (.008, .0385), (0, .0388)], BLACKB, knob, axis="-Y", segs=32)
    for i in range(16):
        a = 2 * pi * i / 16
        B("knob flute", (math.sin(a) * .0212, -.021, math.cos(a) * .0212), (.0035, .019, .0035), BLACKB, knob, .0008,
          rot=(0, a, 0))
    w.extrude("pointer bar", [(-.005, .0), (.005, .0), (.0035, .047), (-.0035, .047)], "Y", -.0395, -.0305, BLACKB, knob,
              bev=.0012)
    B("pointer line", (0, -.0399, .03), (.0016, .0008, .032), WHITE, knob, 0)
    B("skirt index", (0, -.0052, .0305), (.003, .0012, .006), WHITE, knob, 0)
    a0 = -2.356
    steps = [(1, a0)]
    f = 1
    for k in range(1, 6):
        f += 5
        steps.append((f, a0 + k * .4712))
        f += 3
        steps.append((f, a0 + k * .4712))
    steps.append((f + 14, a0))
    m.anim(knob, "rotation_euler", [(fr, (0, a, 0)) for fr, a in steps], f"UI.{v}:knob")
    # cable gland on the right side + cable to the shelf
    C("gland nut", (.093, .01, .03), .011, .008, BRASS, r, axis="X", verts=6)
    C("gland cap", (.1, .01, .03), .008, .008, BRASS, r, axis="X", verts=16)
    pts = w.bezier_pts([(.104, .01, .03), (.125, .015, .028), (.14, .03, .01), (.15, .07, .006)], 12)
    w.sweep("cable", pts, .0055, CABLE, r, segs=8)
    for sx in (-1, 1):
        B("wall lug", (sx * .07, .062, .17), (.03, .004, .025), HAMMER, r, .002)
    for x in (-.07, .07):
        for y in (-.045, .045):
            C("foot", (x, y, .002), .008, .004, RUBBER, r, verts=10)
    return r, {"label": "로터리 선택 스위치", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": f"UI.{v}:knob", "trigger": "click", "label": "손잡이"}]}


# ================================================================ HERO: six-fader mixer
def slider_mixer():
    v = "slider_mixer"
    r = root(v)
    W = .32
    prof = [(-.11, .006), (.11, .006), (.11, .085), (.072, .092), (-.11, .036)]
    w.extrude("chassis", prof, "X", -W / 2, W / 2, BLUEST, r, bev=.003)
    for x0, x1 in ((-W / 2 - .012, -W / 2), (W / 2, W / 2 + .012)):
        w.extrude("walnut cheek", [(-.114, 0), (.114, 0), (.114, .092), (.074, .1), (-.114, .042)], "X", x0, x1, WALNUT,
                  r, bev=.003)
    tilt = math.atan2(.092 - .036, .072 + .11)
    phi = pi / 2 - tilt
    face = part(v, "face", (0, -.019, .0655), r, rot=(-phi, 0, 0))
    w.quad("face print", (0, -.0016, 0), MX_W, MX_H, AT.mat(), face, uvrect=UV_MIXFACE)
    B("face plate", (0, -.0003, 0), (MX_W + .004, .002, MX_H + .004), BRUSHED, face, .0008)
    fm = fmap(MX_W, MX_H, 500, 290)
    satin_bg(cv_mixface, rng, (.66, .66, .63))
    cv_mixface.rect(0, 0, 500, 3, (.25, .25, .25))
    xs = [-.113 + i * .048 for i in range(6)]
    slot_c, slot_h = -.035, .085
    rests = [-.02, -.035, -.01, -.045, -.028, -.04]
    for i, x in enumerate(xs):
        B("fader slot", (x, -.0016, slot_c), (.0035, .0012, slot_h), w.FLAT("ui slot black", (.01, .01, .01), 0, .8),
          face, 0)
        # printed scale beside the slot
        for k, t in enumerate(("+10", "0", "10", "20", "30", "40")):
            zz = slot_c + slot_h / 2 - .004 - k * (slot_h - .008) / 5
            cv_mixface.line(*fm(x + .006, zz), *fm(x + .011, zz), 1.6, INK_K)
            cv_mixface.text(t, fm(x + .013, zz)[0], fm(x, zz)[1] - 3, 1.0, INK_K)
        cv_mixface.ctext(str(i + 1), *fm(x, -.083), 2.0, INK_K)
        # fader cap
        fd = part(v, f"fader{i + 1}", (x, -.002, rests[i]), face)
        B("fader stem", (0, -.002, 0), (.003, .006, .004), BLACKB, fd, 0)
        w.extrude("fader cap", [(-.016, -.011), (-.016, .011), (-.006, .009), (-.006, -.009)], "X", -.0085, .0085,
                  BLACKB, fd, bev=.0015)
        B("cap line", (0, -.0162, 0), (.016, .0008, .0016), WHITE, fd, 0)
        tgt = max(-.075, min(.003, rests[i] + (.028 if i % 2 == 0 else -.026)))
        m.anim(fd, "location", [(1, (x, -.002, rests[i])), (6 + 2 * i, (x, -.002, tgt)),
                                (18 + 2 * i, (x, -.002, rests[i] + (rests[i] - tgt) * .5)),
                                (34, (x, -.002, rests[i]))], f"UI.{v}:faders")
        # mute button, pan + gain knobs
        B("mute button", (x, -.004, .016), (.012, .006, .008), RED if i % 3 else BLACKB, face, .0015)
        for zk, rk in ((.042, .0075), (.07, .0085)):
            w.lathe("small knob", [(rk, 0), (rk, .004), (rk * .85, .011), (rk * .6, .0125), (0, .0128)], BLACKB, face,
                    loc=(x, -.0016, zk), axis="-Y", segs=16)
            B("knob mark", (x, -.0146, zk + rk * .4), (.0012, .0006, rk * .7), WHITE, face, 0, rot=(0, .3 * (i - 2.5), 0))
            cv_mixface.arc(*fm(x, zk), rk * 500 / MX_W + 6, -135, 135, 1.2, INK_K)
    for zk, t in ((.042, "PAN"), (.07, "GAIN"), (.016, "MUTE")):
        cv_mixface.text(t, 4, fm(0, zk)[1] - 4, 1.2, INK_K)
    cv_mixface.grime(np.random.default_rng(8), .1)
    # rear jacks + mains lead
    for i, x in enumerate(xs):
        C("jack nut", (x, .111, .05), .0055, .003, CHROME, r, axis="Y", verts=6)
        C("jack hole", (x, .1125, .05), .003, .001, w.FLAT("ui slot black", (.01, .01, .01), 0, .8), r, axis="Y", verts=10)
    pts = w.bezier_pts([(.13, .11, .03), (.13, .14, .02), (.11, .16, .005), (.06, .16, .004)], 10)
    w.sweep("mains lead", pts, .0032, w.FLAT("ui black lead", (.02, .02, .02), 0, .5), r, segs=6)
    return r, {"label": "슬라이더 믹서", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": f"UI.{v}:faders", "trigger": "click", "label": "페이더"}]}


# ================================================================ items
def toggle_switch_plate():
    v = "toggle_switch_plate"
    r = root(v)
    w.extrude("box", [(-.05, .004), (.05, .004), (.05, .064), (-.05, .034)], "X", -.08, .08, BLUEST, r, bev=.003)
    tilt = math.atan2(.03, .1)
    face = part(v, "face", (0, -.0005, .049), r, rot=(-(pi / 2 - tilt), 0, 0))
    W_, H_ = .15, .095
    B("plate", (0, -.001, 0), (W_, .002, H_), BRUSHED, face, .0008)
    w.quad("plate print", (0, -.0022, 0), W_, H_, AT.mat(), face, uvrect=UV_TOG)
    fm = fmap(W_, H_, 256, 160)
    satin_bg(cv_tog, rng, (.68, .68, .65))
    ups = (1, 0, 1, 1)
    for i, x in enumerate((-.051, -.017, .017, .051)):
        C("bushing", (x, -.006, -.005), .0042, .008, CHROME, face, axis="Y", verts=12)
        C("nut", (x, -.003, -.005), .0068, .0025, CHROME, face, axis="Y", verts=6)
        a = -.45 if ups[i] else .45
        d = Vector((0, -math.cos(a), -math.sin(a)))
        p0 = Vector((x, -.009, -.005))
        w.sweep("bat", [tuple(p0), tuple(p0 + d * .02)], lambda t: .002 + .001 * t, CHROME, face, segs=8)
        m.sphere("bat tip", tuple(p0 + d * .0205), .0031, CHROME, face, seg=10)
        cv_tog.ctext("ON", *fm(x, .024), 1.6, INK_K, height=-1)
        cv_tog.ctext("OFF", *fm(x, -.034), 1.6, INK_K, height=-1)
        cv_tog.ctext(str(i + 1), *fm(x, .039), 1.4, INK_K, height=-1)
    w.screws("screw", [(sx * .068, -.002, sz * .04) for sx in (-1, 1) for sz in (-1, 1)], .0028, CHROME, face, axis="-Y",
             h=.0015)
    for x in (-.065, .065):
        for y in (-.04, .04):
            C("foot", (x, y, .002), .006, .004, RUBBER, r, verts=8)
    return r, {"label": "토글 스위치 판", "role": "item", "display": ["shelf", "counter", "table"]}


def push_button_box():
    v = "push_button_box"
    r = root(v)
    Wd, D, H = .085, .07, .19
    B("station body", (0, 0, H / 2), (Wd, D, H), YELLOW, r, .009)
    B("front flange", (0, -D / 2 - .002, H / 2), (Wd - .008, .004, H - .012), YELLOW, r, .003)
    w.screws("cover screw", [(sx * .034, -D / 2 - .004, H / 2 + sz * .086) for sx in (-1, 1) for sz in (-1, 1)], .003,
             CHROME, r, axis="-Y", h=.0015)
    for k, (zc, mat, mush) in enumerate(((.132, GREEN, False), (.068, RED, True))):
        w.lathe("guard collar", [(.017, 0), (.017, .006), (.0145, .009), (.012, .009)], CHROME if mush else BLACKB, r,
                loc=(0, -D / 2 - .004, zc), axis="-Y", segs=20, cap=False)
        if mush:
            w.lathe("mushroom head", [(.006, 0), (.006, .01), (.02, .012), (.021, .016), (.018, .021), (.008, .0235),
                                      (0, .024)], mat, r, loc=(0, -D / 2 - .004, zc), axis="-Y", segs=24)
        else:
            w.lathe("flush button", [(.012, 0), (.012, .007), (.0105, .0085), (0, .0088)], mat, r,
                    loc=(0, -D / 2 - .004, zc), axis="-Y", segs=20)
        w.quad("legend", (0, -D / 2 - .0042, zc - (.035 if mush else .027)), .036, .009, AT.mat(), r,
               uvrect=sub_uv(UV_PB, k, 2))
    # cable gland on top + cable
    C("gland body", (0, 0, H + .006), .011, .012, BRASS, r, verts=6)
    C("gland cap", (0, 0, H + .016), .009, .008, BRASS, r, verts=16)
    pts = w.bezier_pts([(0, 0, H + .02), (0, .0, H + .05), (0, .04, H + .07), (0, .08, H + .04), (0, .1, .1), (0, .11, .005)], 20)
    w.sweep("pendant cable", pts, .0065, CABLE, r, segs=10)
    for sx in (-1, 1):
        B("mount lug", (sx * (Wd / 2 + .006), .02, H - .02), (.012, .006, .02), YELLOW, r, .002)
    return r, {"label": "누름 버튼함", "role": "item", "display": ["shelf", "counter", "table"]}


def pressure_gauge():
    v = "pressure_gauge"
    r = root(v)
    cz = .1
    w.lathe("case", [(0, .0), (.046, .0), (.05, .004), (.05, .028), (.053, .03), (.053, .036), (.0465, .037)], BRASS, r,
            loc=(0, .018, cz), axis="-Y", segs=40, cap=False)
    w.disk("dial", .0462, AT.mat(), r, loc=(0, -.0145, cz), axis="-Y", segs=40, uvrect=UV_GAUGE)
    w.lathe("glass", [(.047, 0), (.047, .002), (.03, .005), (0, .0058)], GLASS, r, loc=(0, -.0175, cz), axis="-Y", segs=32)
    nd = part(v, "needle", (0, -.0155, cz), r, rot=(0, -.45, 0))
    B("needle", (0, 0, .018), (.0016, .0006, .042), BLACKB, nd, 0)
    B("needle tail", (0, 0, -.006), (.004, .0006, .01), BLACKB, nd, 0)
    C("hub", (0, -.016, cz), .0035, .002, BRASS, r, axis="Y", verts=10)
    # stem, hex, iron tee with a red handwheel valve
    C("stem", (0, .0, .042), .0065, .02, BRASS, r, verts=12)
    C("hex", (0, 0, .032), .011, .01, BRASS, r, verts=6)
    C("tee body", (0, 0, .016), .012, .07, IRON, r, axis="X", verts=14)
    for x in (-.036, .036):
        C("pipe flange", (x, 0, .016), .016, .006, IRON, r, axis="X", verts=14)
    C("tee boss", (0, 0, .026), .012, .006, IRON, r, verts=14)
    C("valve stem", (0, -.026, .016), .003, .03, CHROME, r, axis="Y", verts=8)
    m.torus("handwheel rim", (0, -.04, .016), .014, .0025, RED, r, axis="Y", seg=20)
    for k in range(3):
        a = k * 2 * pi / 3
        B("spoke", (math.sin(a) * .007, -.04, .016 + math.cos(a) * .007), (.0025, .0025, .014), RED, r, 0, rot=(0, a, 0))
    C("wheel nut", (0, -.0415, .016), .0035, .003, CHROME, r, axis="Y", verts=6)
    return r, {"label": "압력계", "role": "item", "display": ["shelf", "counter", "table"]}


def indicator_lamp_strip():
    v = "indicator_lamp_strip"
    r = root(v)
    B("channel", (0, 0, .036), (.30, .045, .044), CRINK, r, .003)
    for x in (-.138, .138):
        B("foot bracket", (x, .0, .004), (.018, .07, .008), BRUSHED, r, .0015)
        B("upright", (x, .018, .02), (.018, .004, .03), BRUSHED, r, .001)
    cols = ("red", "amber", "green", "blue", "white")
    for i, c in enumerate(cols):
        x = -.12 + i * .06
        w.lathe("lamp bezel", [(.013, 0), (.013, .005), (.0112, .008), (.0095, .008)], CHROME, r, loc=(x, -.0225, .045),
                axis="-Y", segs=18)
        w.lathe("lamp jewel", [(.0098, 0), (.0098, .005), (.0072, .011), (.003, .0135), (0, .0138)], JEWEL[c], r,
                loc=(x, -.03, .045), axis="-Y", segs=8, smooth=False)
        w.quad("lamp label", (x, -.0228, .0195), .05, .008, AT.mat(), r, uvrect=sub_uv(UV_LAMPS, i, 5))
    pts = w.bezier_pts([(.1, .0225, .03), (.11, .05, .02), (.13, .07, .006), (.17, .08, .005)], 10)
    w.sweep("lead", pts, .004, CABLE, r, segs=6)
    return r, {"label": "표시등 줄", "role": "item", "display": ["shelf", "counter", "table"]}


def dial_knob_set():
    v = "dial_knob_set"
    r = root(v)
    tilt = .35
    for x in (-.1, .1):
        w.extrude("bracket", [(-.03, 0), (.035, 0), (.035, .004), (.004, .062), (-.002, .062)], "X", x - .002, x + .002,
                  BLUEST, r, bev=.0008)
    face = part(v, "face", (0, .0, .036), r, rot=(-tilt, 0, 0))
    W_, H_ = .22, .086
    B("plate", (0, .001, 0), (W_, .003, H_), BRUSHED, face, .001)
    w.quad("plate print", (0, -.0006, 0), W_, H_, AT.mat(), face, uvrect=UV_KNOBS)
    fm = fmap(W_, H_, 384, 150)
    satin_bg(cv_knobs, rng, (.70, .70, .67))
    # knob 1: big skirted pointer knob
    x1 = -.068
    w.lathe("skirted knob", [(.024, 0), (.024, .004), (.019, .008), (.015, .009), (.0145, .024), (.012, .028), (0, .0285)],
            BROWNB, face, loc=(x1, -.0007, 0), axis="-Y", segs=28)
    B("skirt index", (x1 + .0, -.005, .021), (.002, .001, .005), WHITE, face, 0)
    cv_knobs.ticks(*fm(x1, 0), 47, 52, -135, 135, 11, 1.4, INK_K)
    for k in range(0, 11, 2):
        a = math.radians(-135 + 27 * k)
        cx, cy = fm(x1, 0)
        cv_knobs.ctext(str(k), cx + math.sin(a) * 61, cy - math.cos(a) * 61, 1.4, INK_K, height=-1)
    # knob 2: fluted knob with chrome cap
    x2 = .0
    w.lathe("fluted knob", [(.016, 0), (.016, .016), (.013, .019), (0, .0195)], BLACKB, face, loc=(x2, -.0007, 0),
            axis="-Y", segs=24)
    for i in range(12):
        a = 2 * pi * i / 12
        B("flute", (x2 + math.sin(a) * .016, -.009, math.cos(a) * .016), (.003, .015, .003), BLACKB, face, .0006, rot=(0, a, 0))
    C("knob cap", (x2, -.0205, 0), .008, .002, CHROME, face, axis="Y", verts=16)
    B("cap mark", (x2, -.0217, .004), (.0012, .0005, .006), BLACKB, face, 0)
    cv_knobs.arc(*fm(x2, 0), 38, -135, 135, 1.4, INK_K)
    cv_knobs.ctext("MIN", *fm(x2 - .02, -.03), 1.2, INK_K, height=-1)
    cv_knobs.ctext("MAX", *fm(x2 + .02, -.03), 1.2, INK_K, height=-1)
    # knob 3: chicken-head pointer
    x3 = .062
    w.lathe("chicken base", [(.011, 0), (.011, .01), (.009, .012), (0, .012)], BLACKB, face, loc=(x3, -.0007, 0),
            axis="-Y", segs=18)
    w.extrude("chicken head", [(-.006, -.012), (.006, -.012), (.0025, .026), (-.0025, .026)], "Y", -.024, -.011, BLACKB,
              face, bev=.0015)
    for o in face.children:
        if o.name.startswith("chicken head"):
            o.location.x = x3
            o.rotation_euler = (0, .6, 0)
    for k, t in enumerate(("A", "B", "C", "D", "E")):
        a = math.radians(-60 + 30 * k + 34)
        cx, cy = fm(x3, 0)
        cv_knobs.ctext(t, cx + math.sin(a) * 40, cy - math.cos(a) * 40, 1.4, INK_K, height=-1)
    w.screws("screw", [(sx * .1, -.0005, sz * .034) for sx in (-1, 1) for sz in (-1, 1)], .0025, CHROME, face, axis="-Y",
             h=.0012)
    return r, {"label": "다이얼 노브 세트", "role": "item", "display": ["shelf", "counter", "table"]}


def joystick_lever():
    v = "joystick_lever"
    r = root(v)
    B("cast base", (0, 0, .028), (.12, .12, .048), HAMMER, r, .006)
    B("top flange", (0, 0, .055), (.13, .13, .008), BRUSHED, r, .002)
    w.screws("flange screw", [(sx * .055, sy * .055, .0592) for sx in (-1, 1) for sy in (-1, 1)], .004, CHROME, r, axis="Z")
    prof = [(.032, 0)]
    for k in range(6):
        prof += [(.03 - k * .0025, .004 + k * .0075), (.024 - k * .0022, .0075 + k * .0075)]
    prof += [(.01, .05), (.0065, .052)]
    w.lathe("rubber boot", prof, RUBBER, r, loc=(0, 0, .059), segs=20, cap=False)
    lev = part(v, "lever", (0, 0, .07), r, rot=(.16, -.1, 0))
    C("shaft", (0, 0, .07), .0055, .14, CHROME, lev, verts=12)
    m.sphere("ball knob", (0, 0, .152), .019, RED, lev, seg=20)
    C("knob collar", (0, 0, .134), .0075, .006, BLACKB, lev, verts=12)
    pts = w.bezier_pts([(0, .06, .02), (0, .085, .015), (.03, .1, .005), (.08, .1, .005)], 10)
    w.sweep("cable", pts, .005, CABLE, r, segs=6)
    return r, {"label": "조작 레버", "role": "item", "display": ["shelf", "counter", "table"]}


def keypad_metal():
    v = "keypad_metal"
    r = root(v)
    w.extrude("housing", [(-.065, .0), (.065, .0), (.065, .052), (-.065, .022)], "X", -.05, .05, GREYST, r, bev=.004)
    tilt = math.atan2(.03, .13)
    face = part(v, "face", (0, -.0005, .037), r, rot=(-(pi / 2 - tilt), 0, 0))
    W_, H_ = .088, .12
    B("bezel", (0, -.001, 0), (W_, .003, H_), BRUSHED, face, .002)
    w.quad("face print", (0, -.0026, 0), W_ - .004, H_ - .004, AT.mat(), face, uvrect=UV_KEYFACE)
    for j in range(4):
        for i in range(3):
            x, z = (i - 1) * .025, .022 - j * .023
            B("key", (x, -.005, z), (.019, .005, .0175), BRUSHED, face, .0018)
            w.quad("legend", (x, -.0076, z), .015, .0135, AT.mat(), face, uvrect=sub_uv(UV_KEYS, i, 3, j, 4))
    for x, c in ((-.034, "red"), (.034, "green")):
        w.lathe("led", [(.0028, 0), (.0028, .002), (0, .0035)], JEWEL[c], face, loc=(x, -.0025, .049), axis="-Y", segs=10)
    w.screws("tamper screw", [(sx * .038, -.0026, sz * .054) for sx in (-1, 1) for sz in (-1,)], .0026, CHROME, face,
             axis="-Y", h=.0012)
    return r, {"label": "금속 키패드", "role": "item", "display": ["shelf", "counter", "table"]}


# ================================================================ props
def wire_spool():
    v = "wire_spool"
    r = root(v)
    R = .07
    for x in (-.047, .047):
        C("flange", (x, 0, R), R, .01, OAK, r, axis="X", verts=24, bev=0)
        C("arbor hole", (x * 1.12, 0, R), .012, .002, w.FLAT("ui dark hole", (.02, .015, .01), 0, .9), r, axis="X", verts=12)
    C("core", (0, 0, R), .048, .084, COPPER, r, axis="X", verts=24)
    pts = w.helix((-.04, 0, R), (.04, 0, R), .052, 16, 14, ref=(0, 0, 1))
    w.sweep("wound wire", pts, .0024, WIRE_RED2, r, segs=4, cap=False)
    tail = w.bezier_pts([pts[-1], (.035, -.03, R + .02), (.03, -.07, .03), (-.01, -.1, .004)], 12)
    w.sweep("loose end", tail, .0019, WIRE_RED2, r, segs=5)
    return r, {"label": "전선 릴", "role": "prop", "display": ["shelf", "counter", "table", "floor"]}


def fuse_box_small():
    v = "fuse_box_small"
    r = root(v)
    B("box", (0, 0, .09), (.14, .07, .18), GREYST, r, .004)
    B("cover", (0, -.037, .09), (.132, .006, .172), GREYST, r, .004)
    B("cover rib", (0, -.0405, .09), (.11, .002, .15), GREYST, r, .002)
    for z in (.04, .14):
        C("hinge knuckle", (-.068, -.04, z), .0045, .025, CHROME, r, verts=10)
    B("latch", (.06, -.042, .09), (.01, .006, .03), CHROME, r, .002)
    C("latch screw", (.06, -.0455, .09), .003, .002, BLACKB, r, axis="Y", verts=10)
    B("hasp", (.066, -.044, .065), (.006, .004, .016), CHROME, r, .001)
    w.quad("warning", (0, -.0417, .125), .032, .032, AT.mat(), r, uvrect=UV_WARN)
    for x in (-.035, .035):
        C("conduit", (x, 0, .195), .011, .03, CHROME, r, verts=14)
        C("lock nut", (x, 0, .183), .015, .005, CHROME, r, verts=6)
    return r, {"label": "소형 퓨즈함", "role": "prop", "display": ["shelf", "counter", "table", "floor"]}


def label_tape_roll():
    v = "label_tape_roll"
    r = root(v)
    ring = [(.0125, 0), (.028, 0), (.028, .012), (.0125, .012), (.0125, 0)]
    core = [(.0095, 0), (.0125, 0), (.0125, .013), (.0095, .013), (.0095, 0)]
    for (loc, col, axis) in (((0, 0, 0), "red", "Z"), ((.008, .006, .0125), "black", "Z"), ((.066, .0, .028), "blue", "X")):
        if axis == "Z":
            w.lathe("tape roll", ring, TAPE[col], r, loc=loc, segs=28, cap=False)
            w.lathe("core", core, WHITE, r, loc=(loc[0], loc[1], loc[2] - .0005), segs=20, cap=False)
        else:
            w.lathe("tape roll", [(a, b - .006) for a, b in ring], TAPE[col], r, loc=loc, axis="X", segs=28, cap=False)
            w.lathe("core", [(a, b - .0065) for a, b in core], WHITE, r, loc=loc, axis="X", segs=20, cap=False)
    B("tape tail", (.066, -.05, .0006), (.012, .05, .0008), TAPE["blue"], r, 0)
    return r, {"label": "라벨 테이프", "role": "prop", "display": ["shelf", "counter", "table"]}


# ================================================================ build
BUILDERS = [knife_switch_panel, meter_panel, rotary_dial_box, slider_mixer,
            toggle_switch_plate, push_button_box, pressure_gauge, indicator_lamp_strip, dial_knob_set, joystick_lever,
            keypad_metal, wire_spool, fuse_box_small, label_tape_roll]
roots, man = [], {}
for fn in BUILDERS:
    rt, spec = fn()
    roots.append(rt)
    man[rt.name] = spec
AT.bake()
for rt in roots:
    w.finalize(rt)
bpy.context.scene.frame_set(1)
for rt in roots:
    man[rt.name]["tris"] = w.tris(rt)
    man[rt.name]["drawCalls"] = w.draw_calls(rt)
manifest, step, cols = m.export(KIT, roots, man, meta={"shop": "UI", "notes": "assets-src/market/WEB_UI_NOTES.md"})
for v_ in manifest["variants"]:
    print("VARIANT", v_["node"], v_["role"], v_["size"], v_["tris"], v_["drawCalls"], flush=True)
if RENDER:
    m.preview(KIT, step, cols, res=(1400, 900), samples=20)
    for rt, spec in zip(roots, man.values()):
        if spec["role"] == "hero":
            w.shot_root(KIT, rt.name, samples=20)
    w.shot_root(KIT, "UI.knife_switch_panel", suffix="_open", frame=18, samples=16)
    w.shot_root(KIT, "UI.meter_panel", suffix="_action", frame=17, samples=16)
    w.shot_root(KIT, "UI.rotary_dial_box", suffix="_turn", frame=33, samples=16, dirv=(.2, -1, .3))
    w.shot_root(KIT, "UI.slider_mixer", suffix="_move", frame=10, samples=16)
    for rt, spec in zip(roots, man.values()):
        if spec["role"] != "hero":
            w.shot_root(KIT, rt.name, res=(520, 520), samples=12)
print("UI_DONE", flush=True)
