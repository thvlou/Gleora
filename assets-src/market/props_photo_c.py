"""Gleora market — PHOTO image-reference item kit (props_photo_c), item cells 1-6 of
design/asset-refs/photo/photo-detail.webp (sizes from photo-scale.webp). See IMAGE_ASSETS.md.

    1 folding bellows camera   2 slide projector   3 developing tank + reel
    4 darkroom timer           5 stereo slide viewer   6 small enlarger

Run headless:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_photo_c.py -- [render=all|none] [pose=<frame>]

Output: src/assets/market/props_photo_c.glb + .json, assets-src/market/blend/props_photo_c.blend,
assets-src/market/previews/props_photo_c*.png and props_photo_c__vs_ref.png (render beside the reference cell).
Generic, unbranded designs; no text, letters or numbers anywhere (dial and scale carry tick marks only).
Blender: Z-up, front -Y. Roots "PHOTO.<variant>", origin bottom centre; moving parts "PHOTO.<variant>.<part>".
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m
import photo_c_common as pc
from photo_c_common import (bx, beam, prism, rrect, lathe, disc, rod, sph, tor, ribbon, card, tube, part, clip,
                            finalize, tris, screw, ppbr, fl, imat, seg, PI, TAU, rad, S, C, MIX, FBM)
import bpy
import numpy as np
from mathutils import Vector

KIT = "props_photo_c"


# ====================================================================== texture presets (sRGB-ish albedo values)

@m.preset
def photo_c_wood(n, rng, color=(.43, .22, .13)):
    """Old camera woodwork: reddish brown, dark grime blotches, pale rubbed spots, black specks."""
    fine = FBM(n, 6, rng, 5, sx=.12, sy=8)
    fig = FBM(n, 2, rng, 4, sx=.3, sy=2)
    lines = S(np.abs(np.sin((fine * 6 + fig * 3) * PI)), 0, .25)
    alb = C(color) * (.78 + .25 * fig[..., None] + .12 * fine[..., None]) * (1 - .2 * (1 - lines)[..., None])
    grime = S(FBM(n, 4, rng, 5), .5, .85)
    alb = alb * (1 - .35 * grime[..., None])
    worn = S(FBM(n, 18, rng, 4), .69, .74)
    alb = MIX(alb, C((.52, .34, .19)), worn * .35)
    specks = S(FBM(n, 110, rng, 2), .74, .78)
    alb = MIX(alb, C((.05, .035, .025)), specks * .5)
    sc = m._scratches(n, rng, 40)
    alb = MIX(alb, C((.50, .33, .19)), sc * .35)
    return alb, .55 + .2 * grime - .1 * worn + .1 * sc, fine * .25 - worn * .2 - sc * .15


@m.preset
def photo_c_leatherette(n, rng, color=(.035, .033, .03)):
    """Black pebbled covering flaking to tan board."""
    pebble = FBM(n, 90, rng, 2)
    flake = S(FBM(n, 24, rng, 4), .70, .73)
    specks = S(FBM(n, 120, rng, 2), .75, .78)
    rub = S(FBM(n, 4, rng, 4), .55, .8)
    alb = C(color) * (.8 + .4 * pebble[..., None]) + C((.05, .035, .02)) * rub[..., None]
    t = np.clip(flake + specks, 0, 1)
    alb = MIX(alb, C((.42, .27, .14)), t * .85)
    return alb, .62 - .1 * rub + .15 * t, pebble * .7 - t * .4


@m.preset
def photo_c_brass(n, rng, color=(.66, .50, .24)):
    tarn = S(FBM(n, 5, rng, 5), .45, .8)
    sc = m._scratches(n, rng, 50)
    alb = C(color) * (.92 + .15 * FBM(n, 30, rng, 2)[..., None]) * (1 - .38 * tarn[..., None])
    alb = MIX(alb, C((.28, .30, .20)), .2 * S(FBM(n, 12, rng, 3), .7, .8))
    return alb, .28 + .28 * tarn + .1 * sc, -sc * .15


@m.preset
def photo_c_bellows(n, rng, color=(.36, .15, .16)):
    grain = FBM(n, 70, rng, 3)
    wear = S(FBM(n, 5, rng, 5), .6, .82)
    alb = C(color) * (.75 + .4 * grain[..., None]) * (1 - .25 * S(FBM(n, 3, rng, 4), .4, .8)[..., None]) \
        + C((.10, .06, .05)) * wear[..., None]
    return alb, .62 + .12 * grain - .12 * wear, grain * .5


@m.preset
def photo_c_handle(n, rng, color=(.34, .17, .10)):
    grain = FBM(n, 60, rng, 3)
    cr = 1 - S(np.abs(FBM(n, 9, rng, 4) - .5), 0, .02)
    scuff = S(FBM(n, 5, rng, 5), .6, .82)
    alb = C(color) * (.75 + .35 * grain[..., None]) * (1 - .45 * cr[..., None]) + C((.10, .07, .04)) * scuff[..., None]
    return alb, .5 + .15 * grain + .2 * scuff, grain * .6 - cr * .5


@m.preset
def photo_c_green(n, rng, color=(.50, .54, .41)):
    """Hammer-ish green enamel on steel: dark specks, small chips to dark metal, edge grime, scratches."""
    tone = FBM(n, 3, rng, 4)
    paint = C(color) * (.88 + .16 * tone[..., None]) * (.96 + .06 * FBM(n, 60, rng, 2)[..., None])
    chips = S(FBM(n, 40, rng, 4), .75, .77)
    specks = S(FBM(n, 220, rng, 2), .755, .785)
    sc = m._scratches(n, rng, 45)
    under = MIX(C((.22, .20, .15)), C((.42, .33, .22)), FBM(n, 8, rng, 3))
    t = np.clip(chips + specks * .6, 0, 1)
    alb = MIX(paint, under, t)
    alb = MIX(alb, C((.70, .70, .60)), sc * .35)
    grime = S(FBM(n, 4, rng, 5), .55, .85)
    alb = alb * (1 - .25 * grime[..., None])
    return alb, .5 + .2 * grime + .2 * t, -t * .35 - sc * .1 + .04 * FBM(n, 40, rng, 2)


@m.preset
def photo_c_blackworn(n, rng, color=(.035, .033, .03)):
    """Black bakelite / crackle paint worn to brown at specks and chips."""
    base = C(color) * (.85 + .3 * FBM(n, 30, rng, 2)[..., None])
    chips = S(FBM(n, 40, rng, 4), .75, .775)
    specks = S(FBM(n, 220, rng, 2), .755, .785)
    sc = m._scratches(n, rng, 90)
    t = np.clip(chips * .8 + specks * .6 + sc * .55, 0, 1)
    under = MIX(C((.30, .22, .15)), C((.50, .40, .30)), FBM(n, 10, rng, 3))
    alb = MIX(base, under, t)
    rub = S(FBM(n, 3, rng, 4), .5, .8)
    alb = alb + .025 * rub[..., None]
    return alb, .5 - .12 * rub + .25 * t, -t * .3 + .05 * FBM(n, 40, rng, 2)


@m.preset
def photo_c_cream(n, rng, color=(.84, .80, .69)):
    """Aged cream enamel / plastic: soft yellowing, grime, dark pin specks, fine scratches."""
    tone = FBM(n, 3, rng, 4)
    alb = C(color) * (.92 + .1 * tone[..., None]) * (.97 + .05 * FBM(n, 50, rng, 2)[..., None])
    grime = S(FBM(n, 5, rng, 5), .58, .85)
    alb = alb * (1 - .22 * grime[..., None])
    specks = S(FBM(n, 170, rng, 2), .75, .78)
    alb = MIX(alb, C((.36, .30, .22)), specks * .55)
    sc = m._scratches(n, rng, 30)
    alb = MIX(alb, C((.55, .50, .42)), sc * .3)
    return alb, .5 + .15 * grime + .1 * sc, FBM(n, 70, rng, 2) * .1 - sc * .08


@m.preset
def photo_c_pink(n, rng, color=(.78, .52, .45)):
    """Salmon moulded plastic with white craze lines and pale scuffs."""
    tone = FBM(n, 3, rng, 4)
    alb = C(color) * (.9 + .14 * tone[..., None]) * (.97 + .05 * FBM(n, 70, rng, 2)[..., None])
    craze = 1 - S(np.abs(FBM(n, 4, rng, 3, sx=1, sy=1) - .5), 0, .006)
    craze2 = 1 - S(np.abs(FBM(n, 7, rng, 3) - .5), 0, .004)
    cz = np.clip(craze + craze2 * .6, 0, 1)
    alb = MIX(alb, C((.90, .78, .72)), cz * .6)
    specks = S(FBM(n, 160, rng, 2), .75, .78)
    alb = MIX(alb, C((.92, .85, .80)), specks * .5)
    grime = S(FBM(n, 4, rng, 5), .55, .85)
    alb = alb * (1 - .2 * grime[..., None])
    return alb, .42 + .12 * grime + .1 * cz, -cz * .3 + FBM(n, 60, rng, 2) * .08


# ====================================================================== materials

MT = {}


def materials():
    MT.update(
        WOOD=ppbr("photo c camera wood", "photo_c_wood", (.36, .165, .095), 0, 101, 512, .4),
        LTH=ppbr("photo c leatherette", "photo_c_leatherette", None, 0, 102, 512, .6),
        BR=ppbr("photo c brass", "photo_c_brass", (.66, .50, .24), 1.0, 103, 256, .3),
        BEL=ppbr("photo c bellows", "photo_c_bellows", (.36, .15, .16), 0, 104, 256, .5),
        HDL=ppbr("photo c handle leather", "photo_c_handle", (.36, .19, .11), 0, 105, 256, .6),
        GRN=ppbr("photo c green paint", "photo_c_green", (.50, .54, .41), 0, 106, 512, .4),
        BLK=ppbr("photo c black worn", "photo_c_blackworn", (.035, .033, .03), 0, 107, 512, .4),
        CRM=ppbr("photo c cream", "photo_c_cream", (.84, .80, .69), 0, 108, 512, .3),
        PNK=ppbr("photo c pink plastic", "photo_c_pink", (.78, .52, .45), 0, 109, 512, .4),
        CH=fl("photo c chrome", (.62, .62, .60), 1.0, .22),
        ST=fl("photo c steel", (.30, .29, .27), 1.0, .42),
        DM=fl("photo c dark metal", (.05, .045, .04), .8, .45),
        GL=fl("photo c lens glass", (.008, .010, .016), 0, .03),
        GLW=fl("photo c warm lens glass", (.035, .022, .012), 0, .02),
        GLV=fl("photo c viewer glass", (.012, .010, .022), 0, .02),
        RUB=fl("photo c rubber", (.012, .012, .011), 0, .85),
        RED=fl("photo c red band", (.30, .025, .018), 0, .45),
        SLOT=fl("photo c slot black", (.004, .004, .004), 0, .9),
        SLD=fl("photo c slide card", (.60, .55, .42), 0, .7),
        FILM=fl("photo c slide film", (.035, .04, .05), 0, .15),
        DIFF=fl("photo c diffuser", (.035, .038, .038), 0, .12),
        FLAP=fl("photo c flap paint", (.20, .12, .10), .3, .45),
        CAB=fl("photo c cable", (.012, .011, .010), 0, .55),
    )
    # timer dial: pale ring with tick marks only (no numerals)
    n = 512
    rng = np.random.default_rng(11)
    img = np.ones((n, n, 3)) * C((.80, .78, .72)) * (.95 + .08 * FBM(n, 8, rng, 3)[..., None])
    cx = cy = n / 2
    for i in range(60):
        a = TAU * i / 60
        r0 = .80 if i % 5 else .70
        seg(img, (cx + r0 * n / 2 * math.sin(a), cy - r0 * n / 2 * math.cos(a)),
            (cx + .93 * n / 2 * math.sin(a), cy - .93 * n / 2 * math.cos(a)), 3 if i % 5 == 0 else 2, (.10, .09, .08))
    y, x = np.mgrid[0:n, 0:n]
    rr = np.hypot(x - cx, y - cy) / (n / 2)
    ring = (np.abs(rr - .96) < .012).astype(float)
    img = img * (1 - ring[..., None]) + C((.35, .33, .30)) * ring[..., None]
    MT["DIAL"] = imat("photo c timer dial", img, .45)
    # enlarger column scale: cream strip, tick marks only
    h, w = 512, 32
    sc_img = np.ones((h, w, 3)) * C((.80, .74, .60)) * (.94 + .1 * pc._n2(w, h, 6, rng, 3)[..., None])
    for k in range(0, h, 8):
        ln = w * (.8 if k % 40 == 0 else .45)
        seg(sc_img, (0, k), (ln, k), 1.6 if k % 40 == 0 else 1.0, (.12, .10, .08))
    MT["SCALE"] = imat("photo c enlarger scale", sc_img, .5)
    return MT


def axis_from(a):
    a = Vector(a).normalized()
    side = a.cross(Vector((0, 0, 1)))
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    side.normalize()
    up = side.cross(a).normalized()
    return (a, side, up)


# ====================================================================== 1 folding bellows camera

def folding_bellows():
    V = "PHOTO.folding_bellows"
    R = m.empty(V)
    WD, LT, BR, BL = MT["WOOD"], MT["LTH"], MT["BR"], MT["BLK"]
    W2, Y0, Y1, H = .069, -.037, .037, .142
    # body: leatherette core + wooden front rim and corner strips
    bx("fb core", (0, .003, H / 2 + .001), (2 * W2 - .004, .068, H - .002), LT, R, .002, 2, uv=.09)
    for c, s in [((0, Y0 + .004, H - .007), (2 * W2, .010, .014)), ((0, Y0 + .004, .008), (2 * W2, .010, .016)),
                 ((-W2 + .007, Y0 + .004, H / 2), (.014, .010, H - .02)), ((W2 - .007, Y0 + .004, H / 2), (.014, .010, H - .02))]:
        bx("fb rim", c, s, WD, R, .0015, 2, uv=.08)
    for sx in (-1, 1):
        bx("fb corner strip", (sx * (W2 - .003), Y1 - .003, H / 2), (.0075, .0075, H), WD, R, .0012, 2, uv=.08)
        bx("fb top strip", (sx * (W2 - .003), 0, H - .003), (.0075, .074, .0075), WD, R, .0012, 2, uv=.08)
        for yy in (Y0 + .003, Y1 - .003):
            bx("fb corner cap", (sx * (W2 - .001), yy, H - .001), (.0095, .0095, .0095), BR, R, .0012)
            bx("fb foot cap", (sx * (W2 - .001), yy, .004), (.0095, .0095, .008), BR, R, .0012)
        lathe("fb side knob", [(.0035, 0), (.0035, .002), (.0075, .0025), (.0075, .0070, .0006), (.0060, .0080), (0, .0082)],
              BR, R, (sx * W2, -.010, .072), "X" if sx > 0 else "-X", 28)
    bx("fb back strip", (0, Y1 - .003, H - .003), (2 * W2, .0075, .0075), WD, R, .0012, 2, uv=.08)
    # dark interior visible round the bellows
    bx("fb opening", (0, Y0 + .0055, .076), (.106, .002, .110), MT["SLOT"], R, 0)
    # carrying handle: arched leather strap with brass end clips
    pts = []
    for i in range(11):
        t = i / 10
        a = PI * (1 - t)
        pts.append(Vector((.046 * math.cos(a), 0, H + .004 + .022 * math.sin(a) ** .8)))
    for i in range(10):
        beam("fb handle", pts[i], pts[i + 1], .017, .0065, MT["HDL"], R, .001, uv=.06)
    for sx in (-1, 1):
        bx("fb handle clip", (sx * .046, 0, H + .004), (.012, .020, .006), BR, R, .0012)
        tor("fb handle ring", (sx * .040, 0, H + .009), .005, .0012, BR, R, "Y", 16, 6)
        screw("fb clip screw", (sx * .046, 0, H + .007), .002, "Z", BR, R)
    # drop bed: wooden board, leatherette top, brass rails, hinge
    bx("fb bed", (0, Y0 - .0625, .0065), (.134, .125, .013), WD, R, .0015, 2, uv=.09)
    bx("fb bed skin", (0, Y0 - .0625, .0133), (.118, .112, .001), LT, R, 0, uv=.09)
    for sx in (-1, 1):
        bx("fb bed rail", (sx * .022, Y0 - .062, .0142), (.006, .104, .0018), BR, R, .0004)
        # folding struts (bed corner -> body side knob)
        beam("fb strut", (sx * .064, Y0 - .108, .015), (sx * (W2 + .002), -.010, .070), .006, .0022, BR, R, .0005, up=(1, 0, 0))
        beam("fb strut short", (sx * .064, Y0 - .058, .015), (sx * (W2 + .002), -.016, .050), .005, .002, BR, R, .0005, up=(1, 0, 0))
        lathe("fb strut pin", [(.003, 0), (.003, .002), (.0045, .0025), (0, .003)], BR, R, (sx * .0645, Y0 - .108, .015),
              "X" if sx > 0 else "-X", 16)
    rod("fb hinge", (-.063, Y0 - .002, .012), (.063, Y0 - .002, .012), .0028, BR, R, 16)
    # front standard (moves for focusing)
    zc = .066
    yf = Y0 - .074
    fs = part(f"{V}.front_standard", (0, yf, .014), R)
    bx("fb carriage", (0, yf + .004, .0165), (.072, .022, .004), BR, fs, .0006)
    for sx in (-1, 1):
        bx("fb upright", (sx * .027, yf + .004, .038), (.0065, .006, .042), BR, fs, .0006)
    bx("fb lensboard", (0, yf, zc), (.066, .005, .066), BR, fs, .0012, 2)
    for sx in (-1, 1):
        for sz in (-1, 1):
            screw("fb lb screw", (sx * .0285, yf - .0025, zc + sz * .0285), .0018, "-Y", MT["DM"], fs)
    c = (0, yf - .0025, zc)
    lathe("fb lens barrel", [(.0262, 0), (.0262, .003), (.0235, .0035), (.0235, .018), (.0250, .0185), (.0250, .023, .0004),
                             (.0215, .0235), (.0215, .0215)], BL, fs, c, "-Y", 56)
    lathe("fb lens ring", [(.0270, .0005), (.0270, .0040), (.0250, .0045)], BR, fs, c, "-Y", 56)
    lathe("fb lens trim", [(.0252, .0185), (.0252, .0205), (.0236, .021)], BR, fs, c, "-Y", 56)
    lathe("fb lens inner", [(.0216, .0215), (.0185, .0190)], MT["SLOT"], fs, c, "-Y", 48)
    lathe("fb lens glass", [(.0186, .0190), (.012, .0208), (0, .0215)], MT["GL"], fs, c, "-Y", 56)
    bx("fb shutter lever", (.019, yf - .010, zc + .018), (.010, .002, .003), BR, fs, .0004, rot=(0, rad(-30), 0))
    # bellows (pleated, tapering body -> lensboard); scales in Y with the standard
    yb = Y0 + .006
    L = yb - (yf + .0025)
    bel = part(f"{V}.bellows", (0, yb, .076), R)
    import bmesh
    bm = bmesh.new()
    rings = []
    N = 13
    for i in range(N):
        t = i / (N - 1)
        hw = .047 + (.029 - .047) * t + (.0055 if i % 2 == 0 else -.0035)
        hh = .051 + (.029 - .051) * t + (.0055 if i % 2 == 0 else -.0035)
        z = .076 + (zc - .076) * t
        y = yb - t * L
        ch = .004
        pts2 = [(hw - ch, hh), (-hw + ch, hh), (-hw, hh - ch), (-hw, -hh + ch), (-hw + ch, -hh), (hw - ch, -hh), (hw, -hh + ch), (hw, hh - ch)]
        rings.append([bm.verts.new((p[0], y, z + p[1])) for p in pts2])
    for i in range(N - 1):
        zc_i = .076 + (zc - .076) * (i + .5) / (N - 1)
        for k in range(8):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % 8], rings[i + 1][(k + 1) % 8], rings[i + 1][k]))
            f.normal_update()
            cen = f.calc_center_median()
            if f.normal.dot(Vector((cen.x, 0, cen.z - zc_i))) < 0:
                f.normal_flip()
    pc._mk("fb bellows", bm, MT["BEL"], bel, uv=.04)
    LF = .020
    clip(fs, "location", [(1, (0, 0, 0)), (16, (0, -LF, 0)), (26, (0, -LF, 0)), (42, (0, 0, 0))], f"{V}:focus")
    clip(bel, "scale", [(1, (0, 0, 0)), (16, (0, LF / L, 0)), (26, (0, LF / L, 0)), (42, (0, 0, 0))], f"{V}:focus")
    return finalize(R)


# ====================================================================== 2 slide projector

def slide_projector():
    V = "PHOTO.slide_projector"
    R = m.empty(V)
    G, BL = MT["GRN"], MT["BLK"]
    bx("sp housing", (0, .055, .074), (.130, .240, .124), G, R, .009, 3, uv=.12)
    bx("sp nose", (0, -.092, .060), (.124, .058, .096), G, R, .007, 3, uv=.12)
    bx("sp seam", (0, .055, .0135), (.1325, .2425, .003), MT["DM"], R, .0008)
    bx("sp nose seam", (0, -.092, .0135), (.1265, .060, .003), MT["DM"], R, .0008)
    # lens
    c = (0, -.121, .060)
    lathe("sp lens barrel", [(.037, 0), (.037, .005), (.034, .0055), (.034, .013), (.0365, .0135), (.0365, .022, .0009),
                             (.0310, .023), (.0310, .017)], BL, R, c, "-Y", 64)
    lathe("sp lens ring", [(.0312, .0175), (.0312, .0215), (.0265, .022), (.0265, .0175), (.0230, .017)], MT["CH"], R, c, "-Y", 48)
    lathe("sp lens glass", [(.0232, .0168), (.016, .0192), (0, .0202)], MT["GLW"], R, c, "-Y", 48)
    # top vents
    for row, y in enumerate((-.045, -.027, -.009)):
        for i in range(11):
            x = -.040 + i * .008
            bx("sp vent", (x, y, .1362), (.0034, .013, .0012), MT["SLOT"], R, 0)
    # feet
    for sx in (-1, 1):
        for y in (-.105, .150):
            lathe("sp foot", [(0, 0), (.009, 0), (.010, .002), (.010, .012), (0, .012)], MT["RUB"], R, (sx * .048, y, 0), "Z", 20)
    # right-hand focus knob
    lathe("sp knob", [(.010, 0), (.010, .003), (.021, .0035), (.021, .016, .0011), (.019, .0185), (0, .019)], BL, R,
          (.065, .085, .095), "X", 48)
    # carrier gate (dark slot in the right side)
    bx("sp gate", (.0652, -.034, .052), (.002, .036, .064), MT["SLOT"], R, 0)
    bx("sp gate frame", (.0655, -.034, .052), (.0015, .042, .070), MT["DM"], R, .0004)
    # slide carrier (push-pull)
    car = part(f"{V}.carrier", (.066, -.034, .052), R)
    bx("sp carrier tray", (.100, -.034, .0245), (.076, .034, .004), MT["ST"], car, .0006)
    bx("sp carrier back", (.100, -.0185, .050), (.076, .003, .052), MT["ST"], car, .0006)
    bx("sp carrier lip", (.100, -.0505, .030), (.076, .003, .008), MT["ST"], car, .0006)
    for i in range(5):
        x = .118 - i * .0095
        y = -.022 - i * .0045
        ang = rad(4 - i * 2.5)
        bx("sp slide", (x, y, .054), (.046, .0022, .046), MT["SLD"], car, .0004, rot=(0, ang, 0))
        bx("sp slide film", (x, y, .054), (.030, .0026, .024), MT["FILM"], car, 0, rot=(0, ang, 0))
    bx("sp carrier end", (.139, -.034, .040), (.004, .034, .036), MT["ST"], car, .0006)
    rod("sp carrier stem", (.141, -.034, .040), (.150, -.034, .040), .003, MT["ST"], car, 12)
    lathe("sp carrier knob", [(.004, 0), (.004, .002), (.012, .0025), (.012, .013, .0009), (.010, .015), (0, .0152)], BL, car,
          (.149, -.034, .040), "X", 40)
    clip(car, "location", [(1, (0, 0, 0)), (10, (-.026, 0, 0)), (16, (-.026, 0, 0)), (28, (0, 0, 0))], f"{V}:advance")
    return finalize(R)


# ====================================================================== 3 developing tank + reel

def dev_tank():
    V = "PHOTO.dev_tank"
    R = m.empty(V)
    BL, CR = MT["BLK"], MT["CRM"]
    lathe("dt tank", [(0, 0), (.0450, 0), (.0468, .002), (.0468, .068), (.0505, .0690), (.0505, .0850, .0007), (.0482, .0862),
                      (.0482, .1150), (.0462, .1172), (.0444, .1165), (.0444, .0870), (0, .0870)], BL, R, (0, 0, 0), "Z", 72, uvs=.07)
    tor("dt red band", (0, 0, .1055), .0484, .0012, MT["RED"], R, "Z", 72, 6)
    # reel (lifts out)
    rl = part(f"{V}.reel", (0, 0, 0.087), R)
    lathe("dt reel hub", [(.0100, 0.087), (.0100, 0.1108), (.0060, 0.1112), (.0060, 0.095), (0, 0.095)], CR, rl, (0, 0, 0), "Z", 32)
    lathe("dt reel floor", [(0, 0.089), (.0415, 0.089), (.0415, 0.091), (0, 0.091)], MT["SLOT"], rl, (0, 0, 0), "Z", 48)
    tor("dt reel rim", (0, 0, 0.1085), .0395, .0017, CR, rl, "Z", 56, 6)
    for k in range(5):
        a = TAU * k / 5 + .3
        p0 = Vector((math.cos(a) * .0105, math.sin(a) * .0105, 0.1085))
        p1 = Vector((math.cos(a) * .0390, math.sin(a) * .0390, 0.1085))
        beam("dt reel spoke", p0, p1, .0042, .0034, CR, rl, .0006)
    sp = []
    turns = 3.4
    K = 44
    for i in range(K + 1):
        t = i / K
        a = -TAU * turns * t
        r = .0125 + (.0370 - .0125) * t
        sp.append((r * math.cos(a), r * math.sin(a), 0.1085))
    tube("dt reel spiral", sp, .0013, CR, rl, res=3)
    clip(rl, "location", [(1, (0, 0, 0)), (14, (0, 0, .055)), (24, (0, 0, .055)), (38, (0, 0, 0))], f"{V}:lift")
    clip(rl, "rotation_euler", [(1, (0, 0, 0)), (14, (0, 0, rad(70))), (24, (0, 0, rad(70))), (38, (0, 0, 0))], f"{V}:lift")
    # lid leaning on the tank (static)
    yaw, tilt = rad(-28), rad(18)
    u = Vector((math.cos(yaw), math.sin(yaw), 0))
    n = (u * math.cos(tilt) + Vector((0, 0, 1)) * math.sin(tilt)).normalized()
    Rl = .052
    cen = u * .074 + Vector((0, 0, Rl * math.cos(tilt) + .005))
    lathe("dt lid", [(0, 0), (.042, 0), (.047, .002), (.047, .004), (.053, .0045), (.053, .0160, .0012), (.0515, .0180),
                     (.045, .0188), (0, .0198)], BL, R, cen, axis_from(n), 72, uvs=.07)
    return finalize(R)


# ====================================================================== 4 darkroom timer

def darkroom_timer():
    V = "PHOTO.darkroom_timer"
    R = m.empty(V)
    BL, CR = MT["BLK"], MT["CRM"]
    z0, z1, wb, wt = .008, .142, .080, .053
    ch = .006
    hous = [(-wb, z0), (wb, z0), (wt + ch * .2, z1 - ch), (wt - ch, z1), (-wt + ch, z1), (-wt - ch * .2, z1 - ch)]
    prism("tm housing", hous, -.050, .050, BL, R, plane="XZ", bev=.0035, segs=2, uv=.10)
    slope = (wb - wt) / (z1 - z0)
    inset = .0085
    pz0, pz1 = z0 + .009, z1 - .009
    plate = [(-(wb - inset - slope * (pz0 - z0)), pz0), (wb - inset - slope * (pz0 - z0), pz0),
             (wb - inset - slope * (pz1 - z0), pz1), (-(wb - inset - slope * (pz1 - z0)), pz1)]
    prism("tm face plate", plate, -.0518, -.0498, CR, R, plane="XZ", bev=.0006, segs=1, uv=.12)
    for xs, z in ((-1, pz0 + .007), (1, pz0 + .007), (-1, pz1 - .007), (1, pz1 - .007)):
        x = xs * (wb - inset - slope * (z - z0) - .008)
        screw("tm screw", (x, -.0518, z), .0024, "-Y", MT["DM"], R)
    dc = Vector((-.006, -.0520, .074))
    disc("tm dial", dc, .046, MT["DIAL"], R, "-Y", segs=64)
    tor("tm dial bezel", dc + Vector((0, -.0004, 0)), .0462, .0011, MT["CH"], R, "Y", 64, 6)
    bx("tm index", dc + Vector((.002, -.0006, .0425)), (.0018, .0008, .007), MT["SLOT"], R, 0)
    # toggle switch
    tc = Vector((.043, -.0518, .030))
    lathe("tm switch plate", [(0, 0), (.0105, 0), (.0105, .0012), (0, .0012)], MT["ST"], R, tc, "-Y", 24)
    lathe("tm switch nut", [(0, 0), (.0080, 0), (.0080, .0035), (.0060, .004), (.0060, .0078), (.0045, .0082), (0, .0082)],
          MT["CH"], R, tc, "-Y", 6)
    rod("tm switch lever", tc + Vector((0, -.007, 0)), tc + Vector((0, -.011, .021)), .0021, MT["CH"], R, 10)
    sph("tm switch tip", tc + Vector((0, -.0112, .0222)), .0034, MT["CH"], R, 12, 6)
    for sx in (-1, 1):
        for y in (-.036, .036):
            lathe("tm foot", [(0, 0), (.0065, 0), (.007, .002), (.007, .0085), (0, .0085)], MT["RUB"], R, (sx * .062, y, 0), "Z", 16)
    # knob (turns)
    kn = part(f"{V}.knob", tuple(dc), R)
    lathe("tm knob", [(.0275, 0), (.0300, .0025), (.0300, .0195, .0011), (.0275, .0235), (.0255, .0245), (0, .0248)],
          BL, kn, dc, "-Y", 72)
    bx("tm knob pointer", dc + Vector((.0035, -.0251, .012)), (.0028, .0008, .022), CR, kn, 0, rot=(0, rad(-10), 0))
    clip(kn, "rotation_euler", [(1, (0, 0, 0)), (14, (0, rad(-250), 0)), (22, (0, rad(-250), 0)), (48, (0, 0, 0))], f"{V}:wind")
    return finalize(R)


# ====================================================================== 5 stereo slide viewer

def stereo_viewer():
    V = "PHOTO.stereo_viewer"
    R = m.empty(V)
    PK = MT["PNK"]
    ring = []
    for z, w, d, r in ((.004, .128, .056, .012), (.012, .140, .064, .014), (.058, .140, .064, .016), (.074, .118, .048, .014)):
        ring += [(x, .020 + y, z) for x, y in rrect(w, d, r, 4)]
    pc.hull("sv body", ring, PK, R, bev=.002, segs=2, uv=.10)
    for sx in (-1, 1):
        xo = sx * .0355
        prism("sv hood", rrect(.064, .060, .017, 6, (xo, .038)), -.054, -.012, PK, R, plane="XZ", bev=.0045, segs=3, uv=.10)
        prism("sv eye well", rrect(.046, .043, .011, 5, (xo, .038)), -.0548, -.0540, MT["SLOT"], R, plane="XZ", bev=0)
        disc("sv lens", (xo, -.0551, .038), .0175, MT["GLV"], R, "-Y", segs=40)
        tor("sv lens rim", (xo, -.0549, .038), .0180, .0011, MT["DM"], R, "Y", 40, 5)
    bx("sv nose bridge", (0, -.034, .050), (.020, .036, .036), PK, R, .006, 2, uv=.10)
    bx("sv flap seat", (0, .036, .0745), (.100, .020, .008), PK, R, .003, 2, uv=.10)
    lathe("sv side knob", [(.0030, 0), (.0030, .002), (.0065, .0025), (.0065, .0070, .0005), (.0055, .0080), (0, .0082)],
          MT["BR"], R, (.0695, .016, .040), "X", 24)
    hz, hy = .0805, .040
    for sx in (-1, 1):
        rod("sv hinge", (sx * .046, hy, hz), (sx * .030, hy, hz), .0035, MT["DM"], R, 12)
    fp = part(f"{V}.flap", (0, hy, hz), R)
    bx("sv flap frame", (0, hy + .0022, hz + .027), (.098, .0040, .052), MT["FLAP"], fp, .0012, 2)
    bx("sv flap lip", (0, hy - .002, hz + .0515), (.098, .008, .0035), MT["FLAP"], fp, .0008)
    bx("sv flap pane", (0, hy - .0001, hz + .027), (.082, .0012, .040), MT["DIFF"], fp, 0)
    rod("sv flap knuckle", (-.028, hy, hz), (.028, hy, hz), .0034, MT["DM"], fp, 12)
    fp.rotation_euler = (rad(-20), 0, 0)
    clip(fp, "rotation_euler", [(1, (0, 0, 0)), (14, (rad(104), 0, 0)), (24, (rad(104), 0, 0)), (40, (0, 0, 0))], f"{V}:flap")
    return finalize(R)


# ====================================================================== 6 small enlarger

def enlarger():
    V = "PHOTO.enlarger"
    R = m.empty(V)
    BL, BR = MT["BLK"], MT["BR"]
    bx("en base", (0, 0, .0125), (.230, .215, .025), BL, R, .003, 2, uv=.12)
    bx("en easel frame", (-.012, -.020, .0262), (.180, .150, .0026), BL, R, .0008, uv=.12)
    bx("en easel paper", (-.012, -.020, .0277), (.166, .136, .0012), MT["CRM"], R, 0, uv=.2)
    for xx, yy, ww, dd in ((-.012, -.094, .180, .006), (.077, -.020, .006, .150)):
        bx("en easel blade", (xx, yy, .0292), (ww, dd, .0020), MT["ST"], R, .0005)
    cx, cy = .046, .078
    bx("en column foot", (cx, cy, .036), (.060, .050, .022), BL, R, .002, 2, uv=.1)
    for sx in (-1, 1):
        screw("en foot bolt", (cx + sx * .020, cy - .018, .047), .0035, "Z", BR, R)
    bx("en column", (cx, cy, .200), (.028, .028, .310), BL, R, .0015, 2, uv=.1)
    card("en column scale", (cx + .003, cy - .0145, .205), (.011, .0012, .27), MT["SCALE"], R, face="-Y", edge=(.5, .5))
    bx("en column cap", (cx, cy, .358), (.032, .032, .006), BL, R, .001)
    rod("en lock rod", (cx + .026, cy, .110), (cx + .026, cy, .300), .0022, BR, R, 10)
    for z in (.110, .300):
        bx("en rod bracket", (cx + .020, cy, z), (.014, .008, .006), BR, R, .0006)
    # head on carriage (moves up/down)
    hx, hy = -.020, .006
    hd = part(f"{V}.head", (cx, cy, 0.222), R)
    bx("en carriage", (cx, cy, 0.222), (.040, .040, .036), BR, hd, .0015, 2)
    beam("en arm", (cx - .006, cy - .010, 0.224), (hx + .02, hy + .02, 0.218), .022, .014, BR, hd, .0012)
    lathe("en collar", [(.050, 0.160), (.0515, 0.162), (.0515, 0.186), (.050, 0.188)], BR, hd, (hx, hy, 0), "Z", 56)
    lathe("en lamphouse", [(.0495, 0.187), (.0495, 0.192), (.0465, 0.214), (.0420, 0.242), (.0360, 0.262), (.0315, 0.272),
                           (.0315, 0.280), (.0240, 0.283), (.0140, 0.289), (.0100, 0.290), (.0100, 0.300), (0, 0.300)],
          BL, hd, (hx, hy, 0), "Z", 56, uvs=.08)
    for k in range(14):
        a = TAU * k / 14
        p = Vector((hx + .0317 * math.cos(a), hy + .0317 * math.sin(a), 0.276))
        bx("en vent", p, (.0012, .0040, .0050), MT["SLOT"], hd, 0, rot=(0, 0, a))
    pl = []
    for i in range(9):
        pl.append((.0375 if i % 2 == 0 else .0335, 0.160 - i * .0030))
    lathe("en bellows", [(.044, 0.1605)] + pl + [(.032, 0.135)], BL, hd, (hx, hy, 0), "Z", 40)
    bx("en lens stage", (hx, hy, 0.1325), (.078, .078, .006), MT["ST"], hd, .0012, 2)
    lathe("en lens", [(0, 0.1295), (.0175, 0.1295), (.0175, 0.12), (.0190, 0.1185), (.0190, 0.1115, .0006), (.0160, 0.11),
                      (.0160, 0.1), (.0175, 0.0985), (.0175, 0.0955), (.0130, 0.095)], BL, hd, (hx, hy, 0), "Z", 48)
    lathe("en lens ring", [(.0178, 0.099), (.0178, 0.095), (.0140, 0.0945)], BR, hd, (hx, hy, 0), "Z", 40)
    disc("en lens glass", (hx, hy, 0.0956), .0128, MT["GL"], hd, "-Z", segs=32)
    lathe("en stage knob", [(.0025, 0), (.0025, .003), (.0055, .0035), (.0055, .0080, .0005), (0, .0085)], BR, hd,
          (hx - .037, hy - .020, 0.1325), "-X", 20)
    tube("en cable", [(hx, hy, 0.300), (hx + .002, hy + .012, 0.320), (hx + .025, hy + .045, 0.34), (cx - .005, cy + .020, 0.35),
                      (cx + .010, cy + .032, 0.325), (cx + .012, cy + .036, 0.27)], .0022, MT["CAB"], hd, res=5)
    # crank wheel on the carriage
    ck = part(f"{V}.crank", (cx + .020, cy, 0.212), hd)
    rod("en crank axle", (cx + .020, cy, 0.212), (cx + .036, cy, 0.212), .003, BR, ck, 12)
    lathe("en crank wheel", [(.004, 0), (.004, .002), (.023, .0025), (.024, .0040, .0008), (.024, .0070, .0008), (.022, .0075),
                             (0, .0080)], BL, ck, (cx + .034, cy, 0.212), "X", 48)
    rod("en crank arm", (cx + .043, cy, 0.212), (cx + .043, cy - .006, 0.194), .0022, BL, ck, 8)
    lathe("en crank grip", [(.0035, 0), (.0035, .014), (0, .0145)], BL, ck, (cx + .043, cy - .006, 0.194), "X", 14)
    clip(hd, "location", [(1, (0, 0, 0)), (20, (0, 0, .042)), (28, (0, 0, .042)), (48, (0, 0, 0))], f"{V}:raise")
    clip(ck, "rotation_euler", [(1, (0, 0, 0)), (20, (rad(-540), 0, 0)), (28, (rad(-540), 0, 0)), (48, (0, 0, 0))], f"{V}:raise")
    return finalize(R)


# ====================================================================== build

BUILD = [
    (folding_bellows, 1, "접이식 주름상자 카메라", "hero", ["shelf", "counter", "table"], [("focus", "click", "초점 맞추기")]),
    (slide_projector, 2, "슬라이드 환등기", "hero", ["shelf", "counter", "table"], [("advance", "click", "슬라이드 넘기기")]),
    (dev_tank, 3, "필름 현상 탱크", "hero", ["shelf", "counter", "table"], [("lift", "click", "릴 꺼내기")]),
    (darkroom_timer, 4, "암실 타이머", "hero", ["shelf", "counter", "table"], [("wind", "click", "타이머 돌리기")]),
    (stereo_viewer, 5, "입체 슬라이드 뷰어", "hero", ["shelf", "counter", "table"], [("flap", "click", "덮개 여닫기")]),
    (enlarger, 6, "소형 확대기", "hero", ["counter", "table"], [("raise", "click", "높이 조절")]),
]


# comparison-sheet camera per reference cell (the reference poses each object at its own angle)
VIEWS = {1: (.22, -1.0, .42), 2: (1.0, -.85, .72), 3: (.12, -1.0, .55), 4: (.30, -1.0, .40), 5: (.30, -1.0, .45),
         6: (.22, -1.0, .30)}


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a.split("=", 1) for a in args if "=" in a)
    render = opt.get("render", "all")
    m.reset()
    bpy.context.scene.render.fps = 30
    bpy.context.scene.render.fps_base = 1.0
    materials()
    roots, man, cells = [], {}, []
    for fn, cell, label, role, display, clips in BUILD:
        r = fn()
        roots.append(r)
        cells.append((r, cell, VIEWS.get(cell)))
        man[r.name] = {"label": label, "role": role, "display": display, "tris": tris(r), "ref_cell": cell,
                       "clips": [{"name": f"{r.name}:{a}", "trigger": t, "label": l} for a, t, l in clips]}
        print("VARIANT", r.name, man[r.name]["tris"], flush=True)
    man_out, step, cols = m.export(KIT, roots, man)
    for v in man_out["variants"]:
        print("SIZE", v["node"], v["size"], v["tris"], v["parts"], [c["name"] for c in v["clips"]], flush=True)
    print("GLB_BYTES", man_out["bytes"], flush=True)
    if render == "none":
        return
    if "pose" in opt:
        bpy.context.scene.frame_set(int(opt["pose"]))
    m.preview(KIT, step, cols, res=(1600, 1000), samples=24)
    bpy.context.scene.camera.data.clip_start = .002
    for r in roots:
        m.closeup(KIT, r.name, res=(800, 800), samples=24)
    pc.compare_sheet(KIT, cells, tile=420, samples=24)


main()
