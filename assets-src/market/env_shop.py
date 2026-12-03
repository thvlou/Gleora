"""env_shop — 가게 내부 모듈 키트 (바닥·벽·천장 2 m 타일, 벽 선반, 유리장, 카운터, 서랍장, 타공판, 조명, 상자, 출구).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/env_shop.py

CONTRACT 치수: 내부 폭 3.7(런타임 갱신, 벽 x=±1.85) × 깊이 12 × 높이 3.2 m, 2 m 타일, 선반 단 0.35/0.75/1.15/1.55/1.95 m (깊이 0.42),
카운터·유리장 윗면 0.95 m. 정면 -Y = 통로(사용자) 쪽. 모든 방 모듈은 바닥 높이(z=0)에 놓는다.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import bpy
from mathutils import Vector
import market_core as m
import env_common as E

KIT = "env_shop"
m.reset()
bpy.context.scene.render.fps = 30
CEIL = 3.2
HALF_W = 1.85                       # interior half width (runtime: walls at x = ±1.85)

# ---------------------------------------------------------------- materials
M = {}
M["floor"] = E.mat("shop floor", "concrete_worn", (.52, .50, .46), 1024, 301, normal=.7)
M["plaster"] = E.mat("shop plaster", "plaster_old", (.76, .72, .63), 512, 302, normal=.6)
M["board"] = E.mat("shop board", "wood_weathered", (.36, .29, .21), 512, 303, normal=.8)
M["board_paint"] = E.mat("shop board paint", "paint_worn", (.30, .40, .36), 512, 304, normal=.7)
M["timber"] = E.mat("shop timber", "wood", (.33, .23, .14), 512, 305, normal=.7)
M["rust"] = E.mat("shop rust iron", "rust_iron", (.12, .10, .09), 512, 306, metallic=.3)
M["steel"] = E.mat("shop dark steel", "sheet_paint", (.16, .18, .17), 512, 316, normal=.4)
M["green_metal"] = E.mat("shop green metal", "sheet_paint", (.38, .45, .39), 512, 307)
M["grey_metal"] = E.mat("shop grey metal", "sheet_paint", (.58, .58, .54), 256, 308)
M["galv"] = E.mat("shop galvanised", "galvanized", None, 512, 309, metallic=.6)
M["cab_wood"] = E.mat("cabinet wood", "wood_varnish", (.36, .21, .11), 512, 310, normal=.6)
M["top_wood"] = E.mat("counter top", "wood_varnish", (.44, .29, .16), 512, 311, normal=.6)
M["enamel"] = E.mat("shade enamel", "enamel", (.86, .85, .80), 256, 312)
M["enamel_green"] = E.mat("lamp green enamel", "enamel", (.30, .40, .33), 256, 313)
M["brass"] = E.mat("shop brass", "brass", None, 256, 314, metallic=.9, normal=.3)
M["paper"] = E.mat("label paper", "paper", (.86, .82, .70), 256, 315, normal=.2)
M["black"] = E.flat("shop black", (.03, .03, .03), 0, .6)
M["glass_bulb"] = E.flat("shop bulb glass", (1.0, .92, .78), 0, .05, alpha=.4, emission=((1.0, .78, .5), 2.0))
M["filament"] = E.flat("shop filament", (1.0, .6, .25), 0, .5, emission=((1.0, .58, .22), 30))
M["cable"] = E.flat("shop cable", (.05, .045, .04), 0, .55)


def glass_mat(name, seed, base_alpha=.16, dirt=.45, size=512):
    rng = np.random.default_rng(seed)
    smudge = m.fbm(size, 4, rng, 5)
    spots = m._smooth(m.fbm(size, 40, rng, 2), .7, .8)
    streak = m._smooth(m.fbm(size, 2, rng, 4, sx=8, sy=.4), .55, .8)
    d = np.clip(m._smooth(smudge, .45, .85) * .7 + spots * .5 + streak * .4, 0, 1)
    alb = np.ones((size, size, 3)) * np.array((.78, .82, .80))
    alb = alb * (1 - d[..., None] * .5) + np.array((.42, .36, .26)) * d[..., None] * .5
    alpha = base_alpha + dirt * d
    return E.mat_arrays(name, alb, .05 + .5 * d, None, alpha=alpha)


M["glass"] = glass_mat("cabinet glass", 320, .07, .22)
M["skylight"] = glass_mat("skylight glass", 321, .3, .5)


def pegboard_mat():
    n = 512
    rng = np.random.default_rng(330)
    alb, rough, h = E.preset_arrays("wood_varnish", n, 331, (.50, .38, .25))   # brown hardboard
    yy, xx = np.mgrid[0:n, 0:n]
    pitch = n / 20
    dx = (xx % pitch) - pitch / 2
    dy = (yy % pitch) - pitch / 2
    hole = 1 - m._smooth(np.sqrt(dx * dx + dy * dy), 3.2, 4.4)
    alb = alb * (1 - hole[..., None] * .92)
    return E.mat_arrays("pegboard", alb, np.clip(rough + hole * .2, 0, 1), h * .3 - hole * 2.0, normal=.8)


M["peg"] = pegboard_mat()


def cardboard_mats():
    n = 512
    rng = np.random.default_rng(340)
    alb, rough, h = E.preset_arrays("cardboard", n, 341, (.56, .43, .28))
    flute = (np.sin(np.arange(n) / n * 2 * np.pi * 70) * .5 + .5)[None, :] * np.ones((n, 1))
    plain = E.mat_arrays("cardboard", alb, rough, h + flute * .05, normal=.4)
    # stamp decal (ink with alpha): generic numbers only
    ink = np.ones((256, 256, 3)) * np.array((.16, .12, .10))
    a = np.zeros((256, 256))
    img = np.zeros((256, 256, 3))
    E.stamp_text(img, "No.12", 40, 52, 6, (1, 1, 1), rng, 1.0)
    E.stamp_text(img, "35", 74, 120, 10, (1, 1, 1), rng, 1.0)
    a = img[..., 0] * (m.fbm(256, 20, rng, 3) > .22)
    # stamp border
    a[30:34, 18:236] = a[220:224, 18:236] = .9
    a[30:224, 18:22] = a[30:224, 232:236] = .9
    a *= (m.fbm(256, 30, rng, 3) * .6 + .5)
    stamp = E.mat_arrays("box stamp", ink, np.full((256, 256), .7), None, alpha=np.clip(a * 1.2, 0, 1), clip=True)
    tape = E.mat("packing tape", "plastic", (.66, .50, .30), 256, 342, normal=.2)
    return plain, stamp, tape


M["card"], M["stamp"], M["tape"] = cardboard_mats()


# ---------------------------------------------------------------- room tiles

def room_floor():
    rng = np.random.default_rng(1)
    r = m.empty("ENV.room_floor")
    ph = rng.random(4) * 6

    def fn(u, v):
        x, y = -1 + 2 * u, -1 + 2 * v
        f = (1 - abs(x) ** 8) * (1 - abs(y) ** 8)
        return (x, y, f * (.003 * math.sin(x * 2.3 + ph[0]) * math.sin(y * 1.9 + ph[1]) - .004 *
                           math.exp(-((x + .3) ** 2 + (y - .4) ** 2) / .2)))
    E.surface("floor", 14, 14, fn, M["floor"], r, uvscale=(1, 1))
    for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        E.mesh("floor skirt", [(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], -.05), (a[0], a[1], -.05)],
               [(0, 3, 2, 1)], M["floor"], r, uv=1.0)
    # a few loose bits of grit / a bent nail / a paper scrap
    for i in range(6):
        E.m.sphere("grit", (rng.uniform(-.9, .9), rng.uniform(-.9, .9), .003), rng.uniform(.004, .009), M["floor"], r,
                   scale=(1, .8, .5), seg=6, uv=.1)
    E.m.tube("bent nail", [(.42, -.3, .002), (.46, -.29, .002), (.475, -.27, .006)], .0015, M["rust"], r, res=3)
    E.surface("paper scrap", 3, 2, lambda u, v: (-.5 + u * .09, .55 + v * .06, .001 + .008 * u * u), M["paper"], r,
              uvscale=(.5, .5))
    return r


def room_wall():
    """Old plaster over a plank wainscot, timber posts at the tile edges, conduit. Face at y=0, front -Y."""
    rng = np.random.default_rng(2)
    r = m.empty("ENV.room_wall")
    E.blk("plaster", (-1, 0, 1.06), (1, .1, CEIL), M["plaster"], r, bev=.0, uv=1.3)
    # plaster edge relief: slightly proud patches
    for i in range(3):
        x, z = rng.uniform(-.7, .7), rng.uniform(1.3, 2.8)
        w, h = rng.uniform(.2, .45), rng.uniform(.15, .35)
        E.blk("plaster patch", (x - w / 2, -.006, z - h / 2), (x + w / 2, .0, z + h / 2), M["plaster"], r, bev=.004,
              uv=1.3)
    z = .0
    while z < 1.0:
        w = min(rng.uniform(.13, .17), 1.02 - z)
        E.board("wainscot board", (-1, -.012, z + w / 2), (1, -.012, z + w / 2), w - .006, .02, (0, -1, 0),
                M["board_paint"] if rng.random() < .55 else M["board"], r)
        z += w
    E.board("chair rail", (-1, -.03, 1.04), (1, -.03, 1.04), .06, .03, (0, -1, 0), M["timber"], r, bev=.006)
    E.board("skirting", (-1, -.03, .07), (1, -.03, .07), .14, .02, (0, -1, 0), M["timber"], r)
    for x in (-1, 1):
        s = 1 if x < 0 else -1
        E.blk("post", (x if x < 0 else x - .06, -.07, 0), (x + .06 if x < 0 else x, .0, CEIL), M["timber"], r, bev=.006)
    E.blk("wall plate", (-1, -.09, CEIL - .16), (1, .0, CEIL), M["timber"], r, bev=.008)
    E.rod("conduit", (-1, -.035, 2.72), (1, -.035, 2.72), .012, M["grey_metal"], r)
    for x in (-.6, .3):
        E.blk("saddle", (x - .015, -.05, 2.70), (x + .015, -.01, 2.74), M["rust"], r, bev=0)
    for i in range(4):
        x, zz = rng.uniform(-.8, .8), rng.uniform(1.4, 2.4)
        E.rod("nail", (x, 0, zz), (x, -.03, zz - .004), .0022, M["rust"], r, verts=5)
    return r


def room_wall_b():
    """Corrugated galvanised upper wall on girts + painted plywood dado. Face at y=0, front -Y."""
    rng = np.random.default_rng(3)
    r = m.empty("ENV.room_wall_b")
    E.blk("backing", (-1, .02, 0), (1, .06, CEIL), E.flat("shop wall void", (.05, .045, .04), 0, .95), r, bev=0)
    for i, (xc, wd) in enumerate(((-.5, 1.05), (.5, 1.05))):
        o = E.corrugated("wall sheet", wd, CEIL - .95 - .16, M["galv"], r, wobble=.004, seed=10 + i, uvsize=.8)
        o.location = (xc, -.0 + .004 * i, .95)
    for z in (1.2, 2.1, 2.9):
        E.blk("girt", (-1, .0, z), (1, .02, z + .08), M["timber"], r, bev=.004)
        for x in np.linspace(-.9, .9, 7):
            E.bolt("sheet screw", (x, -.012, z + .04), .007, M["galv"], r)
    E.blk("dado ply", (-1, -.02, .0), (1, .0, .95), M["board_paint"], r, bev=.004, uv=1.0)
    E.board("dado cap", (-1, -.035, .95), (1, -.035, .95), .05, .03, (0, -1, 0), M["timber"], r, bev=.006)
    E.blk("kick plate", (-1, -.026, 0), (1, -.02, .16), M["galv"], r, bev=.002)
    for x in (-1, 1):
        E.blk("post", (x if x < 0 else x - .06, -.07, 0), (x + .06 if x < 0 else x, .0, CEIL), M["timber"], r, bev=.006)
    E.blk("wall plate", (-1, -.09, CEIL - .16), (1, .0, CEIL), M["timber"], r, bev=.008)
    E.rod("conduit", (-1, -.035, 2.72), (1, -.035, 2.72), .012, M["grey_metal"], r)
    E.blk("switch box", (.55, -.06, 1.25), (.67, -.01, 1.42), M["grey_metal"], r, bev=.006)
    E.rod("switch drop", (.61, -.035, 1.42), (.61, -.035, 2.71), .008, M["grey_metal"], r)
    return r


def room_ceiling():
    """Exposed timber beam + purlins, plank boards, and a glazed skylight strip along Y. Origin at floor level."""
    r = m.empty("ENV.room_ceiling")
    E.blk("beam", (-1, -.08, CEIL - .24), (1, .08, CEIL + .02), M["timber"], r, bev=.01)
    for x in (-.46, .46):
        E.blk("purlin", (x - .05, -1, CEIL - .02), (x + .05, 1, CEIL + .1), M["timber"], r, bev=.006)
    for side in (-1, 1):
        x0, x1 = (-1, -.51) if side < 0 else (.51, 1)
        x = x0
        while x < x1 - .01:
            w = min(.12, x1 - x)
            E.board("ceiling board", (x + w / 2, -1, CEIL + .11), (x + w / 2, 1, CEIL + .11), w - .006, .02, (0, 0, -1),
                    M["board"], r)
            x += w
    # skylight: glass panes on T-bars, slight fall
    E.blk("skylight", (-.41, -1, CEIL + .155), (.41, 1, CEIL + .165), M["skylight"], r, bev=0, uv=1.0)
    for x0, x1 in ((-1, -.43), (.43, 1)):      # roof deck above the boards (closes the ceiling seen from below)
        E.blk("roof deck", (x0, -1, CEIL + .125), (x1, 1, CEIL + .145), M["board"], r, bev=0, uv=1.0)
    for x in (-.41, 0, .41):
        E.blk("glazing bar", (x - .015, -1, CEIL + .1), (x + .015, 1, CEIL + .16), M["rust"], r, bev=.002)
    for y in (-.5, .5):
        E.blk("glazing cross", (-.41, y - .012, CEIL + .13), (.41, y + .012, CEIL + .16), M["rust"], r, bev=.002)
    # a few dead leaves lying on the glass
    leaf = E.flat("dead leaf", (.42, .30, .12), 0, .8)
    rng = np.random.default_rng(4)
    for i in range(5):
        c = Vector((rng.uniform(-.35, .35), rng.uniform(-.9, .9), CEIL + .165))
        a = rng.uniform(0, 6.3)
        d = Vector((math.cos(a), math.sin(a), 0)) * .04
        n = Vector((-math.sin(a), math.cos(a), 0)) * .015
        E.mesh("leaf", [tuple(c - d), tuple(c + n), tuple(c + d), tuple(c - n)], [(0, 1, 2, 3)], leaf, r, uv=.1)
    return r


# ---------------------------------------------------------------- display furniture

SHELF_Z = (.35, .75, 1.15, 1.55, 1.95)


def angle_post(r, x, y, z0, z1, ox, oy, mat_, w=.04, t=.004):
    """L-section upright at (x,y); flanges point toward ox/oy (±1)."""
    E.blk("angle a", (min(x, x + ox * w), y - t / 2 if oy == 0 else min(y, y + oy * t), z0),
          (max(x, x + ox * w), y + t / 2 if oy == 0 else max(y, y + oy * t), z1), mat_, r, bev=.0015)
    E.blk("angle b", (min(x, x + ox * t), min(y, y + oy * w), z0), (max(x, x + ox * t), max(y, y + oy * w), z1), mat_,
          r, bev=.0015)


def shelf_wall():
    rng = np.random.default_rng(10)
    r = m.empty("ENV.shelf_wall")
    w, h, d = 2.0, 2.2, .45
    for x, ox in ((-w / 2, 1), (w / 2, -1)):
        for y, oy in ((-d / 2, 1), (d / 2, -1)):
            angle_post(r, x, y, 0, h, ox, oy, M["steel"])
            E.blk("foot plate", (x - .03 if ox < 0 else x, y - .03 if oy < 0 else y, 0),
                  (x if ox < 0 else x + .03, y if oy < 0 else y + .03, .005), M["steel"], r, bev=0)
    for z in SHELF_Z:
        for y in (-d / 2 + .02, d / 2 - .02):
            E.blk("shelf rail", (-w / 2 + .004, y - .02, z - .065), (w / 2 - .004, y + .02, z - .025), M["steel"], r,
                  bev=.0015)
        yy = -.21
        for k in range(2):
            bw = .21
            sag = rng.uniform(0, .004)
            E.board("shelf plank", (-w / 2 + .01, yy + bw / 2, z - .0125 - sag), (w / 2 - .01, yy + bw / 2, z - .0125),
                    bw - .005, .025, (0, 0, 1), M["board"] if rng.random() < .7 else M["timber"], r)
            yy += bw
        for x in (-w / 2 + .02, w / 2 - .02):
            for y in (-d / 2 + .02, d / 2 - .02):
                E.bolt("bolt", (x, y, z - .045), .006, M["galv"], r, axis="X")
    for zz in ((.05, 1.1), (1.1, 2.15)):
        E.board("x brace", (-w / 2 + .03, d / 2 - .006, zz[0]), (w / 2 - .03, d / 2 - .006, zz[1]), .03, .004, (0, 1, 0),
                M["steel"], r, bev=0)
        E.board("x brace", (w / 2 - .03, d / 2 - .01, zz[0]), (-w / 2 + .03, d / 2 - .01, zz[1]), .03, .004, (0, 1, 0),
                M["steel"], r, bev=0)
    for i, z in enumerate(SHELF_Z):
        m.empty(f"ENV.shelf_wall.slot_{i}", (0, -.1, z), r)
    return r


def glass_cabinet():
    r = m.empty("ENV.glass_cabinet")
    w, d, top = 1.6, .6, .955
    cw = M["cab_wood"]
    E.blk("plinth", (-w / 2, -d / 2, 0), (w / 2, d / 2, .13), cw, r, bev=.008)
    E.blk("plinth kick", (-w / 2 + .02, -d / 2 - .005, .0), (w / 2 - .02, -d / 2 + .01, .05), M["black"], r, bev=.002)
    E.blk("deck", (-w / 2 + .03, -d / 2 + .03, .13), (w / 2 - .03, d / 2 - .03, .145), cw, r, bev=.003)
    p = .035
    for x in (-w / 2, w / 2 - p):
        for y in (-d / 2, d / 2 - p):
            E.blk("corner post", (x, y, .13), (x + p, y + p, top), cw, r, bev=.004)
    for y in (-d / 2, d / 2 - p):
        E.blk("top rail", (-w / 2, y, top - .035), (w / 2, y + p, top), cw, r, bev=.004)
        E.blk("bottom rail", (-w / 2, y, .13), (w / 2, y + p, .17), cw, r, bev=.004)
    for x in (-w / 2, w / 2 - p):
        E.blk("top rail side", (x, -d / 2, top - .035), (x + p, d / 2, top), cw, r, bev=.004)
    E.blk("mid mullion", (-.015, -d / 2, .17), (.015, -d / 2 + .02, top - .035), cw, r, bev=.003)
    g = M["glass"]
    gz0, gz1 = .17, top - .035
    E.blk("glass front", (-w / 2 + p, -d / 2 + .012, gz0), (w / 2 - p, -d / 2 + .018, gz1), g, r, bev=0, uv=1.0)
    for x in (-w / 2 + .012, w / 2 - .018):
        E.blk("glass side", (x, -d / 2 + p, gz0), (x + .006, d / 2 - p, gz1), g, r, bev=0, uv=1.0)
    E.blk("glass top", (-w / 2 + p - .01, -d / 2 + p - .01, top - .008), (w / 2 - p + .01, d / 2 - p + .01, top), g, r,
          bev=0, uv=1.0)
    # sliding back doors (owner side): two framed panes on offset tracks
    for i, (x0, x1) in enumerate(((-w / 2 + p, .02), (-.02, w / 2 - p))):
        y = d / 2 - .02 - i * .014
        E.blk("door pane", (x0 + .02, y - .003, gz0 + .02), (x1 - .02, y + .003, gz1 - .02), g, r, bev=0, uv=1.0)
        E.blk("door frame b", (x0, y - .006, gz0), (x1, y + .006, gz0 + .025), cw, r, bev=.002)
        E.blk("door frame t", (x0, y - .006, gz1 - .025), (x1, y + .006, gz1), cw, r, bev=.002)
        E.blk("door pull", (x1 - .09 if i == 0 else x0 + .06, y + .005, .45), (x1 - .06 if i == 0 else x0 + .09, y + .01,
                                                                                .52), M["brass"], r, bev=.002)
    shelf_z = (.40, .67)
    for z in shelf_z:
        E.blk("glass shelf", (-w / 2 + .05, -d / 2 + .05, z - .006), (w / 2 - .05, d / 2 - .05, z), g, r, bev=0, uv=1.0)
        for x in (-w / 2 + .05, w / 2 - .07):
            for y in (-d / 2 + .06, d / 2 - .08):
                E.blk("shelf clip", (x, y, z - .016), (x + .02, y + .02, z - .006), M["brass"], r, bev=0)
    m.empty("ENV.glass_cabinet.slot_top", (0, 0, top), r)
    m.empty("ENV.glass_cabinet.slot_in_0", (0, 0, shelf_z[0]), r)
    m.empty("ENV.glass_cabinet.slot_in_1", (0, 0, shelf_z[1]), r)
    m.empty("ENV.glass_cabinet.slot_deck", (0, 0, .145), r)
    return r


def counter():
    rng = np.random.default_rng(20)
    r = m.empty("ENV.counter")
    w, d, top = 2.0, .7, .95
    tw = M["top_wood"]
    E.blk("counter top", (-w / 2 - .02, -d / 2 - .03, top - .045), (w / 2 + .02, d / 2, top), tw, r, bev=.012)
    E.blk("carcass", (-w / 2 + .02, -d / 2 + .02, .08), (w / 2 - .02, d / 2 - .02, top - .045), M["cab_wood"], r,
          bev=.006)
    E.blk("toe kick", (-w / 2 + .05, -d / 2 + .06, 0), (w / 2 - .05, d / 2 - .05, .08), M["black"], r, bev=.002)
    # front (customer side, -Y): 3 drawers over 3 panelled doors
    yf = -d / 2 + .02
    n = 3
    cw = (w - .08) / n
    for i in range(n):
        x0 = -w / 2 + .04 + i * cw
        out = rng.uniform(0, .03) if i == 1 else 0
        E.blk("drawer front", (x0 + .01, yf - .022 - out, top - .2), (x0 + cw - .01, yf - out, top - .06),
              M["cab_wood"], r, bev=.005)
        E.blk("drawer pull", (x0 + cw / 2 - .05, yf - .04 - out, top - .14), (x0 + cw / 2 + .05, yf - .022 - out,
                                                                                top - .125), M["brass"], r, bev=.003)
        E.blk("door stile", (x0 + .01, yf - .02, .1), (x0 + cw - .01, yf, top - .22), M["cab_wood"], r, bev=.005)
        E.blk("door panel", (x0 + .07, yf - .028, .16), (x0 + cw - .07, yf - .018, top - .28), M["top_wood"], r,
              bev=.01)
        E.blk("door knob", (x0 + cw - .06, yf - .04, .5), (x0 + cw - .04, yf - .02, .53), M["brass"], r, bev=.002)
    # worn edge strip / brass corner guards
    for x in (-w / 2 - .02, w / 2 + .02 - .03):
        E.blk("corner guard", (x, -d / 2 - .035, top - .05), (x + .03, -d / 2 + .0, top + .002), M["brass"], r, bev=.002)
    m.empty("ENV.counter.slot_top", (0, 0, top), r)
    return r


def drawer_cabinet():
    rng = np.random.default_rng(30)
    r = m.empty("ENV.drawer_cabinet")
    w, h, d = .9, 1.3, .45
    gm = M["green_metal"]
    E.blk("cab body", (-w / 2, -d / 2 + .01, .06), (w / 2, d / 2, h), gm, r, bev=.006)
    E.blk("cab plinth", (-w / 2 + .02, -d / 2 + .03, 0), (w / 2 - .02, d / 2 - .02, .06), M["black"], r, bev=.003)
    E.blk("cab top", (-w / 2 - .01, -d / 2, h - .02), (w / 2 + .01, d / 2 + .005, h + .005), gm, r, bev=.004)
    cols, rows = 5, 11
    cw = (w - .04) / cols
    rh = (h - .12) / rows
    y = -d / 2 + .01
    lab_m = M["paper"]
    for i in range(cols):
        for j in range(rows):
            x0 = -w / 2 + .02 + i * cw
            z0 = .08 + j * rh
            out = rng.choice([0, 0, 0, 0, 0, 0, .02, .05, .1])
            E.blk("drawer", (x0 + .004, y - .018 - out, z0 + .004), (x0 + cw - .004, y - out, z0 + rh - .004), gm, r,
                  bev=.002, uv=.25)
            E.blk("label frame", (x0 + cw / 2 - .035, y - .021 - out, z0 + rh * .55), (x0 + cw / 2 + .035,
                                                                                       y - .018 - out, z0 + rh * .85),
                  M["galv"], r, bev=0, uv=.1)
            E.blk("label", (x0 + cw / 2 - .03, y - .0215 - out, z0 + rh * .58), (x0 + cw / 2 + .03, y - .02 - out,
                                                                                 z0 + rh * .82), lab_m, r, bev=0, uv=.15)
            E.blk("pull", (x0 + cw / 2 - .025, y - .03 - out, z0 + rh * .22), (x0 + cw / 2 + .025, y - .018 - out,
                                                                               z0 + rh * .4), M["galv"], r, bev=0,
                  uv=.1)
    return r


def pegboard():
    r = m.empty("ENV.pegboard")
    w, h = 2.0, 1.2
    E.blk("peg board", (-w / 2, -.006, 0), (w / 2, .0, h), M["peg"], r, bev=0, uv=.5)
    for x in (-w / 2 + .02, 0, w / 2 - .02):
        E.blk("spacer", (x - .02, .0, 0), (x + .02, .025, h), M["timber"], r, bev=.002)
    for (a, b) in (((-w / 2, 0), (w / 2, 0)), ((-w / 2, h), (w / 2, h))):
        zc = a[1] + (.02 if a[1] == 0 else -.02)
        E.board("peg frame", (a[0], -.012, zc), (b[0], -.012, zc), .04, .014, (0, -1, 0), M["timber"], r)
    for x in (-w / 2 + .02, w / 2 - .02):
        E.board("peg frame", (x, -.012, .04), (x, -.012, h - .04), .04, .014, (0, -1, 0), M["timber"], r)
    hooks = [(-.75, .95), (-.25, .95), (.25, .95), (.75, .95), (-.5, .5), (.5, .5)]
    for i, (x, z) in enumerate(hooks):
        L = .12 if i < 4 else .16
        E.m.tube("peg hook", [(x, .0, z + .02), (x, -.01, z), (x, -L * .6, z - .005), (x, -L, z + .01),
                              (x, -L - .01, z + .035)], .0028, M["galv"], r, res=3)
        E.blk("hook plate", (x - .012, -.008, z - .01), (x + .012, -.004, z + .03), M["galv"], r, bev=0, uv=.1)
        m.empty(f"ENV.pegboard.hook_{i}", (x, -L + .005, z + .005), r)
    return r


def pendant_lamp():
    """Origin = ceiling mount point (top). Hangs down ~0.95 m."""
    r = m.empty("ENV.pendant_lamp")
    E.lathe("canopy", [(0, -.03), (.05, -.03), (.055, -.01), (.06, 0)], M["enamel"], r, segs=16)
    E.rod("cord", (0, 0, -.03), (0, 0, -.78), .004, M["cable"], r, verts=6)
    E.lathe("holder", [(0, -.78), (.02, -.78), (.022, -.84), (.03, -.85), (.03, -.86), (.0, -.86)], M["black"], r, segs=12)
    # enamel shade: outer cream, flared rim with rolled edge (outer + inner surface)
    out = [(.03, -.84), (.06, -.85), (.12, -.88), (.18, -.93), (.215, -.975), (.225, -.985), (.22, -.99)]
    inn = [(.215, -.982), (.175, -.94), (.115, -.892), (.058, -.862), (.032, -.852)]
    E.lathe("shade", out + inn, M["enamel"], r, segs=28)
    E.lathe("bulb", [(.012, -.86), (.02, -.875), (.03, -.9), (.031, -.915), (.024, -.935), (.012, -.945), (0, -.947)],
            M["glass_bulb"], r, segs=12)
    E.m.tube("filament", [(-.007, 0, -.91), (0, .002, -.918), (.007, 0, -.91)], .0013, M["filament"], r, res=3)
    return r


def desk_lamp_arm():
    r = m.empty("ENV.desk_lamp_arm")
    em = M["enamel_green"]
    E.lathe("lamp base", [(0, 0), (.09, 0), (.095, .01), (.09, .03), (.035, .04), (.025, .06), (0, .06)],
            M["enamel_green"], r, segs=24)
    p0 = Vector((0, 0, .06)); p1 = Vector((.05, .02, .42)); p2 = Vector((.32, .04, .62))
    for off in (-.012, .012):
        o = Vector((0, off, 0))
        E.rod("arm bar", p0 + o, p1 + o, .005, em, r, verts=6)
        E.rod("arm bar", p1 + o, p2 + o, .005, em, r, verts=6)
    for a, b in ((p0, p1), (p1, p2)):
        mid = a.lerp(b, .5) + Vector((0, .03, 0))
        pts = [tuple(a.lerp(b, .25 + .5 * t / 14) + Vector((0, .03, .007 * math.sin(t * 2.2)))) for t in range(15)]
        E.m.tube("spring", pts, .004, M["galv"], r, res=2)
    for p in (p0, p1, p2):
        E.m.cyl("knuckle", tuple(p), .014, .04, M["rust"], r, axis="Y", verts=10)
    # shade: cone with rim, pointing down-forward
    shade = m.empty("ENV.desk_lamp_arm.head", tuple(p2), r)
    E.lathe("shade", [(.02, .0), (.03, -.02), (.06, -.06), (.085, -.12), (.09, -.13), (.085, -.128), (.055, -.06),
                      (.026, -.022)], em, shade, segs=24, loc=(0, 0, 0))
    E.lathe("bulb", [(.01, -.04), (.024, -.06), (.026, -.08), (.016, -.098), (0, -.1)], M["glass_bulb"], shade, segs=10)
    shade.rotation_euler = (0, math.radians(28), 0)
    return r


def stool_bar():
    r = m.empty("ENV.stool_bar")
    E.lathe("seat", [(0, .72), (.17, .72), (.178, .735), (.172, .758), (0, .76)], M["timber"], r, segs=24)
    E.lathe("seat ring", [(.13, .69), (.14, .705), (.13, .72)], M["rust"], r, segs=16)
    for k in range(4):
        a = k / 4 * 2 * math.pi + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        E.rod("leg", (c * .13, s * .13, .71), (c * .22, s * .22, 0), .012, M["rust"], r, verts=8)
        E.m.cyl("cap", (c * .22, s * .22, .008), .015, .016, M["black"], r, verts=8, bev=0)
    for z, rr in ((.25, .195), (.48, .165)):
        E.lathe("ring", [(rr - .008, z - .008), (rr, z), (rr - .008, z + .008)], M["rust"], r, segs=20)
    return r


def crate(r, name, loc, rotz, size, seed):
    rng = np.random.default_rng(seed)
    c = m.empty(name, loc, r, rot=(0, 0, rotz))
    w, d, h = size
    t = .014
    for zc in (h * .22, h * .62):
        for sgn in (-1, 1):
            E.board("crate side", (-w / 2 + .02, sgn * (d / 2 - t / 2), zc), (w / 2 - .02, sgn * (d / 2 - t / 2), zc),
                    h * .32, t, (0, sgn, 0), M["board"] if rng.random() < .6 else M["timber"], c, bev=.003)
    for sgn in (-1, 1):
        E.board("crate end", (sgn * (w / 2 - t / 2), -d / 2 + .01, h * .45), (sgn * (w / 2 - t / 2), d / 2 - .01,
                                                                             h * .45),
                h * .85, t, (sgn, 0, 0), M["board"], c, bev=.003)
        E.blk("hand hole", (sgn * (w / 2 + .001) - .002, -.06, h * .72), (sgn * (w / 2 + .001) + .002, .06, h * .82),
              M["black"], c, bev=.003)
        for s2 in (-1, 1):
            E.blk("crate post", (sgn * (w / 2 - t) - .012, s2 * (d / 2 - t) - .012, .0),
                  (sgn * (w / 2 - t) + .012, s2 * (d / 2 - t) + .012, h), M["timber"], c, bev=.003)
    for i in range(3):
        y = -d / 2 + .05 + i * (d - .1) / 2
        E.board("crate bottom", (-w / 2 + .01, y, .008), (w / 2 - .01, y, .008), .08, .012, (0, 0, 1), M["board"], c)
    return c


def crate_stack():
    r = m.empty("ENV.crate_stack")
    crate(r, "ENV.crate_stack.crate_a", (0, 0, 0), 0, (.56, .38, .3), 1)
    crate(r, "ENV.crate_stack.crate_b", (.0, .0, .3), .06, (.56, .38, .3), 2)
    crate(r, "ENV.crate_stack.crate_c", (.6, .02, 0), -.04, (.5, .36, .26), 3)
    return r


def box(r, loc, size, rotz=0, open_top=False, rng=None):
    w, d, h = size
    b = E.blk("box", (loc[0] - w / 2, loc[1] - d / 2, loc[2]), (loc[0] + w / 2, loc[1] + d / 2, loc[2] + h), M["card"], r,
              bev=.006, uv=.6)
    E.blk("tape", (loc[0] - .025, loc[1] - d / 2 - .001, loc[2] + h - .12), (loc[0] + .025, loc[1] + d / 2 + .001,
                                                                             loc[2] + h + .001), M["tape"], r, bev=0)
    E.blk("tape", (loc[0] - .025, loc[1] - d / 2 - .001, loc[2] - .0), (loc[0] + .025, loc[1] - d / 2, loc[2] + .1),
          M["tape"], r, bev=0)
    # stamp decal on the front face (-Y)
    s = min(w, h) * .55
    E.m.plane("stamp", (loc[0] + w * .18, loc[1] - d / 2 - .0015, loc[2] + h * .5), (s, s), M["stamp"], r,
              rot=(math.radians(90), 0, rng.uniform(-.1, .1) if rng is not None else 0))
    if open_top:
        for sgn in (-1, 1):
            ang = math.radians(rng.uniform(100, 140))
            p = (loc[0], loc[1] + sgn * d / 2, loc[2] + h)
            q = (loc[0], loc[1] + sgn * (d / 2 + math.cos(math.pi - ang) * d * .48), loc[2] + h + math.sin(ang) * d * .48)
            E.board("flap", p, q, w - .01, .004, (0, -sgn * math.sin(ang), math.cos(ang)), M["card"], r, bev=0, uv=.6)
    return b


def box_stack():
    rng = np.random.default_rng(40)
    r = m.empty("ENV.box_stack")
    box(r, (0, 0, 0), (.6, .42, .38), rng=rng)
    box(r, (.02, .01, .38), (.5, .38, .3), rng=rng)
    box(r, (-.02, 0, .68), (.42, .32, .26), open_top=True, rng=rng)
    box(r, (.62, -.02, 0), (.44, .36, .32), rng=rng)
    return r


def exit_frame():
    """Far-end wall 3.7 × 3.2 with a 1.6 m steel-framed doorway and two sheet-metal door leaves ajar.
    Face (room side) at y=0 looking -Y; outside is +Y. Doors are hinged parts with a toggle clip."""
    rng = np.random.default_rng(50)
    r = m.empty("ENV.exit_frame")
    W2, dw, dh = HALF_W, 1.6, 2.25
    E.blk("end wall L", (-W2, 0, 0), (-dw / 2 - .06, .14, CEIL), M["plaster"], r, bev=.006, uv=1.6)
    E.blk("end wall R", (dw / 2 + .06, 0, 0), (W2, .14, CEIL), M["plaster"], r, bev=.006, uv=1.6)
    E.blk("end wall T", (-dw / 2 - .06, 0, dh + .06), (dw / 2 + .06, .14, CEIL), M["plaster"], r, bev=.006, uv=1.6)
    # dado boards on the end wall
    for (x0, x1) in ((-W2 + .06, -dw / 2 - .08), (dw / 2 + .08, W2 - .06)):
        z = 0
        while z < 1.0:
            wv = min(rng.uniform(.13, .17), 1.02 - z)
            E.board("end board", (x0, -.012, z + wv / 2), (x1, -.012, z + wv / 2), wv - .006, .02, (0, -1, 0),
                    M["board_paint"] if rng.random() < .5 else M["board"], r)
            z += wv
    # steel channel frame
    fm = M["green_metal"]
    for x in (-dw / 2 - .06, dw / 2):
        E.blk("jamb", (x, -.04, 0), (x + .06, .16, dh + .06), fm, r, bev=.003)
    E.blk("head", (-dw / 2 - .06, -.04, dh), (dw / 2 + .06, .16, dh + .06), fm, r, bev=.003)
    E.blk("sill", (-dw / 2, -.02, 0), (dw / 2, .16, .02), M["galv"], r, bev=.002)
    E.blk("sign plate", (-.2, -.045, dh + .12), (.2, -.04, dh + .3), M["enamel"], r, bev=.003)
    # door leaves (sheet metal on a frame), pivots at the hinge
    leaves = []
    for side, ang in ((-1, 70), (1, 22)):
        hx = side * dw / 2
        piv = m.empty(f"ENV.exit_frame.door_{'l' if side < 0 else 'r'}", (hx, .14, 0), r)
        lw = dw / 2 - .01
        x0, x1 = (0, lw) if side < 0 else (-lw, 0)
        E.blk("leaf", (x0, -.0, .02), (x1, .035, dh - .01), M["green_metal"], piv, bev=.004, uv=1.0)
        for z in (.4, 1.1, 1.8):
            E.blk("leaf rib", (x0 + .04, .035, z), (x1 - .04, .05, z + .05), M["green_metal"], piv, bev=.003)
        for z in (.25, dh - .25):
            E.m.cyl("hinge", ((x0 if side < 0 else x1), .02, z), .015, .12, M["rust"], piv, verts=10)
        hx2 = x1 - .08 if side < 0 else x0 + .08
        E.blk("handle", (hx2 - .012, -.04, 1.0), (hx2 + .012, -.0, 1.15), M["rust"], piv, bev=.003)
        E.blk("bolt latch", (hx2 - .01, -.02, dh - .3), (hx2 + .01, -.0, dh - .05), M["rust"], piv, bev=.002)
        piv.rotation_euler = (0, 0, math.radians(-ang * side))
        leaves.append((piv, ang, side))
    piv, ang, side = leaves[1]
    m.anim(piv, "rotation_euler", [(1, (0, 0, math.radians(-22 * side))), (30, (0, 0, math.radians(-85 * side)))],
           "ENV.exit_frame:open")
    piv.rotation_euler = (0, 0, math.radians(-22 * side))
    # bright outdoor backdrop (runtime may hide/replace)
    bd = E.m.plane("ENV.exit_frame.backdrop", (0, 2.4, 1.6), (3.6, 3.2),
                   E.flat("outdoor glow", (1.0, .96, .88), 0, 1, emission=((1.0, .95, .85), 3.0)), r,
                   rot=(math.radians(90), 0, 0))
    bd.name = "ENV.exit_frame.backdrop"
    E.blk("outside ground", (-dw / 2 - .3, .16, -.02), (dw / 2 + .3, 2.4, 0), M["floor"], r, bev=0, uv=1.0)
    return r


# ---------------------------------------------------------------- build

roots = [room_floor(), room_wall(), room_wall_b(), room_ceiling(), shelf_wall(), glass_cabinet(), counter(),
         drawer_cabinet(), pegboard(), pendant_lamp(), desk_lamp_arm(), stool_bar(), crate_stack(), box_stack(),
         exit_frame()]
KEEP = {"ENV.exit_frame.backdrop"}
for rt in roots:
    E.finalize(rt, keep=KEEP)

LABELS = {
    "ENV.room_floor": ("가게 바닥 2×2 m", ["floor"], {"tile": 2.0}),
    "ENV.room_wall": ("가게 벽 — 회벽·판자", ["wall"], {"tile": 2.0, "face": "y=0 facing -Y"}),
    "ENV.room_wall_b": ("가게 벽 — 함석·합판", ["wall"], {"tile": 2.0, "face": "y=0 facing -Y"}),
    "ENV.room_ceiling": ("가게 천장 — 보·채광창", ["ceiling"], {"tile": 2.0, "ceiling_z": CEIL,
                                                         "origin": "floor level"}),
    "ENV.shelf_wall": ("철제 벽 선반", ["wall"], {"slots": [f"ENV.shelf_wall.slot_{i}" for i in range(5)],
                                            "shelf_z": list(SHELF_Z), "shelf_depth": .42}),
    "ENV.glass_cabinet": ("유리 진열장", ["floor"], {"slots": ["ENV.glass_cabinet.slot_top", "ENV.glass_cabinet.slot_in_0",
                                                          "ENV.glass_cabinet.slot_in_1",
                                                          "ENV.glass_cabinet.slot_deck"]}),
    "ENV.counter": ("나무 카운터", ["floor"], {"slots": ["ENV.counter.slot_top"]}),
    "ENV.drawer_cabinet": ("부품 서랍장", ["floor"], {}),
    "ENV.pegboard": ("타공판", ["wall"], {"slots": [f"ENV.pegboard.hook_{i}" for i in range(6)]}),
    "ENV.pendant_lamp": ("법랑 펜던트 등", ["hang"], {"origin": "ceiling mount (top)", "bulb_local": [0, -.91, 0]}),
    "ENV.desk_lamp_arm": ("관절 스탠드", ["counter", "table"], {}),
    "ENV.stool_bar": ("높은 의자", ["floor"], {}),
    "ENV.crate_stack": ("쌓인 나무 상자", ["floor"], {}),
    "ENV.box_stack": ("쌓인 종이 상자", ["floor"], {}),
    "ENV.exit_frame": ("안쪽 출구 벽", ["wall"], {"clips": [{"name": "ENV.exit_frame:open", "trigger": "toggle",
                                                       "label": "문"}],
                                            "backdrop": "ENV.exit_frame.backdrop",
                                            "doorway": {"width": 1.6, "height": 2.25}}),
}
man_v = {}
for rt in roots:
    lab, disp, extra = LABELS[rt.name]
    man_v[rt.name] = E.manifest_entry(rt, lab, disp, **extra)
    print("TRIS", rt.name, man_v[rt.name]["tris"], flush=True)
man, step, cols = m.export(KIT, roots, man_v, meta={"notes": "see assets-src/market/ENV_NOTES.md"})
print("GLB bytes", man["bytes"], flush=True)
