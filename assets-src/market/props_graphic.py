"""GRAPHIC 가게 소품 키트 — 인쇄소 · 종이와 편집물 (props_graphic).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_graphic.py -- [sheet] [close] [open]

- 모든 인쇄물(포스터·신문·엽서·표지·라벨)은 numpy 로 그린 한 장의 아틀라스(2048×1280)에 모은다.
  글자는 Blender FONT 곡선을 삼각형으로 래스터해 찍는다(일반 단어·무의미한 문구만, 상표 없음).
- hero 4종(교정 인쇄기·잉크 롤러·포트폴리오·실크스크린)은 이름 붙은 부품 빈 오브젝트 + NLA 클립.
- 출력: src/assets/market/props_graphic.glb/.json, blend/props_graphic.blend, previews/props_graphic__*.png
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402
from print_common import P, F, put_text, fill_rect, blend  # noqa: E402

KIT = "props_graphic"
K = "GRAPHIC"
RAD = math.radians

RED = (.80, .13, .08)
BLACK = (.07, .07, .075)
BLUE = (.10, .24, .58)
YEL = (.96, .76, .16)
CREAM = (.94, .92, .86)
NEWS = (.86, .84, .77)


def frect(h, w, cells, rng, octv=4):
    n = max(h, w)
    return m.fbm(n, cells, rng, octv)[:h, :w]


def text_lines(img, x0, y0, x1, y1, lh, color, rng, alpha=.7, bar=.42):
    """Illegible column text: word-length bars on a baseline grid."""
    y = y0
    while y + lh * bar <= y1:
        x = x0
        end = x1 if rng.random() > .14 else x0 + (x1 - x0) * rng.uniform(.25, .8)
        while x < end - 2:
            wl = rng.uniform(1.6, 6.5) * lh * .55
            fill_rect(img, x, y, min(x + wl, end), y + lh * bar, color, alpha * rng.uniform(.75, 1))
            x += wl + lh * .38
        y += lh


def ht(val, cell, angle=.26):
    h, w = val.shape

    def fn(cx, cy):
        return val[np.clip(cy.astype(int), 0, h - 1), np.clip(cx.astype(int), 0, w - 1)]
    return pc.halftone(h, w, cell, fn, angle)


def multiply(img, mask, color, alpha=1.0):
    a = np.clip(mask, 0, 1)[..., None] * alpha
    img[:] = img * (1 - a) + img * np.array(color) * a


def photo_val(h, w, rng, kind=0):
    """A soft 'photograph' value field (0 = white, 1 = dark) for halftones."""
    ys, xs = np.mgrid[0:h, 0:w] / max(h, w)
    base = frect(h, w, 3, rng, 5)
    if kind == 0:   # horizon with figure-ish blocks
        v = .25 + .5 * (ys > .55) + .25 * base
        v += .35 * ((np.abs(xs - .3) < .06) & (ys > .3))
    elif kind == 1:  # sun / sky gradient
        v = .15 + .6 * ys * ys + .3 * base
    else:
        v = .2 + .6 * base + .2 * np.sin(xs * 12) * (ys > .5)
    return np.clip(v, 0, 1)


def reg_mark(img, x, y, r, color=BLACK):
    h, w = img.shape[:2]
    blend(img, pc.ring_mask(h, w, x, y, r * .55, r * .7), color)
    fill_rect(img, x - r, y - .6, x + r, y + .6, color)
    fill_rect(img, x - .6, y - r, x + .6, y + r, color)


# ---------------------------------------------------------------- printed designs (all generic, procedural)

def d_poster_swiss(rng, w=270, h=380):
    img = pc.paper_base(h, w, (.94, .92, .87), rng, .05, .12)
    for i in range(1, 6):
        fill_rect(img, i * w / 6 - .5, 0, i * w / 6 + .5, h, (.78, .76, .72), .45)
    blend(img, pc.disc_mask(h, w, w * .64, h * .35, w * .33), RED)
    blend(img, pc.poly_mask(h, w, [(w * .64, h * .35), (w * .97, h * .35), (w * .97, h * .02)]), BLACK, .9)
    put_text(img, "24", w * .06, h * .60, h * .36, BLACK, "bold")
    fill_rect(img, w * .07, h * .635, w * .93, h * .645, BLACK)
    put_text(img, "Form und Raum", w * .07, h * .7, h * .045, BLACK, "bold")
    put_text(img, "Ausstellung 12.3 – 30.4", w * .07, h * .75, h * .028, RED, "bold")
    for c in range(3):
        text_lines(img, w * (.07 + c * .3), h * .79, w * (.07 + c * .3 + .26), h * .95, h * .02, BLACK, rng, .55)
    return pc.ink_texture(img, rng, .06)


def d_poster_bold(rng, w=270, h=380):
    img = pc.paper_base(h, w, CREAM, rng, .05, .1)
    fill_rect(img, w * .05, h * .04, w * .95, h * .96, BLUE)
    yy = (np.mgrid[0:h, 0:w][0] / h)
    blend(img, ht(np.ones((h, w)) * (1.1 - yy), 5) * pc.disc_mask(h, w, w * .42, h * .42, w * .36), YEL)
    blend(img, pc.poly_mask(h, w, [(w * .55, h * .96), (w * .95, h * .5), (w * .95, h * .96)]), RED, .95)
    put_text(img, "FORM", w * .5, h * .86, h * .2, CREAM, "cond", "center")
    put_text(img, "No. 7  —  Druck & Farbe", w * .08, h * .93, h * .028, CREAM, "bold")
    return pc.ink_texture(img, rng, .1)


def d_litho(rng, w=360, h=250):
    img = pc.paper_base(h, w, (.95, .93, .88), rng, .05, .18)
    x0, y0, x1, y1 = w * .1, h * .1, w * .9, h * .78
    for k in range(9):
        yk = y0 + (y1 - y0) * (.45 + k * .06)
        fill_rect(img, x0, yk, x1, yk + (y1 - y0) * .028, RED, .9)
    sun = pc.disc_mask(h, w, w * .5, h * .4, h * .25)
    v = photo_val(h, w, rng, 1)
    blend(img, ht(v, 4.2, .6) * sun, BLACK, .92)
    for (x, y) in ((x0 - 12, y0 - 12), (x1 + 12, y0 - 12), (x0 - 12, y1 + 12), (x1 + 12, y1 + 12)):
        reg_mark(img, x, y, 7)
    put_text(img, "3/20", x0, h * .9, 13, (.35, .35, .38), "mono", alpha=.7)
    put_text(img, "untitled, 1968", x1, h * .9, 13, (.35, .35, .38), "garamond_i", "right", alpha=.7)
    return img


def d_news(rng, w=300, h=410, variant=0):
    img = pc.paper_base(h, w, NEWS, rng, .08, .3)
    ink = (.12, .12, .13)
    put_text(img, "Feuilleton" if variant == 0 else "Abendblatt", w / 2, 50, 54, ink, "serif_b", "center",
             max_w=w * .9)
    fill_rect(img, 10, 60, w - 10, 62, ink)
    put_text(img, "No. 1185", 12, 74, 10, ink, "serif")
    put_text(img, "Morgen-Ausgabe", w - 12, 74, 10, ink, "serif", "right")
    fill_rect(img, 10, 78, w - 10, 79, ink)
    if variant == 0:
        put_text(img, "Market opens at dawn", 12, 104, 25, ink, "serif_b", max_w=w - 24)
        pv = photo_val(130, 170, rng, 0)
        blk = ht(pv, 3.2, .78)
        img[118:248, 12:182] = img[118:248, 12:182] * (1 - blk[..., None] * .85) + np.array(ink) * blk[..., None] * .85
        text_lines(img, 190, 118, w - 12, 400, 8, ink, rng, .55)
        text_lines(img, 12, 258, 95, 400, 8, ink, rng, .55)
        text_lines(img, 101, 258, 182, 400, 8, ink, rng, .55)
        put_text(img, "Paper prices rise", 12, 270, 13, ink, "serif_b")
    else:
        pv = photo_val(150, w - 24, rng, 2)
        blk = ht(pv, 3.4, .78)
        img[86:236, 12:w - 12] = img[86:236, 12:w - 12] * (1 - blk[..., None] * .85) + np.array(ink) * blk[..., None] * .85
        put_text(img, "Rain over the alley", 12, 262, 24, ink, "serif_b", max_w=w - 24)
        for c in range(3):
            text_lines(img, 12 + c * 96, 274, 12 + c * 96 + 88, 400, 8, ink, rng, .55)
    return img


def d_postcard(rng, k, w=180, h=120):
    img = np.ones((h, w, 3)) * np.array((.95, .94, .9))
    b = 7
    inner = np.ones((h - 2 * b, w - 2 * b, 3))
    ih, iw = inner.shape[:2]
    ys, xs = np.mgrid[0:ih, 0:iw] / np.array([ih, iw])[:, None, None]
    if k == 0:  # sunset sea
        inner[:] = m._col((.98, .62, .30)) * (1 - ys[..., None]) + m._col((.92, .32, .38)) * ys[..., None]
        blend(inner, pc.disc_mask(ih, iw, iw * .5, ih * .55, ih * .22), (.99, .9, .55))
        for s in range(6):
            fill_rect(inner, 0, ih * (.6 + s * .07), iw, ih * (.6 + s * .07 + .045), (.12, .26, .5), .95)
    elif k == 1:  # mountains
        inner[:] = m._col((.55, .75, .9))
        blend(inner, pc.poly_mask(ih, iw, [(0, ih), (iw * .3, ih * .25), (iw * .62, ih)]), (.32, .38, .45))
        blend(inner, pc.poly_mask(ih, iw, [(iw * .3, ih * .25), (iw * .36, ih * .4), (iw * .25, ih * .38)]), (.97, .97, .97))
        blend(inner, pc.poly_mask(ih, iw, [(iw * .35, ih), (iw * .7, ih * .35), (iw, ih * .8), (iw, ih)]), (.22, .45, .3))
        fill_rect(inner, 0, ih * .85, iw, ih, (.2, .36, .22))
    elif k == 2:  # geometric town
        inner[:] = m._col((.95, .88, .7))
        cols = [RED, BLUE, YEL, (.2, .5, .4), BLACK]
        x = 4
        while x < iw - 4:
            bw = rng.uniform(12, 28); bh = rng.uniform(.3, .75) * ih
            fill_rect(inner, x, ih - bh, x + bw, ih, cols[int(rng.integers(len(cols)))])
            for wy in range(int(ih - bh) + 6, ih - 6, 9):
                fill_rect(inner, x + 3, wy, x + bw - 3, wy + 3, (.95, .9, .7), .7)
            x += bw + 3
    elif k == 3:  # greetings typographic
        inner[:] = m._col((.15, .45, .48))
        blend(inner, pc.ring_mask(ih, iw, iw * .82, ih * .3, 14, 17), (.95, .85, .6))
        put_text(inner, "Greetings", iw * .08, ih * .62, 34, (.97, .9, .72), "garamond_i")
        put_text(inner, "from the market", iw * .1, ih * .82, 12, (.97, .9, .72), "serif")
    elif k == 4:  # sepia halftone view
        inner[:] = m._col((.9, .84, .7))
        blk = ht(photo_val(ih, iw, rng, 0), 2.6, .78)
        blend(inner, blk, (.25, .16, .1), .9)
    else:  # flowers
        inner[:] = m._col((.96, .93, .86))
        for _ in range(30):
            x, y, r = rng.uniform(0, iw), rng.uniform(0, ih), rng.uniform(4, 11)
            c = [(.9, .3, .4), (.95, .7, .2), (.4, .3, .7), (.9, .5, .6)][int(rng.integers(4))]
            for p in range(5):
                a = p * 2 * math.pi / 5
                blend(inner, pc.disc_mask(ih, iw, x + math.cos(a) * r * .6, y + math.sin(a) * r * .6, r * .5), c)
            blend(inner, pc.disc_mask(ih, iw, x, y, r * .3), (.98, .85, .3))
    img[b:h - b, b:w - b] = inner
    return pc.ink_texture(img, rng, .05)


def d_book(rng, k, w=230, h=290):
    if k == 0:
        img = np.ones((h, w, 3)) * np.array((.9, .88, .82))
        s = w * .16
        for i in range(4):
            for j in range(5):
                c = RED if (i, j) == (2, 1) else BLACK
                fill_rect(img, w * .1 + i * s * 1.3, h * .08 + j * s * 1.3, w * .1 + i * s * 1.3 + s,
                          h * .08 + j * s * 1.3 + s, c, .92)
        put_text(img, "Raster", w * .1, h * .93, h * .07, BLACK, "bold")
    elif k == 1:
        img = np.ones((h, w, 3)) * np.array((.12, .28, .22))
        for i in range(9):
            blend(img, pc.ring_mask(h, w, w * .5, h * .42, 8 + i * 11, 12 + i * 11), (.86, .72, .35), .9)
        put_text(img, "Kreis", w / 2, h * .9, h * .08, (.9, .8, .5), "serif_b", "center")
    else:
        img = np.ones((h, w, 3)) * np.array((.08, .08, .08))
        blk = ht(photo_val(int(h * .62), int(w * .84), rng, 1), 3.0)
        y0, x0 = int(h * .08), int(w * .08)
        sub = img[y0:y0 + blk.shape[0], x0:x0 + blk.shape[1]]
        blend(sub, blk, (.92, .9, .85))
        put_text(img, "Archive", w * .08, h * .84, h * .075, (.95, .95, .92), "bold")
        put_text(img, "1960 – 1975", w * .08, h * .92, h * .04, RED, "bold")
    return pc.ink_texture(img, rng, .08)


def d_spine(rng, k, w=300, h=36):
    bg = [(.9, .88, .82), (.12, .28, .22), (.08, .08, .08)][k]
    fg = [BLACK, (.9, .8, .5), (.95, .95, .92)][k]
    img = np.ones((h, w, 3)) * np.array(bg)
    put_text(img, ["Raster", "Kreis", "Archive 1960 – 1975"][k], 18, h * .68, h * .5, fg, ["bold", "serif_b", "bold"][k])
    blend(img, pc.disc_mask(h, w, w - 20, h / 2, h * .26), fg)
    return pc.ink_texture(img, rng, .1)


def d_zine(rng, k, w=150, h=210):
    pink, blue, yel, green = (.98, .36, .55), (.10, .38, .80), (1.0, .85, .1), (.0, .62, .45)
    pairs = [(pink, blue), (yel, blue), (green, pink), (pink, yel)]
    a, b = pairs[k]
    img = pc.paper_base(h, w, (.96, .95, .92), rng, .05, .05)
    ys, xs = np.mgrid[0:h, 0:w]
    if k == 0:
        multiply(img, pc.disc_mask(h, w, w * .4, h * .4, w * .35), a)
        multiply(img, ht(np.clip(1 - ys / h, 0, 1), 4.5, .3), b, .9)
    elif k == 1:
        for i in range(7):
            multiply(img, ((xs + ys * .6 + i * 30) % 60 < 18).astype(float) * (ys < h * .7), a)
        multiply(img, pc.poly_mask(h, w, [(w * .1, h * .7), (w * .9, h * .2), (w * .9, h * .7)]), b, .85)
    elif k == 2:
        multiply(img, ht(frect(h, w, 3, rng), 4, .7), a)
        multiply(img, pc.disc_mask(h, w, w * .6, h * .35, w * .25), b, .9)
    else:
        multiply(img, (np.abs(((xs - w / 2) ** 2 + (ys - h * .4) ** 2) ** .5 % 22 - 11) < 5).astype(float), a)
        multiply(img, ht(np.clip(ys / h, 0, 1), 3.5, .4), b, .7)
    dx = int(rng.integers(1, 3))
    put_text(img, ["ZINE", "issue", "riso", "Heft"][k], w * .08 + dx, h * .9, h * .12, b, "cond", alpha=.9)
    put_text(img, f"No. {k + 3}", w * .92, h * .95, h * .045, BLACK, "mono", "right", alpha=.8)
    return img


def d_carton_front(rng, w=160, h=240):
    img = np.ones((h, w, 3)) * np.array((.95, .95, .93))
    ys, xs = np.mgrid[0:h, 0:w]
    stripes = (((xs - ys) % 26) < 9) & (ys > h * .55)
    blend(img, stripes.astype(float), (.93, .45, .25))
    blend(img, pc.disc_mask(h, w, w * .5, h * .3, w * .22), (.12, .2, .32))
    blend(img, pc.disc_mask(h, w, w * .5, h * .3, w * .1), (.95, .95, .93))
    put_text(img, "Sample", w / 2, h * .5, h * .07, (.12, .2, .32), "bold", "center")
    put_text(img, "250 ml", w / 2, h * .93, h * .04, (.12, .2, .32), "bold", "center")
    return img


def d_carton_side(rng, w=100, h=240):
    img = np.ones((h, w, 3)) * np.array((.95, .95, .93))
    fill_rect(img, 0, h * .55, w, h, (.93, .45, .25))
    text_lines(img, 10, 20, w - 10, h * .45, 8, (.2, .2, .25), rng, .6)
    x = 14
    while x < w - 14:
        bw = rng.choice([1, 1, 2, 3])
        fill_rect(img, x, h * .62, x + bw, h * .8, BLACK)
        x += bw + rng.choice([1, 2, 2, 3])
    fill_rect(img, 12, h * .6, w - 12, h * .61, (.95, .95, .93))
    return img


def d_carton_top(rng, w=160, h=100):
    img = np.ones((h, w, 3)) * np.array((.12, .2, .32))
    put_text(img, "open here", w / 2, h * .6, h * .17, (.95, .95, .93), "bold", "center")
    return img


def d_stickers(rng, w=200, h=260):
    img = np.ones((h, w, 3)) * np.array((.9, .9, .88))
    cols = [RED, BLUE, YEL, (.2, .6, .4), (.95, .5, .6), BLACK]
    for j in range(5):
        for i in range(4):
            cx, cy = 26 + i * 50, 28 + j * 50
            c = cols[(i + j * 2) % len(cols)]
            kind = (i + j) % 4
            if kind == 0:
                blend(img, pc.disc_mask(h, w, cx, cy, 21), (.99, .99, .98))
                blend(img, pc.disc_mask(h, w, cx, cy, 18), c)
            elif kind == 1:
                pts = [(cx + (20 if q % 2 == 0 else 9) * math.cos(q * math.pi / 5 - math.pi / 2),
                        cy + (20 if q % 2 == 0 else 9) * math.sin(q * math.pi / 5 - math.pi / 2)) for q in range(10)]
                blend(img, pc.poly_mask(h, w, pts), c)
            elif kind == 2:
                fill_rect(img, cx - 20, cy - 12, cx + 20, cy + 12, (.99, .99, .98))
                fill_rect(img, cx - 17, cy - 9, cx + 17, cy + 9, c)
                put_text(img, "OK" if j % 2 else "NEW", cx, cy + 5, 13, (.98, .98, .96), "bold", "center")
            else:
                blend(img, pc.poly_mask(h, w, [(cx - 18, cy - 6), (cx + 4, cy - 6), (cx + 4, cy - 16),
                                               (cx + 20, cy), (cx + 4, cy + 16), (cx + 4, cy + 6), (cx - 18, cy + 6)]), c)
    return img


def d_tin_lid(rng, w=200, h=140):
    img = np.ones((h, w, 3)) * np.array((.75, .14, .12))
    fill_rect(img, 8, 8, w - 8, h - 8, (.95, .9, .78))
    fill_rect(img, 13, 13, w - 13, h - 13, (.75, .14, .12))
    for q in range(5):
        cx = 40 + q * 30
        blend(img, pc.disc_mask(h, w, cx, 40, 8), (.95, .85, .4))
    put_text(img, "Stickers", w / 2, h * .7, 30, (.95, .9, .78), "garamond_i", "center")
    put_text(img, "No. 7  ·  assorted", w / 2, h * .86, 11, (.95, .9, .78), "bold", "center")
    return pc.ink_texture(img, rng, .08)


def d_ink_label(rng, k, w=300, h=70):
    cols = [(.0, .6, .85), (.92, .9, .86), (.85, .2, .1)]
    names = ["PROCESS CYAN", "OPAQUE WHITE", "VERMILION"]
    img = np.ones((h, w, 3)) * np.array((.94, .92, .86))
    fill_rect(img, 0, 0, w, 10, (.1, .1, .12))
    fill_rect(img, 0, h - 10, w, h, (.1, .1, .12))
    fill_rect(img, 14, 16, 60, h - 16, cols[k])
    fill_rect(img, 14, 16, 60, h - 16, BLACK, .0)
    put_text(img, names[k], 72, 38, 17, (.1, .1, .12), "bold", max_w=w - 84)
    put_text(img, "printing ink  ·  1 kg", 72, 54, 10, (.1, .1, .12), "serif")
    return pc.ink_texture(img, rng, .1)


def d_ream_label(rng, w=160, h=110):
    img = np.ones((h, w, 3)) * np.array((.97, .97, .95))
    fill_rect(img, 5, 5, w - 5, h - 5, (.2, .3, .45))
    fill_rect(img, 8, 8, w - 8, h - 8, (.97, .97, .95))
    put_text(img, "500 SHEETS", w / 2, 36, 20, (.2, .3, .45), "bold", "center")
    put_text(img, "80 g/m²", w / 2, 62, 16, (.2, .2, .22), "serif", "center")
    put_text(img, "210 × 297", w / 2, 88, 14, (.2, .2, .22), "mono", "center")
    return img


def stencil_open(h, w):
    """Shared design for the silkscreen (open mesh) and the print beneath."""
    o = pc.disc_mask(h, w, w * .35, h * .45, h * .28)
    o = np.maximum(o, pc.poly_mask(h, w, [(w * .5, h * .78), (w * .9, h * .2), (w * .9, h * .78)]))
    t = np.zeros((h, w, 3))
    put_text(t, "PRINT", w * .1, h * .93, h * .2, (1, 1, 1), "cond")
    return np.clip(np.maximum(o, t[..., 0]), 0, 1)


def d_screen(rng, w=260, h=190):
    i = np.arange(w)
    j = np.arange(h)
    mesh = ((i[None, :] % 3 == 0) | (j[:, None] % 3 == 0)).astype(float)
    img = np.ones((h, w, 3)) * np.array((.86, .82, .55))
    img *= (1 - .12 * mesh[..., None])
    emul = 1 - stencil_open(h, w)
    blend(img, emul, (.18, .42, .52), .92)
    ink = (stencil_open(h, w) > .5) & (frect(h, w, 5, rng) > .58)
    blend(img, ink.astype(float), RED, .5)
    return img


def d_screen_print(rng, w=260, h=190):
    img = pc.paper_base(h, w, (.95, .94, .9), rng, .05, .05)
    o = stencil_open(h, w)
    partial = np.mgrid[0:h, 0:w][0] > h * .42
    blend(img, o * partial, RED, .93)
    return pc.ink_texture(img, rng, .12)


def d_proof(rng, w=240, h=180):
    img = pc.paper_base(h, w, (.95, .93, .87), rng, .05, .1)
    put_text(img, "Proof", 18, 58, 46, BLACK, "serif_b")
    fill_rect(img, 18, 70, w - 18, 73, RED)
    text_lines(img, 18, 84, w - 18, 160, 10, BLACK, rng, .8)
    put_text(img, "ok", w - 30, h - 10, 18, (.25, .3, .55), "garamond_i", alpha=.8)
    return pc.ink_texture(img, rng, .15)


def d_forme(rng, w=220, h=160):
    img = np.ones((h, w, 3)) * np.array((.30, .30, .32))
    i = np.arange(w)
    img *= (1 - .15 * ((i[None, :] % 5) == 0))[..., None]
    put_text(img, "Proof", w - 18, 50, 40, (.03, .03, .035), "serif_b", "right", mirror=True)
    for r in range(6):
        y = 70 + r * 14
        x = w - 18
        while x > 18:
            wl = rng.uniform(10, 34)
            fill_rect(img, max(18, x - wl), y, x, y + 7, (.04, .04, .045), .9)
            x -= wl + 5
    return img


def d_ink_patch(rng, w=260, h=160):
    slab = np.ones((h, w, 3)) * np.array((.52, .53, .54))
    ys, xs = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xs / 18, (w - xs) / 18, ys / 14, (h - ys) / 14])
    edge = np.clip(edge + (frect(h, w, 9, rng) - .5) * 1.2, 0, 1)
    streak = .85 + .15 * np.sin(ys * .9 + frect(h, w, 4, rng) * 6)
    ink = np.ones((h, w, 3)) * np.array((.05, .07, .16)) * streak[..., None]
    a = edge[..., None]
    return slab * (1 - a) + ink * a, .58 - .48 * edge


def d_marble(rng, w=220, h=160):
    ys, xs = np.mgrid[0:h, 0:w]
    warp = frect(h, w, 4, rng, 5) * 40
    band = np.sin((xs + warp * 2.0) * .09 + ys * .02)
    img = np.ones((h, w, 3)) * np.array((.86, .82, .70))
    blend(img, (band > .55).astype(float), (.55, .18, .15), .85)
    blend(img, (band < -.6).astype(float), (.15, .25, .4), .85)
    blend(img, (np.abs(band) < .06).astype(float), (.95, .9, .8), .9)
    return img


def d_label(rng, text, w=120, h=60, fk="mono", bg=(.93, .9, .8), fg=(.15, .15, .2)):
    img = np.ones((h, w, 3)) * np.array(bg)
    fill_rect(img, 3, 3, w - 3, 5, fg, .6)
    put_text(img, text, w / 2, h * .66, h * .32, fg, fk, "center", max_w=w - 10)
    return pc.ink_texture(img, rng, .06)


def d_brass_label(rng, w=120, h=40):
    img = np.ones((h, w, 3)) * np.array((.72, .55, .26))
    img *= (.85 + .3 * frect(h, w, 6, rng))[..., None]
    fill_rect(img, 3, 3, w - 3, 4, (.3, .2, .08))
    fill_rect(img, 3, h - 4, w - 3, h - 3, (.3, .2, .08))
    put_text(img, "No. 2", w / 2, h * .7, h * .5, (.2, .13, .05), "serif_b", "center")
    return img


def d_roll_end(rng, w=128, h=128):
    ys, xs = np.mgrid[0:h, 0:w] + .5
    dx, dy = xs - w / 2, ys - h / 2
    r = np.sqrt(dx * dx + dy * dy) / (w / 2)
    a = np.arctan2(dy, dx)
    spiral = np.sin((r * 26 + a / (2 * math.pi)) * 2 * math.pi)
    img = np.ones((h, w, 3)) * np.array((.9, .88, .82))
    img *= (1 - .18 * (spiral > .6))[..., None]
    blend(img, (r < .38).astype(float), (.18, .16, .14))
    blend(img, ((r > .38) & (r < .42)).astype(float), (.6, .58, .52))
    return img


def build_atlas():
    rng = np.random.default_rng(7)
    A = pc.Atlas("gr print atlas", 2048, 1280)
    A.put("news0", d_news(rng, variant=0))
    A.put("news1", d_news(rng, variant=1))
    A.put("poster_swiss", d_poster_swiss(rng))
    A.put("poster_bold", d_poster_bold(rng))
    for k in range(3):
        A.put(f"book{k}", d_book(rng, k))
    A.put("stickers", d_stickers(rng))
    A.put("carton_front", d_carton_front(rng))
    A.put("carton_side", d_carton_side(rng))
    for k in range(4):
        A.put(f"zine{k}", d_zine(rng, k))
    A.put("litho", d_litho(rng))
    A.put("screen", d_screen(rng))
    A.put("screen_print", d_screen_print(rng))
    A.put("proof", d_proof(rng))
    A.put("marble", d_marble(rng))
    alb, rough = d_ink_patch(rng)
    A.put("ink_patch", alb, rough)
    A.put("forme", d_forme(rng), .35)
    A.put("tin_lid", d_tin_lid(rng), .35)
    A.put("ream_label", d_ream_label(rng))
    for k in range(6):
        A.put(f"card{k}", d_postcard(rng, k))
    A.put("carton_top", d_carton_top(rng))
    A.put("roll_end", d_roll_end(rng))
    for k in range(3):
        A.put(f"ink_label{k}", d_ink_label(rng, k), .4)
    for k in range(3):
        A.put(f"spine{k}", d_spine(rng, k))
    A.put("brass_label", d_brass_label(rng), .35)
    A.put("folio_label", d_label(rng, "PRINTS 1–24"))
    A.put("tube_label", d_label(rng, "do not fold", fk="garamond_i"))
    return A


def page_edge_mat():
    n = 128
    rng = np.random.default_rng(3)
    j = np.arange(n)
    lines = ((j % 3) == 0).astype(float)[:, None] * np.ones((1, n))
    alb = np.ones((n, n, 3)) * np.array((.92, .9, .84))
    alb *= (1 - .1 * lines - .06 * m.fbm(n, 6, rng, 3))[..., None]
    return pc.arrays_mat("gr page edges", alb, .9, h=lines * .4, normal=.4)


# ---------------------------------------------------------------- materials

M = {}


def mats():
    M["iron"] = P("gr press iron", "print_paint", (.13, .21, .18), 512, 11, normal=.5)
    M["iron_black"] = P("gr black iron", "print_paint", (.045, .045, .045), 256, 12, normal=.5)
    M["steel"] = P("gr steel", "brushed", (.66, .66, .64), 256, 13, metallic=1, normal=.3)
    M["lead"] = P("gr type metal", "chrome", (.38, .38, .40), 256, 14, metallic=.8, normal=.4)
    M["brass"] = P("gr brass", "brass", None, 256, 15, metallic=1, normal=.3)
    M["copper"] = P("gr copper", "brass", (.66, .34, .2), 256, 16, metallic=1, normal=.3)
    M["wood"] = P("gr wood", "wood", (.56, .40, .24), 512, 17, normal=.5)
    M["wood_dark"] = P("gr wood dark", "wood", (.24, .14, .08), 256, 18, normal=.5)
    M["ply"] = P("gr plywood", "wood", (.70, .58, .42), 512, 19, normal=.4)
    M["frame_wood"] = P("gr frame wood", "wood", (.10, .08, .06), 256, 20, normal=.4)
    M["paper"] = pc.clean_paper("gr paper", (.92, .90, .84), 256, 21)
    M["newsprint"] = pc.clean_paper("gr newsprint", (.84, .82, .75), 256, 22, fibre=.1, fleck=.4)
    M["board_white"] = pc.clean_paper("gr white board", (.94, .93, .91), 128, 23, fibre=.04)
    M["tympan"] = pc.clean_paper("gr oiled tympan", (.80, .72, .52), 128, 25, fibre=.12, fleck=.5)
    M["kraft"] = pc.clean_paper("gr kraft", (.55, .41, .26), 256, 24, fibre=.18, fleck=.8, normal=.5)
    M["rubber"] = P("gr rubber", "rubber", (.04, .04, .045), 256, 25, normal=.3)
    M["squeegee"] = P("gr squeegee rubber", "rubber", (.62, .36, .10), 128, 26, normal=.3)
    M["cloth_navy"] = P("gr cloth navy", "fabric", (.10, .14, .28), 256, 27, normal=.5)
    M["cloth_cream"] = P("gr cloth cream", "fabric", (.82, .78, .68), 256, 28, normal=.5)
    M["cloth_green"] = P("gr cloth green", "fabric", (.12, .28, .22), 256, 29, normal=.5)
    M["cloth_black"] = P("gr cloth black", "fabric", (.07, .07, .07), 256, 30, normal=.5)
    M["twine"] = P("gr twine", "fabric", (.66, .55, .38), 128, 31, normal=.6)
    M["leather"] = P("gr leather", "leatherette", (.30, .16, .08), 128, 32, normal=.5)
    M["tin"] = P("gr tin mint", "enamel", (.52, .74, .66), 256, 33, normal=.3)
    M["can"] = F("gr tinplate", (.72, .72, .70), 1.0, .32)
    M["ink"] = F("gr ink black", (.02, .025, .04), 0, .18)
    M["ink_red"] = F("gr ink vermilion", (.62, .06, .03), 0, .25)
    M["ink_blue"] = F("gr ink cyan", (.0, .35, .6), 0, .2)
    M["glass"] = F("gr glass", (.9, .95, .95), 0, .03, alpha=.12)
    M["band"] = F("gr rubber band", (.78, .42, .22), 0, .6)
    M["tape"] = F("gr parcel tape", (.66, .48, .26), 0, .35)
    M["white_plastic"] = F("gr white plastic", (.88, .87, .84), 0, .45)
    M["mat_board"] = F("gr mat board", (.93, .91, .86), 0, .9)
    M["tissue"] = F("gr tissue", (.95, .95, .93), 0, .95)
    M["edges"] = page_edge_mat()
    for nm, c in (("cream", (.92, .88, .76)), ("red", (.78, .16, .1)), ("blue", (.16, .3, .62)),
                  ("yellow", (.95, .78, .25)), ("grey", (.55, .55, .53)), ("black", (.08, .08, .09))):
        M["sheet_" + nm] = F("gr sheet " + nm, c, 0, .9)


# ---------------------------------------------------------------- variants

def root(v):
    return m.empty(f"{K}.{v}")


def proof_press(A):
    r = root("proof_press")
    iron, steel, lead, wood = M["iron"], M["steel"], M["lead"], M["wood"]
    prof = [(-.28, 0), (-.236, 0), (-.206, .03), (.206, .03), (.236, 0), (.28, 0), (.28, .066), (.272, .074),
            (-.272, .074), (-.28, .066)]
    pc.prism("bed casting", prof, -.125, .125, iron, r, bev=.003, axis="Y")
    for x in (-.258, .258):
        for y in (-.105, .105):
            m.cyl("foot pad", (x, y, .002), .012, .004, M["rubber"], r, verts=12, bev=0, uv=.05)
    pc.blk("ground bed", (-.262, -.103, .074), (.262, .103, .0805), steel, r, bev=.001)
    for sy in (-1, 1):
        pc.blk("bed bearer", (-.276, sy * .108 - .008, .066), (.276, sy * .108 + .008, .1038), steel, r, bev=.0015)
        for x in (-.2, 0, .2):
            m.cyl("bearer screw", (x, sy * .108, .1039), .0035, .001, M["brass"], r, verts=8, bev=0, uv=.05)
    for x in (-.25, .25):
        for z in (.022, .05):
            m.cyl("hex bolt", (x, -.1255, z), .006, .004, steel, r, axis="Y", verts=6, bev=0, uv=.05)
    pc.face_quad("maker plate", (0, -.1256, .045), (.07, .022), "-Y", A.mat, r, A.uv("brass_label"))
    # forme: chase, furniture, quoins, type block
    cx = .075
    for (lo, hi) in (((cx - .1, -.085), (cx + .1, -.073)), ((cx - .1, .073), (cx + .1, .085)),
                     ((cx - .1, -.073), (cx - .088, .073)), ((cx + .088, -.073), (cx + .1, .073))):
        pc.blk("chase", (*lo, .0805), (*hi, .0985), steel, r, bev=.001)
    tb = (.11, .082)
    pc.blk("type block", (cx - tb[0] / 2, -tb[1] / 2, .0805), (cx + tb[0] / 2, tb[1] / 2, .1035), lead, r, bev=.0004)
    pc.face_quad("type face", (cx, 0, .1037), tb, "+Z", A.mat, r, A.uv("forme"))
    for (lo, hi) in (((cx - .088, -.073), (cx - tb[0] / 2, .073)), ((cx + tb[0] / 2, -.073), (cx + .07, .073)),
                     ((cx - tb[0] / 2, -.073), (cx + tb[0] / 2, -tb[1] / 2)),
                     ((cx - tb[0] / 2, tb[1] / 2), (cx + tb[0] / 2, .073))):
        pc.blk("wood furniture", (*lo, .0805), (*hi, .0985), wood, r, bev=.001, uv=.06)
    for y in (-.03, .03):
        pc.blk("quoin", (cx + .072, y - .012, .0805), (cx + .086, y + .012, .096), steel, r, bev=.001)
    # proof sheet on the feed end
    pc.blk("paper pile", (-.25, -.075, .0805), (-.13, .07, .0835), M["paper"], r, bev=.0005, uv=.08)
    pc.quad("proof sheet", (-.188, -.004, .0838), (.118, .089), A.mat, r, A.uv("proof"), rot=(0, 0, .04))
    # carriage
    R = .045
    X0, X1, Z = .19, -.19, .1038 + R
    car = m.empty(f"{K}.proof_press.carriage", (X0, 0, Z), r)
    cheek = [(-.064, -.040), (.064, -.040), (.064, -.026), (.036, .048), (.018, .058), (-.018, .058), (-.036, .048),
             (-.064, -.026)]
    for sy in (-1, 1):
        y0, y1 = sorted((sy * .126, sy * .140))
        pc.prism("carriage cheek", cheek, y0, y1, iron, car, bev=.003, axis="Y")
        for x in (-.046, .046):
            m.cyl("rail wheel", (x, sy * .113, -.0335), .0095, .012, steel, car, axis="Y", verts=16, uv=.05)
            m.cyl("wheel pin", (x, sy * .141, -.0335), .004, .006, steel, car, axis="Y", verts=8, uv=.05)
        m.cyl("axle boss", (0, sy * .145, 0), .015, .01, steel, car, axis="Y", verts=20, uv=.05)
        pc.rod("handle post", (0, sy * .133, .055), (0, sy * .133, .09), .006, steel, car, verts=10)
    m.cyl("handle grip", (0, 0, .095), .012, .22, M["wood_dark"], car, axis="Y", verts=16, uv=.06)
    for sy in (-1, 1):
        m.cyl("grip ferrule", (0, sy * .118, .095), .0135, .016, steel, car, axis="Y", verts=16, uv=.05)
    cyl = m.empty(f"{K}.proof_press.cylinder", (0, 0, 0), car)
    m.cyl("impression cylinder", (0, 0, 0), R - .001, .25, steel, cyl, axis="Y", verts=40, uv=.08)
    m.cyl("tympan sheet", (0, 0, 0), R, .228, M["tympan"], cyl, axis="Y", verts=40, bev=0, uv=.08)
    pc.blk("gripper bar", (-.007, -.118, R - .003), (.007, .118, R + .004), steel, cyl, bev=.001)
    for sy in (-1, 1):
        m.cyl("cylinder flange", (0, sy * .12, 0), .041, .008, iron, cyl, axis="Y", verts=32, uv=.05)
    m.cyl("cylinder axle", (0, 0, 0), .006, .302, steel, cyl, axis="Y", verts=10, uv=.05)
    n = f"{K}.proof_press:roll"
    m.anim(car, "location", [(1, (X0, 0, Z)), (36, (X1, 0, Z)), (66, (X0, 0, Z))], n)
    th = (X1 - X0) / R
    m.anim(cyl, "rotation_euler", [(1, (0, 0, 0)), (36, (0, th, 0)), (66, (0, 0, 0))], n)
    return r


def ink_roller_tray(A):
    r = root("ink_roller_tray")
    pc.blk("base board", (-.16, -.10, 0), (.16, .10, .016), M["wood"], r, bev=.003)
    pc.blk("inking slab", (-.142, -.086, .016), (.142, .086, .022), M["can"], r, bev=.0015)
    pc.quad("rolled ink", (-.012, 0, .0222), (.2, .128), A.mat, r, A.uv("ink_patch"))
    m.sphere("ink dollop", (.105, .05, .0222), .012, M["ink"], r, scale=(1.5, 1.0, .42), seg=14)
    m.sphere("ink dollop", (.118, .038, .0222), .007, M["ink"], r, scale=(1.3, 1.0, .5), seg=10)
    # palette knife
    knife = []
    with pc.Collect() as c:
        pc.blk("knife blade", (0, -.008, 0), (.075, .008, .0008), M["steel"], None, bev=0)
        m.cyl("knife handle", (-.035, 0, .006), .0065, .07, M["wood_dark"], None, axis="X", verts=10, uv=.05)
        m.cyl("knife ferrule", (-.002, 0, .006), .0055, .008, M["brass"], None, axis="X", verts=10, uv=.05)
    knife = c.objs
    pc.xform(knife, Matrix.Translation((.07, -.06, .0222)) @ Matrix.Rotation(.35, 4, "Z") @ Matrix.Rotation(-.08, 4, "Y"), r)
    # brayer
    Rr = .0175
    X0 = -.03
    br = m.empty(f"{K}.ink_roller_tray.brayer", (X0, 0, .0222 + Rr), r)
    rol = m.empty(f"{K}.ink_roller_tray.roller", (0, 0, 0), br)
    m.cyl("rubber roller", (0, 0, 0), Rr, .1, M["ink"], rol, axis="Y", verts=28, uv=.05)
    for sy in (-1, 1):
        m.cyl("roller hub", (0, sy * .051, 0), .009, .004, M["steel"], rol, axis="Y", verts=14, uv=.05)
    m.cyl("roller axle", (0, 0, 0), .0028, .121, M["steel"], br, axis="Y", verts=8, uv=.05)
    fork = [(0, -.058, 0), (.012, -.058, .012), (.03, -.04, .026), (.045, -.014, .034), (.05, 0, .036),
            (.045, .014, .034), (.03, .04, .026), (.012, .058, .012), (0, .058, 0)]
    pc.polyline_tube("brayer fork", fork, .0029, M["steel"], br, sides=8)
    hp = [(0, 0), (.0055, 0), (.007, .008), (.0105, .03), (.0098, .07), (.0108, .088), (.0075, .1), (0, .102)]
    pc.lathe("brayer handle", hp, M["wood_dark"], br, segs=16, loc=(.05, 0, .036), rot=(0, RAD(62), 0), uvsize=.05)
    pc.lathe("handle ferrule", [(.006, -.004), (.0068, -.004), (.0068, .008), (.006, .008)], M["steel"], br,
             segs=16, loc=(.05, 0, .036), rot=(0, RAD(62), 0), uvsize=.05)
    n = f"{K}.ink_roller_tray:roll"
    Z = .0222 + Rr
    xs = [X0, -.092, .035, X0]
    fr = [1, 16, 40, 56]
    m.anim(br, "location", [(f, (x, 0, Z)) for f, x in zip(fr, xs)], n)
    m.anim(rol, "rotation_euler", [(f, (0, (x - X0) / Rr, 0)) for f, x in zip(fr, xs)], n)
    return r


def portfolio_case(A):
    r = root("portfolio_case")
    W, D = .44, .32
    cloth = M["cloth_navy"]
    pc.blk("base board", (-W / 2, -D / 2, 0), (W / 2, D / 2, .0045), cloth, r, bev=.0012, uv=.08)
    pc.blk("print stack", (-W / 2 + .016, -D / 2 + .013, .0045), (W / 2 - .014, D / 2 - .013, .0175), M["edges"], r,
           bev=.0006, uv=.03)
    pc.quad("top print", (.002, 0, .0177), (W - .05, D - .05), A.mat, r, A.uv("litho"), rot=(0, 0, .012))
    pc.blk("spine cloth", (-W / 2 - .006, -D / 2, 0), (-W / 2 + .004, D / 2, .025), cloth, r, bev=.003, uv=.08)
    for sy in (-1, 1):
        pts = [(W / 2 + .0012, sy * (D / 2 + .0012)), (W / 2 + .0012, sy * (D / 2 - .036)),
               (W / 2 - .036, sy * (D / 2 + .0012))]
        if sy < 0:
            pts = pts[::-1]
        pc.prism("corner tip", pts, -.0004, .005, M["leather"], r, bev=.0006, axis="Z")
    for sy, rz in ((-1, .2), (1, -.15)):
        m.box("ribbon tie", (W / 2 + .03, sy * .07 + .03 * math.sin(rz), .0005), (.075, .014, .0008), M["sheet_red"],
              r, bev=0, rot=(0, 0, rz), uv=.05)
    cov = m.empty(f"{K}.portfolio_case.cover", (-W / 2, 0, .0225), r)
    pc.blk("cover board", (0, -D / 2, -.0045), (W, D / 2, 0), cloth, cov, bev=.0012, uv=.08)
    pc.quad("marbled lining", (W / 2 + .002, 0, -.0046), (W - .02, D - .02), A.mat, cov, A.uv("marble"),
            rot=(math.pi, 0, 0))
    pc.quad("cover label", (W * .58, 0, .00015), (.11, .055), A.mat, cov, A.uv("folio_label"))
    for sy in (-1, 1):
        pts = [(W + .0012, sy * (D / 2 + .0012)), (W + .0012, sy * (D / 2 - .036)), (W - .036, sy * (D / 2 + .0012))]
        if sy < 0:
            pts = pts[::-1]
        pc.prism("corner tip", pts, -.005, .0004, M["leather"], cov, bev=.0006, axis="Z")
        pc.blk("ribbon tie", (W - .004, sy * .07 - .007, -.0012), (W + .06, sy * .07 + .007, -.0004), M["sheet_red"],
               cov, bev=0)
    m.anim(cov, "rotation_euler", [(1, (0, 0, 0)), (24, (0, -RAD(112), 0))], f"{K}.portfolio_case:open")
    return r


def screen_frame(A):
    r = root("screen_frame")
    pc.blk("base board", (-.23, -.18, 0), (.23, .18, .018), M["ply"], r, bev=.002)
    pc.blk("print paper", (-.125, -.115, .018), (.125, .075, .0184), M["paper"], r, bev=0, uv=.08)
    pc.quad("wet print", (0, -.02, .0186), (.25, .183), A.mat, r, A.uv("screen_print"))
    for x in (-.13, .13):
        pc.blk("hinge clamp", (x - .022, .148, .018), (x + .022, .178, .046), M["iron_black"], r, bev=.002)
        m.cyl("clamp screw", (x, .163, .056), .0035, .022, M["steel"], r, verts=8, uv=.05)
        pc.blk("wing nut", (x - .012, .161, .064), (x + .012, .165, .072), M["steel"], r, bev=.001)
    fr = m.empty(f"{K}.screen_frame.frame", (0, .163, .03), r, rot=(-RAD(6), 0, 0))
    wd = M["wood"]
    Yf, Yb = -.325, -.015
    for (lo, hi) in (((-.2, Yf, -.012), (.2, Yf + .03, .014)), ((-.2, Yb - .03, -.012), (.2, Yb, .014)),
                     ((-.2, Yf + .03, -.012), (-.17, Yb - .03, .014)), ((.17, Yf + .03, -.012), (.2, Yb - .03, .014))):
        pc.blk("frame bar", lo, hi, wd, fr, bev=.002, uv=.08)
    cy = (Yf + Yb) / 2
    pc.quad("screen mesh", (0, cy, -.0115), (.34, Yb - Yf - .06), A.mat, fr, A.uv("screen"))
    pc.quad("screen mesh under", (0, cy, -.0118), (.34, Yb - Yf - .06), A.mat, fr, A.uv("screen"), rot=(math.pi, 0, 0))
    for (c, s) in (((0, Yf + .039, -.0112), (.34, .018)), ((0, Yb - .039, -.0112), (.34, .018)),
                   ((-.161, cy, -.0112), (.018, Yb - Yf - .06)), ((.161, cy, -.0112), (.018, Yb - Yf - .06))):
        pc.quad("frame tape", c, s, M["tape"], fr)
    pc.rod("kick leg", (.21, -.26, .0), (.21, -.26, -.05), .0045, M["wood_dark"], fr, verts=8)
    m.cyl("ink bead", (0, -.098, -.0085), .0055, .25, M["ink_red"], fr, axis="X", verts=10, uv=.05)
    sq = m.empty(f"{K}.screen_frame.squeegee", (0, -.075, -.0112), fr, rot=(RAD(12), 0, 0))
    pc.blk("squeegee blade", (-.145, -.0032, 0), (.145, .0032, .032), M["squeegee"], sq, bev=.0008, uv=.05)
    hp = [(-.0125, .028), (.0125, .028), (.0125, .062), (.007, .078), (-.007, .078), (-.0125, .062)]
    pc.prism("squeegee handle", hp, -.152, .152, wd, sq, bev=.002, axis="X")
    n = f"{K}.screen_frame:pull"
    m.anim(sq, "location", [(1, (0, -.075, -.0112)), (8, (0, -.09, -.0112)), (34, (0, -.276, -.0112)),
                             (56, (0, -.075, -.0112))], n)
    return r


def poster_roll(A):
    """Rolled poster, partly unrolled toward the viewer so the printed side lies face-up."""
    r = root("poster_roll")
    L, R = .42, .026
    Yr = .045
    prof = [(0, 0), (R - .0025, 0), (R, .0025), (R, L - .0025), (R - .0025, L), (0, L)]
    pc.lathe("rolled poster", prof, M["paper"], r, segs=28, loc=(-L / 2, Yr, R), rot=(0, RAD(90), 0), uvsize=.12)
    for x, rz in ((-L / 2 - .0002, -math.pi / 2), (L / 2 + .0002, math.pi / 2)):
        pc.disc("roll end", (x, Yr, R), R - .0006, A.mat, r, 24, A.uv("roll_end"), rot=(0, rz, 0))
    for x in (-.12, .13):
        m.torus("rubber band", (x, Yr, R), R + .0006, .0016, M["band"], r, axis="X", seg=28)
    Lf = .15

    def sheet(off):
        def fn(u, v):
            x = -L / 2 + .004 + u * (L - .008)
            y = Yr - v * Lf
            z = .0008 + off + .02 * max(0, (v - .72) / .28) ** 2 + .0015 * math.sin(u * 9) * v
            return (x, y, z)
        return fn
    u0, v0, u1, v1 = A.uv("poster_bold")
    vt = v0 + (v1 - v0) * .27
    o = pc.surface("unrolled print", 16, 10, sheet(.0003), A.mat, r,
                   uvfn=lambda u, v: (u0 + (u1 - u0) * u, vt - (vt - v0) * v))
    o.data.flip_normals()  # u→+X, v→-Y gives a downward normal; print faces up
    pc.surface("unrolled back", 16, 10, sheet(0), M["paper"], r, uvfn=lambda u, v: (u * 3, v))
    return r


def poster_framed(A):
    r = root("poster_framed")
    W, H, fw, fd = .23, .31, .018, .022
    fm = M["frame_wood"]
    with pc.Collect() as c:
        pc.blk("frame top", (-W / 2, -fd / 2, H - fw), (W / 2, fd / 2, H), fm, None, bev=.002, uv=.06)
        pc.blk("frame bottom", (-W / 2, -fd / 2, 0), (W / 2, fd / 2, fw), fm, None, bev=.002, uv=.06)
        pc.blk("frame side", (-W / 2, -fd / 2, fw), (-W / 2 + fw, fd / 2, H - fw), fm, None, bev=.002, uv=.06)
        pc.blk("frame side", (W / 2 - fw, -fd / 2, fw), (W / 2, fd / 2, H - fw), fm, None, bev=.002, uv=.06)
        pc.blk("backing board", (-W / 2 + .006, .004, .006), (W / 2 - .006, .008, H - .006), M["kraft"], None, bev=0)
        iw, ih = W - 2 * fw, H - 2 * fw
        pw, ph = .152, .214
        mx, my = (iw - pw) / 2, (ih - ph) / 2
        zc = H / 2
        for (lo, hi) in (((-iw / 2, 0, zc + ph / 2), (iw / 2, .003, zc + ih / 2)),
                         ((-iw / 2, 0, zc - ih / 2), (iw / 2, .003, zc - ph / 2)),
                         ((-iw / 2, 0, zc - ph / 2), (-pw / 2, .003, zc + ph / 2)),
                         ((pw / 2, 0, zc - ph / 2), (iw / 2, .003, zc + ph / 2))):
            pc.blk("mat board", lo, hi, M["mat_board"], None, bev=.0005, uv=.06)
        pc.face_quad("poster", (0, .0025, zc), (pw, ph), "-Y", A.mat, None, A.uv("poster_swiss"))
        pc.face_quad("glass", (0, -.003, zc), (iw, ih), "-Y", M["glass"], None)
    pc.xform(c.objs, Matrix.Translation((0, 0, .003)) @ Matrix.Rotation(-RAD(9), 4, "X"), r)
    # easel strut (lands on the floor behind)
    top = Vector((0, .012, .2))
    top = Matrix.Rotation(-RAD(9), 4, "X") @ top + Vector((0, 0, .003))
    foot = Vector((0, top.y + .085, 0))
    pc.rod("easel strut", top, foot, .006, M["kraft"], r, verts=6)
    return r


def newspaper_stack(A):
    r = root("newspaper_stack")
    rng = np.random.default_rng(41)
    z = 0
    tops = []
    for i in range(6):
        t = rng.uniform(.007, .011)
        w, d = .30 + rng.uniform(-.006, .004), .205 + rng.uniform(-.004, .004)
        rz = rng.uniform(-.06, .06)
        off = (rng.uniform(-.006, .006), rng.uniform(-.006, .006))
        o = m.box("folded paper", (off[0], off[1], z + t / 2), (w, d, t), M["newsprint"], r, bev=.003,
                  rot=(0, 0, rz), uv=.1)
        tops.append((off, z + t, w, d, rz))
        z += t
    off, zt, w, d, rz = tops[-1]
    pc.quad("front page", (off[0], off[1], zt + .0002), (w - .006, d - .006), A.mat, r,
            A.uv("news0", (0, 0, 1, .5)), rot=(0, 0, rz))
    hx, hy, ht_ = .152, .105, z
    pc.polyline_tube("twine", pc.loop_rect(0, ht_ / 2, hx + .001, ht_ / 2 + .0016, .004, 2, "XZ", .01), .0016,
                     M["twine"], r, sides=5, closed=True)
    pc.polyline_tube("twine", pc.loop_rect(0, ht_ / 2, hy + .001, ht_ / 2 + .0032, .004, 2, "YZ", .03), .0016,
                     M["twine"], r, sides=5, closed=True)
    m.sphere("twine knot", (.03, .01, z + .004), .005, M["twine"], r, seg=8)
    for a in (.3, 2.6):
        pts = [(.03 + .016 * math.cos(a + t) * (1 if k else 1), .01 + .009 * math.sin(a + t), z + .004 + .002 * math.sin(t))
               for k, t in enumerate(np.linspace(-1.2, 1.2, 8))]
        pts = [(.03, .01, z + .004)] + [(.03 + (p[0] - .03) * 1.0, p[1], p[2]) for p in pts] + [(.03, .01, z + .004)]
        pc.polyline_tube("twine bow", pts, .0014, M["twine"], r, sides=5)
    return r


def postcard_rack_small(A):
    r = root("postcard_rack_small")
    base = [(0, 0), (.075, 0), (.075, .006), (.062, .013), (.016, .021), (.011, .03), (0, .031)]
    pc.lathe("rack base", base, M["iron_black"], r, segs=28, uvsize=.06)
    sp = m.empty(f"{K}.postcard_rack_small.spinner", (0, 0, .031), r)
    m.cyl("rack pole", (0, 0, .19), .0055, .36, M["steel"], sp, verts=12, uv=.05)
    m.sphere("pole finial", (0, 0, .375), .01, M["steel"], sp, seg=12)
    d = .062
    card = 0
    for t, z in enumerate((.02, .127, .234)):
        for k in range(4):
            a = k * math.pi / 2 + (t % 2) * math.pi / 4
            with pc.Collect() as c:
                pc.rod("pocket lip", (-.074, -.004, .0), (.074, -.004, .0), .0016, M["steel"], None, verts=6)
                pc.rod("pocket lip", (-.074, -.004, .018), (.074, -.004, .018), .0016, M["steel"], None, verts=6)
                for x in (-.074, .074):
                    pc.rod("pocket side", (x, -.004, 0), (x, .02, .1), .0016, M["steel"], None, verts=6)
                    pc.rod("pocket side", (x, -.004, 0), (x, .022, 0), .0016, M["steel"], None, verts=6)
                pc.rod("pocket arm", (0, .022, .0), (0, d - .003, .0), .0018, M["steel"], None, verts=6)
                pc.rod("pocket arm", (0, .02, .1), (0, d - .003, .1), .0018, M["steel"], None, verts=6)
                for j, (yy, zz, tilt) in enumerate(((.012, .008, .2), (.002, .002, .14))):
                    key = f"card{(card * 2 + j * 3) % 6}"
                    b = m.box("postcard", (0, yy, zz + .045), (.14, .0012, .09), M["board_white"], None, bev=0,
                              rot=(-tilt, 0, 0), uv=.08)
                    q = pc.face_quad("postcard face", (0, yy - .0007, zz + .045), (.136, .086), "-Y", A.mat, None,
                                     A.uv(key))
                    pc.xform([q], Matrix.Translation((0, yy, zz + .045)) @ Matrix.Rotation(-tilt, 4, "X") @
                             Matrix.Translation((0, -yy, -zz - .045)))
            Mx = Matrix.Translation((0, 0, z)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z")
            pc.xform(c.objs, Mx @ Matrix.Translation((0, -d, 0)), sp)
            card += 1
    m.anim(sp, "rotation_euler", [(1, (0, 0, 0)), (40, (0, 0, math.tau))], f"{K}.postcard_rack_small:spin")
    return r


def _book(A, W, D, T, cloth, k, parent, M4):
    with pc.Collect() as c:
        pc.blk("back board", (-W / 2, -D / 2, 0), (W / 2, D / 2, .0026), cloth, None, bev=.0008, uv=.06)
        pc.blk("front board", (-W / 2, -D / 2, T - .0026), (W / 2, D / 2, T), cloth, None, bev=.0008, uv=.06)
        pc.blk("spine", (-W / 2, -D / 2 - .0015, 0), (W / 2, -D / 2 + .004, T), cloth, None, bev=.0018, uv=.06)
        pc.blk("page block", (-W / 2 + .0035, -D / 2 + .003, .0026), (W / 2 - .0035, D / 2 - .004, T - .0026),
               M["edges"], None, bev=0, uv=.02)
        pc.quad("jacket cover", (0, .001, T + .0002), (D - .006, W - .006), A.mat, None, A.uv(f"book{k}"),
                rot=(0, 0, math.pi / 2))
        pc.face_quad("jacket spine", (0, -D / 2 - .0017, T / 2), (W - .01, T - .003), "-Y", A.mat, None,
                     A.uv(f"spine{k}"))
    pc.xform(c.objs, M4, parent)


def book_stack_design(A):
    r = root("book_stack_design")
    z = 0
    specs = [(.30, .24, .034, M["cloth_cream"], 0, .03, (.0, .0)), (.28, .245, .029, M["cloth_green"], 1, -.05, (.01, .006)),
             (.26, .2, .046, M["cloth_black"], 2, .08, (-.012, -.004))]
    for W, D, T, cl, k, rz, (dx, dy) in specs:
        _book(A, W, D, T, cl, k, r, Matrix.Translation((dx, dy, z)) @ Matrix.Rotation(rz, 4, "Z"))
        z += T
    return r


def zine_bundle(A):
    r = root("zine_bundle")
    w, d, t = .148, .21, .0032
    z = 0
    for i in range(5):
        pc.blk("zine", (-w / 2, -d / 2, z), (w / 2, d / 2, z + t), M["paper"], r, bev=.0006, uv=.06)
        z += t
    pc.quad("bundle cover", (0, 0, z + .0002), (w - .002, d - .002), A.mat, r, A.uv("zine1"))
    pc.band("paper band", pc.loop_rect(0, z / 2, w / 2 + .0008, z / 2 + .0008, .0012, 2, "XZ", -.02), .014,
            (0, 1, 0), M["kraft"], r)
    rng = np.random.default_rng(5)
    for k, (rz, dx, dy) in enumerate(((-.16, .03, .01), (.05, -.012, -.02), (.2, .02, -.012))):
        with pc.Collect() as c:
            pc.blk("zine", (-w / 2, -d / 2, 0), (w / 2, d / 2, t), M["paper"], None, bev=.0006, uv=.06)
            pc.quad("zine cover", (0, 0, t + .0002), (w - .002, d - .002), A.mat, None, A.uv(f"zine{[0, 2, 3][k]}"))
            for y in (-.05, .05):
                pc.blk("staple", (-w / 2 + .006, y - .006, t), (-w / 2 + .0075, y + .006, t + .0006), M["steel"], None,
                       bev=0)
        pc.xform(c.objs, Matrix.Translation((dx, dy, z + .0006 + k * (t + .0004))) @ Matrix.Rotation(rz, 4, "Z"), r)
    return r


def printing_plate(A):
    r = root("printing_plate")
    pw, ph = .12, .09
    nu, nv = 60, 45
    S = 4
    hm, wm = (nv + 1) * S, (nu + 1) * S
    img = np.zeros((hm, wm, 3))
    put_text(img, "G", wm * .76, hm * .84, hm * .9, (1, 1, 1), "serif_b", "center", mirror=True)
    v = np.clip(np.mgrid[0:hm, 0:wm][1] / wm * 1.4 - .1, 0, 1)
    dots = pc.halftone(hm, wm, 9.0, lambda cx, cy: np.clip(cx / wm * 1.3 - .05, 0, 1), .5)
    region = np.zeros((hm, wm)); region[int(hm * .1):int(hm * .9), int(wm * .06):int(wm * .46)] = 1
    mask = np.maximum(img[..., 0], dots * region)
    border = np.zeros((hm, wm)); b = 5
    border[:b] = border[-b:] = 1; border[:, :b] = border[:, -b:] = 1
    border[b + 6:-b - 6, b + 6:-b - 6] = 0
    border[:b + 6] = 1; border[-b - 6:] = 1; border[:, :b + 6] = 1; border[:, -b - 6:] = 1
    border[b + 2:b + 6, b + 2:-b - 2] = 0; border[-b - 6:-b - 2, b + 2:-b - 2] = 0
    border[b + 2:-b - 2, b + 2:b + 6] = 0; border[b + 2:-b - 2, -b - 6:-b - 2] = 0
    mask = np.maximum(mask, border)
    k = np.ones(3) / 3
    sm = np.apply_along_axis(lambda x: np.convolve(x, k, "same"), 0, mask)
    sm = np.apply_along_axis(lambda x: np.convolve(x, k, "same"), 1, sm)
    hg = sm[S // 2::S, S // 2::S][:nv + 1, :nu + 1]
    hg = np.flipud(hg)
    copper = np.ones((hm, wm, 3)) * np.array((.70, .38, .22))
    copper *= (.8 + .3 * frect(hm, wm, 8, np.random.default_rng(2)))[..., None]
    alb = copper * (1 - sm[..., None] * .85) + np.array((.04, .04, .05)) * sm[..., None] * .85
    rough = .32 + .25 * sm
    pm = pc.arrays_mat("gr etched plate", alb, rough, h=sm, metallic=.85, normal=.6)
    with pc.Collect() as c:
        pc.blk("mount block", (-pw / 2, -ph / 2, 0), (pw / 2, ph / 2, .0213), M["wood"], None, bev=.0012, uv=.06)
        pc.blk("plate edge", (-pw / 2 + .002, -ph / 2 + .002, .0213), (pw / 2 - .002, ph / 2 - .002, .022), M["copper"],
               None, bev=0, uv=.05)
        pc.relief_grid("etched relief", hg, (pw - .004, ph - .004), .0233, .0012, pm, None, z_floor=.0218)
    tilt = RAD(62)
    Mx = Matrix.Translation((0, .012, 0)) @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Translation((0, ph / 2, 0))
    pc.xform(c.objs, Mx, r)
    pc.blk("rest block", (-.05, .021, 0), (.05, .05, .018), M["wood_dark"], r, bev=.0015, uv=.06)
    return r


def paper_ream(A):
    r = root("paper_ream")
    W, D, H = .297, .21, .05
    wraps = [pc.clean_paper("gr ream wrap blue", (.50, .58, .66), 128, 51, fibre=.1),
             pc.clean_paper("gr ream wrap ochre", (.80, .66, .40), 128, 52, fibre=.1)]
    for i, (rz, dx, dy) in enumerate(((0, 0, 0), (.12, .012, -.006))):
        with pc.Collect() as c:
            pc.blk("wrapped ream", (-W / 2, -D / 2, 0), (W / 2, D / 2, H), wraps[i], None, bev=.0025, uv=.1)
            for sx in (-1, 1):
                pts = [(-D / 2 + .006, .004), (D / 2 - .006, .004), (D / 2 - .028, H * .56), (-D / 2 + .028, H * .56)]
                x0 = sx * (W / 2 + .0002)
                pc.prism("end fold", pts, min(x0, x0 + sx * .0009), max(x0, x0 + sx * .0009), wraps[i], None, bev=0,
                         axis="X")
            pc.quad("ream label", (-.04, 0, H + .0002), (.12, .0825), A.mat, None, A.uv("ream_label"))
            if i == 1:
                pc.quad("torn corner", (W / 2 - .03, -D / 2 + .028, H + .0003), (.07, .05), M["paper"], None,
                        rot=(0, 0, .5))
                o = m.box("torn flap", (W / 2 - .03, -D / 2 + .052, H + .006), (.06, .0006, .018), wraps[i], None,
                          bev=0, rot=(RAD(-60), 0, .5), uv=.1)
        pc.xform(c.objs, Matrix.Translation((dx, dy, i * H)) @ Matrix.Rotation(rz, 4, "Z"), r)
    return r


def mockup_box(A):
    r = root("mockup_box")
    W, D, H, t = .10, .065, .16, .0015
    bw = M["board_white"]
    pc.blk("carton base", (-W / 2, -D / 2, 0), (W / 2, D / 2, t), bw, r, bev=0, uv=.05)
    pc.blk("carton wall", (-W / 2, -D / 2, 0), (W / 2, -D / 2 + t, H), bw, r, bev=0, uv=.05)
    pc.blk("carton wall", (-W / 2, D / 2 - t, 0), (W / 2, D / 2, H), bw, r, bev=0, uv=.05)
    pc.blk("carton wall", (-W / 2, -D / 2, 0), (-W / 2 + t, D / 2, H), bw, r, bev=0, uv=.05)
    pc.blk("carton wall", (W / 2 - t, -D / 2, 0), (W / 2, D / 2, H), bw, r, bev=0, uv=.05)
    pc.face_quad("print front", (0, -D / 2 - .0002, H / 2), (W, H), "-Y", A.mat, r, A.uv("carton_front"))
    pc.face_quad("print back", (0, D / 2 + .0002, H / 2), (W, H), "+Y", A.mat, r, A.uv("carton_front"))
    pc.face_quad("print side", (W / 2 + .0002, 0, H / 2), (D, H), "+X", A.mat, r, A.uv("carton_side"))
    pc.face_quad("print side", (-W / 2 - .0002, 0, H / 2), (D, H), "-X", A.mat, r, A.uv("carton_side"))
    with pc.Collect() as c:
        pc.blk("lid flap", (-W / 2, -D, 0), (W / 2, 0, t), bw, None, bev=0, uv=.05)
        pc.blk("tuck tab", (-W / 2 + .004, -D - .016, 0), (W / 2 - .004, -D, t), bw, None, bev=0, uv=.05)
        pc.quad("lid print", (0, -D / 2, t + .0002), (W, D), A.mat, None, A.uv("carton_top"), rot=(0, 0, math.pi))
    pc.xform(c.objs, Matrix.Translation((0, D / 2, H)) @ Matrix.Rotation(-RAD(112), 4, "X"), r)
    for sx in (-1, 1):
        with pc.Collect() as c:
            pc.blk("dust flap", (0, -D / 2 + .004, 0), (.03, D / 2 - .004, t), bw, None, bev=0, uv=.05)
        pc.xform(c.objs, Matrix.Translation((sx * (W / 2 - t), 0, H)) @ Matrix.Rotation(0 if sx > 0 else math.pi, 4, "Z")
                 @ Matrix.Rotation(-RAD(62), 4, "Y"), r)
    m.sphere("tissue paper", (0, 0, H - .012), .04, M["tissue"], r, scale=(1.1, .72, .45), seg=10)
    return r


def sticker_sheet_tin(A):
    r = root("sticker_sheet_tin")
    pc.prism("tin body", pc.rounded_rect(.12, .085, .012, 3), 0, .024, M["tin"], r, bev=.0015, axis="Z")
    for i, (rz, dz) in enumerate(((.05, .0002), (-.08, .0006), (.02, .001))):
        pc.quad("sticker sheet", (.002 * i, -.002 * i, .024 + dz), (.1, .077), A.mat, r,
                A.uv("stickers", (0, .1, 1, .9)), rot=(0, 0, rz))
    with pc.Collect() as c:
        pc.prism("tin lid", pc.rounded_rect(.123, .088, .013, 3), 0, .0085, M["tin"], None, bev=.0015, axis="Z")
        pc.quad("lid print", (0, 0, .0087), (.112, .078), A.mat, None, A.uv("tin_lid"))
    pc.xform(c.objs, Matrix.Translation((0, .066, .0)) @ Matrix.Rotation(RAD(72), 4, "X") @
             Matrix.Translation((0, .044, 0)), r)
    return r


def paper_offcuts(A):
    r = root("paper_offcuts")
    rng = np.random.default_rng(9)
    cols = ["cream", "red", "blue", "yellow", "grey", "black", "cream"]
    z = 0
    for i in range(16):
        w, d = rng.uniform(.04, .16), rng.uniform(.012, .06)
        rz = rng.uniform(0, math.pi)
        x, y = rng.uniform(-.07, .07), rng.uniform(-.05, .05)
        z += .0009
        if i % 5 == 4:
            key = ["poster_swiss", "poster_bold", "news1"][i % 3]
            pc.quad("printed offcut", (x, y, z), (w, d), A.mat, r, A.uv(key, (.1, .3, .1 + w * 3, .3 + d * 3)),
                    rot=(0, 0, rz))
        else:
            m.box("offcut", (x, y, z), (w, d, .0006), M["sheet_" + cols[i % len(cols)]], r, bev=0, rot=(0, 0, rz),
                  uv=.1)
    return r


def ink_cans(A):
    r = root("ink_cans")
    specs = [(.037, .07, (-.055, .02), 0), (.045, .05, (.04, .03), 1), (.03, .085, (.0, -.045), 2)]
    for i, (R, H, (x, y), k) in enumerate(specs):
        prof = [(0, 0), (R - .002, 0), (R, .003), (R, H - .006), (R + .0015, H - .004), (R + .0015, H), (R - .003, H),
                (R - .003, H - .002), (0, H - .002)]
        pc.lathe("ink can", prof, M["can"], r, segs=28, loc=(x, y, 0), uvsize=.08)
        u0, v0, u1, v1 = A.uv(f"ink_label{k}")
        def fn(u, v, R=R, H=H, x=x, y=y):
            a = -math.pi / 2 - .6 + u * 2 * math.pi
            return (x + (R + .0004) * math.cos(a), y + (R + .0004) * math.sin(a), H * (.12 + v * .66))
        pc.surface("can label", 28, 1, fn, A.mat, r, uvfn=lambda u, v: (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v),
                   smooth=True)
        if i != 1:
            pc.lathe("can lid", [(0, H + .006), (R - .004, H + .006), (R - .002, H + .0045), (R + .002, H + .0045),
                                 (R + .002, H), (R - .001, H)], M["can"], r, segs=28, loc=(x, y, 0), uvsize=.08)
        else:
            pc.disc("ink surface", (x, y, H - .003), R - .003, M["ink_blue"], r, 24)
    pc.lathe("loose lid", [(.044, 0), (.047, 0), (.047, .006), (.044, .0075), (.04, .0075), (0, .0075)], M["can"], r,
             segs=28, loc=(.105, -.035, .046), rot=(RAD(-75), 0, .3), uvsize=.08, smooth=False)
    m.sphere("ink skin", (.1045, -.0365, .044), .02, M["ink_blue"], r, scale=(1, .12, 1), seg=12)
    return r


def poster_tube_bundle(A):
    r = root("poster_tube_bundle")
    L = .56
    specs = [(.034, (0, -.036, .034)), (.038, (0, .038, .038)), (.03, (0, .0, .085)), (.026, (.0, -.07, .026))]
    for R, (x, y, z) in specs:
        prof = [(R - .002, 0), (R, 0), (R, L), (R - .002, L)]
        pc.lathe("poster tube", prof, M["kraft"], r, segs=20, loc=(-L / 2, y, z), rot=(0, RAD(90), 0), uvsize=.12)
        for sx in (-1, 1):
            cap = [(R + .0015, 0), (R + .0015, .012), (R - .003, .0135), (0, .0135)]
            pc.lathe("end cap", cap, M["white_plastic"], r, segs=20, smooth=False,
                     loc=(sx * (L / 2 - .006), y, z),
                     rot=(0, RAD(90) * sx, 0), uvsize=.05)
    pc.face_quad("tube label", (.1, -.072, .03), (.07, .035), "-Y", A.mat, r, A.uv("tube_label"))
    for xx in (-.17, .17):
        pts = pc.loop_rect(-.022, .056, .062, .058, .028, 3, "YZ", xx)
        pc.band("bundle tape", pts, .012, (1, 0, 0), M["tape"], r)
    return r


# ---------------------------------------------------------------- manifest + main

def clip(v, action, trigger, label):
    return {"name": f"{K}.{v}:{action}", "trigger": trigger, "label": label}


SPECS = [
    ("proof_press", proof_press, "hero", "탁상 교정 인쇄기", ["counter", "table", "shelf"], [("roll", "click", "롤러 굴리기")]),
    ("ink_roller_tray", ink_roller_tray, "hero", "잉크 롤러와 잉크판", ["shelf", "counter", "table"], [("roll", "click", "롤러 밀기")]),
    ("portfolio_case", portfolio_case, "hero", "천 포트폴리오 케이스", ["shelf", "counter", "table"], [("open", "toggle", "열기")]),
    ("screen_frame", screen_frame, "hero", "실크스크린 틀", ["counter", "table", "shelf"], [("pull", "click", "스퀴지 밀기")]),
    ("poster_roll", poster_roll, "item", "말린 포스터", ["shelf", "counter", "table"], []),
    ("poster_framed", poster_framed, "item", "액자 포스터", ["shelf", "counter", "wall"], []),
    ("newspaper_stack", newspaper_stack, "item", "묶은 신문 더미", ["shelf", "counter", "floor"], []),
    ("postcard_rack_small", postcard_rack_small, "item", "엽서 회전 진열대", ["counter", "table"], [("spin", "click", "돌리기")]),
    ("book_stack_design", book_stack_design, "item", "디자인 화집 더미", ["shelf", "counter", "table"], []),
    ("zine_bundle", zine_bundle, "item", "진 묶음", ["shelf", "counter", "table"], []),
    ("printing_plate", printing_plate, "item", "인쇄 동판", ["shelf", "counter"], []),
    ("paper_ream", paper_ream, "item", "포장된 종이 묶음", ["shelf", "counter", "floor"], []),
    ("mockup_box", mockup_box, "item", "패키지 목업 상자", ["shelf", "counter"], []),
    ("sticker_sheet_tin", sticker_sheet_tin, "item", "스티커 틴 케이스", ["shelf", "counter", "table"], []),
    ("paper_offcuts", paper_offcuts, "prop", "종이 자투리", ["shelf", "counter", "table"], []),
    ("ink_cans", ink_cans, "prop", "잉크 캔", ["shelf", "counter", "floor"], []),
    ("poster_tube_bundle", poster_tube_bundle, "prop", "포스터 통 묶음", ["shelf", "floor"], []),
]

HEROES = [f"{K}.{s[0]}" for s in SPECS if s[2] == "hero"]


def main():
    a = pc.args()
    m.reset()
    bpy.context.scene.render.fps = 30  # clips are authored at 30 fps (CONTRACT)
    A = build_atlas()
    A.material()
    mats()
    roots, man = [], {}
    for v, fn, role, label, disp, clips in SPECS:
        rt = fn(A)
        pc.finalize(rt)
        roots.append(rt)
        e = {"label": label, "role": role, "display": disp, "tris": pc.tris(rt)}
        if clips:
            e["clips"] = [clip(v, *c) for c in clips]
        man[rt.name] = e
    snap = pc.snapshot_parts()
    manifest, step, cols = m.export(KIT, roots, man, meta={"feature": "graphic"})
    pc.restore_parts(snap)
    for v in manifest["variants"]:
        print(f"VAR {v['node']:<36} {v['role']:<5} tris={v['tris']:>6} size={v['size']} parts={len(v['parts'])}")
    if "sheet" in a:
        pc.sheet(KIT, [rt.name for rt in roots], cols=6, cell=(340, 290), samples=12)
    if "close" in a:
        pc.closeups(KIT, HEROES, res=(800, 640), samples=18)
    if "open" in a:
        pc.set_frame_pose(24)
        pc.closeups(KIT, [f"{K}.portfolio_case", f"{K}.proof_press", f"{K}.screen_frame"], res=(700, 560),
                    samples=14, suffix="_anim")
    if "preview" in a:
        bpy.context.scene.frame_set(1)
        m.preview(KIT, step, cols, res=(1400, 900), samples=16)


main()
