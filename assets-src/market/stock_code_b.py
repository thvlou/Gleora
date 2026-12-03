"""CODE 이미지 레퍼런스 재고 키트 (stock_code_b, IMAGE_ASSETS.md).

레퍼런스: ref_prototype/design/asset-refs/code/prop-reference-sheet.png 칸 5~12.
  5 끈으로 묶은 투명 IC 튜브 다발          → STOCK.code.ic_tube_bundle   shelf, counter   tint: 튜브 플라스틱
  6 겹쳐 놓은 저항 테이프 릴              → STOCK.code.resistor_reels   shelf, counter   tint: 릴 플라스틱
  7 짧은 걸이에 건 트랜지스터 봉지 (받침 틀째) → STOCK.code.transistor_bags  back, shelf      tint: 걸이 틀
  8 리모컨이 담긴 얕은 고리버들 바구니      → STOCK.code.remote_basket    shelf, counter   tint: 리모컨 몸통
  9 알루미늄 방열판 무리                  → STOCK.code.heat_sinks       shelf, counter   tint: 알루미늄
 10 겹쳐 세운 스피커 콘                   → STOCK.code.speaker_cones    back, shelf      tint: 콘 종이
 11 철사 받침에 세운 기판                 → STOCK.code.pcb_rack         shelf, counter   tint: 철사 받침
 12 나사가 담긴 유리병 줄                 → STOCK.code.screw_jars       shelf, back      tint: 뚜껑 (2개)

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_code_b.py [-- norender nopreview]
텍스처 세트 3개: 색 아틀라스(512), 회색 아틀라스(512×256, 모든 ' tint' 재질이 공유), 고리버들(256). 글자 없음.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import market_core as m  # noqa: E402
import codeweb_c_common as cc  # noqa: E402
from codeweb_c_common import PI, RAD, MB  # noqa: E402

KIT, PRE = "stock_code_b", "stock code b "
K = "STOCK.code"
cc.setup()

# ---------------------------------------------------------------- colour atlas
A = cc.Atlas(PRE + "atlas", 512, 512, bg=(.5, .5, .5), rough=.6)
rng = np.random.default_rng(5)
INK = (.03, .03, .03)
SILVER = (.70, .70, .68)

CHIPS = A.region(128, 24).fill((.42, .42, .40), .4)               # chip row inside a tube: black DIPs, silver pins
for k in range(4):
    x0 = 3 + k * 32
    CHIPS.rect(x0, 6, x0 + 27, 18, INK, .35, frac=False)
    for j in range(7):
        CHIPS.rect(x0 + 1 + j * 3.8, 2, x0 + 2.8 + j * 3.8, 6, SILVER, .3, frac=False)
        CHIPS.rect(x0 + 1 + j * 3.8, 18, x0 + 2.8 + j * 3.8, 22, SILVER, .3, frac=False)
    CHIPS.disc(x0 + 3, 9, 1.2, (.2, .2, .2), frac=False)
RES = A.region(128, 48).fill((.60, .50, .34), .8)                 # outer layer of wound resistor tape (4 per tile)
for k in range(4):
    x = 16 + k * 32
    RES.rect(x - 1.2, 8, x + 1.2, 40, (.62, .62, .60), .3, frac=False)
    RES.disc(x, 24, 6, (.72, .44, .22), .6, frac=False, rx=6.5, ry=9.5)
    for j, col in enumerate(((.45, .18, .06), (.08, .06, .05), (.70, .10, .06), (.80, .62, .15))):
        RES.rect(x - 6, 16.5 + j * 4, x + 6, 18.3 + j * 4, col, frac=False)
RES.rect(0, 0, 1, .15, (.74, .68, .52)).rect(0, .85, 1, 1, (.74, .68, .52))
for k in range(8):
    RES.disc(8 + k * 16, 3.5, 1.6, (.25, .22, .18), frac=False)
    RES.disc(8 + k * 16, 44.5, 1.6, (.25, .22, .18), frac=False)
RES.noise(.12, 3, 21)
TAPESIDE = A.region(64, 32).fill((.74, .60, .42), .8)             # wound tape seen through the reel windows
for k in range(10):
    TAPESIDE.rect(0, k * 3.2, 64, k * 3.2 + 1.2, (.50, .30, .16), frac=False)
for k in range(16):
    TAPESIDE.rect(k * 4, 0, k * 4 + 1, 32, (.84, .78, .64), frac=False)
TAPESIDE.noise(.15, 3, 22)
TRANS = A.region(96, 64).fill((.58, .57, .54), .5)                # loose transistors seen through a bag
for k in range(110):
    x, y = 4 + rng.random() * 88, 14 + rng.random() * 48
    a = PI / 2 + (rng.random() - .5) * 1.6
    for t in (-1, 0, 1):
        TRANS.line(x + t * 1.8, y, x + t * 1.8 + math.cos(a) * 11, y + math.sin(a) * 11, 1.0, (.55, .55, .54), .3, frac=False)
    TRANS.disc(x, y, 4.2, (.03, .03, .03), .4, frac=False, rx=4.4, ry=3.6)
PCB = []
for k, base in enumerate(((.10, .27, .13), (.09, .24, .17), (.30, .24, .11))):
    p = A.region(128, 128).fill(base, .45)
    r_ = np.random.default_rng(30 + k)
    lt = tuple(c * 1.5 for c in base)
    for i in range(18):
        if r_.random() < .5:
            y = r_.random() * 128
            p.rect(r_.random() * 50, y, 60 + r_.random() * 68, y + 1.2, lt, frac=False)
        else:
            x = r_.random() * 128
            p.rect(x, r_.random() * 50, x + 1.2, 60 + r_.random() * 60, lt, frac=False)
    for i in range(8):
        x, y = 8 + r_.random() * 96, 10 + r_.random() * 96
        p.rect(x, y, x + 18, y + 9, INK, .35, frac=False)
        for j in range(6):
            p.rect(x + 1 + j * 3, y - 2, x + 2.2 + j * 3, y, SILVER, frac=False)
            p.rect(x + 1 + j * 3, y + 9, x + 2.2 + j * 3, y + 11, SILVER, frac=False)
    for col in ((.10, .20, .55), (.80, .45, .15), (.70, .62, .40), (.75, .25, .12), (.10, .20, .55), (.70, .62, .40)):
        p.disc(10 + r_.random() * 108, 10 + r_.random() * 100, 3 + r_.random() * 2.5, col, .4, frac=False)
    p.rect(20, 120, 108, 128, (.72, .56, .22), .3, frac=False)
    p.specks(40, [(.75, .74, .70)], .6, 1.0, seed=40 + k)
    p.noise(.2, 4, 24 + k, grime=.3)
    PCB.append(p)
RUST = A.region(128, 16).fill((.34, .31, .27), .7)                # speaker frame ring (u around, v radial)
RUST.noise(.3, 6, 25, grime=.3)
for k in range(40):
    RUST.disc(rng.random() * 128, rng.random() * 16, 1 + rng.random() * 2.5, (.40, .20, .09), .85, frac=False)
for k in range(6):
    RUST.disc(10 + k * 128 / 6, 8, 2.4, (.02, .02, .02), frac=False)
FILL = []
for k, (col, dk, bg) in enumerate((((.66, .66, .64), (.22, .22, .22), (.20, .20, .19)),
                                   ((.66, .50, .20), (.28, .20, .08), (.22, .16, .07)))):
    s_ = A.region(128, 64).fill(bg, .4)
    r_ = np.random.default_rng(60 + k)
    for i in range(60):
        x, y = r_.random() * 128, r_.random() * 64
        a = r_.random() * PI
        s_.line(x, y, x + math.cos(a) * 12, y + math.sin(a) * 12, 2.8, col, .3, frac=False)
        s_.line(x, y, x + math.cos(a) * 12, y + math.sin(a) * 12, .9, dk, frac=False)
        s_.disc(x, y, 3.2, col, .3, frac=False)
        s_.line(x - 2, y, x + 2, y, .8, dk, frac=False)
    FILL.append(s_)
SCREWS, BRASS = FILL
DARKR = A.region(16, 16).fill((.05, .05, .05), .7)
TWINE = A.region(32, 16).fill((.62, .50, .30), .9).noise(.3, 4, 26)
STOP = A.region(16, 16).fill((.09, .09, .09), .7)
ATL = A.material(normal=.35)
print("ATLAS", round(A.usage(), 3))

# ---------------------------------------------------------------- grey atlas (lightness only; every tint shares it)
G = cc.Atlas(PRE + "grey atlas", 512, 256, bg=(.85, .85, .85), rough=.5)
GRAIN = G.region(128, 128).fill((.88, .88, .88), .5).noise(.14, 5, 71, grime=.22)
METAL = G.region(128, 128).fill((.86, .86, .86), .4)
for i in range(128):
    METAL.rect(0, i, 128, i + 1, tuple([.72 + .22 * rng.random()] * 3), .32 + .2 * rng.random(), frac=False)
METAL.noise(.25, 5, 72, grime=.4)
METAL.specks(60, [(.55, .55, .55), (.98, .98, .98)], .8, 2.2, seed=79)
CONE = G.region(64, 128).fill((.80, .80, .80), .9)
for k in range(9):
    CONE.rect(0, 6 + k * 14, 64, 8 + k * 14, (.55, .55, .55), frac=False)
CONE.noise(.3, 6, 73, grime=.3)
REMOTE = []
for k in range(2):
    rr = G.region(48, 128).fill((.84, .84, .84), .5)
    rr.disc(36, 12, 4.5, (.35, .35, .35), frac=False)
    for j in range(7 if k == 0 else 6):
        for i in range(3):
            x, y = 12 + i * 12, 28 + j * 13.5
            rr.rect(x - 4.2, y - 3.8, x + 4.2, y + 3.8, (.42, .42, .42) if k == 0 else (.98, .98, .98), .4, frac=False)
            rr.rect(x - 4.2, y + 2.6, x + 4.2, y + 3.8, (.22, .22, .22), frac=False)
    rr.noise(.12, 4, 74 + k, grime=.25)
    REMOTE.append(rr)
CRINK = G.region(128, 128).fill((.92, .92, .92), .2)
c_ = cc.fbm(128, 6, np.random.default_rng(76), 5)
CRINK.img[...] *= (.8 + .4 * c_)[..., None]
CRINK.hgt[...] += c_ * .8


def gmat(label, factor, metallic=0.0, blend=None, tint=True):
    name = f"{PRE}{label}" + (" tint" if tint else "")
    return cc.tex_mat(name, G.img, G.rough, G.hgt, .4, metallic, factor=factor, blend=blend, tag=PRE + "grey atlas")


# factors are as-seen (sRGB) colours; tex_mat stores them linear
TUBE_T = gmat("tube", (.80, .84, .82), blend=.24)
REEL_T = gmat("reel", (.64, .59, .48))
RAIL_T = gmat("rail", (.34, .28, .23))
REMOTE_T = gmat("remote", (.17, .17, .17))
REMOTE_B = gmat("remote beige", (.56, .54, .47), tint=False)
ALU_T = gmat("alu", (.68, .68, .66), metallic=.45)
CONE_T = gmat("cone", (.17, .16, .15))
RACK_T = gmat("rack", (.40, .38, .34), metallic=.3)
LID_T = gmat("lid", (.62, .62, .60), metallic=.7)
BAG = gmat("bag clear", (.90, .92, .92), blend=.26, tint=False)


def wicker(n, seed):
    r_ = np.random.default_rng(seed)
    i = np.arange(n)
    row = (i // 16)[:, None]
    ph = (row % 2) * PI
    over = np.sin(i[None, :] * PI / 16 + ph) * .5 + .5
    across = np.abs(np.sin((i[:, None] % 16) * PI / 16))
    strand = (.25 + .75 * over) * (.4 + .6 * across)
    alb = cc._mix(cc._col((.20, .12, .05)), cc._col((.62, .43, .22)), np.clip(strand, 0, 1))
    alb = alb * (.85 + .25 * cc.fbm(n, 8, r_, 3)[..., None])
    return alb, .8 - .1 * strand, strand


WICK = cc.tex_mat(PRE + "wicker", *wicker(256, 77), 1.0)
GLASS = cc.flat(PRE + "glass", (.22, .30, .28), 0, .05, alpha=.16)
COPPER = cc.flat(PRE + "lid copper", (.42, .20, .11), .8, .4)
BRASSL = cc.flat(PRE + "lid brass", (.52, .40, .18), .8, .35)
SURR = cc.flat(PRE + "surround", (.035, .035, .035), 0, .7)


def root(v):
    return m.empty(f"{K}.{v}")


# ---------------------------------------------------------------- 5 IC tube bundle

def ic_tube_bundle():
    r = root("ic_tube_bundle")
    b = MB()
    L, tw, th = .25, .034, .022
    with b.at((0, .0, 0), (0, 0, RAD(38))):
        for row in range(3):
            for col in range(2):
                y = (col - .5) * (tw + .002)
                x = (-.012 if (row + col) % 2 else .012) + (.008 if row == 2 else 0)
                z = th / 2 + row * (th + .001)
                b.box(ATL, (x, y, z - .002), (L - .02, tw * .78, th * .55),
                      uv={"pz": CHIPS, "ny": CHIPS, "py": CHIPS, "*": DARKR}, skip=("nz",))
                b.box(TUBE_T, (x, y, z), (L, tw, th), uv=GRAIN)
                for sx in (-1, 1):
                    b.box(ATL, (x + sx * (L / 2 - .004), y, z), (.007, tw * .82, th * .8), uv=STOP)
        hw, ht = tw + .004, 3 * (th + .001) + .002
        for xt in (-.02, -.012):
            pts = [(xt, -hw, .001), (xt, -hw - .001, ht * .5), (xt + .002, -hw + .004, ht), (xt + .003, 0, ht + .002),
                   (xt + .004, hw - .004, ht), (xt + .004, hw + .001, ht * .5), (xt + .003, hw, .001)]
            b.sweep(ATL, pts, .0019, 4, uv=TWINE, caps=False)
        b.sweep(ATL, [(-.012, -.004, ht + .003), (.004, -.014, ht + .006), (.012, -.03, ht + .001)], .0017, 4, uv=TWINE)
    b.build("ic tubes", r)
    return r


# ---------------------------------------------------------------- 6 resistor reels

def reel(b, R=.078, wd=.05):
    """Reel lying on local XY (axis Z), bottom at z=0: two windowed flanges, hub, wound resistor tape."""
    for z in (.0012, wd - .0012):
        b.lathe(REEL_T, [(R - .020, z), (R, z)], (0, 0, 0), "Z", 20, uv=GRAIN, smooth=False)
        b.lathe(REEL_T, [(.008, z), (.031, z)], (0, 0, 0), "Z", 12, uv=GRAIN, smooth=False)
        for k in range(3):
            a = k * 2 * PI / 3 + .3
            ca, sa = math.cos(a), math.sin(a)
            p0, p1, hw = .029, R - .018, .013
            nx, ny = -sa * hw, ca * hw
            b.quad(REEL_T, [(ca * p0 - nx, sa * p0 - ny, z), (ca * p1 - nx, sa * p1 - ny, z),
                            (ca * p1 + nx, sa * p1 + ny, z), (ca * p0 + nx, sa * p0 + ny, z)], GRAIN)
    b.cyl(REEL_T, (0, 0, wd / 2), .028, wd - .002, "Z", 12, uv=GRAIN, caps=(False, False))
    b.cyl(ATL, (0, 0, wd / 2), R - .007, wd - .003, "Z", 20, uv=RES, caps=(False, False), rep=10)
    for z in (.0035, wd - .0035):
        b.lathe(ATL, [(.029, z), (R - .008, z)], (0, 0, 0), "Z", 20, uv=TAPESIDE, smooth=False)


def resistor_reels():
    r = root("resistor_reels")
    b = MB()
    with b.at((-.04, .028, 0), (0, 0, .4)):
        reel(b)
    with b.at((.03, -.012, .053), (RAD(-16), RAD(7), .2)):
        reel(b)
    # tape tail lying out from the lower reel (shared edge points → clean strip)
    path = [(-.02, -.052), (.01, -.072), (.045, -.086), (.08, -.088), (.108, -.078), (.125, -.06)]
    L, Rr = [], []
    for i, (x, y) in enumerate(path):
        a, c = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        dx, dy = c[0] - a[0], c[1] - a[1]
        ln = math.hypot(dx, dy)
        nx, ny = -dy / ln * .022, dx / ln * .022
        z = .0015 + (.02 if i == 0 else 0)
        L.append((x + nx, y + ny, z))
        Rr.append((x - nx, y - ny, z))
    for i in range(len(path) - 1):
        b.quad(ATL, [Rr[i], Rr[i + 1], L[i + 1], L[i]], RES)
    b.build("reels", r)
    return r


# ---------------------------------------------------------------- 7 transistor bags on a short hook rail

def transistor_bags():
    r = root("transistor_bags")
    b = MB()
    Wr, Hr = .28, .19
    b.box(RAIL_T, (0, .012, .004), (Wr - .02, .06, .008), uv=METAL)
    for sx in (-1, 1):
        b.box(RAIL_T, (sx * (Wr / 2 - .012), .022, Hr / 2), (.007, .007, Hr), uv=METAL, skip=("nz",))
    b.box(RAIL_T, (0, .022, Hr - .009), (Wr, .005, .018), uv=METAL)
    for sx in (-1, 1):
        b.cyl(RAIL_T, (sx * (Wr / 2 - .012), .0185, Hr - .009), .0035, .002, "Y", 8, uv=GRAIN)
    for k in range(4):
        x = -.093 + k * .062
        z0 = Hr - .009
        hook = [(x, .022, z0 + .010), (x, .014, z0 + .013), (x, .010, z0 + .004), (x, .010, z0 - .014),
                (x, .016, z0 - .024), (x, .010, z0 - .031)]
        b.sweep(RAIL_T, hook, .0018, 4, uv=METAL)
        bt = z0 - .026
        bh, bw = .098, .064
        yb = .008 - .005 * (k % 2)
        with b.at((x + (.003 if k % 2 else -.002), yb, bt - bh / 2), (0, 0, RAD(4 - 3 * k))):
            b.box(ATL, (0, 0, -bh / 2 + .030), (bw - .008, .007, .054),
                  uv={"ny": TRANS, "py": TRANS, "*": TRANS.sub(0, .5, .1, .6)}, skip=("nz",), taper=(.8, .5))
            b.box(BAG, (0, 0, 0), (bw, .011, bh), uv=CRINK)
            b.box(BAG, (0, 0, bh / 2 - .009), (bw, .012, .005), uv=CRINK)
    b.build("bags", r)
    return r


# ---------------------------------------------------------------- 8 basket of remote controls

def remote_basket():
    r = root("remote_basket")
    b = MB()
    with b.at((0, 0, 0), (0, 0, 0), (1.0, .66, 1.0)):
        b.lathe(WICK, [(0, .004), (.112, .004), (.124, 0), (.146, .058), (.153, .068), (.146, .074), (.139, .064),
                       (.120, .012), (0, .012)], (0, 0, 0), "Z", 20, uv=.13, smooth=True)
    rem = [(-.090, .004, RAD(17), RAD(-16), .040, .120, REMOTE_T, 1),
           (-.046, .010, RAD(22), RAD(-6), .046, .158, REMOTE_T, 0),
           (.002, .004, RAD(26), RAD(4), .050, .172, REMOTE_B, 1),
           (.050, .010, RAD(22), RAD(13), .046, .158, REMOTE_T, 0),
           (.094, .002, RAD(16), RAD(22), .042, .124, REMOTE_T, 0)]
    for x, y, tilt, yaw, rw, rl, mat, k in rem:
        z = .024 + rl / 2 * math.sin(tilt) + .009 * math.cos(tilt)
        with b.at((x, y, z), (tilt, 0, yaw)):
            b.box(mat, (0, 0, 0), (rw, rl, .018), uv={"pz": REMOTE[k], "*": GRAIN}, taper=(.93, .98))
    b.build("basket", r)
    return r


# ---------------------------------------------------------------- 9 heat sinks

def sink(b, base, fins, fh, ft=.004):
    bw, bd, bt = base
    b.box(ALU_T, (0, 0, bt / 2), (bw, bd, bt), uv=METAL)
    step = (bw - ft) / (fins - 1)
    for i in range(fins):
        x = -bw / 2 + ft / 2 + i * step
        b.box(ALU_T, (x, 0, bt + fh / 2), (ft, bd, fh), uv=METAL, skip=("nz",))


def heat_sinks():
    r = root("heat_sinks")
    b = MB()
    with b.at((-.062, .045, 0), (0, 0, RAD(6))):
        sink(b, (.085, .050, .007), 8, .095)
    with b.at((.062, .012, 0), (0, 0, RAD(-24))):
        sink(b, (.10, .075, .008), 8, .062)
    with b.at((-.045, -.055, 0), (0, 0, RAD(10))):
        sink(b, (.078, .050, .007), 7, .040)
        b.box(ALU_T, (0, -.032, .0025), (.10, .018, .005), uv=METAL)
    b.build("sinks", r)
    return r


# ---------------------------------------------------------------- 10 speaker cones

def speaker(b, R, n, magnet=True):
    """Speaker facing local +Z (frame plane at z=0, cone going back to -z)."""
    b.lathe(ATL, [(R * .85, 0), (R, 0)], (0, 0, 0), "Z", n, uv=RUST, smooth=False)
    b.lathe(ATL, [(R, 0), (R, -.008)], (0, 0, 0), "Z", n, uv=RUST, smooth=True)
    b.lathe(SURR, [(R * .85, .0005), (R * .80, .007), (R * .75, .0005)], (0, 0, 0), "Z", n, uv=.05)
    b.lathe(CONE_T, [(R * .75, .0005), (R * .46, -R * .22), (R * .27, -R * .33)], (0, 0, 0), "Z", n, uv=CONE)
    b.lathe(CONE_T, [(R * .275, -R * .33), (R * .20, -R * .22), (R * .10, -R * .17), (0, -R * .155)], (0, 0, 0), "Z",
            max(8, n - 4), uv=CONE.sub(0, 0, 1, .25))
    if magnet:
        b.cyl(ATL, (0, 0, -R * .5), R * .32, R * .3, "Z", max(8, n - 6), uv=RUST, cap=DARKR, caps=(True, False))


def speaker_cones():
    r = root("speaker_cones")
    b = MB()
    R1, R2, R3 = .10, .074, .052
    with b.at((-.022, .040, R1 * .985 + .002), (RAD(78), 0, RAD(-4))):
        speaker(b, R1, 18)
    with b.at((.062, -.012, R2 * .99 + .001), (RAD(84), 0, RAD(10))):
        speaker(b, R2, 14, magnet=False)
    with b.at((-.052, -.046, R3 * .99 + .001), (RAD(86), 0, RAD(-8))):
        speaker(b, R3, 12, magnet=False)
    b.build("speakers", r)
    return r


# ---------------------------------------------------------------- 11 PCB rack

def pcb_rack():
    r = root("pcb_rack")
    b = MB()
    Wr, Dr, Hr = .17, .15, .06
    rw = .003
    with b.at((0, 0, 0), (0, 0, RAD(-24))):
        for z in (.008, Hr):
            pts = [(-Wr / 2, -Dr / 2, z), (Wr / 2, -Dr / 2, z), (Wr / 2, Dr / 2, z), (-Wr / 2, Dr / 2, z),
                   (-Wr / 2, -Dr / 2, z)]
            b.sweep(RACK_T, pts, rw, 4, uv=METAL, smooth=False, caps=False)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.sweep(RACK_T, [(sx * Wr / 2, sy * Dr / 2, .0), (sx * Wr / 2, sy * Dr / 2, Hr)], rw, 4, uv=METAL)
        for k in range(5):
            y = -Dr / 2 + .018 + k * .028
            b.sweep(RACK_T, [(-Wr / 2, y, .008), (Wr / 2, y, .008)], rw * .8, 4, uv=METAL, caps=False)
        for k in range(5):
            y = -Dr / 2 + .022 + k * .028
            h = .12 + k * .011
            x = (-.006, .008, -.002, .01, .0)[k]
            with b.at((x, y + .004, .010 + h / 2), (RAD(-7 + k * 1.5), 0, 0)):
                b.box(ATL, (0, 0, 0), (.145, .002, h), uv={"ny": PCB[k % 3], "py": PCB[(k + 1) % 3], "*": DARKR})
                if k == 0:
                    for cx, cz, s in ((-.035, .012, (.024, .007, .012)), (.02, -.012, (.028, .007, .012)),
                                      (.045, .03, (.014, .009, .014)), (-.05, -.03, (.013, .011, .013))):
                        b.box(ATL, (cx, -.0035, cz), s, uv=DARKR, skip=("py",))
                    b.cyl(ATL, (-.012, -.007, .034), .0055, .012, "Y", 8, uv=PCB[1].sub(.0, .0, .08, .08))
    b.build("rack", r)
    return r


# ---------------------------------------------------------------- 12 screw jars

def screw_jars():
    r = root("screw_jars")
    b = MB()
    jars = [(-.099, .030, .078, LID_T, SCREWS), (-.034, .030, .082, COPPER, BRASS), (.032, .031, .090, LID_T, SCREWS),
            (.099, .033, .100, BRASSL, SCREWS)]
    for x, R, H, lid, fill in jars:
        b.cyl(ATL, (x, 0, .004 + (H - .026) / 2), R - .003, H - .026, "Z", 12, uv=fill, cap=fill.sub(0, 0, .5, 1),
              caps=(False, True), a0=x * 40, rep=3)
        b.lathe(GLASS, [(0, 0), (R - .003, 0), (R, .004), (R, H - .020), (R - .007, H - .012), (R - .007, H - .002)],
                (x, 0, 0), "Z", 12, uv=.1)
        b.cyl(lid, (x, 0, H - .005), R - .004, .017, "Z", 12, uv=METAL if lid is LID_T else .05, caps=(False, True))
    b.build("jars", r)
    return r


SPECS = [
    ("ic_tube_bundle", ic_tube_bundle, "prop", "IC 튜브 다발", ["shelf", "counter"], [], 5),
    ("resistor_reels", resistor_reels, "prop", "저항 테이프 릴", ["shelf", "counter"], [], 6),
    ("transistor_bags", transistor_bags, "prop", "트랜지스터 봉지 걸이", ["back", "shelf"], [], 7),
    ("remote_basket", remote_basket, "prop", "리모컨 바구니", ["shelf", "counter"], [], 8),
    ("heat_sinks", heat_sinks, "prop", "방열판 무리", ["shelf", "counter"], [], 9),
    ("speaker_cones", speaker_cones, "prop", "스피커 콘 더미", ["back", "shelf"], [], 10),
    ("pcb_rack", pcb_rack, "prop", "기판 받침", ["shelf", "counter"], [], 11),
    ("screw_jars", screw_jars, "prop", "나사 유리병 줄", ["shelf", "back"], [], 12),
]
HI = (.28, -1.0, .62)
DIRS = {f"{K}.ic_tube_bundle": (.1, -1.0, .5), f"{K}.resistor_reels": HI, f"{K}.remote_basket": HI,
        f"{K}.heat_sinks": (.3, -1.0, .5), f"{K}.pcb_rack": (.2, -1.0, .45), f"{K}.transistor_bags": (.05, -1.0, .12),
        f"{K}.screw_jars": (.05, -1.0, .2), f"{K}.speaker_cones": (.12, -1.0, .3)}

cc.run(KIT, K, PRE, SPECS, "code", stock=True, dirs=DIRS,
       meta={"shop": "CODE", "supplement_of": "stock_code", "source": "IMAGE_ASSETS.md"})
print("STOCK_CODE_B_DONE", flush=True)
