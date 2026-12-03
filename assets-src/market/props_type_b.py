"""TYPE 가게 보조 키트 — 활판 공방·문구 추가 변형 14종 (props_type_b).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_type_b.py -- [sheet] [close] [open] [preview] [items]

- 인수 없이 돌리면 GLB·JSON·blend 만 만든다. sheet = 변형별 썸네일 시트, close = hero 클로즈업,
  open = 클립 도중 자세, preview = market_core.preview 전체 렌더, items = item 클로즈업 전부.
- 기존 props_type.py 와 같은 세계: 같은 프리셋·색(기계 에나멜, 연마 강철, 납, 황동, 나무, 노끈)을
  'type b ' 이름으로 다시 만든다. 활자 면(나무 활자 7, 납 활자, 판틀 조판, 번호 바퀴)은 기존 나무 활자처럼
  좌우 반전이다. 인쇄물(카드·깡통 뚜껑·종이)은 바로 읽힌다. 글자는 숫자·단일 글리프·장식 기호뿐, 단어 없음.
- 활자 면·인쇄물은 높이맵 아틀라스(props_type_b_common.HAtlas) → 노멀맵으로 솟음·눌림을 낸다.
- hero 3종(탁상 활판 인쇄기·엠보싱 도장기·넘버링기)은 이름 붙은 부품 + NLA 클립(30 fps, 쉬는 자세로 복귀).
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402
import props_type_b_common as tc  # noqa: E402
from props_type_b_common import Face, RAD, INK, RED  # noqa: E402

KIT = "props_type_b"
K = "TYPE"
P, F = pc.P, pc.F
M = {}
XV, YV, ZV = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
VIOLET = (.30, .14, .42)


def root(v):
    return m.empty(f"{K}.{v}")


# ================================================================ print / face atlas

def design_press(F_, ox=0, oy=0):
    """Small card forme for the platen press: rules, corner fleurons, big numeral, figure line."""
    w, h = 432, 360
    X = lambda v: ox + v  # noqa: E731
    Y = lambda v: oy + v  # noqa: E731
    F_.rule(X(8), Y(8), X(w - 8), Y(15), 3.2)
    F_.rule(X(8), Y(h - 15), X(w - 8), Y(h - 8), 3.2)
    F_.rule(X(8), Y(15), X(15), Y(h - 15), 3.2)
    F_.rule(X(w - 15), Y(15), X(w - 8), Y(h - 15), 3.2)
    F_.rule(X(22), Y(21), X(w - 22), Y(25), 1.2)
    F_.rule(X(22), Y(h - 25), X(w - 22), Y(h - 21), 1.2)
    F_.rule(X(21), Y(25), X(25), Y(h - 25), 1.2)
    F_.rule(X(w - 25), Y(25), X(w - 21), Y(h - 25), 1.2)
    for cx, cy, rot in ((46, 48, 0), (w - 46, 48, 3), (w - 46, h - 48, 2), (46, h - 48, 1)):
        F_.orn("\u2766", X(cx), Y(cy), 30, rot)
    for k in range(5):
        F_.orn("\u2724", X(w / 2 + (k - 2) * 30), Y(54), 17)
    F_.text("26", X(w / 2), Y(236), 150, "bodoni")
    F_.rule(X(w / 2 - 92), Y(255), X(w / 2 - 14), Y(261), 1.6)
    F_.rule(X(w / 2 + 14), Y(255), X(w / 2 + 92), Y(261), 1.6)
    F_.mask(tc.diamond_mask(F_.h, F_.w, X(w / 2), Y(258), 7, 7))
    F_.text("1 2 3 4 5 6 7 8 9 0", X(w / 2), Y(306), 21, "garamond")


def design_chase(F_):
    """Larger card forme locked in the iron chase: ornament border, asterism, big numeral, figure line."""
    w, h = F_.w, F_.h
    step = 24
    k = 0
    for x in np.arange(18, w - 10, step):
        for y in (16, h - 16):
            F_.orn("\u2724" if k % 2 else "\u273D", x, y, 15)
            k += 1
    for y in np.arange(16 + step, h - 16 - step / 2, step):
        for x in (18, w - 18):
            F_.orn("\u2724" if k % 2 else "\u273D", x, y, 15)
            k += 1
    for inset, t in ((36, 2.6), (43, 1.0)):
        F_.rule(inset, inset - 3, w - inset, inset + 3, t)
        F_.rule(inset, h - inset - 3, w - inset, h - inset + 3, t)
        F_.rule(inset - 3, inset + 3, inset + 3, h - inset - 3, t)
        F_.rule(w - inset - 3, inset + 3, w - inset + 3, h - inset - 3, t)
    F_.orn("\u2042", w / 2, 86, 46)
    F_.text("48", w / 2, 256, 176, "bodoni")
    F_.orn("\u2767", w / 2 - 150, 196, 50)
    F_.orn("\u2619", w / 2 + 150, 196, 50)
    F_.rule(70, 278, w - 70, 283, 1.4)
    F_.text("0 9 8 7 6 5 4 3 2 1", w / 2, 324, 22, "garamond")


NAVY = (.10, .16, .36)


def frame_rules(F_, w, h, inset, t, second=False):
    F_.rule(inset, inset, w - inset, inset + t + 2, t, second)
    F_.rule(inset, h - inset - t - 2, w - inset, h - inset, t, second)
    F_.rule(inset, inset, inset + t + 2, h - inset, t, second)
    F_.rule(w - inset - t - 2, inset, w - inset, h - inset, t, second)


def d_card(kind, rng, w=240, h=340):
    """Letterpress cards with ornaments only (two colours, deep impression)."""
    F_ = Face(w, h)
    if kind == 1:
        frame_rules(F_, w, h, 12, 3.4)
        frame_rules(F_, w, h, 22, 1.4, True)
        for cx, cy, rot in ((44, 46, 0), (w - 44, 46, 3), (w - 44, h - 46, 2), (44, h - 46, 1)):
            F_.orn("\u2766", cx, cy, 0, rot, True, fit=30)
        F_.orn("\u2767", w / 2, h / 2, 0, fit=120)
        for y in (h / 2 - 98, h / 2 + 98):
            for k in range(5):
                F_.orn("\u2724", w / 2 + (k - 2) * 24, y, 0, 0, True, fit=16)
        paper, c1, c2 = (.93, .88, .76), INK, RED
    elif kind == 2:
        for x in np.arange(22, w - 14, 22):
            for y in (20, h - 20):
                F_.orn("\u2724", x, y, 0, 0, True, fit=14)
        for y in np.arange(42, h - 32, 22):
            for x in (22, w - 22):
                F_.orn("\u2724", x, y, 0, 0, True, fit=14)
        frame_rules(F_, w, h, 38, 1.6)
        F_.orn("\u273D", w / 2, h / 2, 0, fit=118)
        for dy in (-96, 96):
            F_.mask(tc.diamond_mask(h, w, w / 2, h / 2 + dy, 9, 13), True)
            F_.rule(w / 2 - 70, h / 2 + dy - 2, w / 2 - 16, h / 2 + dy + 2, 1.6)
            F_.rule(w / 2 + 16, h / 2 + dy - 2, w / 2 + 70, h / 2 + dy + 2, 1.6)
        paper, c1, c2 = (.70, .78, .84), NAVY, RED
    else:
        for k in range(32):
            a = 2 * math.pi * k / 32
            F_.mask(pc.disc_mask(h, w, w / 2 + 86 * math.cos(a), h / 2 + 86 * math.sin(a), 5.0 if k % 2 else 3.0), True)
        F_.orn("\u2740", w / 2, h / 2, 0, fit=104)
        for cx, cy in ((28, 28), (w - 28, 28), (w - 28, h - 28), (28, h - 28)):
            F_.mask(tc.diamond_mask(h, w, cx, cy, 10, 10))
        frame_rules(F_, w, h, 14, 1.6, True)
        paper, c1, c2 = (.92, .78, .74), INK, (.60, .07, .10)
    return tc.finish_print(F_, rng, paper, c1, c2, deboss=.09, fox=.03)


def d_lid(num, bg, fg, rng, n=200, fk="bodoni_b", px=120):
    img = np.ones((n, n, 3)) * np.array(bg)
    nz = tc.noise(n, n, 8, rng, 4)
    img *= (.9 + .15 * nz)[..., None]
    c = n / 2
    pc.blend(img, pc.ring_mask(n, n, c, c, 86, 93), fg)
    pc.blend(img, pc.ring_mask(n, n, c, c, 79, 80.6), fg)
    for k in range(24):
        a = 2 * math.pi * k / 24
        pc.blend(img, pc.disc_mask(n, n, c + 71 * math.cos(a), c + 71 * math.sin(a), 2.2), fg)
    msk = np.zeros((n, n))
    tc.stamp(msk, num, c, c + 4, px, fk, "center", "center")
    pc.blend(img, msk, fg)
    star = np.zeros((n, n))
    tc.stamp(star, "\u2726", c, 34, 16, "orn", "center", "center")
    pc.blend(img, star, fg)
    chip = m._smooth(tc.noise(n, n, 16, rng, 5), .74, .78) * pc.ring_mask(n, n, c, c, 80, 100)
    pc.blend(img, chip, (.55, .55, .55))
    hgt = tc.blur(pc.ring_mask(n, n, c, c, 84, 95), 2) * .05
    return pc.ink_texture(img, rng, .08), .38 + .3 * chip, hgt


def d_sort_side(rng, w=256, h=64):
    nz = tc.noise(h, w, 12, rng, 4)
    alb = np.ones((h, w, 3)) * np.array((.44, .44, .46)) * (.8 + .3 * nz)[..., None]
    hgt = np.zeros((h, w))
    x = 0
    while x < w:
        xi = int(x)
        alb[:, xi:xi + 1] *= .45
        hgt[:, xi:xi + 1] = -.03
        x += rng.uniform(5, 13)
    for yy in (int(h * .62), int(h * .70)):
        alb[yy:yy + 2] *= .55
        hgt[yy:yy + 2] = -.03
    alb[h - 3:] *= .6
    alb[:2] = alb[:2] * .4 + np.array((.03, .03, .04)) * .6
    return alb, .45 + .1 * nz, tc.blur(hgt, 1)


def d_disc_ink(rng, n=256):
    xs, ys = pc.grid_xy(n, n)
    rr = np.hypot(xs - n / 2, ys - n / 2) / (n / 2)
    ring = np.zeros((n, n))
    for _ in range(36):
        r0 = rng.uniform(.1, .98)
        ring += np.clip(1 - np.abs(rr - r0) / rng.uniform(.004, .02), 0, 1) * rng.uniform(.2, 1)
    nz = tc.noise(n, n, 20, rng, 3)
    alb = np.ones((n, n, 3)) * np.array((.022, .022, .028)) * (.8 + .4 * nz)[..., None]
    alb += np.array((.05, .05, .055)) * np.clip(ring, 0, 1)[..., None] * .5
    edge = m._smooth(rr, .9, .99)
    alb = tc.mix(alb, np.array((.012, .012, .015)), edge)
    hgt = tc.noise(n, n, 60, rng, 2) * .02 + ring * .004 + edge * .02
    return alb, .1 + .12 * nz + .1 * np.clip(ring, 0, 1), hgt


def d_rosette(rng, n=192):
    img = np.ones((n, n, 3)) * np.array((.62, .45, .22))
    img *= (.85 + .25 * tc.noise(n, n, 6, rng, 4))[..., None]
    c = n / 2
    raised = np.zeros((n, n))
    raised = np.maximum(raised, pc.ring_mask(n, n, c, c, 82, 88))
    for k in range(36):
        a = 2 * math.pi * k / 36
        raised = np.maximum(raised, pc.disc_mask(n, n, c + 75 * math.cos(a), c + 75 * math.sin(a), 2.6))
    for k in range(12):
        a = 2 * math.pi * k / 12
        raised = np.maximum(raised, tc.ellipse_mask(n, n, c + 40 * math.cos(a), c + 40 * math.sin(a), 22, 8, a))
    for k in range(12):
        a = 2 * math.pi * (k + .5) / 12
        raised = np.maximum(raised, tc.ellipse_mask(n, n, c + 54 * math.cos(a), c + 54 * math.sin(a), 9, 4, a))
    raised = np.maximum(raised, pc.disc_mask(n, n, c, c, 13))
    raised = np.maximum(raised, pc.ring_mask(n, n, c, c, 16, 19))
    low = 1 - raised
    img = img * (1 - .45 * low)[..., None]
    hgt = tc.blur(raised, 1) * .08
    return img, .3 + .25 * low, hgt


def d_num_strip(rng, cw=56, ch=40):
    F_ = Face(cw, ch * 10)
    for d in range(10):
        F_.sort(1, d * ch + 1, cw - 1, (d + 1) * ch - 1)
        tc.stamp(F_.ink, str(d), cw / 2, d * ch + ch / 2, 36, "bold", "center", "center")
    return tc.finish_type(F_, rng, mirror=True, lead=(.60, .60, .62), ink_wear=.15)


def d_loose_sorts(rng, chars, cell=40):
    F_ = Face(cell * len(chars), cell)
    for i, chh in enumerate(chars):
        F_.sort(i * cell + 1, 1, (i + 1) * cell - 1, cell - 1)
        fk = "orn" if ord(chh) > 255 else "garamond"
        tc.stamp(F_.ink, chh, i * cell + cell / 2, cell / 2, 30 if fk == "garamond" else 26, fk, "center", "center")
    return tc.finish_type(F_, rng, mirror=True)


def d_velvet(rng, w, h, caps, ext):
    """Navy velvet bed with pressed instrument wells. caps = [(x0,y0,x1,y1,r) metres], ext = (xmin,xmax,ymin,ymax)."""
    xm0, xm1, ym0, ym1 = ext
    sx, sy = w / (xm1 - xm0), h / (ym1 - ym0)
    well = np.zeros((h, w))
    for x0, y0, x1, y1, r in caps:
        well = np.maximum(well, tc.seg_mask(h, w, (x0 - xm0) * sx, (ym1 - y0) * sy, (x1 - xm0) * sx, (ym1 - y1) * sy,
                                            r * sx))
    well = tc.blur(well, 3)
    pile = tc.noise(h, w, 120, rng, 2)
    sheen = tc.noise(h, w, 4, rng, 4)
    alb = np.ones((h, w, 3)) * np.array((.07, .10, .27)) * (.75 + .3 * sheen + .15 * pile)[..., None]
    alb = alb * (1 - .45 * well)[..., None]
    rim = np.clip(tc.blur(well, 2) - well, 0, 1)
    alb = alb * (1 + 1.2 * rim)[..., None]
    return alb, .92 - .05 * sheen, -well * .09 + pile * .01


def d_satin(rng, w, h):
    xs, ys = pc.grid_xy(h, w)
    weave = np.sin((xs + ys) * 1.4) * .5 + .5
    sheen = tc.noise(h, w, 3, rng, 4)
    alb = np.ones((h, w, 3)) * np.array((.90, .86, .76)) * (.86 + .14 * sheen + .04 * weave)[..., None]
    gold = np.zeros((h, w))
    for ins, t in ((14, 2.2), (20, 1.0)):
        gold = np.maximum(gold, tc.rect_mask(h, w, ins, ins, w - ins, ins + t))
        gold = np.maximum(gold, tc.rect_mask(h, w, ins, h - ins - t, w - ins, h - ins))
        gold = np.maximum(gold, tc.rect_mask(h, w, ins, ins, ins + t, h - ins))
        gold = np.maximum(gold, tc.rect_mask(h, w, w - ins - t, ins, w - ins, h - ins))
    for cx, cy, rot in ((38, 38, 0), (w - 38, 38, 3), (w - 38, h - 38, 2), (38, h - 38, 1)):
        tc.stamp(gold, "\u2766", cx, cy, 24, "orn", "center", "center", rot)
    tc.stamp(gold, "\u2042", w / 2, h / 2, 34, "orn", "center", "center")
    alb = tc.mix(alb, np.array((.74, .56, .26)), gold * .95)
    return alb, .4 - .2 * gold + .1 * weave, -tc.blur(gold, 1) * .04 + weave * .006


def d_inkstick(rng, w=320, h=80):
    nz = tc.noise(h, w, 20, rng, 3)
    alb = np.ones((h, w, 3)) * np.array((.03, .03, .033)) * (.8 + .4 * nz)[..., None]
    gold = np.zeros((h, w))
    gold = np.maximum(gold, tc.rect_mask(h, w, 6, 6, w - 6, 8))
    gold = np.maximum(gold, tc.rect_mask(h, w, 6, h - 8, w - 6, h - 6))
    gold = np.maximum(gold, tc.rect_mask(h, w, 6, 6, 8, h - 6))
    gold = np.maximum(gold, tc.rect_mask(h, w, w - 8, 6, w - 6, h - 6))
    for k in range(5):
        cx = 50 + k * 55
        for rr in (14, 9, 4):
            ring = pc.ring_mask(h, w, cx, h / 2 + (6 if k % 2 else -6), rr - .9, rr + .9)
            ring *= (pc.grid_xy(h, w)[1] < h / 2 + (6 if k % 2 else -6) + 2) if k % 2 == 0 else \
                (pc.grid_xy(h, w)[1] > h / 2 + (6 if k % 2 else -6) - 2)
            gold = np.maximum(gold, ring)
    for k in range(6):
        gold = np.maximum(gold, pc.disc_mask(h, w, 24 + k * 55, h / 2, 2.2))
    worn = m._smooth(tc.noise(h, w, 14, rng, 4), .6, .7)
    alb = tc.mix(alb, np.array((.78, .60, .28)), gold * (1 - worn * .7))
    return alb, .62 - .3 * gold, gold * .05 + nz * .01


def d_tester_scale(rng, w=240, h=40):
    img = np.ones((h, w, 3)) * np.array((.04, .04, .045))
    msk = np.zeros((h, w))
    for i in range(26):
        x = 8 + i * (w - 16) / 25
        L = .55 if i % 5 == 0 else .3
        msk = np.maximum(msk, tc.rect_mask(h, w, x - .8, 0, x + .8, h * L))
        if i % 5 == 0:
            tc.stamp(msk, str(i), x, h * .93, 13, "bold", "center", "base")
    pc.blend(img, msk, (.9, .9, .86))
    return img, .5, -msk * .02


def d_numslip(rng, w=160, h=250):
    F_ = Face(w, h)
    for k, s in enumerate(("004125", "004126", "004127")):
        F_.text(s, w / 2, 70 + k * 64, 34, "bold", True, sorts=False)
    F_.rule(14, 18, w - 14, 21, 1.2)
    F_.rule(14, h - 21, w - 14, h - 18, 1.2)
    return tc.finish_print(F_, rng, (.95, .94, .89), INK, VIOLET, deboss=.03)


def d_ribbon_side(rng, w=256, h=48):
    img = np.ones((h, w, 3)) * np.array((.032, .03, .034))
    img[: h // 2] = np.array((.56, .05, .045))
    nz = tc.noise(h, w, 16, rng, 3, sx=4, sy=.3)
    img *= (.85 + .3 * nz)[..., None]
    img[h // 2 - 1:h // 2 + 1] *= .6
    return img, .42 + .1 * nz, nz * .01


def d_ribbon_top(rng, n=128):
    xs, ys = pc.grid_xy(n, n)
    rr = np.hypot(xs - n / 2, ys - n / 2) / (n / 2)
    rings = np.sin(rr * 120 + tc.noise(n, n, 4, rng, 3) * 3) * .5 + .5
    img = np.ones((n, n, 3)) * np.array((.52, .05, .045)) * (.8 + .25 * rings)[..., None]
    hub = 1 - m._smooth(rr, .24, .27)
    img = tc.mix(img, np.array((.04, .04, .045)), hub)
    return img, .45, rings * .01


def build_atlas():
    rng = np.random.default_rng(301)
    A = tc.HAtlas("type b face atlas", 2048, 1536)
    F1 = Face(432, 360)
    design_press(F1)
    A.add("press_forme", *tc.finish_type(F1, rng))
    F2 = Face(500, 420)
    design_press(F2, 34, 30)
    A.add("press_print", *tc.finish_print(F2, rng, (.96, .94, .89), INK, RED, deboss=.06))
    F3 = Face(520, 380)
    design_chase(F3)
    A.add("chase_forme", *tc.finish_type(F3, rng))
    for key, (w, h), px in (("galley1", (540, 516), 19), ("galley2", (540, 368), 19), ("bundle", (360, 236), 21)):
        F_ = Face(w, h)
        F_.orn("\u2767", w / 2 - 44, 24, 0, fit=20)
        F_.orn("\u273d", w / 2, 24, 0, fit=18)
        F_.orn("\u2619", w / 2 + 44, 24, 0, fit=20)
        F_.lines(12, 44, w - 12, h - 6, px, rng, lead=1.28, fk="serif_b")
        A.add(key, *tc.finish_type(F_, rng))
    F_ = Face(560, 84)
    F_.lines(10, 2, 550, 82, 15, rng, lead=1.33, fk="serif_b", ragged=0)
    A.add("lines_loose", *tc.finish_type(F_, rng))
    A.add("sort_side", *d_sort_side(rng))
    A.add("loose_sorts", *d_loose_sorts(rng, LOOSE_CH))
    for k in (1, 2, 3):
        A.add(f"card{k}", *d_card(k, rng))
    A.add("lid5", *d_lid("5", (.55, .08, .06), (.93, .88, .74), rng))
    A.add("lid12", *d_lid("12", (.12, .22, .45), (.86, .86, .84), rng, px=96))
    A.add("lid40", *d_lid("40", (.10, .30, .19), (.93, .88, .74), rng, px=96))
    A.add("ribbon_side", *d_ribbon_side(rng))
    A.add("ribbon_top", *d_ribbon_top(rng))
    A.add("disc_ink", *d_disc_ink(rng))
    A.add("rosette", *d_rosette(rng))
    A.add("num_strip", *d_num_strip(rng))
    A.add("velvet", *d_velvet(rng, 600, 268, DRAFT_CAPS, DRAFT_EXT))
    A.add("satin", *d_satin(rng, 600, 270))
    A.add("inkstick", *d_inkstick(rng))
    A.add("tester_scale", *d_tester_scale(rng))
    A.add("numslip", *d_numslip(rng))
    A.pack()
    A.material(normal=1.0)
    return A


LOOSE_CH = "37&9\u27660\u27244\u00a71"


def loose_uv(A, k):
    """UV of loose-sort cell k (strip is mirrored, so cell k sits at the mirrored slot)."""
    n = len(LOOSE_CH)
    j = n - 1 - k
    return A.uv("loose_sorts", (j / n, 0, (j + 1) / n, 1))


# ================================================================ materials

def endgrain_mat(name, color, seed):
    n = 256
    rng = np.random.default_rng(seed)
    ys, xs = np.mgrid[0:n, 0:n] / n
    cx, cy = -1.3 + rng.random() * .4, -.8 + rng.random() * .3
    d = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2) + (m.fbm(n, 4, rng, 4) - .5) * .05
    rings = np.sin(d * 140) * .5 + .5
    pores = m._smooth(m.fbm(n, 120, rng, 2), .7, .78)
    alb = np.ones((n, n, 3)) * np.array(color) * (.82 + .2 * rings[..., None]) * (1 - .25 * pores[..., None])
    smudge = m._smooth(m.fbm(n, 3, rng, 5), .5, .8)
    alb = alb * (1 - .3 * smudge[..., None]) + np.array((.03, .03, .05)) * smudge[..., None] * .15
    return pc.arrays_mat(name, alb, .75 - .15 * smudge, h=rings * .3 - pores * .4, normal=.5)


def inked_mat():
    n = 128
    rng = np.random.default_rng(204)
    wear = m._smooth(m.fbm(n, 10, rng, 5), .68, .74)
    alb = np.ones((n, n, 3)) * np.array((.035, .035, .05))
    alb = alb * (1 - wear[..., None]) + np.array((.42, .3, .2)) * wear[..., None]
    return pc.arrays_mat("type b inked type face", alb, .32 + .35 * wear, h=-wear * .5, normal=.4)


def page_edge_mat():
    n = 128
    rng = np.random.default_rng(203)
    j = np.arange(n)
    lines = ((j % 3) == 0).astype(float)[:, None] * np.ones((1, n))
    stock = [(.93, .88, .76), (.70, .78, .84), (.92, .78, .74), (.93, .88, .76)]
    rows = np.array([stock[int(rng.integers(len(stock)))] for _ in range(n // 3 + 1)])
    alb = np.repeat(rows, 3, 0)[:n, None, :] * np.ones((1, n, 1))
    alb *= (1 - .14 * lines - .06 * m.fbm(n, 6, rng, 3))[..., None]
    return pc.arrays_mat("type b card edges", alb, .9, h=lines * .4, normal=.4)


def slate_mat():
    """Inkstone slate with a wet-ink film in the pool and the middle of the grinding face (same height fn as geometry)."""
    n = 256
    rng = np.random.default_rng(231)
    ys, xs = np.mgrid[0:n, 0:n]
    u = (xs + .5) / n
    v = 1 - (ys + .5) / n
    hh = inkstone_h(u, v)
    base = np.ones((n, n, 3)) * np.array((.085, .085, .09)) * (.75 + .5 * m.fbm(n, 6, rng, 5))[..., None]
    fleck = m._smooth(m.fbm(n, 90, rng, 2), .72, .78)
    base = tc.mix(base, np.array((.2, .2, .21)), fleck * .5)
    vein = 1 - m._smooth(np.abs(m.fbm(n, 3, rng, 4, sx=.3, sy=2) - .5), 0, .01)
    base = tc.mix(base, np.array((.16, .15, .14)), vein * .4)
    pool = m._smooth(hh, .45, .3)
    grind = (1 - pool) * m._smooth(hh, .8, .72) * m._smooth(m.fbm(n, 4, rng, 4), .35, .6)
    wet = np.clip(pool + grind * .8, 0, 1)
    alb = tc.mix(base, np.array((.012, .012, .016)), wet)
    rough = .62 - .48 * wet + .08 * fleck
    return pc.arrays_mat("type b inkstone slate", alb, rough, h=m.fbm(n, 40, rng, 3) * .2 - vein * .2, normal=.5)


def bamboo_mat():
    rng = np.random.default_rng(232)
    n = 256
    fib = m.fbm(n, 30, rng, 3, sx=6, sy=.15)
    alb = np.ones((n, n, 3)) * np.array((.78, .64, .40)) * (.85 + .25 * fib)[..., None]
    spot = m._smooth(m.fbm(n, 24, rng, 3), .7, .78)
    alb = tc.mix(alb, np.array((.42, .28, .14)), spot * .6)
    return pc.arrays_mat("type b bamboo", alb, .45 + .15 * fib, h=fib * .3, normal=.5)


def hair_mat():
    rng = np.random.default_rng(233)
    h, w = 128, 64
    v = 1 - (np.arange(h) + .5) / h
    t = m._smooth(v, .45, .8)[:, None] * np.ones((1, w))
    streak = m.fbm(max(h, w), 40, rng, 2, sx=.1, sy=3)[:h, :w]
    alb = np.ones((h, w, 3)) * np.array((.86, .80, .66)) * (.85 + .2 * streak)[..., None]
    alb = tc.mix(alb, np.array((.02, .02, .025)), t * (.85 + .15 * streak))
    return pc.arrays_mat("type b brush hair", alb, .55 - .3 * t, h=streak * .3, normal=.5)


def turned_wood(name, color, seed):
    """'wood' preset with the grain turned 90° — lathe UVs run v along the length, so grain follows the turning."""
    alb, rough, h = pc.preset_arrays("wood", 256, seed, color)
    return pc.arrays_mat(name, np.transpose(alb, (1, 0, 2)), rough.T, h=h.T, normal=.4)


def cork_mat():
    rng = np.random.default_rng(234)
    n = 128
    g = m.fbm(n, 50, rng, 3)
    dots = m._smooth(m.fbm(n, 70, rng, 2), .66, .74)
    alb = np.ones((n, n, 3)) * np.array((.62, .44, .27)) * (.8 + .35 * g)[..., None]
    alb = tc.mix(alb, np.array((.30, .19, .10)), dots * .8)
    return pc.arrays_mat("type b cork", alb, .85, h=g * .4 - dots * .5, normal=.6)


def mats():
    M["iron"] = P("type b press enamel", "print_paint", (.05, .075, .065), 512, 201, normal=.5)
    M["black_enamel"] = P("type b black enamel", "print_paint", (.04, .04, .045), 256, 202, normal=.4)
    M["chase"] = P("type b chase iron", "brushed", (.30, .30, .31), 256, 203, metallic=.85, normal=.35)
    M["steel"] = P("type b steel", "brushed", (.58, .58, .57), 256, 204, metallic=1, normal=.3)
    M["chrome"] = P("type b chrome", "brushed", (.80, .80, .78), 256, 205, metallic=1, normal=.25)
    M["lead"] = P("type b type metal", "brushed", (.40, .40, .42), 256, 206, metallic=.75, normal=.3)
    M["brass"] = P("type b brass", "brass", None, 256, 207, metallic=1, normal=.3)
    M["brass_old"] = P("type b galley brass", "brushed", (.72, .55, .30), 256, 208, metallic=1, normal=.3)
    M["maple_turned"] = turned_wood("type b maple turned", (.72, .55, .34), 241)
    M["walnut_turned"] = turned_wood("type b walnut turned", (.26, .15, .085), 242)
    M["rubber"] = P("type b rubber", "rubber", (.04, .04, .045), 128, 209, normal=.3)
    M["black_plastic"] = P("type b black plastic", "black_plastic", None, 256, 210, normal=.3)
    M["oak"] = P("type b oak", "wood", (.40, .25, .13), 512, 211, normal=.5)
    M["maple"] = P("type b maple", "wood", (.72, .55, .34), 256, 212, normal=.4)
    M["walnut"] = P("type b walnut", "wood", (.24, .14, .08), 256, 213, normal=.4)
    M["cherry"] = P("type b cherry", "wood", (.50, .26, .14), 256, 214, normal=.4)
    M["pear"] = P("type b pearwood", "wood", (.64, .43, .26), 256, 215, normal=.4)
    M["eg_pear"] = endgrain_mat("type b endgrain pear", (.66, .46, .29), 216)
    M["inked"] = inked_mat()
    M["lacquer"] = P("type b lacquer tray", "wood_varnish", (.30, .13, .07), 256, 217, normal=.4)
    M["twine"] = P("type b twine", "fabric", (.68, .57, .40), 128, 218, normal=.7)
    M["kraft"] = pc.clean_paper("type b kraft", (.64, .49, .33), 128, 220, fibre=.12)
    M["edges"] = page_edge_mat()
    M["card_cream"] = pc.clean_paper("type b card cream", (.93, .88, .76), 128, 221)
    M["card_blue"] = pc.clean_paper("type b card blue", (.70, .78, .84), 128, 222)
    M["card_blush"] = pc.clean_paper("type b card blush", (.92, .78, .74), 128, 223)
    M["leatherette"] = P("type b leatherette", "leatherette", (.05, .06, .11), 256, 224, normal=.5)
    M["celadon"] = P("type b celadon", "crackle", (.58, .70, .62), 256, 225, normal=.4)
    M["tin_red"] = P("type b tin red", "print_paint", (.55, .08, .06), 256, 226, normal=.35)
    M["tin_blue"] = P("type b tin blue", "print_paint", (.12, .22, .45), 256, 227, normal=.35)
    M["tin_green"] = P("type b tin green", "print_paint", (.10, .30, .19), 256, 228, normal=.35)
    M["tinplate"] = P("type b tinplate", "brushed", (.74, .74, .72), 128, 229, metallic=1, normal=.2)
    M["slate"] = slate_mat()
    M["bamboo"] = bamboo_mat()
    M["hair"] = hair_mat()
    M["cork"] = cork_mat()
    M["inkstick"] = F("type b ink stick", (.03, .03, .034), 0, .65)
    M["hair_dark"] = F("type b brush hair dark", (.045, .035, .028), 0, .5)
    M["horn"] = F("type b horn cap", (.10, .06, .035), 0, .3)
    M["silk_red"] = F("type b silk cord", (.55, .07, .06), 0, .5)
    M["ebony"] = F("type b ebony", (.035, .028, .024), 0, .32)
    M["blued"] = F("type b blued steel", (.07, .08, .13), 1, .28)
    M["bronze"] = F("type b bronze nib", (.66, .45, .22), 1, .3)
    M["gold"] = F("type b gold", (.86, .66, .32), 1, .22)
    M["ink"] = F("type b ink black", (.012, .012, .016), 0, .1)
    M["roller"] = F("type b inked roller", (.03, .028, .032), 0, .26)
    M["well"] = F("type b dark well", (.015, .015, .016), 0, .8)
    M["glass"] = F("type b lens glass", (.86, .92, .92), 0, .03, alpha=.16)
    M["graphite"] = F("type b graphite", (.12, .12, .13), .3, .35)
    M["ribbon"] = F("type b ribbon black", (.03, .03, .035), 0, .42)


# ================================================================ hero: platen press

TH = RAD(12)
UU = Vector((0, math.sin(TH), math.cos(TH)))
NN = Vector((0, -math.cos(TH), math.sin(TH)))
PO = Vector((0, .07, .14))


def PP(x, s, t):
    return Vector((x, PO.y + UU.y * s + NN.y * t, PO.z + UU.z * s + NN.z * t))


def pbox(name, x, s, t, sx, ss, st, mat, parent=None, bev=.0015, uv=.08):
    """Box in the bed plane frame (x across, s up the bed, t toward the platen)."""
    return m.box(name, tuple(PP(x, s, t)), (sx, st, ss), mat, parent, bev=bev, rot=(-TH, 0, 0), uv=uv)


FRAME = [(-.086, .03), (-.086, .046), (-.074, .062), (-.056, .074), (-.034, .082), (-.018, .1), (-.008, .13),
         (.002, .165), (.02, .205), (.046, .245), (.076, .274), (.104, .29), (.126, .289), (.142, .274),
         (.152, .245), (.156, .2), (.156, .03),
         (.128, .03), (.096, .03), (.07, .06), (.098, .2), (.1, .218), (.092, .232), (.075, .236), (.055, .224),
         (.035, .2), (.02, .165), (.012, .13), (.004, .1), (-.008, .075), (-.022, .058), (-.04, .046), (-.05, .03)]


def side_decal(name, D, key, a0, b0, a1, b1, x, sign, parent):
    """Gold lining decal on a planar side face at x (sign +1 → faces +X)."""
    c = (x + sign * .0003, (a0 + a1) / 2, (b0 + b1) / 2)
    u0, v0, u1, v1 = D.uv(key)
    uvr = (u0, v0, u1, v1) if sign > 0 else (u1, v0, u0, v1)
    return tc.pquad(name, c, (0, sign, 0), (0, 0, 1), (a1 - a0, b1 - b0), D.mat, parent, uvr)


def platen_press_small(A, D):
    V = "platen_press_small"
    r = root(V)
    iron, steel = M["iron"], M["steel"]
    # base board + cast base
    pc.blk("base board", (-.15, -.132, 0), (.15, .162, .018), M["oak"], r, bev=.003, uv=.25)
    for sx in (-1, 1):
        pc.blk("base rail", (min(sx * .079, sx * .101), -.09, .018), (max(sx * .079, sx * .101), .158, .03), iron, r,
               bev=.002, uv=.1)
    pc.blk("base cross", (-.101, -.09, .018), (.101, -.074, .03), iron, r, bev=.002, uv=.1)
    pc.blk("base cross", (-.101, .142, .018), (.101, .158, .03), iron, r, bev=.002, uv=.1)
    for x in (-.09, .09):
        for y in (-.082, .15):
            m.cyl("hold-down bolt", (x, y, .0325), .0055, .005, steel, r, verts=6, bev=.0005, uv=.03)
    for x, y in ((-.135, -.118), (.135, -.118), (-.135, .148), (.135, .148)):
        m.cyl("board screw", (x, y, .0185), .0045, .0012, M["brass"], r, verts=14, bev=0, uv=.03)
        pc.blk("screw slot", (x - .0035, y - .0005, .019), (x + .0035, y + .0005, .0193), M["well"], r, bev=0, uv=.02)
    # cast side frames + gold lining
    for sx in (-1, 1):
        pc.prism("side frame", FRAME, sx * .083 if sx > 0 else -.097, .097 if sx > 0 else -.083, iron, r, bev=.0025,
                 seg=2, uv=.12, axis="X")
    al, (a0, b0, a1, b1) = tc.profile_alpha(FRAME, 1500, .0055, .0011)
    D.put("press_frame", al)
    # bed, chase, forme, furniture
    pbox("bed", 0, 0, -.0345, .17, .156, .021, iron, r, bev=.002)
    for (x, s, sx, ss) in ((0, .052, .132, .008), (0, -.052, .132, .008), (-.062, 0, .008, .096), (.062, 0, .008, .096)):
        pbox("chase bar", x, s, -.013, sx, ss, .022, M["chase"], r, bev=.0008, uv=.05)
    pbox("forme body", 0, 0, -.012, .096, .08, .024, M["lead"], r, bev=.0004, uv=.03)
    tc.pquad("forme face", PP(0, 0, .0003), XV, UU, (.096, .08), A.mat, r, A.uv("press_forme"))
    for (x, s, sx, ss, mk) in ((0, .044, .116, .008, "maple"), (0, -.044, .116, .008, "maple"),
                               (-.053, 0, .01, .08, "oak"), (.053, -.022, .01, .036, "oak")):
        pbox("furniture", x, s, -.0135, sx, ss, .021, M[mk], r, bev=.0006, uv=.05)
    pbox("forme quoin", .053, .02, -.015, .009, .036, .016, M["chase"], r, bev=.0006, uv=.04)
    m.cyl("quoin key hole", tuple(PP(.053, .02, -.0068)), .002, .0008, M["well"], r, verts=10, bev=0,
          rot=(RAD(90) - TH, 0, 0), uv=.02)
    # roller tracks (end in rounded caps beside the ink disc)
    for sx in (-1, 1):
        pbox("roller track", sx * .072, .021, -.0145, .007, .282, .026, steel, r, bev=.001, uv=.06)
        m.cyl("track cap", tuple(PP(sx * .072, .162, -.0145)), .013, .007, steel, r, axis="X", verts=20, bev=.0008, uv=.03)
    # ink disc + support
    m.cyl("ink disc", tuple(PP(0, .13, -.004)), .05, .008, steel, r, verts=56, bev=.001, rot=(RAD(90) - TH, 0, 0), uv=.08)
    pc.disc("ink film", tuple(PP(0, .13, .0003)), .0475, A.mat, r, 56, A.uv("disc_ink"), rot=(RAD(90) - TH, 0, 0))
    m.cyl("disc hub", tuple(PP(0, .13, -.02)), .013, .024, iron, r, verts=24, bev=.001, rot=(RAD(90) - TH, 0, 0), uv=.05)
    pc.rod("disc support bar", (-.09, .12, .272), (.09, .12, .272), .0075, iron, r, verts=16)
    for sx in (-1, 1):
        m.cyl("frame nut", (sx * .1, .12, .272), .0065, .006, steel, r, axis="X", verts=6, bev=.0005, uv=.03)
        m.cyl("frame nut", (sx * .1, -.06, .055), .0065, .006, steel, r, axis="X", verts=6, bev=.0005, uv=.03)
        m.cyl("frame nut", (sx * .1, .118, .12), .006, .006, steel, r, axis="X", verts=6, bev=.0005, uv=.03)
    piv = PP(0, -.105, .04)
    for sx in (-1, 1):   # pillow blocks on the base rails carry the platen shaft
        pc.blk("pillow block", (sx * .085 if sx > 0 else -.097, piv.y - .012, .03), (.097 if sx > 0 else -.085, piv.y + .012,
                                                                                   piv.z), iron, r, bev=.0015, uv=.05)
        m.cyl("pillow cap", (sx * .091, piv.y, piv.z), .012, .012, iron, r, axis="X", verts=24, bev=.0012, uv=.04)
        m.cyl("shaft nut", (sx * .1, piv.y, piv.z), .0062, .005, steel, r, axis="X", verts=6, bev=.0005, uv=.03)
    pc.rod("platen shaft", (-.103, piv.y, piv.z), (.103, piv.y, piv.z), .0045, steel, r, verts=12)
    # ---- rollers (slide down the tracks during the pull)
    S0, S1 = .132, -.096
    er = m.empty(f"{K}.{V}.rollers", tuple(PP(0, S0, 0)), r)
    with pc.Collect() as c:
        for ds in (-.012, .012):
            m.cyl("ink roller", tuple(PP(0, S0 + ds, .0105)), .0105, .124, M["roller"], None, axis="X", verts=28, bev=.0015,
                  uv=.05)
            m.cyl("roller axle", tuple(PP(0, S0 + ds, .0105)), .0022, .152, steel, None, axis="X", verts=10, bev=0, uv=.03)
            for sx in (-1, 1):
                m.cyl("roller truck", tuple(PP(sx * .072, S0 + ds, .0103)), .0118, .005, steel, None, axis="X", verts=24,
                      bev=.0006, uv=.04)
        for sx in (-1, 1):
            pbox("roller yoke", sx * .066, S0, .0105, .004, .036, .007, steel, None, bev=.0008, uv=.04)
    pc.xform(c.objs, Matrix(), er)
    # ---- platen (built closed, rests open)
    ep = m.empty(f"{K}.{V}.platen", tuple(piv), r)
    with pc.Collect() as c:
        pbox("platen", 0, 0, .0086, .158, .13, .016, iron, None, bev=.002)
        for (s, ss) in ((0, .014), (.047, .012), (-.047, .012)):
            pbox("platen rib", 0, s, .025, .15, ss, .018, iron, None, bev=.0012)
        pbox("platen rib", 0, 0, .025, .012, .11, .018, iron, None, bev=.0012)
        a = PP(0, -.052, .026)
        prof = tc.bar_outline([(a.y, a.z), (piv.y, piv.z)], [.0095, .0105])
        for sx in (-1, 1):
            pc.prism("platen arm", prof, .077 if sx > 0 else -.083, .083 if sx > 0 else -.077, iron, None, bev=.0012,
                     axis="X")
            m.cyl("platen hub", (sx * .08, piv.y, piv.z), .011, .012, iron, None, axis="X", verts=20, bev=.001, uv=.04)
        tc.pquad("tympan", PP(0, 0, .0004), -XV, UU, (.15, .12), M["kraft"], None)
        tc.pquad("printed sheet", PP(0, 0, .0002), -XV, UU, (.12, .1), A.mat, None, A.uv("press_print"))
        for s in (.058, -.058):
            pc.rod("tympan bail", PP(-.066, s, -.001), PP(.066, s, -.001), .0018, steel, None, verts=8)
        for sx in (-1, 1):
            pbox("gripper", sx * .054, 0, -.0003, .004, .13, .0008, steel, None, bev=0, uv=.03)
        for x in (-.03, .03):
            pbox("gauge pin", x, -.046, -.0006, .006, .003, .0012, M["brass"], None, bev=0, uv=.02)
    pc.xform(c.objs, Matrix(), ep)
    # ---- handle (right side)
    H = Vector((.105, .006, .148))
    d = Vector((0, -math.cos(RAD(55)), math.sin(RAD(55))))
    eh = m.empty(f"{K}.{V}.handle", tuple(H), r)
    with pc.Collect() as c:
        m.cyl("handle boss", tuple(H), .016, .016, iron, None, axis="X", verts=28, bev=.0015, uv=.05)
        m.cyl("handle nut", (.1155, H.y, H.z), .008, .006, steel, None, axis="X", verts=6, bev=.0006, uv=.03)
        e = H + d * .15
        hb = tc.bar_outline([(H.y - d.y * .012, H.z - d.z * .012), (H.y, H.z), (e.y, e.z)], [.0075, .0085, .0055])
        pc.prism("handle bar", hb, .108, .116, iron, None, bev=.0015, axis="X")
        kn = [(0, 0), (.0055, 0), (.0085, .006), (.0105, .018), (.011, .028), (.0085, .036), (0, .038)]
        pc.lathe("handle grip", kn, M["walnut_turned"], None, segs=20, loc=(.112, e.y - d.y * .006, e.z - d.z * .006),
                 rot=(RAD(35), 0, 0), uvsize=.05)
    pc.xform(c.objs, Matrix(), eh)
    # gold lining decals (after the decal atlas is complete) are placed in main(); remember geometry
    PRESS_DECAL.update(root=r, box=(a0, b0, a1, b1))
    # ---- clip: pull the handle, the rollers run down off the forme, the platen closes, then all returns
    n = f"{K}.{V}:pull"
    B = RAD(46)
    m.anim(eh, "rotation_euler", [(1, (0, 0, 0)), (3, (0, 0, 0)), (16, (RAD(60), 0, 0)), (24, (RAD(60), 0, 0)),
                                  (40, (0, 0, 0)), (50, (0, 0, 0))], n)
    m.anim(ep, "rotation_euler", [(1, (B, 0, 0)), (8, (B, 0, 0)), (17, (0, 0, 0)), (24, (0, 0, 0)), (37, (B, 0, 0)),
                                  (50, (B, 0, 0))], n)
    R0, R1 = tuple(PP(0, S0, 0)), tuple(PP(0, S1, 0))
    m.anim(er, "location", [(1, R0), (2, R0), (9, R1), (28, R1), (45, R0), (50, R0)], n)
    return r


PRESS_DECAL = {}
EMB_DECAL = {}


# ================================================================ hero: embossing seal

EMB_FRAME = [(.092, .012), (.092, .088), (.086, .102), (.072, .109), (.04, .108), (.0, .104), (-.04, .102),
             (-.06, .1), (-.07, .094), (-.074, .082), (-.07, .066), (-.058, .058), (-.03, .062), (.0, .064),
             (.028, .06), (.044, .05), (.05, .034), (.054, .02), (.06, .012)]


def embossing_seal(A, D):
    V = "embossing_seal"
    r = root(V)
    en = M["black_enamel"]
    base = pc.rounded_rect(.11, .19, .024, 5)
    pc.prism("base plate", base, 0, .012, en, r, bev=.003, axis="Z")
    for x in (-.04, .04):
        for y in (-.07, .07):
            m.cyl("felt foot", (x, y, -.0004), .007, .0012, M["rubber"], r, verts=12, bev=0, uv=.03)
    m.cyl("lower die", (0, -.055, .016), .022, .008, M["brass"], r, verts=40, bev=.0008, uv=.05)
    pc.disc("lower die face", (0, -.055, .0202), .0205, A.mat, r, 40, A.uv("rosette"))
    pc.prism("cast frame", EMB_FRAME, -.016, .016, en, r, bev=.003, seg=2, uv=.1, axis="X")
    m.cyl("plunger boss", (0, -.055, .078), .017, .052, en, r, verts=32, bev=.002, uv=.06)
    m.cyl("boss collar", (0, -.055, .0535), .0186, .004, M["brass"], r, verts=32, bev=.0006, uv=.04)
    m.cyl("boss cap ring", (0, -.055, .1035), .0178, .002, M["brass"], r, verts=32, bev=.0004, uv=.04)
    for sx in (-1, 1):
        pc.blk("pivot ear", (sx * .009 if sx > 0 else -.016, .062, .098), (.016 if sx > 0 else -.009, .082, .123), en, r,
               bev=.002, uv=.05)
    m.cyl("pivot pin", (0, .072, .116), .0035, .038, M["steel"], r, axis="X", verts=12, bev=.0004, uv=.03)
    for sx in (-1, 1):
        m.cyl("pin head", (sx * .0195, .072, .116), .005, .002, M["steel"], r, axis="X", verts=12, bev=.0004, uv=.03)
    al, (a0, b0, a1, b1) = tc.profile_alpha(EMB_FRAME, 2400, .0035, .0008)
    al[:, :int(round((-.033 - a0) * 2400))] = 0   # lining stops where the round plunger boss starts
    D.put("emb_frame", al)
    bl, (c0, d0, c1, d1) = tc.profile_alpha(base, 1800, .0055, .001)
    D.put("emb_base", bl)
    EMB_DECAL.update(root=r, box=(a0, b0, a1, b1), bbox=(c0, d0, c1, d1))
    # plunger + upper die
    PZ = .05
    epl = m.empty(f"{K}.{V}.plunger", (0, -.055, PZ), r)
    with pc.Collect() as c:
        m.cyl("plunger rod", (0, -.055, .074), .0075, .068, M["chrome"], None, verts=20, bev=.0006, uv=.04)
        m.cyl("plunger cap", (0, -.055, .109), .0092, .004, M["chrome"], None, verts=20, bev=.0008, uv=.03)
        m.cyl("die collar", (0, -.055, .042), .014, .008, en, None, verts=28, bev=.001, uv=.04)
        m.cyl("upper die", (0, -.055, .034), .022, .008, M["brass"], None, verts=40, bev=.0008, uv=.05)
    pc.xform(c.objs, Matrix(), epl)
    # lever
    elv = m.empty(f"{K}.{V}.lever", (0, .072, .116), r)
    with pc.Collect() as c:
        cl = [(.08, .116), (.05, .1215), (.0, .1235), (-.055, .1235), (-.078, .13), (-.094, .143)]
        pc.prism("lever", tc.bar_outline(cl, [.0095, .0085, .0078, .0078, .0072, .0066]), -.006, .006, en, None,
                 bev=.002, axis="X")
        m.cyl("lever hub", (0, .072, .116), .0095, .012, en, None, axis="X", verts=20, bev=.001, uv=.04)
        m.cyl("lever neck", (0, -.096, .149), .0055, .012, M["brass"], None, verts=16, bev=.0006, uv=.03,
              rot=(RAD(35), 0, 0))
        m.sphere("lever knob", (0, -.1005, .1555), .0125, M["black_plastic"], None, seg=24, uv=.05)
    pc.xform(c.objs, Matrix(), elv)
    n = f"{K}.{V}:press"
    m.anim(elv, "rotation_euler", [(1, (0, 0, 0)), (4, (0, 0, 0)), (11, (RAD(6.5), 0, 0)), (18, (RAD(6.5), 0, 0)),
                                   (28, (0, 0, 0)), (36, (0, 0, 0))], n)
    m.anim(epl, "location", [(1, (0, -.055, PZ)), (8, (0, -.055, PZ)), (11, (0, -.055, PZ - .0085)),
                             (18, (0, -.055, PZ - .0085)), (24, (0, -.055, PZ)), (36, (0, -.055, PZ))], n)
    return r


# ================================================================ hero: numbering machine

def numbering_machine(A):
    V = "numbering_machine"
    r = root(V)
    en, ch = M["black_enamel"], M["chrome"]
    # printed slip under the foot
    with pc.Collect() as c:
        pc.blk("paper slip", (-.028, -.044, 0), (.028, .044, .0003), M["card_cream"], None, bev=0, uv=.1)
        pc.quad("slip print", (0, 0, .00032), (.056, .088), A.mat, None, A.uv("numslip"))
    pc.xform(c.objs, Matrix.Translation((.004, -.006, 0)) @ Matrix.Rotation(RAD(-9), 4, "Z"), r)
    # fixed frame
    for lo, hi in (((-.03, -.036, .0003), (.03, -.014, .0055)), ((-.03, .014, .0003), (.03, .036, .0055)),
                   ((-.03, -.014, .0003), (-.021, .014, .0055)), ((.021, -.014, .0003), (.03, .014, .0055))):
        pc.blk("base foot", lo, hi, en, r, bev=.0012, uv=.05)
    for sx in (-1, 1):
        pc.blk("side column", (sx * .023 if sx > 0 else -.029, -.017, .005), (.029 if sx > 0 else -.023, .017, .079), en, r,
               bev=.0015, uv=.06)
    pc.blk("top bridge", (-.029, -.017, .074), (.029, .017, .082), en, r, bev=.0015, uv=.05)
    m.cyl("shaft bushing", (0, 0, .085), .0075, .006, ch, r, verts=24, bev=.0006, uv=.03)
    m.cyl("selector knob", (.033, 0, .055), .0065, .006, ch, r, axis="X", verts=18, bev=.0008, uv=.03)
    for k in range(14):
        a = 2 * math.pi * k / 14
        m.box("knurl", (.033, .0065 * math.cos(a), .055 + .0065 * math.sin(a)), (.0056, .0009, .0009), ch, r, bev=0,
              rot=(a, 0, 0), uv=.02)
    for i, z in enumerate((.044, .05, .056, .062, .068)):
        m.cyl("selector dot", (.0292, -.012, z), .0009, .0006, M["chrome"] if i else M["gold"], r, axis="X", verts=8,
              bev=0, uv=.02)
    # moving plunger: head with number wheels, shaft, knob
    ep = m.empty(f"{K}.{V}.plunger", (0, 0, 0), r)
    zc, R = .0295, .0085
    with pc.Collect() as c:
        for sx in (-1, 1):
            pc.blk("head cheek", (sx * .0185 if sx > 0 else -.0215, -.013, .024), (.0215 if sx > 0 else -.0185, .013, .05),
                   ch, None, bev=.0008, uv=.04)
        pc.blk("head back", (-.0185, .0105, .022), (.0185, .013, .05), ch, None, bev=.0005, uv=.04)
        pc.blk("head top", (-.0215, -.013, .046), (.0215, .013, .05), ch, None, bev=.0008, uv=.04)
        pc.blk("head brow", (-.0185, -.013, .0405), (.0185, -.0105, .046), ch, None, bev=.0005, uv=.04)
        m.box("brow mark", (0, -.01315, .043), (.0008, .0004, .0035), M["ink"], None, bev=0, uv=.02)
        m.cyl("wheel axle", (0, 0, zc), .0018, .043, M["steel"], None, axis="X", verts=10, bev=0, uv=.03)
        u0, v0, u1, v1 = A.uv("num_strip")
        for i, dg in enumerate((0, 0, 4, 1, 2, 8)):
            xc = -.0145 + i * .0058
            xa, xb = xc - .0024, xc + .0024
            a_start = -(1 - (dg + .5) / 10) * 2 * math.pi

            def fn(u, v, xa=xa, xb=xb, a_start=a_start):
                a = a_start + 2 * math.pi * v
                return (xa + (xb - xa) * u, -R * math.cos(a), zc + R * math.sin(a))
            pc.surface("number wheel", 1, 30, fn, A.mat, None, uvfn=lambda u, v: (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v))
            for xx, rot in ((xa, (0, -RAD(90), 0)), (xb, (0, RAD(90), 0))):
                pc.disc("wheel side", (xx, 0, zc), R - .0003, M["steel"], None, 20, rot=rot)
        pc.rod("plunger shaft", (0, 0, .05), (0, 0, .122), .0042, ch, None, verts=16)
        kn = [(0, 0), (.0052, 0), (.0062, .004), (.0115, .009), (.0145, .015), (.0142, .02), (.0095, .0235), (0, .0248)]
        pc.lathe("press knob", kn, M["walnut_turned"], None, segs=24, loc=(0, 0, .118), uvsize=.04)
    pc.xform(c.objs, Matrix(), ep)
    # return spring between bushing and knob (compresses on the press)
    es = m.empty(f"{K}.{V}.spring", (0, 0, .088), r)
    with pc.Collect() as c:
        pc.polyline_tube("return spring", tc.helix(.0068, 0, .0298, 7, 10), .00075, M["steel"], None, sides=5)
    pc.xform(c.objs, Matrix.Translation((0, 0, .088)), es)
    n = f"{K}.{V}:press"
    dz = .0205
    m.anim(ep, "location", [(1, (0, 0, 0)), (3, (0, 0, 0)), (9, (0, 0, -dz)), (14, (0, 0, -dz)), (24, (0, 0, 0)),
                            (30, (0, 0, 0))], n)
    k = (.0298 - dz) / .0298
    m.anim(es, "scale", [(1, (1, 1, 1)), (3, (1, 1, 1)), (9, (1, 1, k)), (14, (1, 1, k)), (24, (1, 1, 1)),
                         (30, (1, 1, 1))], n)
    return r


# ================================================================ items: lead type and lockups

def type_block(name, lo, hi, A, top_key, parent, sides=("-Y", "+X", "-X", "+Y")):
    """Block of set type: lead body, mirrored face on top, sort-side texture on visible sides."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    pc.blk(name, lo, hi, M["lead"], parent, bev=.0003, uv=.03)
    pc.quad(name + " face", ((x0 + x1) / 2, (y0 + y1) / 2, z1 + .0002), (x1 - x0, y1 - y0), A.mat, parent, A.uv(top_key))
    hgt = z1 - z0
    for s in sides:
        if s in ("-Y", "+Y"):
            c = ((x0 + x1) / 2, y0 - .0002 if s == "-Y" else y1 + .0002, (z0 + z1) / 2)
            sz = (x1 - x0 - .0006, hgt - .0006)
        else:
            c = (x1 + .0002 if s == "+X" else x0 - .0002, (y0 + y1) / 2, (z0 + z1) / 2)
            sz = (y1 - y0 - .0006, hgt - .0006)
        frac = min(1.0, sz[0] / .05)
        pc.face_quad(name + " side", c, sz, s, A.mat, parent, A.uv("sort_side", (0, 0, frac, 1)))


def page_cord(name, x0, y0, x1, y1, zs, parent, knot=(1, -1), tail=True):
    for z in zs:
        pc.polyline_tube(name, pc.loop_rect((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + .0011, (y1 - y0) / 2 + .0011,
                                             .0016, 2, "XY", z), .0011, M["twine"], parent, sides=5, closed=True)
    kx = x1 + .0012 if knot[0] > 0 else x0 - .0012
    ky = y0 - .0012 if knot[1] < 0 else y1 + .0012
    zk = zs[-1]
    m.sphere(name + " knot", (kx, ky, zk), .0026, M["twine"], parent, scale=(1, 1, .8), seg=10, uv=.02)
    if tail:
        pc.polyline_tube(name + " end", [(kx, ky, zk), (kx + .006 * knot[0], ky + .004 * knot[1], zk - .006),
                                          (kx + .012 * knot[0], ky + .012 * knot[1], .0013),
                                          (kx + .022 * knot[0], ky + .016 * knot[1], .0011)], .0011, M["twine"], parent,
                         sides=5)
        pc.polyline_tube(name + " end", [(kx, ky, zk), (kx + .002 * knot[0], ky + .007 * knot[1], zk - .007),
                                          (kx + .004 * knot[0], ky + .016 * knot[1], .0012),
                                          (kx + .001 * knot[0], ky + .028 * knot[1], .0011)], .0011, M["twine"], parent,
                         sides=5)


def loose_sorts(A, parent, items):
    """items = [(x, y, rz, k, lying)] single lead sorts showing mirrored glyph k on the face."""
    for x, y, rz, k, lying in items:
        sw, sb = .0042, .0049
        with pc.Collect() as c:
            pc.blk("loose sort", (-sw / 2, -sb / 2, 0), (sw / 2, sb / 2, .0233), M["lead"], None, bev=.0002, uv=.02)
            pc.quad("sort face", (0, 0, .0234), (sw - .0003, sb - .0003), A.mat, None, loose_uv(A, k))
            m.box("sort nick", (0, -sb / 2 - .0001, .007), (sw - .0004, .0004, .0006), M["well"], None, bev=0, uv=.02)
        if lying == 1:      # on its back, face toward -Y before the turn rz
            M4 = Matrix.Translation((x, y, sb / 2)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(RAD(90), 4, "X") @ \
                Matrix.Translation((0, 0, -.0233 / 2))
        elif lying == 2:    # on its side
            M4 = Matrix.Translation((x, y, sw / 2)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(RAD(-90), 4, "Y") @ \
                Matrix.Translation((0, 0, -.0233 / 2))
        else:
            M4 = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, "Z")
        pc.xform(c.objs, M4, parent)


def hempel_quoin(name, cx, cy, rz, L, W, H, parent, mat=None):
    mat = mat or M["chase"]
    lo, up = tc.quoin_outlines(L, W)
    with pc.Collect() as c:
        pc.prism(name + " wedge", lo, 0, H, mat, None, bev=.0006, seg=1, uv=.04, axis="Z")
        pc.prism(name + " wedge", up, 0, H, mat, None, bev=.0006, seg=1, uv=.04, axis="Z")
        m.cyl(name + " key hole", (.002, 0, H + .0001), .0034, .0003, M["well"], None, verts=16, bev=0, uv=.02)
        m.cyl(name + " hole rim", (.002, 0, H), .0046, .0004, M["steel"], None, verts=16, bev=0, uv=.02)
    pc.xform(c.objs, Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(rz, 4, "Z"), parent)


def chase_lockup(A):
    r = root("chase_lockup")
    ch = M["chase"]
    for lo, hi in (((-.14, -.11, 0), (.14, -.094, .02)), ((-.14, .094, 0), (.14, .11, .02)),
                   ((-.14, -.094, 0), (-.124, .094, .02)), ((.124, -.094, 0), (.14, .094, .02))):
        pc.blk("chase bar", lo, hi, ch, r, bev=.0018, uv=.08)
    for x, y in ((-.132, -.102), (.132, -.102), (-.132, .102), (.132, .102)):
        m.cyl("corner rivet", (x, y, .0202), .0028, .0008, ch, r, verts=10, bev=0, uv=.02)
    type_block("type forme", (-.065, -.05, 0), (.065, .045, .0233), A, "chase_forme", r, sides=())
    furn = [(-.124, -.094, .124, -.07, "oak"), (-.124, -.07, .124, -.05, "maple"),
            (-.124, -.05, -.098, .045, "maple"), (-.098, -.05, -.077, .045, "oak"), (-.077, -.05, -.065, .045, "walnut"),
            (.065, -.05, .078, .045, "walnut"), (.078, -.05, .1, .045, "maple"), (.1, -.05, .124, .045, "oak"),
            (-.124, .045, .124, .063, "maple"), (-.124, .063, .124, .075, "walnut"),
            (-.124, .075, -.072, .094, "oak"), (.098, .075, .124, .094, "oak"), (-.0195, .075, -.0105, .094, "walnut")]
    for x0, y0, x1, y1, mk in furn:
        wdt, dep = x1 - x0 - .0004, y1 - y0 - .0004
        if dep > wdt:
            m.box("furniture", ((x0 + x1) / 2, (y0 + y1) / 2, .0095), (dep, wdt, .019), M[mk], r, bev=.0008,
                  rot=(0, 0, RAD(90)), uv=.1)
        else:
            m.box("furniture", ((x0 + x1) / 2, (y0 + y1) / 2, .0095), (wdt, dep, .019), M[mk], r, bev=.0008, uv=.1)
    hempel_quoin("quoin", -.048, .0845, 0, .046, .018, .016, r, M["steel"])
    hempel_quoin("quoin", .042, .0845, 0, .1, .018, .016, r, M["steel"])
    return r


def galley_tray(A):
    r = root("galley_tray")
    br = M["brass_old"]
    pc.blk("galley floor", (-.15, -.09, 0), (.15, .09, .0025), br, r, bev=.0008, uv=.15)
    pc.blk("galley head", (-.15, .084, 0), (.15, .09, .018), br, r, bev=.0008, uv=.15)
    pc.blk("galley side", (-.15, -.09, 0), (-.1445, .084, .018), br, r, bev=.0008, uv=.15)
    pc.blk("galley side", (.1445, -.09, 0), (.15, .084, .018), br, r, bev=.0008, uv=.15)
    for x in (-.147, .147):
        for y in (-.07, .0, .07):
            m.cyl("rivet", (x, y, .0182), .0016, .0006, br, r, verts=8, bev=0, uv=.02)
    Z = .0025
    type_block("page", (-.137, -.032, Z), (-.027, .073, Z + .0233), A, "galley1", r, sides=("-Y", "+X"))
    page_cord("page cord", -.137, -.032, -.027, .073, (Z + .007, Z + .011, Z + .015), r, knot=(1, -1))
    type_block("page", (-.012, .005, Z), (.098, .08, Z + .0233), A, "galley2", r, sides=("-Y", "+X", "-X"))
    page_cord("page cord", -.012, .005, .098, .08, (Z + .008, Z + .013), r, knot=(-1, -1), tail=False)
    # loose lines (not yet tied) with leads between
    u0, v0, u1, v1 = A.uv("lines_loose")
    for i in range(3):
        y0 = -.044 + i * .0049
        pc.blk("set line", (-.012, y0, Z), (.1, y0 + .0042, Z + .0233), M["lead"], r, bev=.0002, uv=.02)
        f0, f1 = (i * 20 + 2) / 84, (i * 20 + 22) / 84
        pc.quad("line face", (.044, y0 + .0021, Z + .0235), (.112, .0042), A.mat, r,
                (u0, v1 - (v1 - v0) * f1, u0 + (u1 - u0) * .99, v1 - (v1 - v0) * f0))
        pc.blk("lead", (-.011, y0 + .0042, Z), (.099, y0 + .0049, Z + .019), M["lead"], r, bev=0, uv=.02)
    pc.face_quad("line side", (.044, -.0442, Z + .0116), (.111, .0227), "-Y", A.mat, r, A.uv("sort_side"))
    with pc.Collect() as c:
        pc.blk("composing rule", (-.045, -.004, 0), (.045, .004, .0008), M["brass"], None, bev=.0002, uv=.04)
        m.box("rule ear", (.0455, .0055, .0004), (.006, .004, .0008), M["brass"], None, bev=.0002, uv=.03)
    pc.xform(c.objs, Matrix.Translation((-.085, -.062, Z)) @ Matrix.Rotation(.12, 4, "Z"), r)
    loose_sorts(A, r, [(.115, -.03, .4, 0, 0), (.12, -.055, 1.1, 2, 1), (.105, -.068, .3, 5, 1), (.128, -.072, 2.0, 8, 2)])
    return r


def lead_type_bundle(A):
    r = root("lead_type_bundle")
    x0, x1, y0, y1 = -.035, .035, -.023, .023
    with pc.Collect() as c:
        type_block("type bundle", (x0, y0, 0), (x1, y1, .0233), A, "bundle", None)
        page_cord("page cord", x0, y0, x1, y1, (.006, .0095, .013, .0165), None, knot=(1, -1))
    pc.xform(c.objs, Matrix.Translation((-.012, .006, 0)) @ Matrix.Rotation(RAD(-6), 4, "Z"), r)
    loose_sorts(A, r, [(.04, .02, .3, 1, 0), (.044, -.008, 1.3, 4, 1), (.032, -.03, 2.4, 6, 2), (-.04, -.033, .9, 9, 1)])
    pc.blk("spare lead", (-.03, -.04, 0), (.02, -.0355, .0007), M["lead"], r, bev=0, uv=.02)
    return r


def quoin_key_set(A):
    r = root("quoin_key_set")
    hempel_quoin("hempel quoin", -.026, .024, RAD(4), .09, .02, .012, r)
    hempel_quoin("hempel quoin", -.014, .0, RAD(-5), .09, .02, .012, r, M["steel"])
    # cam quoin (block with an eccentric turned by the key)
    with pc.Collect() as c:
        pc.blk("cam quoin body", (-.022, -.008, 0), (.022, .008, .013), M["chase"], None, bev=.0012, uv=.04)
        pc.blk("cam quoin cheek", (-.022, -.0095, .002), (.022, -.008, .011), M["steel"], None, bev=.0004, uv=.04)
        m.cyl("cam", (0, 0, .0131), .0058, .0012, M["steel"], None, verts=24, bev=.0003, uv=.02)
        pc.blk("key socket", (-.0018, -.0018, .0142), (.0018, .0018, .0145), M["well"], None, bev=0, uv=.02)
    pc.xform(c.objs, Matrix.Translation((.05, .026, 0)) @ Matrix.Rotation(RAD(-8), 4, "Z"), r)
    # T-key lying on its side
    with pc.Collect() as c:
        st = M["steel"]
        pc.rod("key handle", (0, -.02, 0), (0, .02, 0), .0034, st, None, verts=14)
        for y in (-.021, .021):
            m.sphere("handle ball", (0, y, 0), .0044, st, None, seg=14, uv=.02)
        pc.rod("key shaft", (0, 0, 0), (-.034, 0, 0), .003, st, None, verts=12)
        m.cyl("shaft collar", (-.004, 0, 0), .0042, .004, st, None, axis="X", verts=14, bev=.0004, uv=.02)
        pc.prism("key pinion", tc.gear_outline(9, .0034, .0047), -.042, -.034, st, None, bev=.0002, axis="X")
    pc.xform(c.objs, Matrix.Translation((.058, -.022, .0047)) @ Matrix.Rotation(RAD(4), 4, "Z"), r)
    return r


# ================================================================ items: stationery

def tin_closed(name, cx, cy, z0, rz, lid_key, body_mat, A, parent):
    with pc.Collect() as c:
        pc.lathe(name + " body", [(.0286, 0), (.03, .0008), (.03, .0125)], body_mat, None, segs=40, uvsize=.06)
        pc.lathe(name + " lid", [(.0303, .0118), (.0311, .0124), (.0311, .0203), (.0306, .0208), (.0300, .021)], body_mat,
                 None, segs=40, uvsize=.06)
        pc.disc(name + " lid print", (0, 0, .021), .0300, A.mat, None, 40, A.uv(lid_key))
        pc.disc(name + " base", (0, 0, .0002), .0286, M["tinplate"], None, 40, rot=(math.pi, 0, 0))
    pc.xform(c.objs, Matrix.Translation((cx, cy, z0)) @ Matrix.Rotation(rz, 4, "Z"), parent)


def ribbon_tins(A):
    r = root("ribbon_tins")
    tin_closed("ribbon tin", -.036, .012, 0, .4, "lid5", M["tin_red"], A, r)
    tin_closed("ribbon tin", -.027, .021, .021, -.25, "lid12", M["tin_blue"], A, r)
    # open tin with the spool; its lid lies face up in front, the ribbon end drapes onto it
    bx, by = .036, .012
    lx, ly = .022, -.052
    with pc.Collect() as c:
        pc.lathe("loose lid", [(.0303, 0), (.0311, .0005), (.0311, .0085), (.0306, .009), (.03, .0092)], M["tin_green"],
                 None, segs=40, uvsize=.06)
        pc.disc("loose lid print", (0, 0, .0092), .0300, A.mat, None, 40, A.uv("lid40"))
    pc.xform(c.objs, Matrix.Translation((lx, ly, 0)) @ Matrix.Rotation(RAD(-18), 4, "Z"), r)
    with pc.Collect() as c:
        pc.lathe("open tin", [(.0286, 0), (.03, .0008), (.03, .0172), (.0297, .018), (.029, .018)], M["tin_green"], None,
                 segs=40, uvsize=.06)
        pc.lathe("tin inside", [(.029, .018), (.0288, .0172), (.0288, .0014), (.027, .0012), (0, .0012)], M["tinplate"],
                 None, segs=40, uvsize=.06)
        m.cyl("spool flange", (0, 0, .0018), .0255, .0006, M["chrome"], None, verts=40, bev=0, uv=.05)
        # open (spoked) top flange so the wound ribbon shows
        ring_o = [(.0255 * math.cos(a), .0255 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)[:-1]]
        ring_i = [(.0228 * math.cos(a), .0228 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)[:-1]]
        tc.contour_ring("spool rim", ring_o, ring_i, .0142, .0148, M["chrome"], None)
        for k in range(3):
            a = 2 * math.pi * k / 3 + .3
            m.box("spool spoke", (.0145 * math.cos(a), .0145 * math.sin(a), .0145), (.017, .003, .0006), M["chrome"], None,
                  bev=0, rot=(0, 0, a), uv=.02)
        m.cyl("spool boss", (0, 0, .0145), .0075, .0007, M["chrome"], None, verts=24, bev=0, uv=.02)
        m.cyl("spool hub", (0, 0, .008), .0062, .0136, M["black_plastic"], None, verts=20, bev=0, uv=.03)
        su0, sv0, su1, sv1 = A.uv("ribbon_side")
        pc.surface("ribbon roll", 40, 1, lambda u, v: (.0232 * math.cos(2 * math.pi * u), .0232 * math.sin(2 * math.pi * u),
                                                        .0022 + .0119 * v), A.mat, None,
                   uvfn=lambda u, v: (su0 + (su1 - su0) * u, sv0 + (sv1 - sv0) * v))
        pc.disc("ribbon top", (0, 0, .0141), .0232, A.mat, None, 40, A.uv("ribbon_top"))
        m.cyl("hub hole", (0, 0, .01495), .0022, .0003, M["well"], None, verts=4, bev=0, uv=.02)
        zl = .0092 + .0004
        tail = [(.002, -.016, .0142), (.003, -.024, .0164), (.004, -.0298, .0186), (.0045, -.0322, .016),
                (.005, -.0335, .0118), (.006, -.039, zl + .0006), (.007, -.05, zl), (.004, -.062, zl), (-.004, -.072, zl)]
        pc.band("ribbon end", tail, .0058, (1, 0, 0), M["ribbon"], None, closed=False)
    pc.xform(c.objs, Matrix.Translation((bx, by, 0)), r)
    return r


IS_W, IS_D = .14, .088


def inkstone_h(u, v):
    """Carved inkstone top (1 = rim). u across X (IS_W), v across Y (IS_D). Pool at the left end."""
    x, y = u * IS_W, v * IS_D
    d = np.minimum(np.minimum(x, IS_W - x), np.minimum(y, IS_D - y))
    rim = m._smooth(d, .0098, .0072)
    pool_t = m._smooth(x, .036, .05)
    cx, cy = (.05 + IS_W - .01) / 2, IS_D / 2
    dish = np.clip(((x - cx) / (IS_W * .42)) ** 2 + ((y - cy) / (IS_D * .4)) ** 2, 0, 1)
    grind = .70 - .1 * (1 - dish)
    poolz = .1 + .14 * np.clip(((x - .024) / .02) ** 2 + ((y - cy) / (IS_D * .4)) ** 2, 0, 1)
    inner = poolz * (1 - pool_t) + grind * pool_t
    return inner * (1 - rim) + rim


def brush(name, Lh, Lr, rh, hair, M4, parent):
    rot = (0, RAD(90), 0)
    with pc.Collect() as c:
        pc.lathe(name + " cap", [(0, 0), (.0028, 0), (rh * 1.02, .0025), (rh * 1.02, .009)], M["horn"], None, segs=16,
                 rot=rot, uvsize=.03)
        pc.lathe(name + " handle", [(rh, .009), (rh, Lh)], M["bamboo"], None, segs=16, rot=rot, uvsize=.04)
        for zn in (Lh * .38, Lh * .72):
            pc.lathe(name + " node", [(rh, zn - .002), (rh + .0005, zn - .0007), (rh + .0005, zn + .0007), (rh, zn + .002)],
                     M["bamboo"], None, segs=16, rot=rot, uvsize=.04)
        prof = [(rh * .96, Lh - .002), (rh * 1.2, Lh + Lr * .28), (rh * 1.08, Lh + Lr * .58), (rh * .55, Lh + Lr * .86),
                (rh * .12, Lh + Lr * .98), (0, Lh + Lr)]
        arc = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(prof, prof[1:]))
        pc.lathe(name + " hair", prof, hair, None, segs=16, rot=rot, uvsize=arc)
        pc.lathe(name + " collar", [(rh, Lh - .006), (rh * 1.06, Lh - .005), (rh * 1.06, Lh - .001), (rh * .98, Lh)],
                 M["silk_red"], None, segs=16, rot=rot, uvsize=.03)
    pc.xform(c.objs, M4, parent)


def calligraphy_set(A):
    r = root("calligraphy_set")
    lq = M["lacquer"]
    pc.blk("tray board", (-.13, -.08, 0), (.13, .08, .008), lq, r, bev=.0015, uv=.2)
    for lo, hi in (((-.13, -.08, .006), (.13, -.074, .014)), ((-.13, .074, .006), (.13, .08, .014)),
                   ((-.13, -.074, .006), (-.124, .074, .014)), ((.124, -.074, .006), (.13, .074, .014))):
        pc.blk("tray rim", lo, hi, lq, r, bev=.0012, uv=.2)
    FL = .008
    # inkstone (height-field carving)
    nu, nv = 56, 36
    us = np.linspace(0, 1, nu + 1)
    vs = np.linspace(0, 1, nv + 1)
    hg = inkstone_h(us[None, :], vs[:, None])
    o = pc.relief_grid("inkstone", hg, (IS_W, IS_D), FL + .02, .012, M["slate"], r, z_floor=FL)
    o.location = (-.05, .028, 0)
    pc.quad("ink pool", (-.05 - IS_W / 2 + .026, .028, FL + .02 - .012 * (1 - .3)), (.03, .06), M["ink"], r)
    # ink stick resting across the grinding face
    with pc.Collect() as c:
        pc.prism("ink stick", [(0, 0), (.072, 0), (.066, .009), (0, .009)], -.0085, .0085, M["inkstick"], None,
                 bev=.0006, axis="Y")
        pc.quad("ink stick face", (.032, 0, .0092), (.056, .0148), A.mat, None, A.uv("inkstick"))
    pc.xform(c.objs, Matrix.Translation((.034, .057, FL)) @ Matrix.Rotation(RAD(-8), 4, "Z"), r)
    # celadon water dropper
    dp = [(0, 0), (.011, 0), (.0165, .004), (.0185, .011), (.0172, .017), (.012, .0215), (.0055, .0232), (.0042, .0236),
          (.0038, .0262), (.0028, .027), (0, .027)]
    pc.lathe("water dropper", dp, M["celadon"], r, segs=28, loc=(.088, .006, FL), uvsize=.05)
    pc.rod("dropper spout", (.088 - .014, .0, FL + .015), (.088 - .022, -.004, FL + .019), .0022, M["celadon"], r, verts=10)
    # brush rest (two notches)
    rest = [(-.03, 0), (.03, 0), (.03, .008), (.026, .014), (.024, .0175), (.018, .0135), (.012, .011), (.006, .0135),
            (0, .0178), (-.006, .0135), (-.012, .011), (-.018, .0135), (-.024, .0175), (-.026, .014), (-.03, .008)]
    rest = [(y - .046, z + FL) for y, z in rest]
    pc.prism("brush rest", rest, -.074, -.058, M["walnut"], r, bev=.0012, axis="X")
    for (yb, Lh, Lr, rh, hair, xo) in ((-.058, .17, .036, .0042, M["hair_dark"], .1), (-.034, .148, .03, .0036, M["hair"], .086)):
        Lt = Lh + Lr
        zr = FL + .011 + rh * 1.1
        ze = FL + rh
        xr = -.066
        ang = math.atan2(zr - ze, xo - xr)
        M4 = Matrix.Translation((xo, yb, ze)) @ Matrix.Rotation(ang, 4, "Y") @ Matrix.Rotation(math.pi, 4, "Z")
        brush("brush", Lh, Lr, rh, hair, M4, r)
    return r


def nib_holder_tray(A):
    r = root("nib_holder_tray")
    wd = M["cherry"]
    pc.blk("tray floor", (-.095, -.04, 0), (.095, .04, .004), wd, r, bev=.001, uv=.12)
    for lo, hi in (((-.095, -.04, 0), (.095, -.035, .011)), ((-.095, .035, 0), (.095, .04, .015)),
                   ((-.095, -.035, 0), (-.09, .035, .015)), ((.09, -.035, 0), (.095, .035, .015)),
                   ((-.09, -.0148, 0), (.09, -.0118, .009))):
        pc.blk("tray wall", lo, hi, wd, r, bev=.0012, uv=.12)
    rot = (0, RAD(90), 0)
    # holder 1: maple, cork grip, chrome ferrule, bronze nib
    with pc.Collect() as c:
        pc.lathe("holder body", [(0, 0), (.0022, .0008), (.0034, .005), (.0038, .03), (.0041, .1), (.0044, .104)],
                 M["maple_turned"], None, segs=16, rot=rot, uvsize=.04)
        pc.lathe("holder grip", [(.0044, .104), (.0052, .106), (.0054, .13), (.005, .134)], M["cork"], None, segs=16,
                 rot=rot, uvsize=.03)
        pc.lathe("holder ferrule", [(.005, .134), (.0047, .136), (.0045, .15), (.0037, .153), (.003, .1535)], M["chrome"],
                 None, segs=16, rot=rot, uvsize=.03)
        o = tc.nib("nib", .024, .0056, M["bronze"], None)
        o.location = (.146, 0, -.0016)
    pc.xform(c.objs, Matrix.Translation((-.084, -.002, .004 + .0054)) @ Matrix.Rotation(RAD(1.5), 4, "Z"), r)
    # holder 2: oblique, black, brass flange
    with pc.Collect() as c:
        pc.lathe("oblique body", [(0, 0), (.0025, .001), (.0036, .006), (.0042, .12), (.004, .13), (.0034, .136)],
                 M["black_plastic"], None, segs=16, rot=rot, uvsize=.04)
        pc.blk("oblique flange", (.128, -.0015, -.0012), (.141, .0075, .0012), M["brass"], None, bev=.0004, uv=.02)
        m.cyl("flange clip", (.138, .0072, 0), .0018, .006, M["brass"], None, axis="X", verts=10, bev=0, uv=.02)
        o = tc.nib("nib", .022, .005, M["chrome"], None)
        o.location = (.136, .0072, -.0004)
        o.rotation_euler = (0, 0, RAD(-6))
    pc.xform(c.objs, Matrix.Translation((-.078, .0125, .004 + .0042)) @ Matrix.Rotation(RAD(-2), 4, "Z"), r)
    # holder 3: walnut taper, blued nib
    with pc.Collect() as c:
        pc.lathe("taper body", [(0, 0), (.002, .001), (.0032, .01), (.0042, .09), (.0046, .12), (.0046, .13)], M["walnut_turned"],
                 None, segs=16, rot=rot, uvsize=.04)
        pc.lathe("taper ferrule", [(.0046, .13), (.0042, .132), (.004, .145), (.0031, .148)], M["chrome"], None, segs=16,
                 rot=rot, uvsize=.03)
        o = tc.nib("nib", .021, .0052, M["blued"], None)
        o.location = (.142, 0, -.0014)
    pc.xform(c.objs, Matrix.Translation((-.074, .026, .004 + .0046)) @ Matrix.Rotation(RAD(1), 4, "Z"), r)
    # loose nibs in the front well
    rng = np.random.default_rng(41)
    mats_ = [M["bronze"], M["chrome"], M["blued"], M["bronze"], M["chrome"], M["blued"], M["bronze"]]
    for i, mt in enumerate(mats_):
        with pc.Collect() as c:
            tc.nib("loose nib", .026, .0068, mt, None, arch=.0017)
            m.box("nib slit", (.0212, 0, .00095), (.0098, .0003, .00012), M["well"], None, bev=0, uv=.01)
            m.cyl("nib vent", (.0155, 0, .00148), .0008, .0002, M["well"], None, verts=10, bev=0, uv=.01)
        flip = i % 2
        x = -.078 + i * .022 + rng.uniform(-.003, .003) + (.026 if flip else 0)
        y = -.0255 + rng.uniform(-.003, .003)
        pc.xform(c.objs, Matrix.Translation((x, y, .004)) @ Matrix.Rotation(rng.uniform(-.25, .25) + (math.pi if flip else 0),
                                                                             4, "Z"), r)
    return r


def ornament_card_stack(A):
    r = root("ornament_card_stack")
    W, D, H = .105, .15, .021
    pc.blk("card stack", (-W / 2, -D / 2, 0), (W / 2, D / 2, H), M["edges"], r, bev=.0003, uv=.025)
    pc.quad("top card", (0, 0, H + .0002), (W - .0004, D - .0004), A.mat, r, A.uv("card2"))
    pc.band("kraft band", pc.loop_rect(0, H / 2, W / 2 + .0005, H / 2 + .0005, .0008, 2, "XZ", .052), .0095, (0, 1, 0),
            M["kraft"], r, closed=True)
    for (cx, cy, rz, z, key, mk) in ((.018, -.026, RAD(10), H + .0014, "card3", "card_blush"),
                                     (-.012, -.036, RAD(-8), H + .0024, "card1", "card_cream")):
        with pc.Collect() as c:
            pc.blk("loose card", (-W / 2, -D / 2, -.0006), (W / 2, D / 2, 0), M[mk], None, bev=0, uv=.1)
            pc.quad("loose card print", (0, 0, .0001), (W - .0004, D - .0004), A.mat, None, A.uv(key))
        pc.xform(c.objs, Matrix.Translation((cx, cy, z)) @ Matrix.Rotation(rz, 4, "Z"), r)
    return r


# drafting case layout (metres, base frame) — shared by the velvet wells texture and the instruments
DRAFT_EXT = (-.112, .112, -.05, .05)
DRAFT_CAPS = [(-.096, .024, .074, .024, .0085), (-.068, .003, .068, .003, .0075), (-.101, -.021, .047, -.021, .0065),
              (-.1, -.04, -.036, -.04, .0068), (.0, -.04, .045, -.04, .0058), (.058, -.04, .094, -.04, .0052)]


def leg(name, p0, p1, w0, w1, z0, z1, mat, parent):
    prof = tc.bar_outline([p0, p1], [w0 / 2, w1 / 2])
    return pc.prism(name, prof, z0, z1, mat, parent, bev=.0004, seg=1, uv=.03, axis="Z")


def drafting_set_case(A):
    r = root("drafting_set_case")
    lt, ni = M["leatherette"], M["chrome"]
    W, D, HB, HL = .236, .112, .028, .016
    outer = pc.rounded_rect(W, D, .01, 4)
    inner = pc.rounded_rect(W - .012, D - .012, .005, 4)
    pc.prism("case base", outer, 0, .02, lt, r, bev=.0015, axis="Z")
    tc.contour_ring("case rim", outer, inner, .02, HB, lt, r)
    tc.pquad("velvet bed", (0, 0, .0212), XV, YV, (.224, .1), A.mat, r, A.uv("velvet"))
    pc.blk("gold trim", (-W / 2 + .012, -D / 2 - .0003, .0225), (W / 2 - .012, -D / 2 + .0006, .0235), M["gold"], r, bev=0,
           uv=.03)
    m.box("clasp", (0, -D / 2 - .0012, .0205), (.014, .0024, .012), M["brass"], r, bev=.0006, uv=.03)
    for x in (-.075, .075):
        m.cyl("hinge", (x, D / 2 + .0008, HB), .0024, .022, M["brass"], r, axis="X", verts=12, bev=0, uv=.03)
    # lid, opened ~100°
    with pc.Collect() as c:
        pc.prism("case lid", outer, HB + .0001, HB + HL, lt, None, bev=.0015, axis="Z")
        tc.pquad("lid lining", (0, 0, HB - .0001), XV, -YV, (W - .012, D - .012), A.mat, None, A.uv("satin"))
        m.box("lid catch", (0, -D / 2 - .0012, HB + .006), (.012, .0024, .007), M["brass"], None, bev=.0005, uv=.03)
    hp = Vector((0, D / 2, HB))
    pc.xform(c.objs, Matrix.Translation(hp) @ Matrix.Rotation(RAD(-100), 4, "X") @ Matrix.Translation(-hp), r)
    z = .0205
    # large compass
    leg("compass leg", (-.07, .0265), (.058, .0262), .0058, .0026, z, z + .0038, ni, r)
    leg("compass leg", (-.07, .0215), (.046, .0192), .0058, .0028, z, z + .0038, ni, r)
    m.cyl("compass head", (-.072, .024, z + .0032), .0068, .0064, ni, r, verts=24, bev=.0006, uv=.02)
    pc.rod("compass handle", (-.079, .024, z + .0034), (-.095, .024, z + .0034), .0028, ni, r, verts=12)
    for x in (-.088, -.084):
        m.cyl("knurl ring", (x, .024, z + .0034), .0031, .0012, ni, r, axis="X", verts=12, bev=0, uv=.02)
    m.cyl("leg joint", (-.006, .0262, z + .0042), .0026, .0016, ni, r, verts=12, bev=0, uv=.02)
    pc.rod("needle", (.058, .0262, z + .0019), (.074, .0262, z + .0019), .0006, M["steel"], r, verts=6)
    pc.rod("lead clamp", (.046, .0192, z + .002), (.058, .0186, z + .002), .0021, ni, r, verts=10)
    pc.rod("lead", (.058, .0186, z + .002), (.066, .0184, z + .002), .0009, M["graphite"], r, verts=6)
    m.cyl("clamp screw", (.052, .0167, z + .002), .0013, .002, ni, r, axis="Y", verts=8, bev=0, uv=.02)
    # divider
    leg("divider leg", (-.054, .0045), (.06, .0042), .0052, .002, z, z + .0034, ni, r)
    leg("divider leg", (-.054, .0012), (.06, .0016), .0052, .002, z, z + .0034, ni, r)
    m.cyl("divider head", (-.056, .003, z + .003), .006, .006, ni, r, verts=22, bev=.0005, uv=.02)
    pc.rod("divider handle", (-.062, .003, z + .003), (-.068, .003, z + .003), .0024, ni, r, verts=10)
    for y in (.0042, .0016):
        pc.rod("needle", (.06, y, z + .0017), (.068, y, z + .0017), .0005, M["steel"], r, verts=6)
    # ruling pen
    pc.lathe("ruling pen handle", [(0, 0), (.0025, .001), (.0042, .008), (.0045, .05), (.0040, .07), (.0036, .076)],
             M["ebony"], r, segs=16, loc=(-.101, -.021, z + .0045), rot=(0, RAD(90), 0), uvsize=.04)
    pc.rod("pen ferrule", (-.025, -.021, z + .0045), (-.017, -.021, z + .0045), .0036, ni, r, verts=14)
    for dy in (-.0011, .0011):
        leg("pen blade", (-.018, -.021 + dy * 1.6), (.046, -.021 + dy * .25), .0034, .0009, z + .0024, z + .0034, M["steel"], r)
    m.cyl("pen screw", (.024, -.021, z + .0036), .0012, .009, ni, r, axis="Y", verts=8, bev=0, uv=.02)
    m.cyl("pen screw head", (.024, -.0262, z + .0036), .0027, .0018, ni, r, axis="Y", verts=12, bev=0, uv=.02)
    # bow compass
    m.torus("bow spring", (-.096, -.04, z + .0011), .0036, .0011, ni, r, axis="Z", seg=20)
    leg("bow leg", (-.093, -.0388), (-.04, -.0382), .0034, .0018, z, z + .003, ni, r)
    leg("bow leg", (-.093, -.0412), (-.042, -.0425), .0034, .0018, z, z + .003, ni, r)
    pc.rod("bow screw", (-.07, -.035, z + .0018), (-.07, -.0455, z + .0018), .0008, ni, r, verts=6)
    m.cyl("bow nut", (-.07, -.0352, z + .0018), .0024, .0012, ni, r, axis="Y", verts=12, bev=0, uv=.02)
    # lead tube + key
    pc.rod("lead tube", (.004, -.04, z + .0042), (.041, -.04, z + .0042), .0040, M["black_plastic"], r, verts=14)
    for x in (.002, .043):
        m.cyl("tube cap", (x, -.04, z + .0042), .0043, .005, ni, r, axis="X", verts=14, bev=.0004, uv=.02)
    leg("spare key", (.062, -.04), (.092, -.04), .0042, .0032, z, z + .0016, M["steel"], r)
    m.cyl("key bow", (.06, -.04, z + .0008), .0045, .0016, M["steel"], r, verts=14, bev=0, uv=.02)
    return r


def linen_tester(A):
    """Folding linen tester, opened: black base frame with mm scales, back leaf with window, lens plate on top."""
    r = root("linen_tester")
    en, ch = M["black_plastic"], M["chrome"]
    hb, ha, T = .0235, .0128, .0018
    for lo, hi in (((-hb, -hb, 0), (hb, -ha, T)), ((-hb, ha, 0), (hb, hb, T)),
                   ((-hb, -ha, 0), (-ha, ha, T)), ((ha, -ha, 0), (hb, ha, T))):
        pc.blk("base frame", lo, hi, en, r, bev=.0005, uv=.03)
    pc.quad("scale strip", (0, -ha - .0026, T + .00005), (.0256, .0042), A.mat, r, A.uv("tester_scale"))
    pc.quad("scale strip", (-ha - .0026, 0, T + .00005), (.0256, .0042), A.mat, r, A.uv("tester_scale"),
            rot=(0, 0, RAD(-90)))
    ZT = .048
    yb = hb + .0012
    # hinge knuckles (alternating leaves) at the base and under the lens plate
    for zz in (T * .5 + .0004, ZT + T * .5):
        for k, x in enumerate((-.0175, -.0105, -.0035, .0035, .0105, .0175)):
            m.cyl("hinge knuckle", (x, yb, zz), .0016, .0066, ch, r, axis="X", verts=12, bev=.0003, uv=.02)
        pc.rod("hinge pin", (-.0215, yb, zz), (.0215, yb, zz), .0007, ch, r, verts=8)
    lw = .0012
    for lo, hi in (((-.0205, yb - lw / 2, .0016), (-.0135, yb + lw / 2, ZT)), ((.0135, yb - lw / 2, .0016), (.0205, yb + lw / 2, ZT)),
                   ((-.0135, yb - lw / 2, .0016), (.0135, yb + lw / 2, .009)),
                   ((-.0135, yb - lw / 2, ZT - .0075), (.0135, yb + lw / 2, ZT))):
        pc.blk("back leaf", lo, hi, en, r, bev=.0003, uv=.03)
    tc.square_ring("lens plate", hb, .0132, ZT + .0002, ZT + .0002 + T, en, r)
    m.torus("lens bezel", (0, 0, ZT + T + .0004), .0134, .0010, ch, r, seg=36)
    m.torus("lens bezel", (0, 0, ZT - .0001), .0134, .0007, ch, r, seg=36)
    pc.lathe("lens", [(0, -.0018), (.008, -.0013), (.0131, -.0003), (.0134, .0), (.0131, .0003), (.008, .0013),
                      (0, .0018)], M["glass"], r, segs=36, loc=(0, 0, ZT + .001), uvsize=.03)
    for x, y in ((-.019, -.019), (.019, -.019), (-.019, .019), (.019, .019)):
        m.cyl("plate rivet", (x, y, ZT + .0002 + T), .0011, .0005, ch, r, verts=10, bev=0, uv=.02)
    return r


def wood_type_numeral_7(A):
    r = root("wood_type_numeral_7")
    rel = pc.text_relief("numeral relief", "7", .085, .0028, M["inked"], M["eg_pear"], None, "sans", 0.0, True, 3)
    xs = [vv.co.x for vv in rel.data.vertices]
    ys = [vv.co.y for vv in rel.data.vertices]
    gw, gh = max(xs) - min(xs), max(ys) - min(ys)
    BW, BH, T = gw + .014, gh + .014, .0233 - .0028
    pc.blk("type block", (-BW / 2, -T / 2, 0), (BW / 2, T / 2, BH), M["pear"], r, bev=.0015, uv=.06)
    pc.face_quad("end grain face", (0, -T / 2 - .0002, BH / 2), (BW - .003, BH - .003), "-Y", M["eg_pear"], r)
    pc.face_quad("end grain back", (0, T / 2 + .0002, BH / 2), (BW - .003, BH - .003), "+Y", M["eg_pear"], r)
    pc.xform([rel], Matrix.Translation((0, -T / 2, BH / 2)) @ Matrix.Rotation(RAD(90), 4, "X"), r)
    return r


# ================================================================ decals, manifest, main

def place_decals(D):
    pr = PRESS_DECAL["root"]
    a0, b0, a1, b1 = PRESS_DECAL["box"]
    side_decal("frame lining", D, "press_frame", a0, b0, a1, b1, .097, 1, pr)
    side_decal("frame lining", D, "press_frame", a0, b0, a1, b1, -.097, -1, pr)
    er = EMB_DECAL["root"]
    a0, b0, a1, b1 = EMB_DECAL["box"]
    side_decal("frame lining", D, "emb_frame", a0, b0, a1, b1, .016, 1, er)
    side_decal("frame lining", D, "emb_frame", a0, b0, a1, b1, -.016, -1, er)
    c0, d0, c1, d1 = EMB_DECAL["bbox"]
    tc.pquad("base lining", ((c0 + c1) / 2, (d0 + d1) / 2, .0123), XV, YV, (c1 - c0, d1 - d0), D.mat, er, D.uv("emb_base"))


DETAILS = [  # (variant, look-at (root space), camera (root space), lens, tag)
    ("numbering_machine", (0, -.012, .03), (.025, -.13, .075), 70, "wheels"),
    ("platen_press_small", (0, .07, .15), (.05, -.30, .34), 55, "forme"),
    ("chase_lockup", (0, 0, .02), (.03, -.17, .26), 55, "forme"),
    ("embossing_seal", (0, -.055, .028), (.06, -.17, .09), 60, "dies"),
    ("galley_tray", (-.05, .02, .025), (-.02, -.14, .2), 55, "page"),
]


def detail_shots():
    s = pc.studio(20)
    tops = [o for o in s.objects if o.parent is None and o.type == "EMPTY"]
    for v, look, cam, lens, tag in DETAILS:
        rn = f"{K}.{v}"
        for t in tops:
            for o in [t, *t.children_recursive]:
                o.hide_render = t.name != rn
        rt = bpy.data.objects[rn]
        pc.shot(pc.PREV / f"{KIT}__{v}_{tag}.png", rt.matrix_world @ Vector(look), rt.matrix_world @ Vector(cam), lens,
                (800, 640), 20)
    for t in tops:
        for o in [t, *t.children_recursive]:
            o.hide_render = False


def clip(v, action, trigger, label):
    return {"name": f"{K}.{v}:{action}", "trigger": trigger, "label": label}


SH = ["shelf", "counter", "table"]
SPECS = [
    ("platen_press_small", "hero", "탁상 활판 인쇄기", ["counter", "table", "shelf"], [("pull", "click", "손잡이 당기기")]),
    ("embossing_seal", "hero", "엠보싱 도장기", SH, [("press", "click", "레버 누르기")]),
    ("numbering_machine", "hero", "넘버링기", SH, [("press", "click", "누르기")]),
    ("chase_lockup", "item", "판틀에 짠 조판", SH, []),
    ("galley_tray", "item", "황동 조판 트레이", SH, []),
    ("lead_type_bundle", "item", "묶은 금속 활자", SH, []),
    ("quoin_key_set", "item", "쿼인과 열쇠", SH, []),
    ("ribbon_tins", "item", "타자기 리본 깡통", SH, []),
    ("calligraphy_set", "item", "서예 도구 세트", SH, []),
    ("nib_holder_tray", "item", "펜대 트레이", SH, []),
    ("ornament_card_stack", "item", "장식 활판 카드 묶음", SH, []),
    ("drafting_set_case", "item", "제도기 케이스", SH, []),
    ("linen_tester", "item", "접이식 확대경", SH, []),
    ("wood_type_numeral_7", "item", "나무 활자 7", SH, []),
]
HEROES = [f"{K}.{s[0]}" for s in SPECS if s[1] == "hero"]


def main():
    a = pc.args()
    m.reset()
    bpy.context.scene.render.fps = 30  # clips are authored at 30 fps (CONTRACT)
    tc.load_fonts()
    A = build_atlas()
    mats()
    D = tc.DecalAtlas("type b gold lining decal", 1024, 512)
    builders = {"platen_press_small": lambda: platen_press_small(A, D), "embossing_seal": lambda: embossing_seal(A, D)}
    roots, man = [], {}
    for v, role, label, disp, clips in SPECS:
        fn = builders.get(v) or (lambda v=v: globals()[v](A))
        roots.append(fn())
    D.material(np.random.default_rng(77))
    place_decals(D)
    for (v, role, label, disp, clips), rt in zip(SPECS, roots):
        pc.finalize(rt)
        e = {"label": label, "role": role, "display": disp, "tris": pc.tris(rt)}
        if clips:
            e["clips"] = [clip(v, *c) for c in clips]
        man[rt.name] = e
    snap = pc.snapshot_parts()
    manifest, step, cols = m.export(KIT, roots, man, meta={"feature": "type", "supplements": "props_type"})
    pc.restore_parts(snap)
    for v in manifest["variants"]:
        print(f"VAR {v['node']:<34} {v['role']:<5} tris={v['tris']:>6} size={v['size']} parts={len(v['parts'])}")
    if "sheet" in a:
        pc.sheet(KIT, [rt.name for rt in roots], cols=5, cell=(420, 340), samples=14)
    if "close" in a:
        pc.closeups(KIT, HEROES, res=(900, 720), samples=20)
    if "items" in a:
        pc.closeups(KIT, [rt.name for rt in roots if rt.name not in HEROES], res=(800, 640), samples=16)
    if "detail" in a:
        detail_shots()
    only = [x[5:].split(",") for x in a if x.startswith("only=")]
    if only:
        pc.closeups(KIT, [f"{K}.{v}" for v in only[0]], res=(800, 640), samples=16)
    if "open" in a:
        pc.set_frame_pose(20)
        pc.closeups(KIT, HEROES, res=(800, 640), samples=16, suffix="_anim")
        pc.set_frame_pose(1)
    if "preview" in a:
        bpy.context.scene.frame_set(1)
        m.preview(KIT, step, cols, res=(1400, 900), samples=16)


main()
