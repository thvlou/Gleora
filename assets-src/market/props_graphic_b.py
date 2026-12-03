"""GRAPHIC 보조 키트 — 인쇄소·화방 물건 8종 (props_graphic_b, ITEMS_B.md 3단계).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_graphic_b.py [-- only=paper_cutter,light_box nosheet nopreview]

- 기존 props_graphic 과 같은 세계: 같은 기계 녹색 도장(print_paint), 브러시 강철, 원목, 종이 프리셋.
- 인쇄면(재단기 눈금판, 커팅 매트, 스프레이 캔 흘러내림, 드럼 망사, 필름)은 numpy 로 그린 아틀라스.
  글자는 숫자만 쓴다 (단어·상표 없음).
- hero 2종: 종이 재단기(칼날 내리기, click), 라이트 박스(불 켜기, toggle).
- 출력: src/assets/market/props_graphic_b.glb/.json, blend/props_graphic_b.blend, previews/props_graphic_b*.png
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402
import webui_common as wu  # noqa: E402
import props_b_common_guw as cg  # noqa: E402
from print_common import P, F, put_text, fill_rect, blend  # noqa: E402

KIT, K, PRE = "props_graphic_b", "GRAPHIC", "graphic b "
RAD = math.radians

RED = (.80, .13, .08)
BLACK = (.07, .07, .075)
BLUE = (.10, .24, .58)
YEL = (.96, .76, .16)
CREAM = (.94, .92, .86)
PINK = (.94, .27, .55)


def frect(h, w, cells, rng, octv=4, sx=1, sy=1):
    n = max(h, w)
    return m.fbm(n, cells, rng, octv, sx, sy)[:h, :w]


def canvas(img, rough=None):
    h, w = img.shape[:2]
    return wu.Canvas(img, rough if rough is not None else np.zeros((h, w)), np.zeros((h, w)))


# ================================================================ printed / painted surfaces (numbers only)

def d_cutter_grid(rng, W=512, H=388, GW=.37):
    img = pc.paper_base(H, W, (.95, .95, .92), rng, .03, .04)
    cv = canvas(img)
    cm = W / GW * .01
    blue, red = (.15, .33, .62), (.74, .16, .10)
    x0, y0 = W - 4, 4          # zero corner = cutting edge (right) × fence (top)
    i = 0
    while x0 - i * cm > 20:
        x = x0 - i * cm
        maj = i % 5 == 0
        cv.rect(x - (.7 if maj else .35), y0, x + (.7 if maj else .35), H - 15, blue, .8 if maj else .4)
        if i % 2 == 0 and i:
            put_text(img, str(i), x, H - 4, 9, blue, "bold", "center", .85)
        i += 1
    j = 0
    while y0 + j * cm < H - 15:
        y = y0 + j * cm
        maj = j % 5 == 0
        cv.rect(20, y - (.7 if maj else .35), x0, y + (.7 if maj else .35), blue, .8 if maj else .4)
        if j % 2 == 0 and j:
            put_text(img, str(j), 17, y + 3.5, 9, blue, "bold", "right", .85)
        j += 1
    # paper-size outlines anchored at the zero corner (dashed red)
    for pw, ph in ((.105, .148), (.148, .21), (.21, .297)):
        xa, yb = x0 - pw * 100 * cm, y0 + ph * 100 * cm
        for t in np.arange(y0, min(yb, H - 15), 7):
            cv.rect(xa - .6, t, xa + .6, min(t + 4, yb), red, .75)
        if yb < H - 15:
            for t in np.arange(xa, x0, 7):
                cv.rect(t, yb - .6, min(t + 4, x0), yb + .6, red, .75)
    for t in np.arange(0, 330, 6):      # 45° guide from the zero corner
        cv.line(x0 - t, y0 + t, x0 - t - 3, y0 + t + 3, 1.0, red, .55)
    xs = np.mgrid[0:H, 0:W][1] / W
    g = m._smooth(frect(H, W, 5, rng), .5, .85) * xs ** 3
    img *= (1 - .3 * g[..., None])
    for _ in range(45):                  # blade scuffs along the cutting edge
        x, y, ln = W - rng.uniform(3, 50), rng.uniform(0, H), rng.uniform(10, 70)
        cv.line(x, y, x + rng.uniform(-2, 2), y + ln, .7, (.55, .55, .55), .3)
    return pc.ink_texture(img, rng, .05)


def d_cut_poster(rng, W=240, H=320):
    img = pc.paper_base(H, W, (.97, .88, .62), rng, .05, .08)
    dots = pc.halftone(H, W, 6.5, lambda cx, cy: np.clip(1.15 - cy / H * 1.3, 0, 1), .3)
    blend(img, dots * pc.disc_mask(H, W, W * .56, H * .36, W * .36), RED, .95)
    blend(img, pc.poly_mask(H, W, [(0, H * .58), (W, H * .40), (W, H * .50), (0, H * .68)]), (.98, .97, .93), .9)
    fill_rect(img, W * .08, H * .74, W * .92, H * .755, BLACK)
    fill_rect(img, 0, H * .84, W, H * .90, BLUE)
    put_text(img, "07", W * .08, H * .70, H * .19, BLACK, "bold")
    put_text(img, "1968", W * .92, H * .96, H * .035, BLACK, "mono", "right")
    return pc.ink_texture(img, rng, .08)


def d_mat(rng, W=512, H=352, MW=.32):
    img = np.ones((H, W, 3)) * np.array((.085, .30, .225))
    img *= (.9 + .16 * frect(H, W, 6, rng))[..., None]
    cv = canvas(img)
    cm = W / MW * .01
    ln = (.62, .80, .70)
    nx, ny = int(W / cm) - 2, int(H / cm) - 2
    gx0, gy0 = (W - nx * cm) / 2, (H - ny * cm) / 2
    for i in range(nx + 1):
        x = gx0 + i * cm
        maj = i % 5 == 0
        cv.rect(x - (.65 if maj else .32), gy0, x + (.65 if maj else .32), gy0 + ny * cm, ln, .8 if maj else .42)
        if i % 2 == 0:
            put_text(img, str(i), x, gy0 - 3, 7, ln, "bold", "center", .8)
    for j in range(ny + 1):
        y = gy0 + j * cm
        maj = j % 5 == 0
        cv.rect(gx0, y - (.65 if maj else .32), gx0 + nx * cm, y + (.65 if maj else .32), ln, .8 if maj else .42)
        if j % 2 == 0:
            put_text(img, str(ny - j), gx0 - 3, y + 2.5, 7, ln, "bold", "right", .8)
    ox, oy = gx0, gy0 + ny * cm
    for ang in (30, 45, 60):
        a = math.radians(ang)
        L = min(nx * cm / math.cos(a), ny * cm / math.sin(a))
        for t in np.arange(0, L, 7):
            cv.line(ox + t * math.cos(a), oy - t * math.sin(a), ox + (t + 4) * math.cos(a), oy - (t + 4) * math.sin(a),
                    .8, ln, .45)
    for rr in (5 * cm, 10 * cm):
        cv.arc(ox, oy, rr, 0, 90, .8, ln)
    for _ in range(150):                 # knife cuts (mostly along the grid)
        x, y = rng.uniform(gx0, gx0 + nx * cm), rng.uniform(gy0, gy0 + ny * cm)
        L = rng.uniform(8, 90)
        k = rng.integers(0, 4)
        dx, dy = [(1, 0), (0, 1), (.7, .7), (rng.uniform(-1, 1), rng.uniform(-1, 1))][k]
        cv.line(x, y, x + dx * L, y + dy * L, .55, (.30, .52, .42), .55)
    st = m._smooth(frect(H, W, 4, rng), .6, .8)
    img *= (1 - .22 * st[..., None])
    return img


def d_can(rng, col, W=256, H=320):
    img = np.ones((H, W, 3)) * np.array(col)
    img *= (.93 + .1 * frect(H, W, 5, rng))[..., None]
    rough = np.full((H, W), .36)
    cv = canvas(img, rough)
    mist = m._smooth(frect(H, W, 30, rng, 2), .55, .75) * (1 - np.mgrid[0:H, 0:W][0] / (H * .25)).clip(0, 1)
    img[:] = img * (1 - .25 * mist[..., None])
    for _ in range(int(rng.integers(8, 13))):
        x, L, wd = rng.uniform(0, W), rng.uniform(.06, .5) * H, rng.uniform(1.6, 3.8)
        dk = tuple(np.array(col) * .74)
        cv.rect(x - wd / 2, 0, x + wd / 2, L, dk, .92, rough=.16)
        cv.disk(x, L, wd * .78, dk, .92, rough=.16)
    for _ in range(22):
        x, y = rng.uniform(0, W), rng.uniform(H * .2, H)
        a = rng.uniform(-.5, .5)
        L = rng.uniform(4, 22)
        cv.line(x, y, x + math.cos(a) * L, y + math.sin(a) * L, .9, (.70, .70, .67), .7, rough=.3)
    g = (np.mgrid[0:H, 0:W][0] / H) ** 8
    img *= (1 - .45 * g[..., None])
    return img, rough


def d_drum(rng, W=512, H=368):
    img = np.ones((H, W, 3)) * np.array((.05, .05, .055))
    i, j = np.arange(W), np.arange(H)
    weave = ((i[None, :] % 3 == 0) | (j[:, None] % 3 == 0)).astype(float)
    img *= (1 + 1.1 * weave)[..., None]
    ys, xs = np.mgrid[0:H, 0:W]
    area = m._smooth(np.minimum.reduce([ys - H * .12, H * .88 - ys, xs - W * .08, W * .86 - xs]) / 14, 0, 1)
    ink = np.clip(m._smooth(frect(H, W, 5, rng), .36, .55) + .5 * pc.halftone(H, W, 7, lambda cx, cy:
                  np.clip(.8 - cy / H * .5, 0, 1), .5), 0, 1) * area
    pink = np.array(PINK) * (.7 + .3 * weave)[..., None]
    img = img * (1 - ink[..., None] * .85) + pink * ink[..., None] * .85
    band = ((ys < 22) | (ys > H - 22)).astype(float)
    steel = np.ones((H, W, 3)) * .5 * (.85 + .2 * frect(H, W, 40, rng, 2, sx=6, sy=.2))[..., None]
    img = img * (1 - band[..., None]) + steel * band[..., None]
    rough = .48 - .2 * ink - .15 * band
    return img, rough


def d_riso_label(rng, S=128):
    img = np.ones((S, S, 3)) * np.array((.08, .08, .08))
    blend(img, pc.disc_mask(S, S, S / 2, S / 2, S * .47), PINK)
    blend(img, pc.ring_mask(S, S, S / 2, S / 2, S * .36, S * .40), (.97, .95, .92))
    put_text(img, "26", S / 2, S * .62, S * .32, (.97, .95, .92), "bold", "center")
    for k in range(3):
        a = k * 2 * math.pi / 3 - math.pi / 2
        cx, cy = S / 2 + math.cos(a) * S * .43, S / 2 + math.sin(a) * S * .43
        blend(img, pc.disc_mask(S, S, cx, cy, 2.5), (.97, .95, .92))
    return pc.ink_texture(img, rng, .06)


def d_trans(rng, W=384, H=308):
    """Backlit colour transparency (8×10 sheet): returned as the 'on' (transmitted) colours."""
    ys, xs = np.mgrid[0:H, 0:W]
    img = m._mix(m._col((.50, .82, .95)), m._col((.98, .97, .92)), (ys / H) ** .8)
    blend(img, pc.poly_mask(H, W, [(0, H * .70), (W, H * .45), (W, H * .58), (0, H * .83)]), (.99, .84, .12), .92)
    dots = pc.halftone(H, W, 6, lambda cx, cy: np.clip(1 - np.sqrt((cx - W * .36) ** 2 + (cy - H * .42) ** 2) /
                                                      (H * .36), 0, 1) * .95 + .05, .4)
    blend(img, dots * pc.disc_mask(H, W, W * .36, H * .42, H * .31), (.88, .12, .52), .95)
    fill_rect(img, W * .60, H * .60, W * .86, H * .84, (.10, .18, .45))
    blend(img, pc.disc_mask(H, W, W * .73, H * .72, H * .07), (.98, .97, .92))
    cv = canvas(img)
    for k, c in enumerate([(0, .62, .88), (.88, .10, .55), (.98, .9, .1), (.05, .05, .05), (.55, .55, .55),
                           (.85, .3, .1)]):
        cv.rect(W * .56 + k * 15, 16, W * .56 + k * 15 + 13, 27, c)
    for (cx, cy) in ((24, 24), (W - 24, H - 24), (24, H - 24)):
        cv.disk(cx, cy, 6, (.05, .05, .05), r_in=4.6)
        cv.line(cx - 10, cy, cx + 10, cy, 1.1, (.05, .05, .05))
        cv.line(cx, cy - 10, cx, cy + 10, 1.1, (.05, .05, .05))
    b = 9
    img[:b] = .02; img[-b:] = .02; img[:, :b] = .02; img[:, -b:] = .02
    for k in range(3):                    # notch code
        cv.rect(W - 40 + k * 9, 0, W - 36 + k * 9, 5, (.97, .97, .95))
    put_text(img, "045", 40, H - 1.5, 8, (.92, .92, .9), "mono")
    put_text(img, "4", W - 30, H - 1.5, 8, (.92, .92, .9), "mono")
    return img


def d_strip(rng, W=512, H=72):
    """35 mm colour negative strip (transmitted colours)."""
    base = np.array((.86, .50, .26))
    img = np.ones((H, W, 3)) * base
    for f in range(6):
        x0 = 8 + f * 83
        fh, fw = 49, 75
        ys, xs = np.mgrid[0:fh, 0:fw] / np.array([fh, fw])[:, None, None]
        k = f % 3
        if k == 0:
            pos = m._mix(m._col((.45, .65, .9)), m._col((.25, .45, .2)), (ys > .6).astype(float))
            blend(pos, pc.disc_mask(fh, fw, fw * .7, fh * .3, 7), (.98, .9, .6))
        elif k == 1:
            pos = np.ones((fh, fw, 3)) * np.array((.85, .82, .75))
            blend(pos, pc.poly_mask(fh, fw, [(fw * .2, fh), (fw * .45, fh * .2), (fw * .7, fh)]), (.75, .2, .15))
        else:
            pos = m._mix(m._col((.9, .85, .7)), m._col((.2, .25, .4)), xs)
            blend(pos, pc.disc_mask(fh, fw, fw * .35, fh * .55, 13), (.95, .95, .9))
        neg = (1 - pos * .85) * base * 1.05
        img[11:11 + fh, x0:x0 + fw] = neg
    holes = np.zeros((H, W))
    cv = canvas(img)
    for k in range(int(W / 9.5)):
        x = 3 + k * 9.5
        for y0 in (3, H - 8):
            holes[y0:y0 + 5, int(x):int(x) + 6] = 1
    for f in range(6):
        x = 8 + f * 83 + 37
        cv.line(x - 3, 66.5, x + 3, 66.5, 1, (.55, .25, .1))
    return img, holes


def d_blade(rng, base, ink, W=512, H=48):
    img = np.ones((H, W, 3)) * np.array(base)
    img *= (.88 + .16 * frect(H, W, 8, rng))[..., None]
    yy = np.mgrid[0:H, 0:W][0] / H
    streak = frect(H, W, 6, rng, 3, sx=4, sy=.25)
    inkm = np.clip(m._smooth(yy + .25 * (streak - .5), .72, .97), 0, 1)
    img = img * (1 - inkm[..., None]) + np.array(ink) * inkm[..., None]
    return img, .72 - .5 * inkm


def build_atlas():
    rng = np.random.default_rng(71)
    A = pc.Atlas("graphic b print atlas", 2048, 1024)
    A.put("cutter_grid", d_cutter_grid(rng), .55)
    A.put("mat", d_mat(rng), .62)
    alb, rough = d_drum(rng)
    A.put("drum", alb, rough)
    A.put("cut_poster", d_cut_poster(rng), .85)
    for k, col in enumerate(((.70, .06, .04), (.06, .17, .50), (.90, .64, .05))):
        alb, rough = d_can(rng, col)  # noqa
        A.put(f"can{k}", alb, rough)
    tr = d_trans(rng)
    A.put("trans_off", .03 + .40 * tr * np.array((.9, .9, .88)), .18)
    st, holes = d_strip(rng)
    off = .03 + .38 * st * np.array((.9, .9, .88))
    off = off * (1 - holes[..., None]) + np.array((.40, .41, .41)) * holes[..., None]
    A.put("strip_off", off, .2)
    A.put("riso_label", d_riso_label(rng), .4)
    alb, rough = d_blade(rng, (.62, .36, .10), (.62, .06, .04))
    A.put("blade_or", alb, rough)
    alb, rough = d_blade(rng, (.13, .42, .26), (.04, .04, .05))
    A.put("blade_gr", alb, rough)
    A.material()
    # backlit versions of the films (emissive) — shown only while the lamp is on
    G = pc.Atlas("graphic b film glow", 512, 384, (0, 0, 0))
    G.put("trans_on", tr * .95 + .03)
    on = st * (1 - holes[..., None]) + np.ones(3) * holes[..., None]
    G.put("strip_on", on)
    G.mat = cg.img_mat("graphic b film glow", G.img, rough=.15, emission=1.5)
    return A, G


def d_ruler(rng, W, H, length, px):
    img = np.ones((H, W, 3)) * .58
    img *= (.9 + .14 * frect(H, W, 40, rng, 2, sx=8, sy=.1))[..., None]
    rough = np.full((H, W), .28)
    cv = canvas(img, rough)
    mm = W / (length * 1000)
    x0 = 4
    k = 0
    dark = (.08, .08, .085)
    while x0 + k * mm < W - 3:
        x = x0 + k * mm
        L = H * (.42 if k % 10 == 0 else .3 if k % 5 == 0 else .18)
        cv.rect(x - .38, 0, x + .38, L, dark, .95, rough=.65)
        if k % 10 == 0:
            put_text(img, str(k // 10), x + (1.5 if k == 0 else 0), H * .42 + px + 1, px, dark, "bold",
                     "left" if k == 0 else "center")
        k += 1
    return img, rough


def build_metal_atlas():
    rng = np.random.default_rng(72)
    A = pc.Atlas("graphic b metal print", 1024, 128, (.58, .58, .58))
    alb, rough = d_ruler(rng, 1024, 56, .30, 13)
    A.put("ruler_steel", alb, rough)
    alb, rough = d_ruler(rng, 1024, 36, .36, 9)
    A.put("ruler_cut", alb, rough)
    A.mat = pc.arrays_mat("graphic b metal print", A.img, A.rough, metallic=1.0)
    return A


def build_film_atlas():
    """Halftone litho films: RGBA, alpha MASK (black / rubylith opaque, clear base cut out)."""
    rng = np.random.default_rng(73)
    S = 1024
    alb = np.ones((S, S, 3)) * np.array((.025, .025, .03))
    alpha = np.zeros((S, S))
    rects = {}
    W, H = 400, 506
    for k in range(4):
        ox, oy = (k % 2) * 512 + 56, (k // 2) * 512 + 3
        a = np.zeros((H, W))
        col = np.ones((H, W, 3)) * np.array((.025, .025, .03))
        ys, xs = np.mgrid[0:H, 0:W]
        if k == 0:      # coarse positive: sun disc + graded bars
            dots = pc.halftone(H, W, 10, lambda cx, cy: np.clip(1 - np.sqrt((cx - W * .5) ** 2 + (cy - H * .34) ** 2)
                                                               / (W * .36), 0, 1), .26)
            a = np.maximum(a, dots * pc.disc_mask(H, W, W * .5, H * .34, W * .36))
            for b in range(4):
                y0 = H * (.64 + b * .07)
                bar = pc.halftone(H, W, 8, lambda cx, cy, b=b: np.clip(cx / W * (1 - b * .2), 0, 1), .26)
                a = np.maximum(a, bar * ((ys > y0) & (ys < y0 + H * .05)))
        elif k == 1:    # rubylith masking film with cut windows
            col[:] = (.62, .06, .04)
            a[:] = 1
            win = np.maximum.reduce([pc.disc_mask(H, W, W * .35, H * .32, W * .2),
                                     pc.poly_mask(H, W, [(W * .55, H * .2), (W * .88, H * .2), (W * .88, H * .55),
                                                         (W * .55, H * .55)]),
                                     pc.poly_mask(H, W, [(W * .14, H * .62), (W * .86, H * .62), (W * .86, H * .7),
                                                         (W * .14, H * .7)])])
            a = a * (1 - win)
            a[:30] = 0; a[-30:] = 0; a[:, :26] = 0; a[:, -26:] = 0
        elif k == 2:    # fine photo halftone
            v = np.clip(.25 + .55 * frect(H, W, 3, rng, 5) + .3 * (ys / H > .58) - .25 * pc.disc_mask(H, W, W * .7, H * .3,
                                                                                                    W * .12, 30), 0, 1)
            dots = pc.halftone(H, W, 5.2, lambda cx, cy: v[np.clip(cy.astype(int), 0, H - 1),
                                                           np.clip(cx.astype(int), 0, W - 1)], .78)
            box = (xs > W * .08) & (xs < W * .92) & (ys > H * .1) & (ys < H * .86)
            a = np.maximum(a, dots * box)
        else:           # negative: solid black with clear dots
            dots = pc.halftone(H, W, 9, lambda cx, cy: np.clip(.15 + .7 * np.abs(np.sin(cx / W * 5) *
                                                                                   np.cos(cy / H * 4)), 0, 1), .26)
            box = (xs > W * .1) & (xs < W * .9) & (ys > H * .12) & (ys < H * .82)
            a = np.where(box, 1 - dots, 1.0)
            a[:14] = 0; a[-14:] = 0; a[:, :12] = 0; a[:, -12:] = 0
        m3 = np.zeros((H, W, 3))
        cv = canvas(m3)
        for (cx, cy) in ((W / 2, 16), (W / 2, H - 16)):
            cv.disk(cx, cy, 6, (1, 1, 1), r_in=4.4)
            cv.line(cx - 11, cy, cx + 11, cy, 1.1, (1, 1, 1))
            cv.line(cx, cy - 11, cx, cy + 11, 1.1, (1, 1, 1))
        for (cx, cy, sx, sy) in ((18, 30, 1, 1), (W - 18, 30, -1, 1), (18, H - 30, 1, -1), (W - 18, H - 30, -1, -1)):
            cv.line(cx - sx * 12, cy, cx - sx * 2, cy, 1.0, (1, 1, 1))
            cv.line(cx, cy - sy * 12, cx, cy - sy * 2, 1.0, (1, 1, 1))
        put_text(m3, ["65", "R2", "150", "85"][k] if k != 1 else "02", W - 22, H - 6, 10, (1, 1, 1), "mono", "right")
        if k == 1:
            a = np.clip(a - m3[..., 0], 0, 1)
        else:
            a = np.maximum(a, m3[..., 0])
        alb[oy:oy + H, ox:ox + W] = col
        alpha[oy:oy + H, ox:ox + W] = a
        rects[k] = ((ox + .5) / S, 1 - (oy + H - .5) / S, (ox + W - .5) / S, 1 - (oy + .5) / S)
    mat = cg.img_mat("graphic b litho film", alb, rough=.12, alpha=alpha)
    return mat, rects


def build_tick_mat():
    """Graduation ticks for the set squares (alpha MASK). Rows: 13.2 cm, 14.3 cm (ticks at the row bottom),
    13.2 cm with ticks at the row top (for legs whose quad is turned 90°)."""
    W, H = 1024, 96
    m3 = np.zeros((H, W, 3))
    cv = canvas(m3)
    rects = {}
    for row, (L, top) in enumerate(((.132, False), (.143, False), (.132, True))):
        y0 = row * 32
        yb = y0 + 31                       # ticks start at the plastic's edge
        mm = (W - 12) / (L * 1000)
        for k in range(int(L * 1000) + 1):
            x = 6 + k * mm
            t = 12 if k % 10 == 0 else 8 if k % 5 == 0 else 5
            if top:
                cv.rect(x - .45, y0 + 1, x + .45, y0 + 1 + t, (1, 1, 1))
            else:
                cv.rect(x - .45, yb - t, x + .45, yb, (1, 1, 1))
            if k % 10 == 0 and k:
                put_text(m3, str(k // 10), x, y0 + 26 if top else yb - 14, 10, (1, 1, 1), "bold", "center")
        rects[row] = ((0 + .5) / W, 1 - (y0 + 32 - .5) / H, (W - .5) / W, 1 - (y0 + .5) / H)
    alb = np.ones((H, W, 3)) * np.array((.03, .03, .035))
    return cg.img_mat("graphic b scale ticks", alb, rough=.4, alpha=m3[..., 0]), rects


# ================================================================ materials

M = {}


def mats():
    M["iron"] = P("graphic b machine green", "print_paint", (.13, .21, .18), 512, 111, normal=.5)
    M["iron_black"] = P("graphic b black iron", "print_paint", (.045, .045, .045), 256, 112, normal=.5)
    M["steel"] = P("graphic b steel", "brushed", (.66, .66, .64), 256, 113, metallic=1, normal=.3)
    M["blade"] = P("graphic b blade steel", "brushed", (.76, .76, .74), 256, 114, metallic=1, normal=.2)
    M["chrome"] = P("graphic b chrome", "chrome", (.74, .74, .72), 256, 115, metallic=1, normal=.3)
    M["alu"] = P("graphic b aluminium", "brushed", (.80, .80, .78), 256, 116, metallic=1, normal=.25)
    M["knurl"] = P("graphic b knurled aluminium", "wu_hammertone", (.70, .70, .68), 128, 130, metallic=1, normal=.9)
    M["brass"] = P("graphic b brass", "brass", None, 256, 117, metallic=1, normal=.3)
    M["wood"] = P("graphic b wood", "wood", (.56, .40, .24), 512, 118, normal=.5)
    M["wood_dark"] = P("graphic b wood dark", "wood", (.24, .14, .08), 256, 119, normal=.5)
    M["beech"] = P("graphic b varnished beech", "wood_varnish", (.62, .44, .26), 256, 120, normal=.4)
    M["rubber"] = P("graphic b rubber", "rubber", (.04, .04, .045), 256, 121, normal=.3)
    M["bakelite"] = P("graphic b black bakelite", "wu_bakelite", (.03, .028, .026), 256, 122, normal=.3)
    M["plastic_dk"] = P("graphic b dark plastic", "black_plastic", None, 256, 123, normal=.3)
    M["plastic_grey"] = P("graphic b grey plastic", "wu_aged_plastic", (.30, .31, .31), 256, 124, normal=.35)
    M["case"] = P("graphic b warm grey plastic", "wu_aged_plastic", (.70, .68, .62), 512, 125, normal=.35)
    M["mat_side"] = P("graphic b mat rubber", "rubber", (.07, .22, .15), 128, 126, normal=.3)
    M["cork"] = P("graphic b cork", "leatherette", (.50, .34, .20), 128, 127, normal=.6)
    M["paper"] = pc.clean_paper("graphic b paper", (.92, .90, .84), 256, 128)
    M["board"] = pc.clean_paper("graphic b white board", (.90, .89, .85), 256, 129, fibre=.06, fleck=.3)
    M["card_red"] = pc.clean_paper("graphic b red card", (.72, .10, .07), 128, 131, fibre=.08)
    M["ink"] = F("graphic b ink red", (.55, .05, .03), 0, .22)
    M["ink_blue"] = F("graphic b ink blue", (.05, .14, .42), 0, .22)
    M["pink"] = F("graphic b fluoro pink plastic", PINK, 0, .4)
    M["nylon"] = F("graphic b white nylon", (.86, .85, .80), 0, .45)
    M["tin"] = F("graphic b tinplate", (.74, .74, .72), 1.0, .3)
    M["valve_white"] = F("graphic b white actuator", (.90, .89, .86), 0, .45)
    M["cap"] = [F("graphic b cap red", (.62, .04, .03), 0, .18, alpha=.62), F("graphic b cap blue", (.05, .14, .45), 0, .2),
                F("graphic b cap yellow", (.88, .62, .04), 0, .18, alpha=.62)]
    M["diffuser"] = F("graphic b opal acrylic", (.33, .34, .34), 0, .2)
    M["glow"] = F("graphic b lamp glow", (.97, .96, .92), 0, .4, emission=((.97, .96, .92), 4.0))
    M["glass"] = F("graphic b lens glass", (.9, .95, .95), 0, .03, alpha=.15)
    M["film_base"] = F("graphic b film base", (.86, .88, .88), 0, .05, alpha=.07)
    M["sq_clear"] = F("graphic b clear plastic", (.50, .68, .78), 0, .1, alpha=.45)
    M["sq_orange"] = F("graphic b orange plastic", (.98, .42, .06), 0, .12, alpha=.62)
    M["sq_green"] = F("graphic b green plastic", (.10, .62, .32), 0, .12, alpha=.55)
    M["sq_pink"] = F("graphic b magenta plastic", (.88, .18, .45), 0, .12, alpha=.55)


# ================================================================ variants

def root(v):
    return m.empty(f"{K}.{v}")


def part(v, p, loc, parent, rot=(0, 0, 0)):
    return m.empty(f"{K}.{v}.{p}", loc, parent, rot)


def paper_cutter():
    v = "paper_cutter"
    r = root(v)
    W, D, T = .40, .32, .022
    Z0 = .004 + T
    xb = .178                                    # cutting line (blade plane)
    pc.blk("base board", (-W / 2, -D / 2, .004), (W / 2, D / 2, Z0), M["wood"], r, bev=.003, uv=.25)
    for x in (-W / 2 + .03, W / 2 - .03):
        for y in (-D / 2 + .03, D / 2 - .03):
            m.cyl("rubber foot", (x, y, .002), .012, .004, M["rubber"], r, verts=14, bev=0, uv=.05)
    fy = D / 2 - .034
    gx0, gx1, gy0, gy1 = -W / 2 + .008, xb - .001, -D / 2 + .008, fy - .001
    pc.quad("grid print", ((gx0 + gx1) / 2, (gy0 + gy1) / 2, Z0 + .0002), (gx1 - gx0, gy1 - gy0), A.mat, r,
            A.uv("cutter_grid"))
    # lower blade bar (stationary)
    pc.blk("lower blade bar", (xb, -D / 2 + .006, Z0), (xb + .016, D / 2 - .006, Z0 + .004), M["steel"], r, bev=.0008,
           uv=.06)
    pc.face_quad("ground edge", (xb + .0012, 0, Z0 + .0041), (.0022, D - .02), "+Z", M["blade"], r)
    for y in (-.12, -.04, .04):
        m.cyl("bar screw", (xb + .009, y, Z0 + .0043), .0028, .0008, M["steel"], r, verts=10, bev=0, uv=.04)
    # back fence with steel scale
    pc.blk("fence", (gx0, fy, Z0), (xb - .004, fy + .018, Z0 + .014), M["alu"], r, bev=.0012, uv=.08)
    pc.face_quad("fence scale", ((gx0 + xb - .004) / 2, fy - .0002, Z0 + .0075), (xb - .004 - gx0 - .004, .0105), "-Y",
                 MA.mat, r, MA.uv("ruler_cut"))
    for x in (-.13, .02):
        m.cyl("fence thumbscrew", (x, fy + .009, Z0 + .0185), .0075, .009, M["brass"], r, verts=16, bev=.0008, uv=.04)
        m.cyl("thumbscrew stem", (x, fy + .009, Z0 + .0145), .0028, .002, M["steel"], r, verts=8, bev=0, uv=.04)
    # hinge bracket + spring
    yp, zp = .135, Z0 + .03
    pc.blk("hinge bracket", (xb + .001, .112, Z0), (xb + .021, D / 2 - .002, Z0 + .052), M["iron"], r, bev=.003, uv=.08)
    pc.blk("bracket foot", (xb - .002, .108, Z0), (xb + .024, D / 2, Z0 + .006), M["iron"], r, bev=.0015, uv=.08)
    m.cyl("pivot bolt", (xb + .006, yp, zp), .0052, .05, M["steel"], r, axis="X", verts=14, uv=.04)
    m.cyl("pivot nut", (xb - .0195, yp, zp), .0085, .005, M["steel"], r, axis="X", verts=6, bev=.0008, uv=.04)
    m.cyl("washer", (xb + .0225, yp, zp), .011, .0015, M["steel"], r, axis="X", verts=20, bev=0, uv=.04)
    m.cyl("tension knob", (xb + .0275, yp, zp), .0125, .0085, M["brass"], r, axis="X", verts=24, bev=.001, uv=.04)
    for k in range(12):
        t = 2 * math.pi * k / 12
        m.box("knob knurl", (xb + .0275, yp + math.cos(t) * .0125, zp + math.sin(t) * .0125), (.0075, .0018, .0018),
              M["brass"], r, bev=0, rot=(t, 0, 0), uv=.03)
    # cut poster + offcut strip on the board
    pu = A.uv("cut_poster")
    pc.blk("poster stock", (.0, -.1375, Z0), (.176, .0975, Z0 + .0005), M["paper"], r, bev=0, uv=.1)
    pc.quad("poster sheet", (.088, -.02, Z0 + .0006), (.176, .235), A.mat, r, pu)

    pc.quad("offcut strip", (-.07, -.04, Z0 + .0005), (.014, .235), A.mat, r,
            (pu[0], pu[1], pu[0] + (pu[2] - pu[0]) * .08, pu[3]), rot=(0, 0, .14))
    # blade arm (pivot on the bolt, rest raised)
    REST = -RAD(24)
    arm = part(v, "arm", (xb, yp, zp), r, rot=(REST, 0, 0))
    L = .318
    pc.prism("upper blade", [(-.006, -.010), (-.022, -.028), (-L + .02, -.028), (-L + .006, -.018), (-L + .006, -.006),
                             (-.006, -.004)], -.0028, 0, M["blade"], arm, bev=.0005, axis="X")
    pc.face_quad("honed bevel", (-.00285, -L / 2 - .002, -.0255), (L - .05, .0045), "-X", M["chrome"], arm)
    pc.prism("arm casting", [(0, -.014), (-L + .03, -.0065), (-L + .014, .0), (-L + .03, .0095), (0, .017)],
             -.016, -.0028, M["iron"], arm, bev=.002, axis="X")
    m.cyl("arm hub", (-.0095, 0, 0), .019, .0135, M["iron"], arm, axis="X", verts=24, bev=.002, uv=.06)
    for y in (-.07, -.17, -.26):
        m.sphere("rivet", (-.0162, y, -.002), .0035, M["steel"], arm, scale=(.45, 1, 1), seg=10)
    hrot = (RAD(25), 0, 0)
    hp = (-.0095, -L + .026, .006)
    pc.lathe("handle stem", [(.0062, 0), (.0062, .018), (.0075, .02), (.0075, .024), (0, .0242)], M["steel"], arm, segs=16,
             loc=hp, rot=hrot, uvsize=.04)
    pc.lathe("handle grip", [(0, .022), (.0105, .022), (.0128, .028), (.014, .05), (.0158, .074), (.0135, .088),
                             (.008, .095), (0, .0962)], M["bakelite"], arm, segs=20, loc=hp, rot=hrot, uvsize=.05)
    m.anim(arm, "rotation_euler", [(1, (REST, 0, 0)), (9, (0, 0, 0)), (13, (0, 0, 0)), (30, (REST, 0, 0))],
           f"{K}.{v}:blade")
    return r


def light_box():
    v = "light_box"
    r = root(v)
    W, D = .40, .30
    pc.prism("case", pc.rounded_rect(W, D, .014, 3), .004, .046, M["case"], r, bev=.003, axis="Z")
    outer = pc.rounded_rect(W + .002, D + .002, .015, 3)
    inner = pc.rounded_rect(W - .032, D - .032, .004, 3)
    cg.frame_xy("alu rim", outer, inner, .043, .0525, M["alu"], r, uv=.08, inner_z=.0505)
    Zd = .049
    pc.blk("opal diffuser", (-(W - .032) / 2, -(D - .032) / 2, .044), ((W - .032) / 2, (D - .032) / 2, Zd), M["diffuser"],
           r, bev=0, uv=.1)
    for x in (-W / 2 + .03, W / 2 - .03):
        for y in (-D / 2 + .03, D / 2 - .03):
            m.cyl("foot", (x, y, .002), .011, .004, M["rubber"], r, verts=12, bev=0, uv=.05)
    # films lying on the opal top (reflected-light colours)
    tc, trot, ts = (-.058, .022), .07, (.20, .16)
    sc, srot, ss = (.062, -.083), -.05, (.235, .033)
    pc.quad("transparency", (*tc, Zd + .0004), ts, A.mat, r, A.uv("trans_off"), rot=(0, 0, trot))
    pc.quad("negative strip", (*sc, Zd + .0007), ss, A.mat, r, A.uv("strip_off"), rot=(0, 0, srot))
    # lamp: glow panel + backlit films, hidden inside the case until switched on
    OFF = (0, 0, -.008)
    lamp = part(v, "lamp", OFF, r)
    pc.quad("lamp glow", (0, 0, Zd + .0002), (W - .033, D - .033), M["glow"], lamp)
    pc.quad("transparency lit", (*tc, Zd + .0010), ts, G.mat, lamp, G.uv("trans_on"), rot=(0, 0, trot))
    pc.quad("negative strip lit", (*sc, Zd + .0013), ss, G.mat, lamp, G.uv("strip_on"), rot=(0, 0, srot))
    # slide loupe standing on the transparency
    lx, ly, lz = -.025, .05, Zd + .0016
    pc.lathe("loupe skirt", [(.0215, 0), (.0225, .002), (.0225, .009), (.0192, .0105)], M["glass"], r, segs=28,
             loc=(lx, ly, lz), uvsize=.05)
    pc.lathe("loupe body", [(.0194, .0095), (.0168, .036), (.0185, .039), (.0185, .046), (.0155, .047)],
             M["plastic_dk"], r, segs=28, loc=(lx, ly, lz), uvsize=.05)
    pc.disc("loupe lens", (lx, ly, lz + .0455), .0156, M["glass"], r, 24)
    m.torus("lens ring", (lx, ly, lz + .0465), .0168, .0012, M["chrome"], r, seg=24)
    # rocker switch on the front
    sx = W / 2 - .055
    pc.blk("switch bezel", (sx - .013, -D / 2 - .0035, .017), (sx + .013, -D / 2 + .002, .035), M["plastic_dk"], r,
           bev=.0012)
    rk = part(v, "switch", (sx, -D / 2 - .0035, .026), r, rot=(RAD(12), 0, 0))
    pc.blk("rocker", (-.009, -.003, -.0065), (.009, .002, .0065), M["plastic_dk"], rk, bev=.0012)
    pc.blk("rocker mark", (-.0006, -.0032, .002), (.0006, -.0028, .005), M["nylon"], rk, bev=0)
    # cord out of the back, lying on the shelf
    pts = wu.bezier_pts([(.12, D / 2 - .002, .02), (.13, D / 2 + .02, .014), (.15, D / 2 + .03, .006),
                         (.2, D / 2 + .022, .004), (.225, D / 2 - .03, .004)], 18)
    wu.sweep("mains cord", pts, .0032, M["plastic_dk"], r, segs=7)
    n = f"{K}.{v}:light"
    m.anim(rk, "rotation_euler", [(1, (RAD(12), 0, 0)), (4, (-RAD(12), 0, 0)), (10, (-RAD(12), 0, 0))], n)
    m.anim(lamp, "location", [(1, OFF), (4, OFF), (5, (0, 0, 0)), (10, (0, 0, 0))], n)
    return r


def cutting_mat_set():
    v = "cutting_mat_set"
    r = root(v)
    MW, MD, MT = .32, .22, .003
    pc.blk("cutting mat", (-MW / 2, -MD / 2, 0), (MW / 2, MD / 2, MT), M["mat_side"], r, bev=.0008, uv=.05)
    pc.quad("mat print", (0, 0, MT + .0001), (MW - .002, MD - .002), A.mat, r, A.uv("mat"))
    # steel ruler on a cork backing
    with pc.Collect() as c:
        pc.blk("cork backing", (-.148, -.011, 0), (.148, .011, .0015), M["cork"], None, bev=0, uv=.05)
        pc.blk("steel ruler", (-.15, -.0135, .0015), (.15, .0135, .0027), M["steel"], None, bev=.0003, uv=.08)
        pc.quad("ruler scale", (0, .0005, .00275), (.298, .0255), MA.mat, None, MA.uv("ruler_steel"))
    pc.xform(c.objs, Matrix.Translation((.005, .052, MT)) @ Matrix.Rotation(-.11, 4, "Z"), r)
    # precision craft knife
    with pc.Collect() as c:
        pc.lathe("knife handle", [(0, 0), (.0028, .0005), (.0042, .003), (.0046, .007), (.0046, .086), (.0042, .089)],
                 M["knurl"], None, segs=16, uvsize=.02)
        pc.lathe("knife collet", [(.0042, .088), (.0039, .092), (.0043, .095), (.0043, .107), (.0027, .114),
                                  (.0016, .116), (0, .1162)], M["chrome"], None, segs=16, uvsize=.03)
        pc.prism("knife blade", [(-.0024, .1125), (.0024, .1125), (.0012, .124), (-.0024, .143)], -.00028, .00028,
                 M["blade"], None, bev=0, axis="Y")
    pc.xform(c.objs, Matrix.Translation((-.04, -.045, MT + .0046)) @ Matrix.Rotation(.38, 4, "Z")
             @ Matrix.Rotation(RAD(90), 4, "Y"), r)
    # red card with a circle cut out, the cut disc beside it
    card = cg.flat_shape("red card", [(-.055, -.038), (.055, -.038), (.055, .038), (-.055, .038)],
                         [cg.circle(.012, .002, .021, 32)], 0, .0005, M["card_red"], None, uv=.05)
    pc.xform([card], Matrix.Translation((.085, -.04, MT + .0003)) @ Matrix.Rotation(-.2, 4, "Z"), r)
    disc = cg.flat_shape("cut disc", cg.circle(0, 0, .0208, 32), [], 0, .0005, M["card_red"], None, uv=.05)
    pc.xform([disc], Matrix.Translation((-.115, -.07, MT + .0003)), r)
    return r


def _tri_inner(p, q, d):
    c = 1 - d * math.sqrt(1 / p ** 2 + 1 / q ** 2)
    return [(d, d), (p * (c - d / q), d), (d, q * (c - d / p))]


def curve_ruler_set():
    v = "curve_ruler_set"
    r = root(v)
    piv = Vector((-.056, -.084, 0))
    TH = .0016
    zb = 0.0
    # pieces: (outer, holes, hole centre, material, rotation, ticks [(p0, p1, row)])
    a45 = .15
    sq45 = ([(0, 0), (a45, 0), (0, a45)], [_tri_inner(a45, a45, .024)], (.011, .011), M["sq_clear"],
            [((.008, 0), .132, 0, False), ((0, .008), .132, 2, True)])
    p, q = .16, .16 * math.tan(RAD(30))
    sq30 = ([(0, 0), (p, 0), (0, q)], [_tri_inner(p, q, .02)], (.011, .011), M["sq_orange"],
            [((.008, 0), .143, 1, False)])
    fa_ctrl = [(0, .02), (.02, .003), (.05, -.004), (.085, 0), (.12, .012), (.155, .016), (.185, .008), (.208, .012),
               (.218, .03), (.21, .05), (.19, .056), (.165, .05), (.14, .042), (.115, .046), (.09, .06), (.06, .072),
               (.032, .07), (.012, .055), (.002, .04)]
    fa = ([(x, y) for x, y, *_ in cg.catmull([(x, y, 0) for x, y in fa_ctrl], 5)],
          [cg.circle(.056, .034, 0, 24, .021, .0115, .25), cg.circle(.132, .028, 0, 20, .018, .0055, .12)],
          (.196, .031), M["sq_green"], [])
    fb_ctrl = [(0, 0), (.03, -.008), (.07, -.006), (.11, .004), (.145, .02), (.168, .042), (.17, .065), (.155, .08),
               (.135, .078), (.125, .06), (.11, .046), (.085, .039), (.06, .041), (.035, .048), (.015, .04), (.002, .022)]
    fb = ([(x, y) for x, y, *_ in cg.catmull([(x, y, 0) for x, y in fb_ctrl], 5)],
          [cg.circle(.06, .018, 0, 24, .024, .0085, .08), cg.circle(.148, .056, .0065, 16)],
          (.014, .019), M["sq_pink"], [])
    pieces = [(sq45, 0.0), (sq30, RAD(22)), (fb, RAD(35)), (fa, RAD(65 - 180))]
    TK, trect = TICKS
    for i, ((outer, holes, hc, mat, ticks), ang) in enumerate(pieces):
        hcx, hcy = hc
        z = zb + i * (TH + .00015)
        sh = [(x - hcx, y - hcy) for x, y in outer]
        hl = [[(x - hcx, y - hcy) for x, y in h] for h in holes] + [cg.circle(0, 0, .003, 12)]
        with pc.Collect() as c:
            cg.flat_shape(f"drawing aid {i}", sh, hl, 0, TH, mat, None, uv=.05)
            for (p0, L, row, vert) in ticks:
                if vert:
                    c0, rz = (p0[0] + .0045 - hcx, p0[1] + L / 2 - hcy), math.pi / 2
                else:
                    c0, rz = (p0[0] + L / 2 - hcx, p0[1] + .0045 - hcy), 0.0
                pc.quad("scale ticks", (*c0, TH + .00012), (L, .009), TK, None, trect[row], rot=(0, 0, rz))
        Mx = Matrix.Translation(piv + Vector((0, 0, z))) @ Matrix.Rotation(ang, 4, "Z")
        pc.xform(c.objs, Mx, r)
    ztop = zb + len(pieces) * (TH + .00015)
    m.cyl("screw post", (piv.x, piv.y, ztop / 2), .0027, ztop, M["brass"], r, verts=12, bev=0, uv=.03)
    pc.lathe("screw head", [(0, 0), (.0062, 0), (.0062, .0008), (.005, .0012), (0, .0013)], M["brass"], r, segs=20,
             loc=(piv.x, piv.y, ztop), uvsize=.03)
    return r


def _squeegee(L, blade_mat, blade_uv, alu=False):
    """Upright squeegee along X (blade down, centre of the blade's top at z=0). Returns created objects."""
    with pc.Collect() as c:
        if alu:
            pc.prism("alu clamp", [(-.0075, -.004), (.0075, -.004), (.0075, .013), (-.0075, .013)], -L / 2, L / 2,
                     M["alu"], None, bev=.0012, axis="X")
            pc.prism("grip", [(-.009, .013), (.009, .013), (.011, .03), (.008, .046), (.004, .05), (-.004, .05),
                              (-.008, .046), (-.011, .03)], -L / 2 + .004, L / 2 - .004, M["beech"], None, bev=.002,
                     axis="X")
        else:
            pc.prism("handle", [(-.006, 0), (.006, 0), (.012, .006), (.014, .03), (.009, .05), (.011, .062), (.006, .07),
                                (-.006, .07), (-.011, .062), (-.009, .05), (-.014, .03), (-.012, .006)],
                     -L / 2, L / 2, M["beech"], None, bev=.002, axis="X")
        pc.blk("blade", (-L / 2 + .002, -.0045, -.034), (L / 2 - .002, .0045, .004), blade_mat, None, bev=.0006, uv=.05)
        pc.face_quad("blade face", (0, -.0047, -.0145), (L - .006, .037), "-Y", A.mat, None, blade_uv)
        for x in (-L / 2 + .03, L / 2 - .03):
            m.cyl("screw", (x, -(.0078 if alu else .0128), .006 if alu else .015), .0026, .0012, M["steel"], None,
                  axis="Y", verts=10, bev=0, uv=.03)
    return c.objs


def squeegee_pair():
    v = "squeegee_pair"
    r = root(v)
    big = _squeegee(.32, P("graphic b squeegee orange", "rubber", (.62, .36, .10), 128, 140, normal=.3),
                    A.uv("blade_or"))
    pc.xform(big, Matrix.Translation((0, -.018, .014)) @ Matrix.Rotation(-RAD(90), 4, "X"), r)
    small = _squeegee(.22, P("graphic b squeegee green", "rubber", (.12, .40, .24), 128, 141, normal=.3),
                      A.uv("blade_gr"), alu=True)
    pc.xform(small, Matrix.Translation((.05, -.018, .039)) @ Matrix.Rotation(.08, 4, "Z")
             @ Matrix.Rotation(-RAD(90), 4, "X"), r)
    # ink film along the big blade's edge
    pc.blk("ink edge", (-.155, -.0535, .0084), (.155, -.0518, .0196), M["ink"], r, bev=0)
    return r


def riso_drum():
    v = "riso_drum"
    r = root(v)
    R, L, cz = .062, .27, .079
    cg.cyl_surface("drum screen", (0, 0, cz), "X", R, L - .016, 48, A.mat, r, A.uv("drum"), a0=RAD(150))
    for sx in (-1, 1):
        pc.lathe("drum rim", [(R - .003, 0), (R + .0025, 0), (R + .0035, .001), (R + .0035, .007), (R + .0025, .008),
                              (R - .003, .008)], M["steel"], r, segs=48, loc=(sx * (L / 2 - .008), 0, cz),
                 rot=(0, RAD(90) * sx, 0), uvsize=.06)
    pc.lathe("ink colour band", [(R + .0004, 0), (R + .0042, .0012), (R + .0042, .0138), (R + .0004, .015)], M["pink"], r,
             segs=48, loc=(L / 2 - .03, 0, cz), rot=(0, RAD(90), 0), uvsize=.06)
    a = RAD(150)
    m.box("master clamp", (0, (R + .0022) * math.cos(a), cz + (R + .0022) * math.sin(a)), (L - .03, .013, .0036),
          M["steel"], r, bev=.0008, rot=(a + math.pi / 2, 0, 0), uv=.06)
    for sx in (-1, 1):
        m.cyl("clamp knuckle", (sx * (L / 2 - .02), (R + .004) * math.cos(a + .14), cz + (R + .004) * math.sin(a + .14)),
              .0035, .012, M["steel"], r, axis="X", verts=10, uv=.03)
    # end frames that the drum stands on
    fr = [(y, z + .0815) for y, z in pc.rounded_rect(.152, .159, .016, 3)]
    for sx in (-1, 1):
        x0, x1 = sorted((sx * L / 2, sx * (L / 2 + .014)))
        pc.prism("end frame", fr, x0, x1, M["plastic_grey"], r, bev=.003, axis="X")
        pc.blk("foot pad", (x0 + .001, -.07, 0), (x1 - .001, -.05, .002), M["rubber"], r, bev=0)
        pc.blk("foot pad", (x0 + .001, .05, 0), (x1 - .001, .07, .002), M["rubber"], r, bev=0)
        m.cyl("bearing boss", (sx * (L / 2 - .003), 0, cz), .022, .008, M["plastic_dk"], r, axis="X", verts=24, uv=.05)
    xo = L / 2 + .014
    # drive gear (left), ink colour panel + cartridge hub (right)
    pc.lathe("drive gear", [(.012, 0), (.041, 0), (.041, .007), (.012, .007), (.012, 0)], M["nylon"], r, segs=40,
             loc=(-xo, 0, cz), rot=(0, -RAD(90), 0), uvsize=.04, cap_top=False)
    teeth = []
    for k in range(36):
        t = 2 * math.pi * k / 36
        teeth.append(((-xo - .0035, math.cos(t) * .0425, cz + math.sin(t) * .0425), (.007, .0042, .0036), 0, t))
    pc.boxes("gear teeth", [((c[0], c[1], c[2]), s, 0, tt) for c, s, _, tt in teeth], M["nylon"], r, uv=.03)
    m.cyl("gear hub", (-xo - .009, 0, cz), .011, .006, M["steel"], r, axis="X", verts=16, uv=.03)
    pc.prism("colour panel", [(y, z + .0815) for y, z in pc.rounded_rect(.12, .128, .012, 3)], xo, xo + .002,
             M["pink"], r, bev=.0008, axis="X")
    pc.disc("colour label", (xo + .0022, 0, .12), .019, A.mat, r, 32, A.uv("riso_label"), rot=(math.pi / 2, 0, math.pi / 2))
    pc.lathe("cartridge hub", [(.023, 0), (.023, .006), (.019, .008), (.019, .018), (.016, .02), (0, .0202)],
             M["plastic_dk"], r, segs=32, loc=(xo + .002, 0, cz - .012), rot=(0, RAD(90), 0), uvsize=.04)
    for k in range(4):
        t = k * math.pi / 2 + .4
        m.box("hub lug", (xo + .016, math.cos(t) * .0195, cz - .012 + math.sin(t) * .0195), (.006, .005, .005),
              M["plastic_dk"], r, bev=.0008, rot=(t, 0, 0), uv=.03)
    # carry handle over the top
    pts = wu.bezier_pts([(-L / 2 - .007, 0, .148), (-L / 2 + .012, 0, .178), (0, 0, .181), (L / 2 - .012, 0, .178),
                         (L / 2 + .007, 0, .148)], 24)
    wu.sweep("carry handle", pts, (.0075, .012), M["plastic_dk"], r, segs=10)
    return r


def spray_cans():
    v = "spray_cans"
    r = root(v)
    R = .0326
    specs = [((-.055, .006), .148, 0, True, .4), ((.0, -.007), .152, 1, False, 2.6), ((.056, .005), .156, 2, True, 4.1)]
    for (x, y), Hb, k, cap, rz in specs:
        z1 = .008 + Hb
        pc.lathe("can base", [(0, .006), (R * .72, .004), (R - .0035, .0005), (R - .0012, 0), (R, .0025), (R, .0082)],
                 M["tin"], r, segs=32, loc=(x, y, 0), uvsize=.06)
        cg.cyl_surface("can body", (x, y, .008 + Hb / 2), "Z", R, Hb, 32, A.mat, r, A.uv(f"can{k}"), a0=rz)
        pc.lathe("can shoulder", [(R, z1 - .0002), (R + .0004, z1 + .0012), (R - .0012, z1 + .0028), (R * .86, z1 + .010),
                                  (R * .58, z1 + .0165), (R * .44, z1 + .0175), (R * .44, z1 + .0205), (R * .38, z1 + .0208),
                                  (R * .37, z1 + .019), (0, z1 + .019)], M["tin"], r, segs=32, loc=(x, y, 0), uvsize=.06)
        pc.lathe("actuator", [(0, z1 + .019), (.0095, z1 + .019), (.0098, z1 + .03), (.009, z1 + .033),
                              (0, z1 + .0335)], M["valve_white"], r, segs=20, loc=(x, y, 0), uvsize=.04)
        m.cyl("nozzle", (x, y - .0098, z1 + .0275), .0022, .0012, M["plastic_dk"], r, axis="Y", verts=10, bev=0, uv=.03)
        if cap:
            rc = R * .9
            pc.lathe("cap", [(rc - .0012, z1 + .0075), (rc, z1 + .0072), (rc + .0004, z1 + .036),
                             (rc * .9, z1 + .0405), (rc * .5, z1 + .0418), (0, z1 + .042)], M["cap"][k], r, segs=32,
                     loc=(x, y, 0), uvsize=.05)
            for zz in (.012, .016, .02):
                m.torus("cap rib", (x, y, z1 + zz), rc + .0002, .0006, M["cap"][k], r, seg=32)
        else:
            m.sphere("paint crust", (x, y - .0102, z1 + .0275), .0026, M["cap"][k], r, scale=(1, .35, 1), seg=10)
    return r


def halftone_film_stack():
    v = "halftone_film_stack"
    r = root(v)
    FM, frects = FILM
    z0 = .0009
    pc.blk("grey board", (-.112, -.139, z0), (.112, .123, z0 + .0018), M["board"], r, bev=.0004, uv=.12)
    zf = z0 + .0019
    layout = [((.0, -.004), .0, 2), ((.006, -.01), .035, 3), ((-.008, -.002), -.05, 1), ((.003, .0), .012, 0)]
    for i, ((x, y), rz, k) in enumerate(layout):
        z = zf + i * .00045
        pc.quad("film base", (x, y, z), (.19, .24), M["film_base"], r, rot=(0, 0, rz))
        pc.quad("film image", (x, y, z + .00012), (.19, .24), FM, r, frects[k], rot=(0, 0, rz))
    zt = zf + 4 * .00045 + .0002
    ye = .118
    with pc.Collect() as c:
        pc.prism("binder clip", [(ye - .013, .0001), (ye + .012, .0001), (ye + .013, .0012),
                                 (ye + .013, .0165), (ye + .011, .0178), (ye - .013, zt + .0006),
                                 (ye - .014, zt - .0006)], -.025, .025, M["iron_black"], None, bev=.0008, axis="X")
        for sx in (-1, 1):
            m.cyl("clip pivot", (sx * .0255, ye + .011, .0158), .0016, .003, M["chrome"], None, axis="X", verts=8,
                  bev=0, uv=.02)
        front = [(-.0262, ye + .011, .0158), (-.024, ye + .002, zt + .0072), (-.021, ye - .02, zt + .0025),
                 (-.019, ye - .03, zt + .0016), (.019, ye - .03, zt + .0016), (.021, ye - .02, zt + .0025),
                 (.024, ye + .002, zt + .0072), (.0262, ye + .011, .0158)]
        pc.polyline_tube("front handle", cg.catmull(front, 4, closed=False), .0011, M["chrome"], None, sides=6)
        back = [(-.0262, ye + .011, .0158), (-.025, ye + .024, .0125), (-.022, ye + .036, .0034),
                (-.02, ye + .042, .0012), (.02, ye + .042, .0012), (.022, ye + .036, .0034), (.025, ye + .024, .0125),
                (.0262, ye + .011, .0158)]
        pc.polyline_tube("back handle", cg.catmull(back, 4, closed=False), .0011, M["chrome"], None, sides=6)
    pc.xform(c.objs, Matrix.Translation((.004, 0, 0)), r)
    return r


# ================================================================ main

SPECS = [
    ("paper_cutter", paper_cutter, "hero", "종이 재단기", ["counter", "table", "shelf"], [("blade", "click", "칼날 내리기")]),
    ("light_box", light_box, "hero", "라이트 박스", ["shelf", "counter", "table"], [("light", "toggle", "불 켜기")]),
    ("cutting_mat_set", cutting_mat_set, "item", "커팅 매트와 칼", ["shelf", "counter", "table"], []),
    ("curve_ruler_set", curve_ruler_set, "item", "운형자와 삼각자", ["shelf", "counter", "table"], []),
    ("squeegee_pair", squeegee_pair, "item", "실크스크린 스퀴지", ["shelf", "counter", "table"], []),
    ("riso_drum", riso_drum, "item", "공판 인쇄 드럼", ["shelf", "counter", "table", "floor"], []),
    ("spray_cans", spray_cans, "item", "스프레이 캔", ["shelf", "counter", "table"], []),
    ("halftone_film_stack", halftone_film_stack, "item", "망점 필름 묶음", ["shelf", "counter", "table"], []),
]

cg.setup()
A, G = build_atlas()
MA = build_metal_atlas()
FILM = build_film_atlas()
TICKS = build_tick_mat()
mats()
cg.run(KIT, K, PRE, SPECS, meta={"feature": "graphic", "supplement_of": "props_graphic"},
       poses=[("paper_cutter", 11, "_down"), ("light_box", 10, "_on")])
print("GRAPHIC_B_DONE", flush=True)
