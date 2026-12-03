"""WEB 이미지 레퍼런스 물건 키트 (props_web_c, IMAGE_ASSETS.md).

레퍼런스: ref_prototype/design/asset-refs/web/prop-reference-sheet.png 칸 1~4.
  1 베이지 PC 스피커 한 쌍 (오른쪽에 볼륨 다이얼·초록 LED)          → WEB.pc_speakers  hero, 클립 volume
  2 외장 박스 모뎀 (훈연 갈색 앞판, 작은 LED, 로커 전원 스위치)       → WEB.box_modem    hero, 클립 power (로커+LED)
  3 베이지 트랙볼 (큰 회색 공, 빈 버튼 2개)                         → WEB.trackball    hero, 클립 roll (공)
  4 일반형 유선 게임패드 (청록 반투명, 원형 방향 로커, 버튼 4개)     → WEB.game_pad     hero, 클립 rocker
     실존 패드와 닮지 않게: 넓은 마름모꼴 몸통에 짧고 넓은 손잡이, 둥근 원판 로커(십자 돌기),
     버튼 4개는 25° 기운 사각 배열, 가운데는 비스듬한 작은 알약 버튼 2개.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_web_c.py [-- norender nopreview nocloseup]
글자·숫자·상표 없음.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import market_core as m  # noqa: E402
import webui_common as w  # noqa: E402
import props_b_common_guw as cg  # noqa: E402
import codeweb_c_common as cc  # noqa: E402
from codeweb_c_common import PI, RAD, MB  # noqa: E402

KIT, K, PRE = "props_web_c", "WEB", "web c "
cc.setup()


# ---------------------------------------------------------------- materials

def aged_beige(n, seed, color):
    """Putty ABS: yellowing, grime in low spots, many fine scuffs and a few dark scratches (as in the sheet)."""
    rng = np.random.default_rng(seed)
    alb, r, h = cc.preset("wu_aged_plastic", n, seed, color)
    sc = m._scratches(n, rng, 45)
    alb = alb * (1 - .10 * sc[..., None])
    grime = cc._sm(cc.fbm(n, 4, rng, 5), .58, .85)
    alb = cc._mix(alb, alb * .78 + cc._col((.03, .025, .01)), grime * .5)
    return alb, r + .1 * sc, h - sc * .2


def pad_plastic(n, seed):
    """Smoky teal translucent plastic look: depth variation, faint internal shapes, glossy."""
    rng = np.random.default_rng(seed)
    base = cc._col((.20, .38, .42)) * (.8 + .3 * cc.fbm(n, 4, rng, 4)[..., None])
    inner = cc._sm(cc.fbm(n, 6, rng, 3), .55, .62)
    alb = cc._mix(base, cc._col((.10, .20, .24)), inner * .35)
    hl = cc._sm(cc.fbm(n, 3, rng, 4, sx=.3, sy=3), .6, .8)
    alb = cc._mix(alb, cc._col((.38, .56, .58)), hl * .35)
    sc = m._scratches(n, rng, 40)
    alb = alb * (1 + .25 * sc[..., None])
    return alb, .16 + .12 * cc.fbm(n, 8, rng, 3) + .15 * sc, -sc * .15


def mottled_ball(n, seed):
    rng = np.random.default_rng(seed)
    blot = cc.fbm(n, 5, rng, 5)
    alb = cc._mix(cc._col((.30, .30, .29)), cc._col((.24, .24, .23)), cc._sm(blot, .45, .7))
    alb = alb * (.92 + .1 * cc.fbm(n, 40, rng, 2)[..., None])
    return alb, .22 + .1 * blot, blot * .05


BEIGE = cc.tex_mat(PRE + "beige plastic", *aged_beige(512, 401, (.80, .75, .63)), .4)
BTNGREY = cc.tex_mat(PRE + "button plastic", *aged_beige(256, 402, (.71, .68, .61)), .3)
def fine_weave(n, seed, color, period=3):
    rng = np.random.default_rng(seed)
    i = np.arange(n)
    wx = np.abs(np.sin(i * PI / period))[None, :] * np.ones((n, 1))
    wy = np.abs(np.sin(i * PI / period))[:, None] * np.ones((1, n))
    chk = ((i[None, :] // period + i[:, None] // period) % 2).astype(float)
    weave = np.where(chk > .5, wx, wy) * .7 + .3 * np.minimum(wx, wy)
    alb = cc._col(color) * (.62 + .45 * weave[..., None]) * (.94 + .1 * cc.fbm(n, 5, rng, 4)[..., None])
    return alb, .9 + .05 * weave, weave * .8


CLOTH = cc.tex_mat(PRE + "speaker cloth", *fine_weave(256, 403, (.50, .50, .48)), .9)
SMOKE = cc.pmat(PRE + "smoked panel", "plastic", (.20, .12, .085), 256, 404, normal=.25, rough_mul=.55)
BALL = cc.tex_mat(PRE + "trackball ball", *mottled_ball(256, 405), .2)
PAD = cc.tex_mat(PRE + "pad teal plastic", *pad_plastic(512, 406), .3)
PADBTN = cc.pmat(PRE + "pad button cream", "wu_aged_plastic", (.84, .78, .64), 256, 407, normal=.3)
DPAD = cc.pmat(PRE + "pad rocker grey", "black_plastic", (.17, .18, .19), 256, 408, normal=.3)
DARK = cc.flat(PRE + "recess dark", (.015, .015, .015), 0, .8)
SOCKET = cc.flat(PRE + "socket dark", (.06, .058, .055), 0, .6)
CABLE = cc.flat(PRE + "cable dark", (.07, .07, .07), 0, .55)
RUBBER = cc.flat(PRE + "rubber foot", (.035, .035, .035), 0, .85)
LED_OFF = cc.flat(PRE + "led dark", (.10, .06, .04), 0, .25)
LED_G = cc.flat(PRE + "led green lit", (.3, 1.0, .25), 0, .2, emission=((.3, 1.0, .25), 3.0))
LED_R = cc.flat(PRE + "led red lit", (1.0, .18, .08), 0, .2, emission=((1.0, .18, .08), 3.0))
ROCK = cc.flat(PRE + "rocker black", (.03, .03, .03), 0, .4)
TEALDK = cc.flat(PRE + "pad boss", (.11, .24, .27), 0, .25)


def root(v):
    return m.empty(f"{K}.{v}")


def part(v, p, loc, parent, rot=(0, 0, 0)):
    return m.empty(f"{K}.{v}.{p}", loc, parent, rot)


def B(name, c, s, mat, parent, bev=.002, rot=(0, 0, 0), uv=.08):
    return m.box(name, c, s, mat, parent, bev, rot, uv)


# ---------------------------------------------------------------- 1 PC speakers

def pc_speakers():
    v = "pc_speakers"
    r = root(v)
    W, D, H, ft = .082, .094, .156, .004
    mb = MB()
    for side, cx in (("left", -.047), ("right", .047)):
        cc.rbox(side + " cabinet", (cx, 0, ft + H / 2), (W, D, H), .011, BEIGE, r, "Z", 4, .005, .2)
        gz = ft + H - .012 - .049
        w.bezel(side + " grille lip", cc.rrect(.068, .100, .008, 3, cx, gz), cc.rrect(.060, .092, .005, 3, cx, gz),
                -D / 2 - .0026, -D / 2 + .001, BEIGE, r, inner_y=-D / 2 - .0016, uv=.2)
        mb.box(CLOTH, (cx, -D / 2 - .0006, gz), (.0605, .0012, .0925), uv=.03)
        mb.box(BEIGE, (cx, D / 2 - .002, ft + .03), (.02, .004, .012), uv=.1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                mb.cyl(RUBBER, (cx + sx * .029, sy * .033, ft / 2), .006, ft, "Z", 10)
    kx, kz = .047 + .012, ft + .033
    mb.cyl(LED_G, (.047 - .026, -D / 2 - .0006, kz + .002), .0019, .0022, "Y", 10)
    for k in range(9):
        a = RAD(-135 + 270 * k / 8)
        mb.disk(DARK, (kx + math.sin(a) * .0175, -D / 2 - .0003, kz + math.cos(a) * .0175), .0006, "-Y", 6)
    mb.sweep(CABLE, w.bezier_pts([(-.047, D / 2 - .001, .02), (-.03, D / 2 + .015, .006), (.0, D / 2 + .02, .003),
                                  (.03, D / 2 + .015, .006), (.047, D / 2 - .001, .02)], 20), .0018, 6)
    mb.build("speaker details", r)
    kn = part(v, "volume", (kx, -D / 2, kz), r)
    w.extrude("volume knob", cc.knurl(16, .0118, .0128), "Y", -.011, 0, BTNGREY, kn, bev=.001, uv=.04)
    w.disk("volume cap", .0112, BTNGREY, kn, loc=(0, -.0112, 0), axis="-Y", segs=24)
    B("volume mark", (0, -.0115, .0075), (.0014, .0005, .005), DARK, kn, 0)
    m.anim(kn, "rotation_euler", [(1, (0, 0, 0)), (10, (0, RAD(100), 0)), (16, (0, RAD(100), 0)), (26, (0, 0, 0))],
           f"{K}.{v}:volume")
    return r


# ---------------------------------------------------------------- 2 box modem

def box_modem():
    v = "box_modem"
    r = root(v)
    W, D, H, ft = .20, .162, .044, .004
    cc.rbox("lower shell", (0, .002, ft + .015), (W - .004, D - .004, .030), .006, BEIGE, r, "Z", 3, .002, .2)
    cc.rbox("top cover", (0, .004, ft + .030 + .007), (W, D - .008, .014), .008, BEIGE, r, "Z", 3, .004, .2)
    mb = MB()
    zl = ft + .018
    mb.box({"ny": SMOKE, "*": SMOKE}, (0, -D / 2 + .0005, zl), (W - .012, .006, .026), uv=.06)
    for i in range(16):                                            # top vent grooves (back half)
        mb.fquad(DARK, (-.072 + i * .0078, .045, ft + .0441), .0034, .040, "Z")
    for i in range(6):                                             # side ribs (right)
        mb.fquad(DARK, (W / 2 + .0002, -.07 + i * .007, ft + .022), .0025, .022, "X")
    leds = [(-.064, LED_G), (-.050, LED_G), (-.036, LED_R), (-.022, None), (-.008, LED_R)]
    for x, _ in leds:
        mb.cyl(LED_OFF, (x, -D / 2 - .0035, zl - .002), .0019, .003, "Y", 10)
    mb.box(ROCK, (.074, -D / 2 - .0035, zl), (.024, .003, .019), uv=.05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.cyl(RUBBER, (sx * .085, sy * .065, ft / 2), .006, ft, "Z", 10)
    mb.build("modem details", r)
    ld = part(v, "leds", (0, -D / 2 - .0052, zl - .002), r)
    lb = MB()
    for x, mat in leds:
        if mat is not None:
            lb.disk(mat, (x, 0, 0), .0017, "-Y", 10)
    lb.build("lit leds", ld)
    rk = part(v, "rocker", (.074, -D / 2 - .005, zl), r, rot=(RAD(-11), 0, 0))
    B("rocker", (0, -.0015, 0), (.017, .005, .014), ROCK, rk, .0015)
    B("rocker ridge", (0, -.0042, .0035), (.012, .0008, .0014), cc.flat(PRE + "rocker grey", (.30, .30, .29), 0, .5), rk, 0)
    p_on, p_off = (RAD(-11), 0, 0), (RAD(11), 0, 0)
    m.anim(rk, "rotation_euler", [(1, p_on), (4, p_off), (16, p_off), (19, p_on), (26, p_on)], f"{K}.{v}:power")
    s1, s0 = (1, 1, 1), (.001, .001, .001)
    m.anim(ld, "scale", [(1, s1), (4, s1), (5, s0), (19, s0), (21, s1), (26, s1)], f"{K}.{v}:power")
    return r


# ---------------------------------------------------------------- 3 trackball

def trackball():
    v = "trackball"
    r = root(v)
    W = .106
    prof = cg.catmull([(-.071, .004), (-.071, .022), (-.064, .034), (-.04, .043), (-.005, .049), (.03, .056),
                       (.058, .052), (.071, .036), (.071, .004)], per=4, closed=False)
    prof = [(-.071, 0)] + [(y, z) for y, z in prof] + [(.071, 0)]
    body = w.extrude("body", prof, "X", -W / 2, W / 2, BEIGE, r, bev=0, uv=.2)
    bv = body.modifiers.new("bevel", "BEVEL")
    bv.width, bv.segments, bv.limit_method = .012, 3, "ANGLE"
    bc = (0, -.022, .044)
    cut = m.sphere("socket cutter", bc, .0335, SOCKET, None, seg=32)
    cut.hide_render = True
    bo = body.modifiers.new("socket", "BOOLEAN")
    bo.operation, bo.object, bo.solver = "DIFFERENCE", cut, "EXACT"
    try:
        bo.material_mode = "TRANSFER"
    except Exception:
        pass
    body.modifiers.new("wn", "WEIGHTED_NORMAL")
    w.lathe("socket ring", [(.0352, 0), (.0356, .0022), (.0340, .0038), (.0330, .003)], BTNGREY, r,
            loc=(0, -.022, .0438), axis="Z", segs=40)
    for sx in (-1, 1):
        cc.rbox("button", (sx * .0215, .041, .0565), (.039, .036, .010), .006, BTNGREY, r, "Z", 3, .003, .1)
    mb = MB()
    mb.sweep(CABLE, w.bezier_pts([(0, .066, .03), (0, .082, .028), (.012, .096, .02), (.035, .102, .014),
                                  (.058, .098, .01), (.072, .088, .006)], 26), .0028, 7)
    mb.box(CABLE, (0, .07, .03), (.012, .012, .009), uv=.05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.cyl(RUBBER, (sx * .038, sy * .055, .0015), .006, .003, "Z", 10)
    mb.build("trackball details", r)
    ball = part(v, "ball", bc, r)
    m.sphere("ball", (0, 0, 0), .0312, BALL, ball, seg=32, uv=.03)
    m.anim(ball, "rotation_euler", [(1, (0, 0, 0)), (16, (-2 * PI, 0, RAD(30))), (24, (-2 * PI - RAD(20), 0, RAD(30)))],
           f"{K}.{v}:roll")
    return r, cut


_cutters = []


def trackball_root():
    r, cut = trackball()
    _cutters.append(cut)
    return r


# ---------------------------------------------------------------- 4 generic game pad

def game_pad():
    v = "game_pad"
    r = root(v)
    ctrl = [(.020, .027), (.045, .031), (.067, .027), (.079, .008), (.078, -.019), (.067, -.041), (.049, -.047),
            (.035, -.035), (.020, -.019), (0, -.015), (-.020, -.019), (-.035, -.035), (-.049, -.047), (-.067, -.041),
            (-.078, -.019), (-.079, .008), (-.067, .027), (-.045, .031), (-.020, .027), (0, .023)]
    outline = cg.catmull(ctrl[::-1], per=4, closed=True)
    zt = .027
    body = w.extrude("body", outline, "Z", 0, zt, PAD, r, bev=0, uv=.12, smooth=False)
    bv = body.modifiers.new("bevel", "BEVEL")
    bv.width, bv.segments, bv.limit_method = .0075, 4, "ANGLE"
    body.modifiers.new("wn", "WEIGHTED_NORMAL")
    mb = MB()
    rx, ry = -.051, -.004
    mb.lathe(DARK, [(.0185, 0), (.0172, -.0012), (.0165, -.002), (0, -.002)], (rx, ry, zt + .0002), "Z", 28)
    bx, by = .051, -.004
    a = RAD(25)
    btns = []
    for i, j in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        dx, dy = i * .0085, j * .0085
        btns.append((bx + dx * math.cos(a) - dy * math.sin(a), by + dx * math.sin(a) + dy * math.cos(a)))
    for x, y in btns:
        mb.disk(DARK, (x, y, zt + .0003), .0080, "Z", 20)
        mb.lathe(PADBTN, [(.0067, 0), (.0067, .0026), (.0058, .0042), (.0035, .0050), (0, .0052)], (x, y, zt), "Z", 20)
    for sx in (-1, 1):
        with mb.at((sx * .0095, .011, zt + .0003), (0, 0, RAD(-25 * sx))):
            mb.box(DPAD, (0, 0, .0009), (.0115, .0046, .0018), uv=.03)
    for x, y in ((-.064, .018), (.064, .018), (0, -.006), (-.03, -.034), (.03, -.034)):
        mb.disk(TEALDK, (x, y, zt + .0002), .0032, "Z", 12)
    pts = w.bezier_pts([(0, .026, .014), (0, .042, .018), (.006, .062, .030), (.03, .074, .034), (.058, .068, .026),
                        (.074, .050, .016), (.080, .030, .008), (.084, .010, .004), (.090, -.004, .003)], 40)
    mb.sweep(CABLE, pts, .0026, 7)
    mb.cyl(CABLE, (0, .030, .014), .0042, .012, "Y", 12)
    mb.build("pad details", r)
    rk = part(v, "rocker", (rx, ry, zt - .001), r)
    rb = MB()
    rb.cyl(DPAD, (0, 0, .002), .0150, .004, "Z", 28, uv=.03)
    rb.lathe(DPAD, [(.015, .004), (.0135, .0052), (.0, .0058)], (0, 0, 0), "Z", 28, uv=.03)
    for rot in (0, PI / 2):
        with rb.at((0, 0, .0062), (0, 0, rot)):
            rb.box(DPAD, (0, 0, .001), (.026, .0078, .0026), uv=.03, skip=("nz",))
    rb.build("rocker", rk)
    tilt = RAD(9)
    m.anim(rk, "rotation_euler", [(1, (0, 0, 0)), (4, (tilt, 0, 0)), (8, (0, 0, 0)), (11, (0, tilt, 0)),
                                  (15, (0, 0, 0)), (18, (-tilt, 0, 0)), (22, (0, 0, 0)), (25, (0, -tilt, 0)),
                                  (29, (0, 0, 0))], f"{K}.{v}:rocker")
    return r


def _remove_cutters():
    import bpy
    for c in _cutters:
        for o in list(bpy.data.objects):
            if o.type == "MESH":
                if any(md.type == "BOOLEAN" and md.object == c for md in o.modifiers):
                    bpy.context.view_layer.objects.active = o
                    bpy.ops.object.select_all(action="DESELECT")
                    o.select_set(True)
                    while o.modifiers:
                        bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
        bpy.data.objects.remove(c)


SPECS = [
    ("pc_speakers", pc_speakers, "hero", "PC 스피커 한 쌍", ["shelf", "counter", "table"], [("volume", "click", "볼륨 돌리기")], 1),
    ("box_modem", box_modem, "hero", "외장 모뎀", ["shelf", "counter", "table"], [("power", "click", "전원 스위치")], 2),
    ("trackball", trackball_root, "hero", "트랙볼", ["shelf", "counter", "table"], [("roll", "click", "공 굴리기")], 3),
    ("game_pad", game_pad, "hero", "유선 게임패드", ["shelf", "counter", "table"], [("rocker", "click", "방향 버튼")], 4),
]

DIRS = {f"{K}.box_modem": (.30, -1.0, .55), f"{K}.trackball": (.28, -1.0, .62), f"{K}.game_pad": (.22, -1.0, .75),
        f"{K}.pc_speakers": (.25, -1.0, .40)}
cc.run(KIT, K, PRE, SPECS, "web", before_finalize=_remove_cutters, dirs=DIRS,
       meta={"shop": "WEB", "supplement_of": "props_web", "source": "IMAGE_ASSETS.md"},
       poses=[("box_modem", 10, "_off")])
print("WEB_C_DONE", flush=True)
