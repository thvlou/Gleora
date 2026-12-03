"""WEB shop kit — old computer & internet terminal store (props_web).

Run headless:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_web.py [-- --no-render]

Roots WEB.<variant>, origin bottom centre, front -Y (glTF +Z). See WEB_UI_NOTES.md.
"""
import sys, math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import webui_common as w  # noqa: E402

KIT = "props_web"
RENDER = "--no-render" not in sys.argv
m.reset()
bpy.context.scene.render.fps = 30          # clips are authored at 30 fps (reset() leaves 24)
bpy.context.scene.render.fps_base = 1.0
pi = math.pi

# ---------------------------------------------------------------- materials (shared within the kit)
PUTTY = w.PBR("web putty plastic", "aged_plastic", (.62, .57, .47), seed=11, size=512, normal=.4)
UMBER = w.PBR("web umber plastic", "aged_plastic", (.17, .125, .09), seed=12, size=256, normal=.35)
IVORY = w.PBR("web ivory keycap", "aged_plastic", (.80, .75, .62), seed=13, size=256, normal=.3)
DKEY = w.PBR("web dark keycap", "aged_plastic", (.24, .22, .20), seed=14, size=256, normal=.3)
BLACK = w.PBR("web black plastic", "black_plastic", seed=15, size=256, normal=.4)
BLUE = w.PBR("web blue hammertone", "hammertone", (.27, .35, .42), seed=16, size=256, normal=.6)
STEEL = w.PBR("web grey enamel steel", "enamel_steel", (.55, .56, .53), seed=17, size=256, normal=.5)
OLIVE = w.PBR("web olive enamel", "enamel_steel", (.20, .23, .18), seed=18, size=256, normal=.5)
WALNUT = w.PBR("web walnut", "wood", (.30, .17, .09), seed=19, size=256, normal=.4)
RUBBER = w.PBR("web rubber", "rubber", seed=20, size=256, normal=.5)
CHROME = w.PBR("web chrome", "chrome", metallic=1.0, seed=21, size=256, normal=.3)
GREYPL = w.PBR("web cool grey plastic", "aged_plastic", (.60, .61, .58), seed=22, size=512, normal=.4)
CREAM = w.PBR("web cream plastic", "aged_plastic", (.80, .74, .60), seed=23, size=512, normal=.35)
OXBLOOD = w.PBR("web oxblood bakelite", "bakelite", (.34, .05, .035), seed=24, size=256, normal=.4)
CRATE = w.PBR("web crate plastic", "aged_plastic", (.30, .38, .45), seed=25, size=256, normal=.4)
PAGES = w.PBR("web page edges", "paper", (.86, .82, .70), seed=26, size=256, normal=.4)
GLASS = w.FLAT("web dark glass", (.025, .03, .028), 0, .06)
SMOKE = w.FLAT("web smoked acrylic", (.30, .22, .15), 0, .08, alpha=.32)
SOFTBLK = w.FLAT("web cable black", (.03, .03, .03), 0, .55)
CABLEGREY = w.FLAT("web cable grey", (.42, .42, .40), 0, .5)
ORANGE = w.FLAT("web rocker orange", (.62, .16, .05), 0, .45)
GOLD = w.FLAT("web contact gold", (.75, .55, .2), 1, .3)

PRINT = w.Atlas("web print atlas", 1024, bg=(.8, .78, .7), rough=.7, normal=.5)
SCREEN = w.Atlas("web screen atlas", 1024, bg=(.02, .02, .02), rough=.12, emission=1.6, normal=0)
rng = np.random.default_rng(7)


def B(name, c, s, mat, parent, bev=.002, rot=(0, 0, 0), uv=.15):
    return m.box(name, c, s, mat, parent, bev, rot, uv)


def C(name, c, r, d, mat, parent, axis="Z", verts=16, bev=.001, uv=.12):
    return m.cyl(name, c, r, d, mat, parent, axis=axis, verts=verts, bev=bev, uv=uv)


def root(v):
    return m.empty(f"WEB.{v}")


def part(v, p, loc, parent, rot=(0, 0, 0)):
    return m.empty(f"WEB.{v}.{p}", loc, parent, rot)


# ---------------------------------------------------------------- screen / print graphics
def glow(arr, k=3, n=3):
    out = arr.copy()
    for _ in range(n):
        out = (out + np.roll(out, k, 0) + np.roll(out, -k, 0) + np.roll(out, k, 1) + np.roll(out, -k, 1)) / 5
    return out


def crt_image(key, wpx, hpx, lines, fg, bg, px, status=None):
    cv, uv = SCREEN.region(key, wpx, hpx)
    cv.fill(bg)
    ink = np.zeros((hpx, wpx, 3))
    tmp = w.Canvas(ink, np.zeros((hpx, wpx)), np.zeros((hpx, wpx)))
    y = px * 6
    for ln in lines:
        tmp.text(ln, px * 9, y, px, fg)
        y += px * 10
    if status:
        tmp.rect(px * 6, hpx - px * 13, wpx - px * 6, hpx - px * 4, tuple(c * .8 for c in fg))
        w.Canvas(ink, np.zeros((hpx, wpx)), np.zeros((hpx, wpx))).text(status, px * 9, hpx - px * 12, px, bg)
    g = glow(ink, max(1, int(px * .8)), 3)
    yy = np.arange(hpx)[:, None]
    scan = .82 + .18 * (np.sin(yy * pi / max(1.0, px * .5)) ** 2)
    xx, yv = np.meshgrid(np.linspace(-1, 1, wpx), np.linspace(-1, 1, hpx))
    vig = np.clip(1 - .35 * (xx ** 4 + yv ** 4), 0, 1)[..., None]
    cv.alb[:] = np.clip((cv.alb + ink * .95 + g * 1.4) * scan[..., None] * vig, 0, 1)
    return uv


AMBER_UV = crt_image("amber", 400, 300, [
    "READY.", "> DIAL 0 1200", "CONNECT 1200", "LOGIN: GUEST", "PASSWORD:", "",
    "> LIST /INDEX", " 001  ARCHIVE    OK", " 002  GALLERY    OK", " 003  DIRECTORY  OK", "> @"],
    (1.0, .55, .10), (.035, .016, .004), 2.2, status="ONLINE  1200 8N1   F1 HELP")
GREEN_UV = crt_image("green", 300, 230, [
    "A>DIR", " NET     COM", " MAIL    TXT", " SITES   DAT", "", "A>TYPE SITES", "001 OPEN", "002 OPEN", "A>@"],
    (.35, 1.0, .35), (.01, .035, .015), 2.4)
PORT_UV = crt_image("portable", 280, 210, [
    "C:\\>DIR".replace("\\", "/"), " TERM    COM", " PHONE   DIR", "", "C:/>TERM", "BAUD 300", "ONLINE", "C:/>@"],
    (.75, 1.0, .55), (.02, .035, .02), 2.2)
LED = {}
for nm, col in (("green", (.3, 1.0, .25)), ("red", (1.0, .15, .08)), ("amber", (1.0, .6, .1)), ("off", (.08, .06, .03))):
    cv, uv = SCREEN.region("led_" + nm, 16, 16)
    cv.fill((.02, .02, .02))
    cv.disk(8, 8, 7, col)
    cv.disk(6, 6, 2.5, tuple(min(1, c + .4) for c in col))
    LED[nm] = uv


def led(name, c, r, color, parent, axis="-Y"):
    return w.disk(name, r, SCREEN.mat(), parent, loc=c, axis=axis, segs=12, uvrect=LED[color])


def label_strip(key, wpx, hpx, items, fg=(.85, .83, .75), bg=(.05, .05, .05), px=2):
    cv, uv = PRINT.region(key, wpx, hpx)
    cv.fill(bg, rough=.6)
    n = len(items)
    for i, t in enumerate(items):
        cv.ctext(t, (i + .5) * wpx / n, hpx / 2, px, fg, height=.6)
    return uv


# ---------------------------------------------------------------- keyboard helpers
def key_rows(rows, u, x0, gap=.003):
    """rows: list (front→back) of [(units, dark)], returns list per row of (xc, width, dark)."""
    out = []
    for r in rows:
        x = x0
        rr = []
        for units, dark in r:
            rr.append((x + units * u / 2, units * u - gap, dark))
            x += units * u
        out.append(rr)
    return out


MAIN15 = [
    [(1.5, 1), (1, 1), (1.5, 1), (7, 0), (1.5, 1), (1, 1), (1.5, 1)],
    [(2.25, 1)] + [(1, 0)] * 10 + [(2.75, 1)],
    [(1.75, 1)] + [(1, 0)] * 11 + [(2.25, 1)],
    [(1.5, 1)] + [(1, 0)] * 12 + [(1.5, 1)],
    [(1, 1)] + [(1, 0)] * 12 + [(2, 1)],
]
PAD4 = [[(2, 1), (1, 1), (1, 1)], [(1, 1)] * 4, [(1, 1)] * 4, [(1, 1)] * 4, [(1, 1)] * 4]


def keys_on_slope(name, parent, rows, u, x0, p_front, alpha, s0, h=.009, light=IVORY, dark=DKEY):
    """Keys on a plane through p_front=(y,z) rising toward +y at angle alpha (rad)."""
    dy, dz = math.cos(alpha), math.sin(alpha)
    L, D = [], []
    for ri, row in enumerate(key_rows(rows, u, x0)):
        s = s0 + ri * u + u / 2
        y = p_front[0] + s * dy
        z = p_front[1] + s * dz
        for xc, wd, dk in row:
            (D if dk else L).append((xc, y, z, wd, u - .003, h))
    if L:
        w.keycaps(name + " keys", L, light, parent, rot=(alpha, 0, 0))
    if D:
        w.keycaps(name + " mod keys", D, dark, parent, rot=(alpha, 0, 0))


def vents(name, parent, n, start, step, size, mat=BLACK):
    for i in range(n):
        c = tuple(s + d * i for s, d in zip(start, step))
        B(name, c, size, mat, parent, bev=0)


def plug_db(name, end, parent, d=1, wide=.045):
    """D-sub plug at a cable end travelling along +/-Y (d): black hood on the cable side, chrome shell beyond."""
    B(name + " hood", (end[0], end[1] + d * .01, end[2]), (wide, .02, .013), BLACK, parent, .002)
    B(name + " shell", (end[0], end[1] + d * .024, end[2]), (wide * .72, .008, .007), CHROME, parent, .001)


def handset(name, parent, mat, span=.17, z_cap=0.0):
    """Telephone handset lying along X with ear/mouth cups pointing down (-Z). Origin = left cup centre."""
    for i, x in enumerate((0, span)):
        w.lathe(name + " cup", [(.0, -.004), (.018, -.004), (.026, -.002), (.029, .004), (.029, .018),
                                (.022, .028), (.012, .032)], mat, parent, loc=(x, 0, z_cap), segs=20)
        w.disk(name + " grille", .016, BLACK, parent, loc=(x, 0, z_cap - .0045), axis="-Z", segs=14)
    pts = w.bezier_pts([(0.004, 0, z_cap + .026), (.04, 0, z_cap + .040), (span / 2, 0, z_cap + .045),
                        (span - .04, 0, z_cap + .040), (span - .004, 0, z_cap + .026)], 20)
    w.sweep(name + " grip", pts, lambda t: (.0105 + .002 * math.cos(t * 2 * pi), .016), mat, parent, segs=10)


# ================================================================ HERO: amber terminal
def terminal_amber():
    v = "terminal_amber"
    r = root(v)
    # base with keyboard slope
    base = [(-.22, 0), (.21, 0), (.21, .085), (-.07, .085), (-.205, .045), (-.22, .036)]
    w.extrude("base shell", base, "X", -.2, .2, PUTTY, r, bev=.006, seg=3)
    B("base seam", (0, -.005, .03), (.401, .432, .003), UMBER, r, .001)
    alpha = math.atan2(.085 - .045, -.07 + .205)
    # keyboard tray (dark) laid on the slope
    mid = ((-.205 - .07) / 2, (.045 + .085) / 2)
    B("keyboard tray", (0, mid[0] + .002, mid[1] + .0015), (.385, .13, .004), UMBER, r, .0015, rot=(alpha, 0, 0))
    u = .0182
    keys_on_slope("main", r, MAIN15, u, -.183, (-.205, .045 + .0035), alpha, .022)
    keys_on_slope("pad", r, PAD4, u, .183 - 4 * u, (-.205, .045 + .0035), alpha, .022, light=DKEY)
    # hood (front block + tapered CRT neck)
    hood = [(-.075, .085), (.11, .085), (.11, .355), (-.06, .358), (-.075, .343)]
    w.extrude("hood", hood, "X", -.195, .195, PUTTY, r, bev=.009, seg=3)
    B("hood seam", (0, .045, .22), (.391, .003, .27), UMBER, r, .001)
    neck = [(-.17, .10), (.17, .10), (.125, .225), (-.125, .225)]
    w.extrude("crt neck", neck, "Z", .095, .325, PUTTY, r, bev=.008)
    B("neck back plate", (0, .226, .19), (.2, .006, .16), UMBER, r, .002)
    vents("neck vent", r, 9, (-.08, .175, .3255), (.02, 0, 0), (.006, .07, .002))
    vents("hood side vent", r, 7, (.1955, .0, .26), (0, .013, 0), (.002, .005, .07))
    vents("hood side vent", r, 7, (-.1955, .0, .26), (0, .013, 0), (.002, .005, .07))
    # bezel and glass
    cz = .22
    outer = w.rrect(.37, .245, .022, 3, 0, cz)
    inner = w.rrect(.285, .2, .028, 3, -.004, cz + .006)
    w.bezel("screen bezel", outer, inner, -.081, -.074, UMBER, r, inner_y=-.077, bev=.0015)

    def glass(u_, v_):
        x = -.004 + (u_ - .5) * .29
        z = cz + .006 + (v_ - .5) * .205
        b = (1 - (2 * u_ - 1) ** 2) * (1 - (2 * v_ - 1) ** 2)
        return (x, -.0752 - .0055 * b, z)
    w.surface("crt glass", 12, 10, glass, SCREEN.mat(), r, uvrect=AMBER_UV)
    # bezel strip under the screen: LEDs + badge
    led("power led", (.13, -.0815, .113), .0035, "green", r)
    led("line led", (.115, -.0815, .113), .0035, "amber", r)
    B("bezel badge", (-.13, -.0815, .113), (.05, .002, .009), CHROME, r, .0008)
    uv = label_strip("term badge", 100, 18, ["- 12 -"], fg=(.15, .14, .12), bg=(.62, .6, .55), px=2)
    w.quad("badge print", (-.13, -.0827, .113), .046, .0075, PRINT.mat(), r, uvrect=uv)
    # side controls: power rocker + two thumbwheels on the right side of the hood
    B("rocker bezel", (.197, -.035, .12), (.006, .032, .024), BLACK, r, .0015)
    pw = part(v, "power", (.2005, -.035, .12), r)
    B("rocker", (0, 0, 0), (.006, .026, .017), ORANGE, pw, .0015)
    B("rocker ridge", (.0032, 0, .005), (.002, .022, .003), ORANGE, pw, .0006)
    m.anim(pw, "rotation_euler", [(1, (0, 0, 0)), (5, (0, -.32, 0)), (14, (0, -.32, 0)), (20, (0, 0, 0))],
           f"WEB.{v}:power")
    for i, zz in enumerate((.17, .2)):
        C("thumbwheel", (.193, -.05, zz), .012, .006, BLACK, r, axis="X", verts=18)
    # rear cable to a D-sub plug resting on the shelf
    pts = w.bezier_pts([(.06, .226, .15), (.07, .25, .12), (.09, .27, .04), (.13, .265, .009)], 14)
    w.sweep("data cable", pts, .0034, SOFTBLK, r, segs=7)
    plug_db("db25", (.13, .265, .0075), r, 1)
    pts = w.bezier_pts([(-.08, .226, .13), (-.09, .25, .08), (-.1, .26, .02), (-.14, .25, .006)], 12)
    w.sweep("mains cord", pts, .0035, SOFTBLK, r, segs=7)
    return r, {"label": "앰버 단말기", "role": "hero", "display": ["counter", "table", "floor"],
               "clips": [{"name": f"WEB.{v}:power", "trigger": "click", "label": "전원"}]}


# ================================================================ HERO: acoustic coupler modem
def modem_acoustic():
    v = "modem_acoustic"
    r = root(v)
    prof = [(-.10, .004), (.10, .004), (.10, .072), (-.058, .072), (-.10, .032)]
    w.extrude("body", prof, "X", -.118, .118, BLUE, r, bev=.003)
    for x0, x1 in ((-.132, -.118), (.118, .132)):
        w.extrude("walnut cheek", [(-.103, 0), (.103, 0), (.103, .078), (-.056, .078), (-.103, .03)],
                  "X", x0, x1, WALNUT, r, bev=.003)
    cvg, guv = PRINT.region("modem grille", 192, 80)
    cvg.fill((.05, .05, .05), rough=.5)
    for gy in range(6, 80, 9):
        for gx in range(6 + (gy // 9 % 2) * 4, 192, 9):
            cvg.disk(gx, gy, 2.6, (.005, .005, .005), height=-1)
    B("top plate", (0, .025, .0726), (.225, .09, .0016), BLACK, r, .0005)
    w.quad("top grille", (0, .025, .0735), .2, .08, PRINT.mat(), r, axis="Z", uvrect=guv)
    w.screws("plate screw", [(sx * .105, .025 + sy * .037, .0734) for sx in (-1, 1) for sy in (-1, 1)], .003, CHROME, r, axis="Z")
    w.screws("cheek screw", [(.132, y, z) for y in (-.06, .07) for z in (.02, .06)], .0035, CHROME, r, axis="X")
    w.screws("cheek screw", [(-.132, y, z) for y in (-.06, .07) for z in (.02, .06)], .0035, CHROME, r, axis="-X")
    # sloped control panel
    ang = math.atan2(.10 - .058, .072 - .032)  # tilt back from vertical
    pnl = part(v, "panel", (0, -.079, .052), r, rot=(-ang, 0, 0))
    uv = label_strip("modem panel", 360, 60, ["PWR", "ORIG", "ANS", "CD", "TX", "RX"], px=1.5)
    w.quad("panel print", (0, -.0012, -.006), .2, .03, PRINT.mat(), pnl, uvrect=uv)
    for i, x in enumerate((-.083, -.05, -.017)):
        C("toggle nut", (x, -.002, .006), .0045, .003, CHROME, pnl, axis="Y", verts=6)
        bat = [(x, -.003, .006), (x, -.016, .012)]
        w.sweep("toggle bat", bat, lambda t: .0018 + .0009 * t, CHROME, pnl, segs=8)
    for i, (x, col) in enumerate(((.017, "green"), (.05, "red"), (.083, "amber"))):
        C("led bezel", (x, -.0012, .006), .004, .002, CHROME, pnl, axis="Y", verts=12)
        led("led", (x, -.0024, .006), .0028, col, pnl)
    # rubber cups
    for x in (-.085, .085):
        w.lathe("coupler cup", [(.031, 0), (.033, .02), (.036, .041), (.036, .046), (.031, .047), (.0255, .03),
                                (.024, .012), (.0, .012)], RUBBER, r, loc=(x, .024, .072), segs=22)
        C("cup collar", (x, .024, .074), .037, .006, BLACK, r, verts=22)
    # handset (lift toggle): lift empty (location) → tilt empty (rotation) → geometry
    hs = part(v, "handset", (-.085, .024, .1015), r)
    tilt = part(v, "handset_tilt", (0, 0, 0), hs)
    handset("handset", tilt, BLACK, span=.17)
    cord = w.helix((.195, .0, .005), (.27, .035, -.088), .0065, 11, 9)
    w.sweep("coiled cord", [(.175, 0, .012)] + cord, .0019, SOFTBLK, tilt, segs=5)
    m.anim(hs, "location", [(1, (-.085, .024, .1015)), (10, (-.085, .024, .158)), (16, (-.085, .02, .162))],
           f"WEB.{v}:handset")
    m.anim(tilt, "rotation_euler", [(1, (0, 0, 0)), (10, (0, -.22, 0)), (16, (.05, -.3, 0))], f"WEB.{v}:handset")
    # rear: round DIN socket + mains lead
    C("din socket", (.05, .101, .035), .009, .004, CHROME, r, axis="Y", verts=14)
    pts = w.bezier_pts([(-.05, .1, .03), (-.05, .13, .02), (-.07, .15, .005), (-.11, .15, .004)], 10)
    w.sweep("mains lead", pts, .0032, SOFTBLK, r, segs=6)
    for x in (-.1, .1):
        for y in (-.08, .08):
            C("foot", (x, y, .002), .009, .004, RUBBER, r, verts=10)
    return r, {"label": "음향 결합 모뎀", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": f"WEB.{v}:handset", "trigger": "toggle", "label": "수화기"}]}


# ================================================================ HERO: luggable portable computer
def portable_computer():
    v = "portable_computer"
    r = root(v)
    H, D, W = .30, .22, .44
    prof = w.rrect(D, H - .012, .02, 3, 0, .012 + (H - .012) / 2)
    w.extrude("case shell", prof, "X", -W / 2, W / 2, GREYPL, r, bev=.004, smooth=False)
    # recessed dark front panel (seen when the keyboard lid is open)
    F = -D / 2 - .003   # front surface of the dark panel
    B("front panel", (0, F + .0025, .157), (W - .03, .005, .25), BLACK, r, .002)
    sx, sz = -.075, .175
    outer = w.rrect(.215, .165, .014, 3, sx, sz)
    inner = w.rrect(.17, .128, .016, 3, sx, sz)
    w.bezel("crt bezel", outer, inner, F - .004, F + .002, UMBER, r, inner_y=F - .001)

    def glass(u_, v_):
        b = (1 - (2 * u_ - 1) ** 2) * (1 - (2 * v_ - 1) ** 2)
        return (sx + (u_ - .5) * .174, F - .0005 - .004 * b, sz + (v_ - .5) * .132)
    w.surface("crt glass", 10, 8, glass, SCREEN.mat(), r, uvrect=PORT_UV)
    # twin floppy drives
    for k, zz in enumerate((.215, .135)):
        B("drive face", (.125, F - .002, zz), (.15, .005, .052), GREYPL, r, .0015)
        B("drive slot", (.125, F - .0047, zz + .006), (.115, .002, .006), BLACK, r, 0)
        B("drive latch", (.125, F - .0065, zz - .01), (.05, .006, .011), DKEY, r, .0015)
        led("drive led", (.19, F - .0047, zz - .016), .0025, "off", r)
    for i in range(6):
        B("speaker slot", (-.075 + (i - 2.5) * .014, F - .0005, .062), (.008, .002, .03), DKEY, r, .0005)
    for k, x in enumerate((.06, .09)):
        C("contrast knob", (x, F - .004, .065), .008, .008, DKEY, r, axis="Y", verts=14)
    # carrying handle on top
    pts = w.bezier_pts([(-.13, 0, .3), (-.12, 0, .322), (0, 0, .328), (.12, 0, .322), (.13, 0, .3)], 18)
    w.sweep("handle", pts, (.007, .012), BLACK, r, segs=8)
    for x in (-.135, .135):
        B("handle bracket", (x, 0, .302), (.026, .03, .01), DKEY, r, .003)
    # rear fan grille + vents, side vents
    w.lathe("fan ring", [(.045, 0), (.045, .004), (.04, .004), (.04, 0)], DKEY, r, loc=(.12, D / 2, .17), axis="Y", segs=24)
    for i in range(5):
        B("fan bar", (.12, D / 2 + .002, .17 + (i - 2) * .016), (.082, .002, .003), DKEY, r, 0)
    vents("side vent", r, 10, (W / 2 + .0005, -.06, .2), (0, .013, 0), (.002, .005, .09))
    vents("side vent", r, 10, (-W / 2 - .0005, -.06, .2), (0, .013, 0), (.002, .005, .09))
    B("mains socket", (-.15, D / 2 + .002, .06), (.03, .004, .022), BLACK, r, .002)
    for x in (-.19, .19):
        for y in (-.09, .09):
            B("foot", (x, y, .006), (.03, .02, .012), RUBBER, r, .003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B("corner bumper", (sx * (W / 2 - .008), sy * (D / 2 - .012) + (0 if sy > 0 else .0), H - .012),
              (.022, .03, .03), RUBBER, r, .006)
            B("corner bumper", (sx * (W / 2 - .008), sy * (D / 2 - .012), .026), (.022, .03, .03), RUBBER, r, .006)
    # keyboard lid — hinge at the bottom front edge, opens 90° to lie flat
    hz = .02
    lid = part(v, "lid", (0, -.145, hz), r)
    T = .034
    B("lid shell", (0, 0, .135), (W - .004, T, .27), GREYPL, lid, .006)
    # rim around the inner face closes the gap to the case when shut (and frames the keys when open)
    rimd = .145 - D / 2 - T / 2 - .001
    for zc in (.004, .266):
        B("lid rim", (0, T / 2 + rimd / 2, zc), (W - .004, rimd, .008), GREYPL, lid, .002)
    for xc in (-W / 2 + .006, W / 2 - .006):
        B("lid rim", (xc, T / 2 + rimd / 2, .135), (.008, rimd, .27), GREYPL, lid, .002)
    for i in range(3):
        B("lid rib", (0, -T / 2 - .001, .03 + i * .012), (W - .06, .002, .005), GREYPL, lid, .001)
        B("lid rib", (0, -T / 2 - .001, .216 + i * .012), (W - .06, .002, .005), GREYPL, lid, .001)
    B("lid recess", (0, -T / 2 - .0005, .135), (W - .09, .002, .1), DKEY, lid, .002)
    B("lid badge", (.13, -T / 2 - .0018, .135), (.05, .002, .014), CHROME, lid, .001)
    uvb = label_strip("portable badge", 120, 30, ["- 2 -"], fg=(.12, .12, .12), bg=(.7, .7, .68), px=2.4)
    w.quad("badge print", (.13, -T / 2 - .003, .135), .046, .011, PRINT.mat(), lid, uvrect=uvb)
    for sx in (-1, 1):
        for sz in (0, 1):
            B("lid bumper", (sx * (W / 2 - .012), -.002, .012 + sz * .246), (.03, T + .006, .03), RUBBER, lid, .006)
    B("lid inner tray", (0, T / 2 - .0015, .135), (W - .03, .004, .25), BLACK, lid, .002)
    u = .0215
    rows = key_rows(MAIN15, u, -.2)
    L, Dk = [], []
    for ri, row in enumerate(rows):
        zr = .07 + ri * u
        for xc, wd, dk in row:
            (Dk if dk else L).append((xc, T / 2, zr, wd, u - .003, .008))
    for ri in range(5):
        for ci in range(3):
            Dk.append((.2 - 3 * u + (ci + .5) * u, T / 2, .07 + ri * u, u - .003, u - .003, .008))
    # function keys on top row
    for ci in range(10):
        Dk.append((-.19 + ci * .028 + .014, T / 2, .07 + 5.4 * u, .022, .013, .007))
    w.keycaps("lid keys", L, CREAM, lid, rot=(-pi / 2, 0, 0))
    w.keycaps("lid mod keys", Dk, DKEY, lid, rot=(-pi / 2, 0, 0))
    for x in (-.18, .18):
        B("lid latch", (x, -T / 2 - .002, .262), (.03, .006, .012), BLACK, lid, .002)
    m.anim(lid, "rotation_euler", [(1, (0, 0, 0)), (8, (.6, 0, 0)), (20, (pi / 2, 0, 0))], f"WEB.{v}:lid")
    return r, {"label": "휴대용 컴퓨터", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": f"WEB.{v}:lid", "trigger": "toggle", "label": "키보드 덮개"}]}


# ================================================================ HERO: dot-matrix printer
def teletype_printer():
    v = "teletype_printer"
    r = root(v)
    W, D = .40, .29
    base = [(-D / 2, 0), (D / 2, 0), (D / 2, .085), (.07, .1), (-.05, .1), (-D / 2 + .01, .07), (-D / 2, .05)]
    w.extrude("lower case", base, "X", -W / 2, W / 2, CREAM, r, bev=.007, seg=3)
    B("case seam", (0, 0, .045), (W + .001, D + .001, .003), UMBER, r, .001)
    vents("top vent", r, 10, (-.17, .095, .0957), (.012, 0, 0), (.006, .02, .002))
    B("front recess", (-.05, -D / 2 - .0005, .025), (.2, .002, .025), UMBER, r, .001)
    lev = w.sweep("paper lever", [(.17, .095, .085), (.172, .1, .1), (.175, .09, .112)], .0035, BLACK, r, segs=6)
    # recess (dark) where the smoked cover sits, carriage + ribbon inside
    B("mechanism well", (-.02, -.005, .098), (.30, .09, .006), BLACK, r, .001)
    B("ribbon cassette", (-.02, .005, .104), (.26, .03, .012), BLACK, r, .002)
    B("platen", (0, .032, .104), (.3, .016, .014), RUBBER, r, .006)
    car = part(v, "carriage", (-.11, -.01, .104), r)
    B("print head", (0, 0, .002), (.026, .022, .016), DKEY, car, .002)
    B("head heatsink", (0, -.002, .012), (.022, .016, .004), CHROME, car, .001)
    for i in range(2):
        B("fin", (0, -.002, .0155 + i * .003), (.022, .016, .0012), CHROME, car, 0)
    B("carriage rail", (0, -.022, .103), (.32, .004, .004), CHROME, r, .0)
    # smoked access cover over the mechanism
    cov = [(-.06, .0), (.06, .0), (.045, .03), (-.05, .022)]
    w.extrude("smoked cover", cov, "X", -.155, .115, SMOKE, r, bev=.002)
    for o in r.children:
        if o.name.startswith("smoked cover"):
            o.location.z = .099
    # right control panel
    B("panel plate", (.155, .01, .101), (.07, .1, .004), BLACK, r, .001)
    uv = label_strip("printer panel", 120, 140, ["", ""], fg=(.8, .8, .75), bg=(.05, .05, .05))
    cv, _ = PRINT.regions["printer panel"]
    for i, t in enumerate(("ONLINE", "FF", "LF")):
        cv.text(t, 6, 18 + i * 32, 1.6, (.82, .8, .72), height=.6)
    w.quad("panel print", (.155, .01, .1032), .066, .094, PRINT.mat(), r, axis="Z", uvrect=uv)
    for i in range(3):
        B("panel button", (.179, .045 - i * .03, .105), (.016, .012, .006), DKEY, r, .002)
    led("ready led", (.135, -.025, .1034), .003, "green", r, axis="Z")
    led("power led", (.145, -.025, .1034), .003, "green", r, axis="Z")
    # platen knob (rotates during feed)
    knob = part(v, "platen_knob", (W / 2 + .002, .035, .085), r)
    w.lathe("knob", [(.0, .0), (.012, .0), (.024, .004), (.025, .02), (.022, .026), (.0, .027)], BLACK, knob,
            axis="X", segs=20)
    for i in range(12):
        a = 2 * pi * i / 12
        B("knob rib", (.012, math.cos(a) * .0245, math.sin(a) * .0245), (.018, .003, .003), BLACK, knob, .0,
          rot=(a, 0, 0))
    C("knob hub", (.028, 0, 0), .006, .004, CHROME, knob, axis="X", verts=12)
    # fanfold paper: emerges from the slot and folds back over the top
    cvp, puv = PRINT.region("fanfold", 256, 384)
    cvp.fill((.93, .92, .86), rough=.85)
    for k in range(0, 384, 48):
        cvp.rect(22, k, 234, k + 24, (.83, .9, .82))
    for k in range(6, 384, 16):
        cvp.disk(9, k, 4, (.25, .24, .22), height=-.6)
        cvp.disk(247, k, 4, (.25, .24, .22), height=-.6)
    cvp.rect(19, 0, 20, 384, (.6, .6, .55))
    cvp.rect(236, 0, 237, 384, (.6, .6, .55))
    rr = np.random.default_rng(3)
    for row in range(46):
        y = 370 - row * 8
        cols_ = ["%04d" % rr.integers(0, 9999), "".join(rr.choice(list("ABCDEFGHIKLMNOPRSTU"), rr.integers(3, 8))),
                 "%3d.%02d" % (rr.integers(0, 999), rr.integers(0, 99))]
        cvp.text("  ".join(cols_), 30, y, .95, (.2, .2, .24), alpha=.85)
    cvp.grime(rr, .12)
    pap = part(v, "paper", (0, 0, 0), r)
    path = [(.066, .09), (.07, .13), (.08, .18), (.105, .205), (.135, .2), (.155, .17), (.162, .13)]
    P = w.bezier_pts([(0, y, z) for y, z in path], 18)

    def fn(u_, v_):
        i = min(int(v_ * (len(P) - 1)), len(P) - 2)
        f = v_ * (len(P) - 1) - i
        p = Vector(P[i]).lerp(Vector(P[i + 1]), f)
        return (-.02 + (u_ - .5) * .24, p.y, p.z)
    w.surface("fanfold paper", 2, 26, fn, PRINT.mat(), pap, uvrect=puv, both=True)
    m.anim(car, "location", [(1, (-.11, -.01, .104)), (12, (.09, -.01, .104)), (23, (-.11, -.01, .104)),
                             (34, (.09, -.01, .104)), (45, (-.11, -.01, .104))], f"WEB.{v}:feed")
    m.anim(knob, "rotation_euler", [(1, (0, 0, 0)), (45, (2 * pi, 0, 0))], f"WEB.{v}:feed")
    m.anim(pap, "location", [(1, (0, 0, 0)), (12, (0, 0, 0)), (16, (0, 0, .008)), (34, (0, 0, .008)),
                             (38, (0, 0, .016)), (45, (0, 0, .0))], f"WEB.{v}:feed")
    # rear: tractor guide + cable
    B("rear paper guide", (-.02, D / 2 - .01, .088), (.26, .014, .006), CHROME, r, .001)
    pts = w.bezier_pts([(-.15, D / 2, .03), (-.16, D / 2 + .03, .02), (-.18, D / 2 + .04, .005)], 8)
    w.sweep("printer cable", pts, .004, SOFTBLK, r, segs=6)
    return r, {"label": "도트 프린터", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": f"WEB.{v}:feed", "trigger": "click", "label": "용지 이송"}]}


# ================================================================ items
def small_monitor_green():
    v = "small_monitor_green"
    r = root(v)
    Wd = .235
    w.bezel("front bezel", w.rrect(Wd, .21, .012, 3, 0, .112), w.rrect(.18, .14, .014, 3, 0, .13), -.125, -.104,
            BLACK, r, inner_y=-.12, bev=.002)
    w.extrude("steel wrap", [(-.105, .006), (.06, .006), (.135, .05), (.135, .175), (.06, .218), (-.105, .218)],
              "X", -Wd / 2 + .004, Wd / 2 - .004, OLIVE, r, bev=.003)
    vents("top vent", r, 8, (-.06, .02, .2185), (.017, 0, 0), (.006, .07, .002))
    def glass(u_, v_):
        b = (1 - (2 * u_ - 1) ** 2) * (1 - (2 * v_ - 1) ** 2)
        return ((u_ - .5) * .184, -.119 - .004 * b, .13 + (v_ - .5) * .144)
    w.surface("crt glass", 8, 8, glass, SCREEN.mat(), r, uvrect=GREEN_UV)
    for i, x in enumerate((-.07, -.045, -.02)):
        w.lathe("knob", [(.007, 0), (.007, .009), (.0055, .011), (.0, .011)], BLACK, r, loc=(x, -.125, .03), axis="-Y", segs=14)
        C("knob cap", (x, -.1365, .03), .0035, .001, CHROME, r, axis="Y", verts=10)
    B("power button", (.07, -.127, .03), (.018, .006, .012), DKEY, r, .002)
    led("power led", (.095, -.1255, .03), .0025, "green", r)
    for x in (-.09, .09):
        B("foot", (x, -.07, .003), (.03, .03, .006), RUBBER, r, .002)
        B("foot", (x, .1, .003), (.03, .03, .006), RUBBER, r, .002)
    return r, {"label": "녹색 모니터", "role": "item", "display": ["shelf", "counter", "table"]}


def mouse_ball():
    v = "mouse_ball"
    r = root(v)
    prof = [(-.048, 0), (.05, 0), (.052, .018), (.035, .032), (-.01, .033), (-.045, .024)]
    w.extrude("body", prof, "X", -.03, .03, PUTTY, r, bev=.006, seg=3)
    for x in (-.0135, .0135):
        w.extrude("button", [(-.047, .022), (-.012, .0315), (-.012, .0335), (-.047, .0245)], "X", x - .012, x + .012,
                  DKEY, r, bev=.0015)
    B("seam", (0, .002, .0015), (.0585, .097, .003), BLACK, r, .001)
    pts = w.bezier_pts([(0, -.05, .015), (0, -.075, .01), (-.02, -.11, .004), (-.07, -.12, .004), (-.1, -.08, .004),
                        (-.08, -.03, .004)], 30)
    w.sweep("cable", pts, .0022, CABLEGREY, r, segs=6)
    B("plug hood", (-.08, -.012, .007), (.02, .03, .012), CABLEGREY, r, .003)
    B("plug shell", (-.08, .005, .007), (.017, .006, .007), CHROME, r, .001)
    return r, {"label": "볼 마우스", "role": "item", "display": ["shelf", "counter", "table"]}


def network_hub():
    v = "network_hub"
    r = root(v)
    W, D, H = .28, .16, .042
    B("case", (0, 0, H / 2 + .004), (W, D, H), STEEL, r, .003)
    B("front plate", (0, -D / 2 - .001, H / 2 + .004), (W - .006, .003, H - .006), BLACK, r, .001)
    for i in range(8):
        x = -.115 + i * .022
        B("rj port", (x, -D / 2 - .0012, .023), (.015, .004, .013), (DKEY), r, .0008)
        B("port mouth", (x, -D / 2 - .0026, .021), (.0115, .002, .008), BLACK, r, 0)
        B("port contacts", (x, -D / 2 - .0028, .025), (.008, .001, .0015), GOLD, r, 0)
        led("link led", (x - .004, -D / 2 - .0028, .0355), .0018, "green" if i % 3 != 2 else "off", r)
        led("act led", (x + .004, -D / 2 - .0028, .0355), .0018, "amber" if i in (1, 4) else "off", r)
    uv = label_strip("hub strip", 300, 14, ["1", "2", "3", "4", "5", "6", "7", "8"], px=1.5)
    w.quad("port numbers", (-.038, -D / 2 - .0029, .0105), .18, .007, PRINT.mat(), r, uvrect=uv)
    B("uplink switch", (.08, -D / 2 - .002, .02), (.01, .004, .006), CHROME, r, .001)
    led("power led", (.115, -D / 2 - .0028, .03), .0025, "green", r)
    vents("side vent", r, 6, (W / 2 + .0005, -.04, .025), (0, .016, 0), (.002, .006, .02))
    vents("side vent", r, 6, (-W / 2 - .0005, -.04, .025), (0, .016, 0), (.002, .006, .02))
    B("dc jack", (.1, D / 2 + .002, .022), (.012, .004, .012), BLACK, r, .001)
    pts = w.bezier_pts([(.1, D / 2 + .004, .022), (.1, D / 2 + .03, .015), (.07, D / 2 + .05, .004),
                        (.02, D / 2 + .05, .004)], 10)
    w.sweep("dc lead", pts, .0025, SOFTBLK, r, segs=6)
    for x in (-.12, .12):
        for y in (-.06, .06):
            C("foot", (x, y, .002), .007, .004, RUBBER, r, verts=8)
    for x in (-.12, .12):
        for y in (-.06, .06):
            w.screws("screw", [(x, y, H + .0042)], .003, CHROME, r, axis="Z")
    return r, {"label": "네트워크 허브", "role": "item", "display": ["shelf", "counter", "table"]}


def floppy_box():
    v = "floppy_box"
    r = root(v)
    W, D = .165, .19
    w.extrude("base tray", [(-D / 2, 0), (D / 2, 0), (D / 2, .085), (-D / 2, .065)], "X", -W / 2, W / 2, CREAM, r, bev=.003)
    B("lock", (0, -D / 2 - .002, .045), (.022, .004, .014), CHROME, r, .002)
    C("lock core", (0, -D / 2 - .0045, .045), .004, .002, BLACK, r, axis="Y", verts=10)
    cvl, luv = PRINT.region("disk labels", 256, 64)
    cvl.fill((.88, .86, .78), rough=.8)
    rr = np.random.default_rng(5)
    for k in range(8):
        x0 = k * 32
        cvl.rect(x0, 0, x0 + 31, 64, tuple(np.array((.9, .88, .8)) - rr.random() * .08))
        cvl.rect(x0, 4, x0 + 31, 9, [(.6, .1, .08), (.1, .25, .5), (.15, .4, .15), (.6, .5, .1)][k % 4])
        for ln in range(3):
            y = 18 + ln * 13
            xs = x0 + 3
            for s in range(rr.integers(3, 7)):
                L = rr.integers(2, 6)
                cvl.line(xs, y + rr.random() * 2, xs + L, y + rr.random() * 2 - 1, 1.1, (.1, .1, .2))
                xs += L + 1
    for i in range(13):
        y = -D / 2 + .022 + i * .0115
        tilt = -.25 + .02 * i
        cz = .074
        B("diskette", (0, y, cz + .004), (.133, .002, .133), BLACK, r, 0, rot=(tilt, 0, 0))
        k = i % 8
        uvk = (luv[0] + (luv[2] - luv[0]) * k / 8, luv[1], luv[0] + (luv[2] - luv[0]) * (k + 1) / 8, luv[3])
        q = w.quad("disk label", (0, 0, 0), .095, .028, PRINT.mat(), r, uvrect=uvk)
        q.rotation_euler = (tilt, 0, 0)
        q.location = Vector((0, y, cz + .004)) + Vector((0, -.0012 * math.cos(tilt) - .045 * math.sin(tilt),
                                                          .045 * math.cos(tilt) - .0012 * math.sin(tilt)))
    # smoked hinged lid (closed)
    w.extrude("smoked lid", [(-D / 2, .065), (D / 2, .085), (D / 2, .15), (-D / 2 + .02, .15), (-D / 2, .13)],
              "X", -W / 2 - .002, W / 2 + .002, SMOKE, r, bev=.004)
    return r, {"label": "디스켓 상자", "role": "item", "display": ["shelf", "counter", "table"]}


def phone_rotary():
    v = "phone_rotary"
    r = root(v)
    prof = [(-.12, .004), (.11, .004), (.11, .072), (.05, .102), (-.02, .102), (-.12, .045)]
    w.extrude("body", prof, "X", -.095, .095, OXBLOOD, r, bev=.012, seg=3)
    B("base plate", (0, -.005, .004), (.18, .21, .008), BLACK, r, .002)
    # dial on the sloped front face
    ang = math.atan2(.10, .057)
    face = part(v, "dial", (0, -.069, .0745), r, rot=(-ang, 0, 0))
    cvd, duv = PRINT.region("rotary dial", 256, 256)
    cvd.fill((.32, .05, .035), rough=.35)
    cvd.disk(128, 128, 127, (.36, .06, .04))
    for i in range(10):
        a = math.radians(75 - 30 * i)
        x, y = 128 + math.sin(a) * 92, 128 - math.cos(a) * 92
        cvd.disk(x, y, 21, (.9, .88, .82), rough=.6, height=-1)
        cvd.disk(x, y, 21, (.2, .03, .02), r_in=19.5, alpha=.8)
        cvd.ctext(str((i + 1) % 10), x, y, 3.2, (.1, .1, .1))
    cvd.disk(128, 128, 52, (.9, .88, .8), rough=.6)
    cvd.disk(128, 128, 52, (.25, .04, .03), r_in=49)
    cvd.rect(98, 120, 158, 136, (.92, .91, .86))
    cvd.rect(98, 120, 158, 121, (.4, .1, .08))
    C("dial well", (0, .0, 0), .049, .006, BLACK, face, axis="Y", verts=28)
    w.lathe("finger wheel", [(.047, .0), (.0475, .004), (.046, .006), (.0, .006)], OXBLOOD, face, loc=(0, -.003, 0),
            axis="-Y", segs=28)
    w.disk("dial face", .0465, PRINT.mat(), face, loc=(0, -.0092, 0), axis="-Y", segs=28, uvrect=duv)
    w.sweep("finger stop", [(.03, -.008, -.017), (.042, -.012, -.024), (.05, -.015, -.026)], .0016, CHROME, face, segs=6)
    # cradle and handset
    for x in (-.072, .072):
        w.extrude("cradle fork", [(.0, 0), (.04, 0), (.04, .03), (.03, .04), (.01, .04), (0, .03)], "X", x - .01, x + .01,
                  OXBLOOD, r, bev=.004)
    for o in r.children:
        if o.name.startswith("cradle fork"):
            o.location = (0, .02, .095)
    B("hook switch", (-.072, .04, .118), (.012, .01, .008), BLACK, r, .002)
    B("hook switch", (.072, .04, .118), (.012, .01, .008), BLACK, r, .002)
    hs = part(v, "handset", (-.105, .04, .108), r)
    handset("handset", hs, OXBLOOD, span=.21)
    cord = w.helix((-.128, .03, .095), (-.13, -.08, .008), .006, 12, 8)
    w.sweep("coiled cord", [(-.112, .04, .104)] + cord, .0018, OXBLOOD, r, segs=5)
    pts = w.bezier_pts([(.0, .11, .02), (.02, .14, .006), (.07, .15, .004)], 8)
    w.sweep("line cord", pts, .0025, BLACK, r, segs=5)
    return r, {"label": "다이얼 전화기", "role": "item", "display": ["shelf", "counter", "table"]}


def handheld_pda():
    v = "handheld_pda"
    r = root(v)
    w.extrude("cradle", [(-.045, 0), (.05, 0), (.05, .02), (.035, .045), (-.02, .03), (-.045, .015)], "X", -.048, .048,
              BLACK, r, bev=.005)
    led("charge led", (.03, -.0455, .01), .0022, "green", r)
    body = part(v, "body", (0, .005, .03), r, rot=(-.42, 0, 0))
    W, H, T = .078, .12, .017
    w.extrude("pda shell", w.rrect(W, H, .01, 3, 0, H / 2), "Y", -T / 2, T / 2, DKEY, body, bev=.003)
    B("screen bezel", (0, -T / 2 - .0005, .072), (.064, .002, .068), BLACK, body, .001)
    cvs, suv = PRINT.region("pda lcd", 160, 170)
    cvs.fill((.52, .58, .46), rough=.25)
    for i in range(3):
        for j in range(3):
            x, y = 22 + j * 52, 38 + i * 40
            cvs.rect(x, y, x + 22, y + 20, (.16, .2, .16))
            cvs.rect(x + 3, y + 3, x + 19, y + 17, (.52, .58, .46))
            cvs.rect(x + 6, y + 7, x + 16, y + 13, (.16, .2, .16))
    cvs.text("12:45", 6, 6, 2, (.13, .16, .13))
    cvs.rect(0, 160, 160, 170, (.42, .48, .38))
    cvs.grime(np.random.default_rng(9), .1)
    w.quad("lcd", (0, -T / 2 - .0018, .073), .058, .062, PRINT.mat(), body, uvrect=suv)
    w.quad("lcd glass", (0, -T / 2 - .0019, .073), .058, .062, w.FLAT("web lcd glass", (.6, .65, .6), 0, .05, alpha=.12), body)
    for x in (-.026, -.011, .011, .026):
        C("app button", (x, -T / 2 - .001, .022), .0045, .003, BLACK, body, axis="Y", verts=12)
    w.lathe("nav pad", [(.008, 0), (.008, .002), (.005, .003), (.0, .003)], BLACK, body, loc=(0, -T / 2, .022), axis="-Y", segs=14)
    C("stylus", (.032, .002, .13), .0025, .1, CHROME, body, verts=8)
    C("stylus cap", (.032, .002, .175), .003, .012, BLACK, body, verts=8)
    return r, {"label": "휴대 단말기", "role": "item", "display": ["shelf", "counter", "table"]}


def web_cam_ball():
    v = "web_cam_ball"
    r = root(v)
    w.lathe("weighted base", [(.0, .0), (.038, .0), (.04, .004), (.034, .012), (.012, .016), (.0, .016)], BLACK, r, segs=24)
    w.sweep("neck", w.bezier_pts([(0, 0, .014), (0, .004, .045), (0, .0, .072)], 8), .006, GREYPL, r, segs=10)
    m.sphere("neck ball", (0, 0, .074), .009, CHROME, r, seg=12)
    head = part(v, "head", (0, 0, .107), r, rot=(.12, 0, 0))
    m.sphere("eyeball shell", (0, 0, 0), .033, GREYPL, head, seg=20)
    w.lathe("lens bezel", [(.019, 0), (.019, .006), (.015, .008), (.0, .008)], BLACK, head, loc=(0, -.027, 0), axis="-Y", segs=20)
    w.lathe("lens ring", [(.012, 0), (.012, .003), (.009, .003)], CHROME, head, loc=(0, -.0345, 0), axis="-Y", segs=18, cap=False)
    m.sphere("lens", (0, -.033, 0), .0085, GLASS, head, scale=(1, .45, 1), seg=14)
    led("cam led", (.016, -.0285, .012), .002, "red", head)
    m.torus("seam band", (0, 0, 0), .033, .0011, BLACK, head, axis="Z", seg=24)
    pts = w.bezier_pts([(0, .03, .006), (0, .06, .004), (.03, .08, .004), (.07, .07, .004)], 10)
    w.sweep("usb lead", pts, .002, GREYPL, r, segs=5)
    return r, {"label": "공 모양 웹캠", "role": "item", "display": ["shelf", "counter", "table"]}


# ================================================================ props
def cable_bundle_grey():
    v = "cable_bundle_grey"
    r = root(v)
    rr = np.random.default_rng(11)
    pts = []
    turns, per = 6, 14
    for i in range(turns * per + 1):
        a = 2 * pi * i / per
        rad = .085 + .006 * math.sin(i * .7) + rr.random() * .003
        pts.append((math.cos(a) * rad, math.sin(a) * rad * .92, .006 + i / (turns * per) * .028 + .004 * math.sin(a * 2)))
    w.sweep("coil", pts, .0045, CABLEGREY, r, segs=6, smooth=True)
    tail = w.bezier_pts([pts[-1], (.12, -.03, .02), (.15, -.08, .008)], 8)
    w.sweep("tail", tail, .0045, CABLEGREY, r, segs=6)
    plug_db("db25", (.15, -.08, .0075), r, -1)
    tail2 = w.bezier_pts([pts[0], (.05, .1, .006), (.0, .14, .006)], 8)
    w.sweep("tail", tail2, .0045, CABLEGREY, r, segs=6)
    B("tie wrap", (.085, 0, .02), (.008, .02, .045), SOFTBLK, r, .002)
    B("tie wrap", (-.085, 0, .02), (.008, .02, .045), SOFTBLK, r, .002)
    return r, {"label": "회색 케이블 묶음", "role": "prop", "display": ["shelf", "counter", "table", "floor"]}


def manual_stack():
    v = "manual_stack"
    r = root(v)
    cols = [((.12, .17, .3), "VOL 1"), ((.78, .72, .58), "VOL 2"), ((.42, .1, .08), "REF")]
    z = 0
    for i, (col, tag) in enumerate(cols):
        cvc, cuv = PRINT.region(f"manual cover {i}", 160, 200)
        cvc.fill(col, rough=.6)
        light = sum(col) > 1.5
        ink = (.12, .12, .14) if light else (.9, .87, .78)
        cvc.rect(0, 30, 160, 54, (.75, .2, .12) if i != 2 else (.85, .8, .7))
        cvc.rect(24, 86, 136, 134, (.92, .9, .82), rough=.8)
        cvc.ctext(tag, 80, 110, 3.2, (.12, .12, .14))
        for k in range(3):
            cvc.rect(16, 158 + k * 10, 96 - k * 20, 162 + k * 10, ink)
        cvc.grime(np.random.default_rng(20 + i), .18)
        T = .022 - .004 * i
        rot = (.0, .0, (i - 1) * .12)
        ox, oy = (i - 1) * .008, (i - 1) * -.006
        B("pages", (ox, oy + .006, z + T / 2), (.205, .265, T - .004), PAGES, r, .001, rot=rot)
        B("cover", (ox, oy, z + .001), (.215, .28, .002), w.FLAT(f"web cover {i}", col, 0, .6), r, .0005, rot=rot)
        B("cover", (ox, oy, z + T - .001), (.215, .28, .002), w.FLAT(f"web cover {i}", col, 0, .6), r, .0005, rot=rot)
        q = w.quad("cover print", (0, 0, 0), .2, .26, PRINT.mat(), r, axis="Z", uvrect=cuv)
        q.rotation_euler = rot
        q.location = (ox, oy, z + T + .0002)
        # spiral binding along the left edge (x = -0.105) — wire helix
        cr, ca = math.cos(rot[2]), math.sin(rot[2])
        p0 = Vector((-.106, -.13, 0)); p1 = Vector((-.106, .13, 0))
        hel = w.helix(tuple(p0), tuple(p1), T * .55, 16, 5)
        hel = [(ox + cr * x - ca * y, oy + ca * x + cr * y, z + T / 2 + zz) for x, y, zz in hel]
        w.sweep("wire spiral", hel, .0009, CHROME, r, segs=3, cap=False)
        z += T + .001
    return r, {"label": "설명서 더미", "role": "prop", "display": ["shelf", "counter", "table"]}


def disk_crate():
    v = "disk_crate"
    r = root(v)
    W, D, H = .32, .22, .13
    B("crate floor", (0, 0, .004), (W, D, .008), CRATE, r, .002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B("corner post", (sx * (W / 2 - .008), sy * (D / 2 - .008), H / 2), (.016, .016, H), CRATE, r, .003)
    for z in (.03, .065, .1, H - .006):
        for sy in (-1, 1):
            B("rail", (0, sy * (D / 2 - .0042), z), (W - .02, .006, .012 if z < .12 else .014), CRATE, r, 0)
        for sx in (-1, 1):
            B("rail", (sx * (W / 2 - .0042), 0, z), (.006, D - .02, .012 if z < .12 else .014), CRATE, r, 0)
    for sx in (-1, 1):
        B("handle cut", (sx * (W / 2 + .0002), 0, H - .03), (.002, .07, .016), BLACK, r, .002)
    for k in (-.05, .05):
        for sy in (-1, 1):
            B("vertical rib", (k * 2, sy * (D / 2 - .0048), H / 2), (.01, .006, H - .03), CRATE, r, 0)
    cvl, luv = PRINT.region("mini labels", 128, 32)
    cvl.fill((.9, .88, .8))
    for k in range(4):
        cvl.rect(k * 32 + 2, 4, k * 32 + 30, 7, [(.6, .1, .1), (.1, .3, .6), (.2, .5, .2), (.7, .5, .1)][k])
        cvl.line(k * 32 + 5, 16, k * 32 + 26, 17, 1.2, (.1, .1, .2))
        cvl.line(k * 32 + 5, 23, k * 32 + 20, 23, 1.2, (.1, .1, .2))
    dcols = [w.FLAT("web diskette blue", (.06, .12, .3), 0, .4), BLACK, w.FLAT("web diskette grey", (.35, .36, .36), 0, .4)]
    rr = np.random.default_rng(4)
    for row, x0 in enumerate((-.075, .075)):
        for i in range(18):
            y = -D / 2 + .02 + i * .0098
            tilt = rr.uniform(-.15, .15)
            mt = dcols[int(rr.integers(0, 3))]
            B("diskette", (x0, y, .008 + .047), (.09, .0033, .094), mt, r, 0, rot=(tilt, 0, 0))
            k = int(rr.integers(0, 4))
            uvk = (luv[0] + (luv[2] - luv[0]) * k / 4, luv[1], luv[0] + (luv[2] - luv[0]) * (k + 1) / 4, luv[3])
            q = w.quad("label", (0, 0, 0), .07, .018, PRINT.mat(), r, uvrect=uvk)
            q.rotation_euler = (tilt, 0, 0)
            q.location = Vector((x0, y, .055)) + Vector((0, -.0018 * math.cos(tilt) - .036 * math.sin(tilt),
                                                         .036 * math.cos(tilt) - .0018 * math.sin(tilt)))
    return r, {"label": "디스켓 운반 상자", "role": "prop", "display": ["shelf", "counter", "floor"]}


# ================================================================ build
BUILDERS = [terminal_amber, modem_acoustic, portable_computer, teletype_printer,
            small_monitor_green, mouse_ball, network_hub, floppy_box, phone_rotary, handheld_pda, web_cam_ball,
            cable_bundle_grey, manual_stack, disk_crate]
roots, man = [], {}
for fn in BUILDERS:
    rt, spec = fn()
    roots.append(rt)
    man[rt.name] = spec
PRINT.bake()
SCREEN.bake()
for rt in roots:
    w.finalize(rt)
bpy.context.scene.frame_set(1)
for rt in roots:
    man[rt.name]["tris"] = w.tris(rt)
    man[rt.name]["drawCalls"] = w.draw_calls(rt)
manifest, step, cols = m.export(KIT, roots, man, meta={"shop": "WEB", "notes": "assets-src/market/WEB_UI_NOTES.md"})
for v_ in manifest["variants"]:
    print("VARIANT", v_["node"], v_["role"], v_["size"], v_["tris"], v_["drawCalls"], flush=True)
if RENDER:
    m.preview(KIT, step, cols, res=(1400, 900), samples=20)
    for rt, spec in zip(roots, man.values()):
        if spec["role"] == "hero":
            w.shot_root(KIT, rt.name, samples=20)
    w.shot_root(KIT, "WEB.modem_acoustic", suffix="_open", frame=16, samples=16)
    w.shot_root(KIT, "WEB.portable_computer", suffix="_open", frame=20, samples=16)
    w.shot_root(KIT, "WEB.teletype_printer", suffix="_feed", frame=12, samples=16)
    w.shot_root(KIT, "WEB.terminal_amber", suffix="_front", dirv=(.15, -1, .25), samples=16)
    for rt, spec in zip(roots, man.values()):
        if spec["role"] != "hero":
            w.shot_root(KIT, rt.name, res=(520, 520), samples=12)
print("WEB_DONE", flush=True)
