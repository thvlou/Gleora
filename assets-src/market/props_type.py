"""TYPE 가게 소품 키트 — 활자 · 서체 · 문방구 (props_type).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_type.py -- [sheet] [close] [open]

- 나무 활자(A·G·R·&)는 Blender 내장 폰트 FONT 곡선을 압출해 실제 형상으로 만들고, 실물 활자처럼 좌우 반전한다.
- 납 활자 면·견본집·타자 원고·자판 글자 등 인쇄면은 한 장의 아틀라스(2048×1280)에 numpy 로 그린다.
  (일반 단어·팬그램·무의미 문구만. 실존 서체 이름·상표 없음)
- hero 4종(휴대용 타자기·활자 케이스 서랍·조판 스틱·엠보싱 라벨기)은 이름 붙은 부품 + NLA 클립.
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

KIT = "props_type"
K = "TYPE"
RAD = math.radians
INK = (.08, .08, .1)
RED = (.72, .1, .08)
VIOLET = (.36, .16, .48)


def frect(h, w, cells, rng, octv=4):
    return m.fbm(max(h, w), cells, rng, octv)[:h, :w]


def text_lines(img, x0, y0, x1, y1, lh, color, rng, alpha=.7, bar=.42):
    y = y0
    while y + lh * bar <= y1:
        x = x0
        end = x1 if rng.random() > .14 else x0 + (x1 - x0) * rng.uniform(.25, .8)
        while x < end - 2:
            wl = rng.uniform(1.6, 6.5) * lh * .55
            fill_rect(img, x, y, min(x + wl, end), y + lh * bar, color, alpha * rng.uniform(.75, 1))
            x += wl + lh * .38
        y += lh


# ---------------------------------------------------------------- printed designs

def d_specimen_left(rng, w=300, h=420):
    img = pc.paper_base(h, w, (.95, .93, .87), rng, .05, .12)
    put_text(img, "ANTIQUA", w / 2, 34, 15, INK, "serif", "center", spacing=1.4)
    fill_rect(img, 30, 44, w - 30, 45, RED)
    put_text(img, "Aa", w / 2, 215, 150, INK, "garamond", "center")
    put_text(img, "Rg", w * .3, 300, 64, INK, "garamond_i", "center")
    put_text(img, "&", w * .72, 300, 70, RED, "garamond_i", "center")
    put_text(img, "72 pt", 30, 340, 12, RED, "serif")
    text_lines(img, 30, 352, w - 30, 400, 8, INK, rng, .55)
    put_text(img, "12", w / 2, h - 10, 10, INK, "serif", "center")
    return img


def d_specimen_right(rng, w=300, h=420):
    img = pc.paper_base(h, w, (.95, .93, .87), rng, .05, .12)
    rows = [("48", "ABCDEFGHIJKLM", 30), ("", "NOPQRSTUVWXYZ", 30), ("36", "abcdefghijklm", 27),
            ("", "nopqrstuvwxyz", 27), ("24", "1234567890 &?!", 24), ("18", "Hamburgefonstiv", 21),
            ("12", "The quick brown fox jumps", 15)]
    y = 50
    for lab, s, px in rows:
        if lab:
            put_text(img, lab, 14, y, 9, RED, "serif")
        put_text(img, s, 36, y, px, INK, "garamond", max_w=w - 48)
        y += px * 1.25 + 4
    fill_rect(img, 36, y - 6, w - 14, y - 5, RED)
    text_lines(img, 36, y + 4, w - 14, h - 30, 9, INK, rng, .55)
    put_text(img, "13", w / 2, h - 10, 10, INK, "serif", "center")
    return img


def d_typed(rng, w=300, h=420):
    img = pc.paper_base(h, w, (.96, .95, .92), rng, .04, .06)
    lines = ["5 November", "", "Dear friend,", "", "The quick brown fox jumps", "over the lazy dog. 0123456789",
             "Pack my box with five dozen", "liquor jugs. xxxxx  Sphinx of", "black quartz, judge my vow.", "",
             "Yours, with ink on the fingers,"]
    y = 40
    for i, s in enumerate(lines):
        if s:
            col = RED if i == 8 else (.06, .06, .09)
            put_text(img, s, 22, y, 14.5, col, "mono", alpha=.9 + .1 * rng.random(), offset=.012)
        y += 17
    return pc.ink_texture(img, rng, .12)


KEYS = ["1234567890-", "QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,./"]


def d_keys(rng, cell=40):
    chars = "".join(KEYS)
    cols = 11
    rows = math.ceil(len(chars) / cols)
    img = np.ones((rows * cell, cols * cell, 3)) * np.array((.05, .05, .05))
    for i, ch in enumerate(chars):
        r, c = divmod(i, cols)
        cx, cy = c * cell + cell / 2, r * cell + cell / 2
        blend(img, pc.ring_mask(*img.shape[:2], cx, cy, cell * .42, cell * .5), (.18, .18, .17))
        put_text(img, ch, cx, cy + cell * .2, cell * .52, (.93, .92, .86), "bold", "center")
    return img


SORT_CH = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789&?!.,;:-aeinorst"


def d_sorts(rng, cols=16, rows=6, cell=26):
    img = np.ones((rows * cell, cols * cell, 3)) * np.array((.56, .56, .58))
    img *= (.85 + .3 * frect(rows * cell, cols * cell, 12, rng))[..., None]
    for i in range(rows * cols):
        r, c = divmod(i, cols)
        ch = SORT_CH[i % len(SORT_CH)]
        x0, y0 = c * cell, r * cell
        fill_rect(img, x0, y0, x0 + cell, y0 + 1.2, (.12, .12, .13))
        fill_rect(img, x0, y0, x0 + 1.2, y0 + cell, (.12, .12, .13))
        put_text(img, ch, x0 + cell / 2, y0 + cell * .78, cell * .78, (.04, .04, .05), "garamond", "center",
                 mirror=True)
    return img


STICK_TEXT = ["In the beginning was the", "word, set by hand in lead", "and spaced with care, line", "by line, until the page"]


def d_stick(rng, k, w=440, h=26):
    img = np.ones((h, w, 3)) * np.array((.56, .56, .58))
    img *= (.85 + .3 * frect(h, w, 14, rng))[..., None]
    put_text(img, STICK_TEXT[k], w - 6, h * .78, h * .8, (.04, .04, .05), "garamond", "right", mirror=True,
             max_w=w - 12)
    x = 0
    while x < w:
        fill_rect(img, x, 0, x + 1, h, (.14, .14, .15), .6)
        x += rng.uniform(5, 13)
    fill_rect(img, 0, 0, w, 1, (.14, .14, .15))
    return img


def d_galley(rng, w=260, h=190):
    img = np.ones((h, w, 3)) * np.array((.54, .54, .56))
    img *= (.85 + .3 * frect(h, w, 12, rng))[..., None]
    put_text(img, "Chapter One", w - 14, 34, 24, (.04, .04, .05), "garamond", "right", mirror=True)
    y = 52
    while y < h - 10:
        x = w - 14
        while x > 14:
            wl = rng.uniform(10, 36)
            fill_rect(img, max(14, x - wl), y, x, y + 7, (.05, .05, .06), .92)
            x -= wl + 5
        y += 13
    return img


def d_ruled(rng, w=256, h=340):
    img = pc.paper_base(h, w, (.96, .96, .93), rng, .04, .05)
    for y in range(44, h, 12):
        fill_rect(img, 0, y, w, y + 1, (.45, .6, .85), .8)
    fill_rect(img, 34, 0, 35.5, h, (.85, .3, .3), .8)
    put_text(img, "notes", 44, 34, 12, (.2, .25, .45), "garamond_i", alpha=.8)
    return img


def d_scale_dial(rng, w=220, h=220):
    img = np.ones((h, w, 3)) * np.array((.93, .89, .78))
    img *= (.93 + .1 * frect(h, w, 6, rng))[..., None]
    cx, cy, R = w / 2, h / 2, w * .45
    for g in range(0, 260, 5):
        a = math.radians(-225 + g / 250 * 270)
        L = .16 if g % 50 == 0 else .1 if g % 10 == 0 else .05
        for t in np.linspace(1 - L, .96, 12):
            x, y = cx + math.cos(a) * R * t, cy + math.sin(a) * R * t
            fill_rect(img, x - .9, y - .9, x + .9, y + .9, INK)
        if g % 50 == 0:
            put_text(img, str(g), cx + math.cos(a) * R * .66, cy + math.sin(a) * R * .66 + 6, 15, INK, "serif", "center")
    put_text(img, "grams", cx, cy + R * .45, 13, RED, "garamond_i", "center")
    blend(img, pc.disc_mask(h, w, cx, cy, 8), (.15, .15, .15))
    return img


def d_bands(rng, w=240, h=150):
    img = np.ones((h, w, 3)) * np.array((.05, .05, .05))
    cols = [list("0123456789"), list("0123456789"), ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG"],
            list("0123456789"), list("0123456789")]
    cw = [32, 32, 80, 32, 32]
    x = 6
    for c, (seq, ww) in enumerate(zip(cols, cw)):
        for k, s in enumerate(seq):
            put_text(img, s, x + ww / 2, 22 + k * 19, 17, (.82, .8, .74), "bold", "center")
        fill_rect(img, x + ww - 1, 0, x + ww + 1, h, (.18, .18, .18))
        x += ww + 2
    return img


STAMPS = ["COPY", "DRAFT", "OK", "★", "→", "No."]


def d_stamp(rng, k, w=72, h=72):
    img = np.ones((h, w, 3)) * np.array((.94, .92, .86))
    col = [RED, VIOLET, (.15, .25, .55), RED, VIOLET, (.15, .25, .55)][k]
    hm, wm = img.shape[:2]
    if k == 3:
        pts = [(w / 2 + (28 if q % 2 == 0 else 12) * math.cos(q * math.pi / 5 - math.pi / 2),
                h / 2 + (28 if q % 2 == 0 else 12) * math.sin(q * math.pi / 5 - math.pi / 2)) for q in range(10)]
        blend(img, pc.poly_mask(hm, wm, pts), col, .85)
    elif k == 4:
        blend(img, pc.poly_mask(hm, wm, [(10, 28), (40, 28), (40, 14), (62, 36), (40, 58), (40, 44), (10, 44)]), col, .85)
    else:
        blend(img, pc.ring_mask(hm, wm, w / 2, h / 2, 29, 33), col, .85)
        put_text(img, STAMPS[k], w / 2, h / 2 + 7, 20 if len(STAMPS[k]) > 2 else 26, col, "bold", "center",
                 max_w=w - 16, alpha=.85)
    return pc.ink_texture(img, rng, .2)


def d_ink_lid(rng, w=220, h=140):
    img = np.ones((h, w, 3)) * np.array((.14, .24, .5))
    fill_rect(img, 9, 9, w - 9, h - 9, (.92, .88, .76))
    fill_rect(img, 14, 14, w - 14, h - 14, (.14, .24, .5))
    put_text(img, "INK PAD", w / 2, 70, 34, (.95, .9, .78), "serif_b", "center")
    put_text(img, "violet  ·  No. 2", w / 2, 100, 14, (.95, .9, .78), "serif", "center")
    return pc.ink_texture(img, rng, .1)


def d_wax_label(rng, w=200, h=70):
    img = np.ones((h, w, 3)) * np.array((.92, .87, .74))
    fill_rect(img, 4, 4, w - 4, h - 4, RED)
    fill_rect(img, 7, 7, w - 7, h - 7, (.92, .87, .74))
    put_text(img, "Sealing Wax", w / 2, 38, 24, RED, "garamond_i", "center")
    put_text(img, "assorted colours", w / 2, 58, 11, INK, "serif", "center")
    return img


def d_tape(rng, w=420, h=28):
    img = np.ones((h, w, 3)) * np.array((.62, .06, .06))
    img *= (.9 + .15 * frect(h, w, 20, rng))[..., None]
    put_text(img, "LETTERS & NUMBERS 123", 10, h * .74, h * .66, (.96, .93, .9), "bold", max_w=w - 20)
    return img


def d_dial(rng, w=220, h=220):
    img = np.ones((h, w, 3)) * np.array((.06, .06, .06))
    cx, cy = w / 2, h / 2
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789&-"
    for i, ch in enumerate(chars):
        a = 2 * math.pi * i / len(chars) - math.pi / 2
        put_text(img, ch, cx + math.cos(a) * w * .4, cy + math.sin(a) * w * .4 + 5, 14, (.95, .95, .9), "bold", "center")
    blend(img, pc.ring_mask(h, w, cx, cy, w * .3, w * .31), (.6, .6, .6))
    return img


def d_card(rng, text, w=120, h=44, fk="serif"):
    img = pc.paper_base(h, w, (.92, .89, .8), rng, .05, .2)
    put_text(img, text, w / 2, h * .66, h * .4, INK, fk, "center", max_w=w - 8, alpha=.85)
    return img


def d_pica(rng, w=440, h=18):
    img = np.ones((h, w, 3)) * np.array((.62, .62, .60))
    for i in range(0, 60):
        x = 6 + i * (w - 12) / 59
        L = h * (.9 if i % 6 == 0 else .45)
        fill_rect(img, x - .6, 0, x + .6, L, INK)
        if i % 12 == 0 and i:
            put_text(img, str(i // 6), x + 2, h * .9, 8, INK, "bold")
    return img


def d_ruler(rng, w=440, h=24):
    img = np.ones((h, w, 3)) * np.array((.78, .62, .40))
    img *= (.88 + .2 * m.fbm(w, 20, rng, 3, sx=4, sy=.2)[:h, :w])[..., None]
    for i in range(0, 201):
        x = 8 + i * (w - 16) / 200
        L = h * (.55 if i % 10 == 0 else .35 if i % 5 == 0 else .2)
        fill_rect(img, x - .5, 0, x + .5, L, INK)
        if i % 10 == 0:
            put_text(img, str(i // 10), x, h * .95, 9, INK, "bold", "center")
    return img


def d_envelope(rng, w=200, h=130):
    img = pc.paper_base(h, w, (.93, .89, .78), rng, .05, .25)
    fill_rect(img, w - 46, 10, w - 10, 52, (.25, .45, .6))
    fill_rect(img, w - 42, 14, w - 14, 48, (.9, .85, .7))
    blend(img, pc.disc_mask(h, w, w - 28, 31, 9), (.75, .25, .2))
    for k in range(3):
        blend(img, pc.ring_mask(h, w, w - 62, 34, 12 + k * 1.5, 12.8 + k * 1.5), INK, .5)
    for k in range(4):
        fill_rect(img, w - 95, 28 + k * 4, w - 75, 29 + k * 4, INK, .4)
    for k, s in enumerate(["Mr. A. Reader", "12 Alley Lane", "Old Town"]):
        put_text(img, s, 60, 80 + k * 16, 13, (.15, .15, .3), "garamond_i", alpha=.85)
    return img


def build_atlas():
    rng = np.random.default_rng(11)
    A = pc.Atlas("ty print atlas", 2048, 1280)
    A.put("spec_l", d_specimen_left(rng))
    A.put("spec_r", d_specimen_right(rng))
    A.put("typed", d_typed(rng))
    A.put("keys", d_keys(rng), .45)
    A.put("sorts", d_sorts(rng), .45)
    A.put("galley", d_galley(rng), .45)
    A.put("ruled", d_ruled(rng))
    A.put("scale_dial", d_scale_dial(rng), .3)
    A.put("dial", d_dial(rng), .4)
    A.put("ink_lid", d_ink_lid(rng), .35)
    A.put("bands", d_bands(rng), .7)
    A.put("envelope", d_envelope(rng))
    for k in range(6):
        A.put(f"stamp{k}", d_stamp(rng, k))
    for k in range(4):
        A.put(f"stick{k}", d_stick(rng, k), .45)
    A.put("wax_label", d_wax_label(rng))
    A.put("tape", d_tape(rng), .35)
    A.put("case_label", d_card(rng, "10 pt Antiqua"))
    A.put("case_label2", d_card(rng, "Spaces & Quads"))
    A.put("pica", d_pica(rng), .4)
    A.put("ruler", d_ruler(rng))
    A.put("stamp_index", np.concatenate([np.concatenate([d_stamp(rng, k) for k in range(3)], 1),
                                         np.concatenate([d_stamp(rng, k) for k in range(3, 6)], 1)], 0))
    return A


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
    rng = np.random.default_rng(4)
    wear = m._smooth(m.fbm(n, 10, rng, 5), .68, .74)
    alb = np.ones((n, n, 3)) * np.array((.035, .035, .05))
    alb = alb * (1 - wear[..., None]) + np.array((.42, .3, .2)) * wear[..., None]
    return pc.arrays_mat("ty inked type face", alb, .32 + .35 * wear, h=-wear * .5, normal=.4)


def page_edge_mat():
    n = 128
    rng = np.random.default_rng(3)
    j = np.arange(n)
    lines = ((j % 3) == 0).astype(float)[:, None] * np.ones((1, n))
    alb = np.ones((n, n, 3)) * np.array((.93, .91, .85))
    alb *= (1 - .1 * lines - .06 * m.fbm(n, 6, rng, 3))[..., None]
    return pc.arrays_mat("ty page edges", alb, .9, h=lines * .4, normal=.4)


# ---------------------------------------------------------------- materials

M = {}


def mats():
    M["body"] = P("ty machine enamel", "print_paint", (.27, .40, .36), 512, 61, normal=.5)
    M["black_enamel"] = P("ty black enamel", "print_paint", (.04, .04, .045), 256, 62, normal=.4)
    M["blue_enamel"] = P("ty blue tin", "print_paint", (.12, .22, .45), 256, 63, normal=.4)
    M["chrome"] = P("ty chrome", "brushed", (.80, .80, .78), 256, 64, metallic=1, normal=.25)
    M["steel"] = P("ty steel", "brushed", (.58, .58, .57), 256, 65, metallic=1, normal=.3)
    M["lead"] = P("ty type metal", "brushed", (.40, .40, .42), 256, 66, metallic=.75, normal=.3)
    M["brass"] = P("ty brass", "brass", None, 256, 67, metallic=1, normal=.3)
    M["black_plastic"] = P("ty black plastic", "black_plastic", None, 256, 68, normal=.3)
    M["rubber"] = P("ty rubber", "rubber", (.04, .04, .045), 128, 69, normal=.3)
    M["oak"] = P("ty case oak", "wood", (.40, .25, .13), 512, 70, normal=.5)
    M["maple"] = P("ty maple", "wood", (.72, .55, .34), 256, 71, normal=.4)
    M["cherry"] = P("ty cherry", "wood", (.50, .26, .14), 256, 72, normal=.4)
    M["walnut"] = P("ty walnut", "wood", (.24, .14, .08), 256, 73, normal=.4)
    M["eg_maple"] = endgrain_mat("ty endgrain maple", (.74, .58, .38), 74)
    M["eg_cherry"] = endgrain_mat("ty endgrain cherry", (.52, .29, .16), 75)
    M["inked"] = inked_mat()
    M["paper"] = pc.clean_paper("ty paper", (.95, .94, .9), 256, 76)
    M["cover"] = pc.clean_paper("ty specimen cover", (.62, .24, .17), 128, 77, fibre=.1)
    M["edges"] = page_edge_mat()
    M["felt"] = P("ty felt violet", "fabric", (.30, .10, .36), 128, 78, normal=.6)
    M["velvet"] = P("ty velvet", "fabric", (.36, .05, .08), 128, 79, normal=.6)
    M["leatherette"] = P("ty leatherette", "leatherette", (.06, .14, .11), 256, 80, normal=.5)
    M["crackle"] = P("ty celadon", "crackle", (.58, .70, .62), 256, 81, normal=.4)
    M["red_plastic"] = P("ty red plastic", "print_paint", (.62, .06, .05), 256, 82, normal=.3)
    M["twine"] = P("ty twine", "fabric", (.68, .57, .40), 128, 83, normal=.7)
    M["ink"] = F("ty ink black", (.02, .02, .03), 0, .2)
    M["ribbon"] = F("ty ribbon", (.04, .04, .045), 0, .7)
    M["well"] = F("ty dark well", (.025, .025, .025), 0, .8)
    M["gold"] = F("ty gold", (.86, .66, .32), 1, .22)
    M["satin"] = F("ty satin", (.88, .84, .74), 0, .35)
    M["pen_green"] = F("ty pen celluloid green", (.06, .22, .14), 0, .12)
    M["pen_maroon"] = F("ty pen maroon", (.32, .04, .06), 0, .12)
    M["wax_red"] = F("ty wax red", (.55, .04, .04), 0, .35)
    M["wax_green"] = F("ty wax green", (.08, .28, .14), 0, .35)
    M["wax_gold"] = F("ty wax gold", (.72, .55, .24), .5, .35)
    M["needle"] = F("ty needle red", (.7, .08, .05), 0, .4)
    M["pencil_wood"] = F("ty pencil wood", (.84, .66, .46), 0, .7)
    M["graphite"] = F("ty graphite", (.12, .12, .13), .3, .35)
    for nm, c in (("yellow", (.9, .66, .08)), ("red", (.66, .08, .06)), ("green", (.10, .34, .2)),
                  ("blue", (.12, .22, .5)), ("black", (.05, .05, .05))):
        M["pencil_" + nm] = F("ty pencil " + nm, c, 0, .35)


def root(v):
    return m.empty(f"{K}.{v}")


# ---------------------------------------------------------------- heroes

def typewriter_portable(A):
    r = root("typewriter_portable")
    V = "typewriter_portable"
    prof = [(-.15, 0), (.15, 0), (.15, .058), (.128, .086), (.052, .086), (.046, .064), (-.066, .064),
            (-.076, .06), (-.14, .034), (-.15, .026)]
    pc.prism("body shell", prof, -.15, .15, M["body"], r, bev=.006, seg=3, axis="X")
    for x in (-.13, .13):
        for y in (-.13, .13):
            m.cyl("rubber foot", (x, y, -.002), .009, .006, M["rubber"], r, verts=12, bev=0, uv=.05)
    pc.quad("type basket well", (0, -.011, .0645), (.25, .108), M["well"], r)
    slope = lambda y: .034 + .4 * (y + .14)  # noqa: E731
    cols = 11
    key_parts = {"T": None, "H": None, "E": None}
    offs = [-.004, .0, .006, .012]
    stems = []
    for ri, row in enumerate(KEYS):
        rr = 3 - ri
        y = -.128 + rr * .019
        zt = slope(y) + .013
        n = len(row)
        for k, ch in enumerate(row):
            x = (k - (n - 1) / 2) * .021 + offs[ri]
            idx = KEYS[0].__len__() * 0 + sum(len(s) for s in KEYS[:ri]) + k
            c, rw = idx % cols, idx // cols
            u0, v0, u1, v1 = A.uv("keys")
            cu, cv = (u1 - u0) / cols, (v1 - v0) / 4
            uvr = (u0 + c * cu, v1 - (rw + 1) * cv, u0 + (c + 1) * cu, v1 - rw * cv)
            par = r
            if ch in key_parts:
                par = m.empty(f"{K}.{V}.key_{ch}", (0, 0, 0), r)
                key_parts[ch] = par
            o = m.cyl("key ring", (x, y, zt - .0022), .0076, .0024, M["chrome"], par, verts=16, bev=.0004, uv=.03)
            o.modifiers["Edge wear bevel"].segments = 1
            o = m.cyl("key cap", (x, y, zt - .0014), .0066, .003, M["black_plastic"], par, verts=16, bev=.0006, uv=.03)
            o.modifiers["Edge wear bevel"].segments = 1
            pc.disc("key legend", (x, y, zt + .0002), .0062, A.mat, par, 14, uvr)
            stems.append(((x, y + .004, (zt - .004 + slope(y + .008)) / 2), (.0018, .0018, zt - .004 - slope(y + .008) + .004),
                          0, RAD(-25)))
    pc.boxes("key levers", stems, M["steel"], r, uv=.03)
    pc.blk("space bar", (-.075, -.149, .035), (.075, -.142, .041), M["chrome"], r, bev=.0015, uv=.04)
    for x in (-.06, .06):
        pc.rod("space bar arm", (x, -.145, .035), (x, -.136, .028), .0016, M["steel"], r, verts=6)
    # type basket: bars fanned around the print point
    PPy, PR = .0775, .056
    bars = []
    for i in range(-13, 14):
        if i == 0:
            continue
        ph = RAD(i * 4.9)
        dirv = Vector((math.sin(ph), -math.cos(ph), 0))
        piv = Vector((math.sin(ph) * PR, PPy - math.cos(ph) * PR, .068))
        bars.append((tuple(piv + dirv * .03 + Vector((0, 0, -.002))), (.0018, .06, .003), ph))
        bars.append((tuple(piv + dirv * .058 + Vector((0, 0, -.003))), (.0035, .006, .005), ph))
    pc.boxes("type bars", bars, M["chrome"], r, uv=.03)
    arc = [(math.sin(RAD(a)) * PR, PPy - math.cos(RAD(a)) * PR, .068) for a in range(-70, 71, 10)]
    pc.polyline_tube("type bar segment", arc, .003, M["steel"], r, sides=6)
    tb = m.empty(f"{K}.{V}.typebar", (0, PPy - PR, .068), r)
    pc.blk("typebar", (-.0009, -.06, -.0035), (.0009, 0, -.0005), M["chrome"], tb, bev=0, uv=.03)
    pc.blk("type slug", (-.00175, -.061, -.0055), (.00175, -.055, -.0005), M["chrome"], tb, bev=0, uv=.03)
    pc.blk("type guide", (-.007, .066, .086), (.007, .072, .106), M["chrome"], r, bev=.001, uv=.03)
    # ribbon spools + ribbon
    for sx in (-1, 1):
        m.cyl("spool cover", (sx * .1, .07, .088), .024, .005, M["chrome"], r, verts=24, bev=.001, uv=.04)
        m.cyl("spool hub", (sx * .1, .07, .092), .006, .004, M["black_plastic"], r, verts=12, bev=0, uv=.03)
    rib = [(-.082, .07, .094), (-.03, .068, .099), (-.008, .066, .1), (.008, .066, .1), (.03, .068, .099), (.082, .07, .094)]
    pc.band("ribbon", rib, .0065, (0, 0, 1), M["ribbon"], r, closed=False)
    # carriage
    CX0, CY, CZ, R = -.03, .095, .105, .0175
    car = m.empty(f"{K}.{V}.carriage", (CX0, CY, CZ), r)
    plat = m.empty(f"{K}.{V}.platen", (0, 0, 0), car)
    m.cyl("platen roller", (0, 0, 0), R, .27, M["rubber"], plat, axis="X", verts=32, uv=.04)
    for sx in (-1, 1):
        m.cyl("platen knob", (sx * .155, 0, 0), .015, .016, M["black_plastic"], plat, axis="X", verts=20, uv=.03)
        m.cyl("knob cap", (sx * .1635, 0, 0), .009, .002, M["chrome"], plat, axis="X", verts=16, bev=0, uv=.03)
        pc.blk("carriage end plate", (sx * .139 - .003, -.02, -.026), (sx * .139 + .003, .03, .02), M["chrome"], car,
               bev=.001, uv=.03)
    m.cyl("platen shaft", (0, 0, 0), .004, .33, M["chrome"], car, axis="X", verts=10, uv=.03)
    pc.blk("carriage rail", (-.16, .006, -.034), (.16, .03, -.022), M["chrome"], car, bev=.002, uv=.04)
    pc.blk("margin scale", (-.135, -.027, -.016), (.135, -.022, -.008), M["chrome"], car, bev=.001, uv=.04)
    pc.quad("scale ticks", (0, -.0272, -.012), (.26, .006), A.mat, car, A.uv("pica"), rot=(math.pi / 2, 0, 0))
    m.box("paper table", (0, .045, .03), (.25, .0025, .07), M["chrome"], car, bev=.0008, rot=(-RAD(35), 0, 0), uv=.04)
    pc.rod("paper bail", (-.125, -.021, .014), (.125, -.021, .014), .0016, M["chrome"], car, verts=8)
    for x in (-.05, .05):
        m.cyl("bail roller", (x, -.021, .014), .0042, .012, M["rubber"], car, axis="X", verts=12, uv=.03)
    Rp = R + .0007
    arc_len = Rp * RAD(110)
    Ls = arc_len + .17
    u0, v0, u1, v1 = A.uv("typed")
    vt = v1 - (v1 - v0) * (Ls / .297)

    def sheet(off):
        def fn(u, v):
            x = -.105 + u * .21
            s = v * Ls
            if s < arc_len:
                t = -math.pi / 2 + s / Rp
                return (x, -(Rp + off) * math.cos(t), (Rp + off) * math.sin(t))
            t = -math.pi / 2 + RAD(110)
            y0, z0 = -(Rp + off) * math.cos(t), (Rp + off) * math.sin(t)
            d = s - arc_len
            return (x, y0 + math.sin(t) * d, z0 + math.cos(t) * d)
        return fn
    pc.surface("typed sheet", 6, 14, sheet(0), A.mat, car, uvfn=lambda u, v: (u0 + (u1 - u0) * u, vt + (v1 - vt) * v))
    o = pc.surface("sheet back", 6, 14, sheet(-.0004), M["paper"], car, uvfn=lambda u, v: (u * 2, v * 2))
    o.data.flip_normals()
    lev = m.empty(f"{K}.{V}.return_lever", (-.15, -.012, .018), car)
    pc.polyline_tube("return lever", [(0, 0, 0), (-.012, -.016, .004), (-.02, -.04, .01), (-.019, -.058, .014)], .0024,
                     M["chrome"], lev, sides=8)
    m.box("lever paddle", (-.019, -.064, .015), (.012, .016, .003), M["chrome"], lev, bev=.001, uv=.03)
    # clips
    n = f"{K}.{V}:carriage_return"
    m.anim(car, "location", [(1, (CX0, CY, CZ)), (8, (CX0, CY, CZ)), (18, (.065, CY, CZ)), (30, (.065, CY, CZ)),
                             (60, (CX0, CY, CZ))], n)
    m.anim(lev, "rotation_euler", [(1, (0, 0, 0)), (6, (0, 0, -.35)), (16, (0, 0, -.35)), (22, (0, 0, 0))], n)
    m.anim(plat, "rotation_euler", [(1, (0, 0, 0)), (6, (0, 0, 0)), (12, (-.42, 0, 0)), (44, (-.42, 0, 0)),
                                    (60, (0, 0, 0))], n)
    n = f"{K}.{V}:key_press"
    for i, ch in enumerate("THE"):
        f0 = 1 + i * 9
        m.anim(key_parts[ch], "location", [(1, (0, 0, 0)), (f0, (0, 0, 0)), (f0 + 3, (0, 0, -.005)), (f0 + 7, (0, 0, 0)),
                                           (30, (0, 0, 0))], n)
    keys = [(1, (0, 0, 0))]
    for i in range(3):
        f0 = 1 + i * 9
        keys += [(f0 + 1, (0, 0, 0)), (f0 + 4, (-RAD(146), 0, 0)), (f0 + 8, (0, 0, 0))]
    keys[-1] = (30, (0, 0, 0))
    seen = {}
    for f, v in keys:
        seen[f] = v
    m.anim(tb, "rotation_euler", sorted(seen.items()), n)
    return r


def type_case_drawer(A):
    r = root("type_case_drawer")
    V = "type_case_drawer"
    W, D, H = .52, .36, .135
    oak, maple = M["oak"], M["maple"]
    pc.blk("case side", (-W / 2, -D / 2, 0), (-W / 2 + .012, D / 2, H), oak, r, bev=.002)
    pc.blk("case side", (W / 2 - .012, -D / 2, 0), (W / 2, D / 2, H), oak, r, bev=.002)
    pc.blk("case top", (-W / 2, -D / 2, H - .01), (W / 2, D / 2, H), oak, r, bev=.002)
    pc.blk("case bottom", (-W / 2, -D / 2, 0), (W / 2, D / 2, .012), oak, r, bev=.002)
    pc.blk("case back", (-W / 2, D / 2 - .008, 0), (W / 2, D / 2, H), oak, r, bev=.001)
    pc.blk("drawer rail", (-W / 2 + .012, -D / 2, .062), (W / 2 - .012, D / 2 - .01, .065), oak, r, bev=0)

    def front(par, z0, z1, label):
        pc.blk("drawer front", (-W / 2 + .013, -D / 2 - .006, z0), (W / 2 - .013, -D / 2 + .012, z1), oak, par, bev=.0025)
        zc = (z0 + z1) / 2
        for x in (-.15, .15):
            for dx in (-.022, .022):
                m.cyl("pull post", (x + dx, -D / 2 - .011, zc), .0035, .01, M["brass"], par, axis="Y", verts=10, uv=.03)
            m.cyl("pull bar", (x, -D / 2 - .0165, zc), .004, .056, M["brass"], par, axis="X", verts=12, uv=.03)
        pc.blk("label holder", (-.04, -D / 2 - .0072, zc - .013), (.04, -D / 2 - .006, zc + .013), M["brass"], par,
               bev=.0004, uv=.04)
        pc.face_quad("drawer card", (0, -D / 2 - .0074, zc), (.072, .02), "-Y", A.mat, par, A.uv(label))
    front(r, .013, .061, "case_label2")
    dr = m.empty(f"{K}.{V}.drawer", (0, 0, 0), r)
    front(dr, .066, .124, "case_label")
    x0, x1, y0, y1 = -.243, .243, -D / 2 + .012, D / 2 - .012
    zb = .068
    pc.blk("tray bottom", (x0, y0, zb), (x1, y1, zb + .004), maple, dr, bev=0)
    for (lo, hi) in (((x0, y1 - .008, zb), (x1, y1, zb + .04)), ((x0, y0, zb), (x0 + .008, y1, zb + .04)),
                     ((x1 - .008, y0, zb), (x1, y1, zb + .04))):
        pc.blk("tray wall", lo, hi, maple, dr, bev=.001)
    ix0, ix1, iy0, iy1 = x0 + .008, x1 - .008, y0 + .012, y1 - .008
    rng = np.random.default_rng(21)
    comps = []
    third = (ix1 - ix0) / 3
    for blk_i in (0, 2):
        bx0 = ix0 + blk_i * third
        for i in range(6):
            for j in range(7):
                comps.append((bx0 + i * third / 6, bx0 + (i + 1) * third / 6, iy0 + j * (iy1 - iy0) / 7,
                              iy0 + (j + 1) * (iy1 - iy0) / 7))
    mx0 = ix0 + third
    for j, ncol in enumerate([4, 3, 5, 2, 4, 3, 6]):
        ws = rng.uniform(.6, 1.4, ncol)
        ws = ws / ws.sum() * third
        xx = mx0
        for wv in ws:
            comps.append((xx, xx + wv, iy0 + j * (iy1 - iy0) / 7, iy0 + (j + 1) * (iy1 - iy0) / 7))
            xx += wv
    dividers = []
    zt = zb + .004
    for (a, b, c, d) in comps:
        dividers.append((((a + b) / 2, d, zt + .015), (b - a + .0025, .0025, .03)))
        dividers.append(((b, (c + d) / 2, zt + .015), (.0025, d - c, .03)))
    pc.boxes("case dividers", dividers, maple, dr, uv=.05)
    sorts, tops = [], []
    su0, sv0, su1, sv1 = A.uv("sorts")
    cu, cv = (su1 - su0) / 16, (sv1 - sv0) / 6
    budget = 700  # lead sorts (≈10 tris each) — keeps the hero under 40k tris and the GLB small
    order = list(range(len(comps)))
    rng.shuffle(order)
    for ci in order:
        a, b, c, d = comps[ci]
        if len(sorts) >= budget:
            break
        fill = rng.uniform(.25, .6)
        body = rng.choice([.0042, .0049, .0063, .0084])
        rows = int((d - c - .004) / body)
        y = c + .002 + body / 2
        for rr in range(int(rows * fill)):
            x = a + .0025
            while x < b - .006:
                sw = rng.uniform(.0025, .006)
                hgt = .0233 - rng.uniform(0, .0006)
                sorts.append(((x + sw / 2, y, zt + hgt / 2), (sw - .0002, body - .0002, hgt), rng.uniform(-.03, .03)))
                k = int(rng.integers(96))
                ccol, crow = k % 16, k // 16
                tops.append((su0 + ccol * cu + cu * .1, sv1 - (crow + 1) * cv + cv * .1, su0 + (ccol + 1) * cu - cu * .1,
                             sv1 - crow * cv - cv * .1))
                x += sw
            y += body
    pc.boxes("lead sorts", sorts, M["lead"], dr, uv=.02, top_uvs=tops, top_mat=A.mat, mat_bottom=False)
    # each compartment floor carries a 'heap' of type (texture of packed sort faces) at a random fill height
    pu0, pv0, pu1, pv1 = A.uv("sorts")
    px_m = 26 / .0042  # atlas pixels per metre for the sort grid (one 26 px cell ≈ one 10 pt body)
    aw, ah = (pu1 - pu0), (pv1 - pv0)
    for (a, b, c, d) in comps:
        fw, fd = (b - a) * px_m / (16 * 26), (d - c) * px_m / (6 * 26)
        fw, fd = min(fw, .98), min(fd, .98)
        ou, ov = rng.uniform(0, 1 - fw), rng.uniform(0, 1 - fd)
        pc.quad("type heap", ((a + b) / 2, (c + d) / 2, zt + rng.uniform(.004, .016)), (b - a - .0025, d - c - .0025),
                A.mat, dr, (pu0 + aw * ou, pv0 + ah * ov, pu0 + aw * (ou + fw), pv0 + ah * (ov + fd)))
    # on top of the case: composing rule, gauge, loose sorts
    pc.blk("composing rule", (-.2, -.1, H), (-.06, -.093, H + .0009), M["brass"], r, bev=0, uv=.04)
    m.box("type gauge", (.12, .02, H + .0012), (.16, .025, .0024), M["steel"], r, bev=.0004, rot=(0, 0, .12), uv=.04)
    pc.quad("gauge scale", (.12, .02, H + .0025), (.155, .02), A.mat, r, A.uv("pica"), rot=(0, 0, .12))
    loose = [((-.02 + i * .012, -.12 + (i % 2) * .01, H + .002), (.0035, .0042, .0233), i * .7, RAD(90))
             for i in range(4)]
    pc.boxes("loose sorts", loose, M["lead"], r, uv=.02)
    m.anim(dr, "location", [(1, (0, 0, 0)), (24, (0, -.24, 0))], f"{K}.{V}:pull")
    return r


def composing_stick(A):
    r = root("composing_stick")
    V = "composing_stick"
    st = M["steel"]
    pc.blk("stick base", (-.115, -.026, 0), (.115, .026, .003), st, r, bev=.0008, uv=.04)
    pc.blk("stick flange", (-.115, .022, 0), (.115, .026, .024), st, r, bev=.0008, uv=.04)
    pc.blk("stick head", (.108, -.026, 0), (.115, .026, .024), st, r, bev=.0008, uv=.04)
    pc.quad("pica scale", (0, .024, .02405), (.22, .0036), A.mat, r, A.uv("pica"))
    KX = -.045
    rng = np.random.default_rng(31)
    sorts, leads = [], []
    tb = .0042
    y = .022
    for li in range(5):
        yc = y - tb / 2
        xend = .108 if li < 4 else KX + .072
        x = KX
        while x < xend - .0015:
            sw = min(rng.uniform(.0018, .0042), xend - x)
            sorts.append(((x + sw / 2, yc, .003 + .0233 / 2), (sw - .00015, tb - .0001, .0233)))
            x += sw
        if li < 4:
            pc.quad("type line face", ((KX + .108) / 2, yc, .0264), (.108 - KX, tb), A.mat, r, A.uv(f"stick{li}"))
        else:
            pc.quad("type line face", ((KX + xend) / 2, yc, .0264), (xend - KX, tb), A.mat, r,
                    A.uv("stick0", (.0, 0, .47, 1)))
        y -= tb
        if li < 4:
            leads.append((((KX + .108) / 2, y - .0004, .003 + .0095), (.108 - KX - .001, .0007, .019)))
            y -= .0008
    pc.boxes("set type", sorts, M["lead"], r, uv=.02)
    pc.boxes("leads", leads, M["lead"], r, uv=.02)
    kn = m.empty(f"{K}.{V}.knee", (KX, 0, 0), r)
    pc.blk("knee plate", (-.006, -.024, .003), (0, .022, .023), st, kn, bev=.0008, uv=.03)
    pc.blk("knee clamp", (-.009, .026, .003), (.003, .034, .023), st, kn, bev=.001, uv=.03)
    m.cyl("clamp boss", (-.003, .036, .014), .005, .004, st, kn, axis="Y", verts=14, uv=.03)
    lv = m.empty(f"{K}.{V}.clamp_lever", (-.003, .038, .014), kn)
    pc.polyline_tube("clamp lever", [(0, 0, 0), (-.012, .002, .0), (-.03, .004, .0), (-.04, .004, .0)], .0022, st,
                     lv, sides=8)
    m.sphere("lever knob", (-.042, .004, 0), .0042, M["walnut"], lv, seg=10)
    n = f"{K}.{V}:adjust"
    m.anim(lv, "rotation_euler", [(1, (0, 0, 0)), (8, (0, -RAD(55), 0)), (32, (0, -RAD(55), 0)), (40, (0, 0, 0))], n)
    m.anim(kn, "location", [(1, (KX, 0, 0)), (8, (KX, 0, 0)), (20, (KX - .014, 0, 0)), (32, (KX, 0, 0))], n)
    return r


def label_maker(A):
    r = root("label_maker")
    V = "label_maker"
    Z0 = .036
    prof = [(-.08, .03), (-.06, .018), (.06, .018), (.085, .03), (.088, .05), (.075, .064), (-.03, .066), (-.08, .058)]
    prof = [(x, z + Z0 - .018) for x, z in prof]
    pc.prism("label maker body", prof, -.021, .021, M["red_plastic"], r, bev=.006, seg=3, axis="Y")
    m.cyl("tape reel housing", (-.052, 0, Z0 + .03), .031, .05, M["red_plastic"], r, axis="Y", verts=32, bev=.004, uv=.05)
    for sy in (-1, 1):
        m.cyl("reel window", (-.052, sy * .025, Z0 + .03), .016, .002, M["black_plastic"], r, axis="Y", verts=24,
              bev=0, uv=.03)
    ztop = Z0 + .048
    m.cyl("dial seat", (.035, 0, ztop - .002), .035, .006, M["chrome"], r, verts=32, bev=.001, uv=.03)
    dl = m.empty(f"{K}.{V}.dial", (.035, 0, ztop), r)
    m.cyl("character dial", (0, 0, .004), .033, .007, M["black_plastic"], dl, verts=32, bev=.001, uv=.03)
    pc.disc("dial letters", (0, 0, .0076), .032, A.mat, dl, 32, A.uv("dial"))
    m.cyl("dial knob", (0, 0, .011), .009, .008, M["chrome"], dl, verts=18, bev=.001, uv=.03)
    for k in range(12):
        a = k * math.tau / 12
        m.box("dial grip", (math.cos(a) * .0335, math.sin(a) * .0335, .004), (.003, .0016, .006), M["black_plastic"],
              dl, bev=0, rot=(0, 0, a), uv=.03)
    m.box("dial pointer", (.073, 0, ztop + .004), (.008, .004, .002), M["chrome"], r, bev=0, uv=.03)
    pc.blk("emboss head", (.078, -.016, Z0 + .002), (.093, .016, Z0 + .03), M["chrome"], r, bev=.002, uv=.03)
    tp = m.empty(f"{K}.{V}.tape", (.093, 0, Z0 + .016), r)
    pc.face_quad("label tape", (.024, -.0006, 0), (.05, .0095), "-Y", A.mat, tp, A.uv("tape"))
    pc.face_quad("label tape back", (.024, .0006, 0), (.05, .0095), "+Y", A.mat, tp, A.uv("tape"))
    tg = m.empty(f"{K}.{V}.trigger", (.07, 0, Z0), r, rot=(0, -RAD(14), 0))
    pc.blk("squeeze lever", (-.135, -.013, -.011), (.004, .013, -.002), M["chrome"], tg, bev=.002, uv=.04)
    pc.blk("lever grip", (-.125, -.0135, -.016), (-.035, .0135, -.0105), M["black_plastic"], tg, bev=.002, uv=.03)
    m.cyl("lever pivot", (0, 0, 0), .004, .046, M["chrome"], tg, axis="Y", verts=12, uv=.03)
    n = f"{K}.{V}:squeeze"
    step = math.tau / 38
    m.anim(dl, "rotation_euler", [(1, (0, 0, 0)), (8, (0, 0, step)), (40, (0, 0, step)), (52, (0, 0, 0))], n)
    m.anim(tg, "rotation_euler", [(1, (0, -RAD(14), 0)), (8, (0, -RAD(14), 0)), (14, (0, -RAD(1), 0)),
                                  (22, (0, -RAD(14), 0)), (52, (0, -RAD(14), 0))], n)
    m.anim(tp, "location", [(1, (.093, 0, Z0 + .016)), (14, (.093, 0, Z0 + .016)), (22, (.101, 0, Z0 + .016)),
                            (44, (.101, 0, Z0 + .016)), (52, (.093, 0, Z0 + .016))], n)
    return r


# ---------------------------------------------------------------- items

def wood_type(v, ch, cap, wood, eg, offset=0.0):
    r = root(v)
    rel = pc.text_relief("letter relief", ch, cap, .0028, M["inked"], eg, None, "sans", offset, True, 3)
    xs = [vv.co.x for vv in rel.data.vertices]
    ys = [vv.co.y for vv in rel.data.vertices]
    gw, gh = max(xs) - min(xs), max(ys) - min(ys)
    BW, BH, T = gw + .014, gh + .014, .0233 - .0028
    pc.blk("type block", (-BW / 2, -T / 2, 0), (BW / 2, T / 2, BH), wood, r, bev=.0015, uv=.06)
    pc.face_quad("end grain face", (0, -T / 2 - .0002, BH / 2), (BW - .003, BH - .003), "-Y", eg, r)
    pc.face_quad("end grain back", (0, T / 2 + .0002, BH / 2), (BW - .003, BH - .003), "+Y", eg, r)
    pc.xform([rel], Matrix.Translation((0, -T / 2, BH / 2)) @ Matrix.Rotation(RAD(90), 4, "X"), r)
    return r


def metal_sort_tray(A):
    r = root("metal_sort_tray")
    st = M["steel"]
    pc.blk("galley floor", (-.1, -.065, 0), (.1, .065, .003), st, r, bev=.0008, uv=.05)
    pc.blk("galley rim", (-.1, .062, 0), (.1, .065, .016), st, r, bev=.0006, uv=.05)
    pc.blk("galley rim", (-.1, -.065, 0), (-.097, .065, .016), st, r, bev=.0006, uv=.05)
    pc.blk("galley rim", (.097, -.065, 0), (.1, .065, .016), st, r, bev=.0006, uv=.05)
    bx, by, bw, bd = -.025, .012, .09, .066
    pc.blk("type page", (bx - bw / 2, by - bd / 2, .003), (bx + bw / 2, by + bd / 2, .0263), M["lead"], r, bev=.0003,
           uv=.02)
    pc.quad("page face", (bx, by, .0264), (bw, bd), A.mat, r, A.uv("galley"))
    for z in (.009, .0125, .016):
        pc.polyline_tube("page cord", pc.loop_rect(bx, by, bw / 2 + .0012, bd / 2 + .0012, .002, 2, "XY", z), .0011,
                         M["twine"], r, sides=5, closed=True)
    pc.polyline_tube("cord end", [(bx + bw / 2 + .001, by - .02, .016), (bx + bw / 2 + .012, by - .03, .01),
                                  (bx + bw / 2 + .02, by - .045, .0035)], .0011, M["twine"], r, sides=5)
    rng = np.random.default_rng(8)
    su0, sv0, su1, sv1 = A.uv("sorts")
    cu, cv = (su1 - su0) / 16, (sv1 - sv0) / 6
    items, tops = [], []
    for i in range(16):
        lying = rng.random() < .5
        sw, sb = rng.uniform(.002, .0045), rng.choice([.0042, .0049, .0063])
        x, y = rng.uniform(.035, .09), rng.uniform(-.055, .04)
        if lying:
            items.append(((x, y, .003 + sb / 2), (sw, sb, .0233), rng.uniform(0, math.pi), RAD(90)))
        else:
            items.append(((x, y, .003 + .0233 / 2), (sw, sb, .0233), rng.uniform(0, math.pi)))
        k = int(rng.integers(96))
        tops.append((su0 + (k % 16) * cu, sv1 - (k // 16 + 1) * cv, su0 + (k % 16 + 1) * cu, sv1 - (k // 16) * cv))
    pc.boxes("loose sorts", items, M["lead"], r, uv=.02, top_uvs=tops, top_mat=A.mat)
    leads = [((-.03 + i * .004, -.048 + i * .0015, .0034 + i * .0008), (.08, .012, .0007), .05 * i) for i in range(3)]
    pc.boxes("spare leads", leads, M["lead"], r, uv=.02)
    return r


def rubber_stamp_set(A):
    r = root("rubber_stamp_set")
    W, D, H, t = .2, .13, .04, .008
    wd = M["maple"]
    pc.blk("box floor", (-W / 2, -D / 2, 0), (W / 2, D / 2, .006), wd, r, bev=.001)
    for (lo, hi) in (((-W / 2, -D / 2, 0), (W / 2, -D / 2 + t, H)), ((-W / 2, D / 2 - t, 0), (W / 2, D / 2, H)),
                     ((-W / 2, -D / 2, 0), (-W / 2 + t, D / 2, H)), ((W / 2 - t, -D / 2, 0), (W / 2, D / 2, H))):
        pc.blk("box wall", lo, hi, wd, r, bev=.0015)
    pc.blk("slot insert", (-W / 2 + t, -D / 2 + t, .006), (W / 2 - t, D / 2 - t, .02), M["walnut"], r, bev=0)
    knob = [(0, 0), (.0065, 0), (.006, .012), (.0048, .022), (.0105, .032), (.0118, .038), (.009, .043), (0, .0445)]
    k = 0
    for j, y in enumerate((-.028, .03)):
        for i, x in enumerate((-.06, 0, .06)):
            mw = (.05, .032)
            pc.blk("stamp mount", (x - mw[0] / 2, y - mw[1] / 2, .014), (x + mw[0] / 2, y + mw[1] / 2, .028), M["maple"],
                   r, bev=.0015, uv=.04)
            pc.quad("mount index", (x, y, .0282), (.03, .03), A.mat, r, A.uv(f"stamp{k}"), rot=(0, 0, (i - 1) * .05))
            pc.lathe("stamp knob", knob, M["walnut"], r, segs=16, loc=(x + .012, y, .028), uvsize=.04)
            pc.disc("knob label", (x + .012, y, .0727), .0085, A.mat, r, 16, A.uv(f"stamp{k}"))
            k += 1
    with pc.Collect() as c:
        pc.blk("lid board", (-W / 2, -D, 0), (W / 2, 0, .01), wd, None, bev=.0015)
        pc.quad("lid index card", (0, -D / 2, -.0002), (W - .02, D - .02), A.mat, None, A.uv("stamp_index"),
                rot=(math.pi, 0, 0))
    pc.xform(c.objs, Matrix.Translation((0, D / 2, H)) @ Matrix.Rotation(-RAD(103), 4, "X"), r)
    for x in (-.06, .06):
        m.cyl("hinge", (x, D / 2, H), .003, .02, M["brass"], r, axis="X", verts=10, uv=.03)
    return r


def date_stamp(A):
    r = root("date_stamp")
    st = M["chrome"]
    pc.blk("die plate", (-.028, -.022, 0), (.028, .022, .007), M["rubber"], r, bev=.0015, uv=.03)
    pc.blk("die frame", (-.03, -.024, .007), (.03, .024, .012), st, r, bev=.0015, uv=.03)
    side = [(-.024, .012), (.024, .012), (.024, .02), (.014, .072), (-.014, .072), (-.024, .02)]
    for sx in (-1, 1):
        pc.prism("side plate", side, sx * .026 - .0015, sx * .026 + .0015, st, r, bev=.0008, axis="X")
        m.cyl("axle nut", (sx * .029, 0, .058), .005, .004, st, r, axis="X", verts=6, bev=0, uv=.03)
    u0, v0, u1, v1 = A.uv("bands")
    Rw, zc = .0135, .058

    o = pc.surface("band wheel", 1, 18, lambda u, v: (-.024 + u * .048, -Rw * math.cos(math.pi * (v - .5)),
                                                        zc + Rw * math.sin(math.pi * (v - .5))), A.mat, r,
                   uvfn=lambda u, v: (u0 + (u1 - u0) * u, v0 + (v1 - v0) * (.35 + .5 * v)))
    o.data.flip_normals()
    m.cyl("wheel core", (0, 0, zc), Rw - .0008, .048, M["rubber"], r, axis="X", verts=18, uv=.03)
    for sy in (-1, 1):
        q = pc.face_quad("band run", (0, sy * (Rw - .001), (zc + .012) / 2 + .002), (.048, zc - .014), "-Y" if sy < 0 else "+Y",
                         A.mat, r, A.uv("bands", (0, .05, 1, .4)))
    pc.rod("handle stem", (0, 0, .072), (0, 0, .088), .004, st, r, verts=10)
    knob = [(0, 0), (.006, 0), (.008, .01), (.017, .028), (.0185, .038), (.013, .047), (0, .049)]
    pc.lathe("handle knob", knob, M["walnut"], r, segs=20, loc=(0, 0, .086), uvsize=.04)
    return r


def ink_pad_tin(A):
    r = root("ink_pad_tin")
    W, D, H = .11, .07, .013
    pc.prism("tin base", pc.rounded_rect(W, D, .008, 3), 0, H, M["blue_enamel"], r, bev=.001, axis="Z")
    pc.prism("pad rim", pc.rounded_rect(W - .006, D - .006, .006, 3), H, H + .0012, M["chrome"], r, bev=.0004, axis="Z")
    pc.quad("inked felt", (0, 0, H + .0013), (W - .014, D - .014), M["felt"], r)
    with pc.Collect() as c:
        pc.prism("tin lid", [(x, y - D / 2) for x, y in pc.rounded_rect(W + .002, D + .002, .008, 3)], 0, .007,
                 M["blue_enamel"], None, bev=.001, axis="Z")
        pc.quad("lid print", (0, -D / 2, .0072), (W - .008, D - .008), A.mat, None, A.uv("ink_lid"),
                rot=(0, 0, math.pi))
        pc.quad("lid inside", (0, -D / 2, -.0002), (W - .004, D - .004), M["chrome"], None, rot=(math.pi, 0, 0))
    pc.xform(c.objs, Matrix.Translation((0, D / 2, H)) @ Matrix.Rotation(-RAD(108), 4, "X"), r)
    m.cyl("hinge", (0, D / 2 + .001, H), .0022, W * .8, M["chrome"], r, axis="X", verts=8, uv=.03)
    return r


def specimen_book(A):
    r = root("specimen_book")
    pw, ph = .148, .21
    pc.blk("soft cover", (-pw - .004, -ph / 2 - .003, 0), (pw + .004, ph / 2 + .003, .0015), M["cover"], r, bev=.0006,
           uv=.08)

    def zf(t):
        return .0015 + .0062 * min(1.0, (t / .22)) ** .5 * (1 - .12 * t)
    for side, key in ((1, "spec_r"), (-1, "spec_l")):
        u0, v0, u1, v1 = A.uv(key)
        fn = (lambda u, v, s=side: (s * u * pw, -ph / 2 + v * ph, zf(u)))
        uvf = (lambda u, v, s=side: ((u0 + (u1 - u0) * u) if s > 0 else (u1 - (u1 - u0) * u), v0 + (v1 - v0) * v))
        o = pc.surface("page", 12, 1, fn, A.mat, r, uvfn=uvf, smooth=True)
        if side < 0:
            o.data.flip_normals()
        for y, fl in ((-ph / 2, side > 0), (ph / 2, side < 0)):
            o = pc.surface("page block edge", 12, 1, lambda u, v, s=side, y=y: (s * u * pw, y, .0015 + v * (zf(u) - .0015)),
                           M["edges"], r, uvfn=lambda u, v: (u * 4, v * .3), smooth=True)
            if fl:
                o.data.flip_normals()
        o = pc.surface("page block fore edge", 1, 1, lambda u, v, s=side: (s * pw, -ph / 2 + u * ph, .0015 + v * (zf(1) - .0015)),
                       M["edges"], r, uvfn=lambda u, v: (u * 4, v * .3), smooth=False)
        if side < 0:
            o.data.flip_normals()
    pc.band("ribbon bookmark", [(.03, .07, zf(.2) + .0003), (.05, 0, zf(.34) + .0003), (.06, -ph / 2, zf(.4) + .0003),
                                (.065, -ph / 2 - .006, .004), (.07, -ph / 2 - .03, .0008)], .0028, (1, 0, 0),
            M["wax_red"], r, closed=False)
    return r


def stencil_letters(A):
    r = root("stencil_letters")
    pc.blk("stencil holder", (-.135, -.026, 0), (.135, .026, .012), M["walnut"], r, bev=.0015, uv=.06)
    pc.blk("holder lip", (-.135, -.026, .012), (.135, -.006, .02), M["walnut"], r, bev=.0015, uv=.06)
    pc.blk("holder lip", (-.135, .006, .012), (.135, .026, .02), M["walnut"], r, bev=.0015, uv=.06)
    br = M["brass"]
    for i, (ch, rz) in enumerate(zip("AR5G&", (-.06, .03, -.02, .05, -.04))):
        p = pc.stencil_plate("stencil plate", ch, .046, .066, .0008, br, None, "bold")
        x = -.104 + i * .052
        pc.xform([p], Matrix.Translation((x, 0, .009)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(RAD(-4 + i * 2), 4, "Y") @
                 Matrix.Rotation(RAD(90), 4, "X") @ Matrix.Translation((0, .033, 0)), r)
    return r


def _pen(parent, M4, body, capped=True):
    with pc.Collect() as c:
        prof = [(0, 0), (.0035, 0), (.0056, .006), (.0062, .02), (.0062, .085), (.0055, .088), (.0055, .1)]
        if capped:
            prof = prof[:-2] + [(.0066, .085), (.0068, .088), (.0068, .128), (.0058, .134), (0, .136)]
        else:
            prof = prof + [(.0045, .101), (.0042, .115), (0, .116)]
        pc.lathe("pen body", prof, body, None, segs=20, rot=(0, RAD(90), 0), uvsize=.04)
        if capped:
            for x in (.09, .124):
                pc.lathe("cap band", [(.0069, x), (.0071, x + .001), (.0071, x + .003), (.0069, x + .004)], M["gold"], None,
                         segs=20, rot=(0, RAD(90), 0), uvsize=.04)
            m.box("pen clip", (.112, 0, .0076), (.04, .0024, .0012), M["gold"], None, bev=.0004, uv=.03)
        else:
            m.cone("nib", (.122, 0, 0), .0038, .0003, .016, M["gold"], None, axis="X", verts=12)
            o = bpy.context.object
            o.scale = (1, 1, .35)
    pc.xform(c.objs, M4, parent)


def fountain_pen_case(A):
    r = root("fountain_pen_case")
    W, D, H = .17, .075, .026
    pc.prism("case base", pc.rounded_rect(W, D, .01, 3), 0, H, M["leatherette"], r, bev=.002, axis="Z")
    pc.quad("velvet bed", (0, 0, H + .0002), (W - .01, D - .01), M["velvet"], r)
    pc.blk("gold trim", (-W / 2 + .004, -D / 2 - .0004, H - .003), (W / 2 - .004, -D / 2 + .001, H - .0018), M["gold"], r,
           bev=0, uv=.03)
    _pen(r, Matrix.Translation((-.068, -.014, H + .0062)), M["pen_green"], True)
    _pen(r, Matrix.Translation((-.07, .016, H + .0058)), M["pen_maroon"], False)
    with pc.Collect() as c:
        prof = [(0, .0), (.0066, .0), (.0068, .002), (.0068, .046), (.0058, .052), (0, .054)]
        pc.lathe("loose cap", prof, M["pen_maroon"], None, segs=20, rot=(0, RAD(90), 0), uvsize=.04)
        m.box("cap clip", (.03, 0, .0076), (.036, .0024, .0012), M["gold"], None, bev=.0004, uv=.03)
    pc.xform(c.objs, Matrix.Translation((.054, .02, H + .0068)) @ Matrix.Rotation(.12, 4, "Z"), r)
    with pc.Collect() as c:
        pc.prism("case lid", [(x, y - D / 2) for x, y in pc.rounded_rect(W, D, .01, 3)], -.016, 0, M["leatherette"],
                 None, bev=.002, axis="Z")
        pc.quad("satin lining", (0, -D / 2, -.0162), (W - .01, D - .01), M["satin"], None, rot=(math.pi, 0, 0))
    pc.xform(c.objs, Matrix.Translation((0, D / 2, H)) @ Matrix.Rotation(-RAD(100), 4, "X") @
             Matrix.Translation((0, 0, .016)), r)
    return r


def pencil_cup(A):
    r = root("pencil_cup")
    prof = [(0, 0), (.035, 0), (.037, .003), (.038, .1), (.0395, .102), (.036, .102), (.034, .006), (0, .006)]
    pc.lathe("ceramic cup", prof, M["crackle"], r, segs=28, uvsize=.08)
    rng = np.random.default_rng(13)
    cols = ["yellow", "red", "green", "yellow", "blue", "black", "yellow"]
    for i, cn in enumerate(cols):
        L = rng.uniform(.15, .19)
        az = i * math.tau / 7 + rng.uniform(-.3, .3)
        tilt = rng.uniform(.08, .2)
        with pc.Collect() as c:
            m.cyl("pencil", (0, 0, L / 2), .0038, L, M["pencil_" + cn], None, verts=6, bev=0, uv=.03)
            m.cone("pencil point", (0, 0, L + .008), .0036, .0011, .016, M["pencil_wood"], None, verts=6)
            m.cone("pencil lead", (0, 0, L + .0175), .0011, .0001, .003, M["graphite"], None, verts=6)
        base = Vector((math.cos(az) * .016, math.sin(az) * .016, .006))
        pc.xform(c.objs, Matrix.Translation(base) @ Matrix.Rotation(az, 4, "Z") @ Matrix.Rotation(tilt, 4, "Y"), r)
    with pc.Collect() as c:
        pc.blk("wood ruler", (-.012, -.0015, 0), (.012, .0015, .2), M["maple"], None, bev=.0004, uv=.04)
        pc.quad("ruler scale", (0, -.0017, .1), (.2, .012), A.mat, None, A.uv("ruler"), rot=(math.pi / 2, -math.pi / 2, 0))
    pc.xform(c.objs, Matrix.Translation((-.01, .018, .006)) @ Matrix.Rotation(-.12, 4, "X") @ Matrix.Rotation(.08, 4, "Y"), r)
    with pc.Collect() as c:
        pc.lathe("brush handle", [(0, 0), (.003, 0), (.0035, .1), (.0042, .14), (.0045, .16), (0, .16)], M["walnut"], None,
                 segs=10, uvsize=.04)
        pc.lathe("brush ferrule", [(.0045, .158), (.0048, .16), (.0048, .175), (.004, .178)], M["chrome"], None, segs=10,
                 uvsize=.04)
        m.cone("brush tip", (0, 0, .186), .0042, .0005, .018, M["black_plastic"], None, verts=10)
    pc.xform(c.objs, Matrix.Translation((.014, -.012, .006)) @ Matrix.Rotation(.2, 4, "X") @ Matrix.Rotation(-.15, 4, "Y"), r)
    return r


def letter_scale(A):
    r = root("letter_scale")
    V = "letter_scale"
    pc.prism("scale base", pc.rounded_rect(.13, .09, .02, 3), 0, .014, M["black_enamel"], r, bev=.003, axis="Z")
    for x in (-.05, .05):
        for y in (-.03, .03):
            m.cyl("foot", (x, y, -.0015), .006, .003, M["rubber"], r, verts=10, bev=0, uv=.03)
    pc.blk("pedestal", (-.018, -.012, .014), (.018, .012, .03), M["black_enamel"], r, bev=.003)
    m.cyl("dial housing", (0, 0, .078), .05, .026, M["black_enamel"], r, axis="Y", verts=36, bev=.004, uv=.05)
    m.torus("dial bezel", (0, -.0135, .078), .046, .0028, M["brass"], r, axis="Y", seg=36)
    pc.disc("dial face", (0, -.0132, .078), .045, A.mat, r, 36, A.uv("scale_dial"), rot=(math.pi / 2, 0, 0))
    nd = m.empty(f"{K}.{V}.needle", (0, -.0142, .078), r)
    m.box("needle", (0, 0, .018), (.0018, .0008, .038), M["needle"], nd, bev=0, uv=.03)
    m.cyl("needle hub", (0, -.0005, 0), .003, .002, M["brass"], nd, axis="Y", verts=10, bev=0, uv=.03)
    pf = m.empty(f"{K}.{V}.platform", (0, 0, .128), r)
    pc.rod("platform stem", (0, 0, -.004), (0, 0, .014), .004, M["chrome"], pf, verts=10)
    pc.blk("platform", (-.048, -.042, .014), (.048, .042, .017), M["brass"], pf, bev=.001, uv=.05)
    pc.blk("letter", (-.04, -.026, .017), (.04, .026, .0185), M["paper"], pf, bev=.0003, uv=.05)
    pc.quad("envelope face", (0, 0, .0187), (.08, .052), A.mat, pf, A.uv("envelope"), rot=(0, 0, .0))
    n = f"{K}.{V}:weigh"
    m.anim(pf, "location", [(1, (0, 0, .128)), (8, (0, 0, .123)), (34, (0, 0, .123)), (44, (0, 0, .128))], n)
    m.anim(nd, "rotation_euler", [(1, (0, 0, 0)), (8, (0, -1.15, 0)), (12, (0, -1.0, 0)), (16, (0, -1.08, 0)),
                                  (34, (0, -1.08, 0)), (44, (0, 0, 0))], n)
    return r


def sealing_wax_set(A):
    r = root("sealing_wax_set")
    W, D, H, t = .17, .1, .03, .006
    wd = M["cherry"]
    pc.blk("tray floor", (-W / 2, -D / 2, 0), (W / 2, D / 2, .005), wd, r, bev=.001)
    for (lo, hi) in (((-W / 2, -D / 2, 0), (W / 2, -D / 2 + t, H)), ((-W / 2, D / 2 - t, 0), (W / 2, D / 2, H)),
                     ((-W / 2, -D / 2, 0), (-W / 2 + t, D / 2, H)), ((W / 2 - t, -D / 2, 0), (W / 2, D / 2, H)),
                     ((.02, -D / 2, 0), (.025, D / 2, H * .8))):
        pc.blk("tray wall", lo, hi, wd, r, bev=.0012)
    pc.face_quad("tray label", (-.03, -D / 2 - .0002, H / 2), (.07, .024), "-Y", A.mat, r, A.uv("wax_label"))
    for i, (mk, y) in enumerate((("wax_red", -.025), ("wax_green", 0.0), ("wax_gold", .025))):
        m.box("wax stick", (-.03, y, .005 + .006), (.1, .012, .012), M[mk], r, bev=.0012, rot=(0, 0, (i - 1) * .03), uv=.03)
    m.sphere("melted tip", (.019, -.025, .011), .0065, M["wax_red"], r, scale=(1, 1.1, .9), seg=10)
    with pc.Collect() as c:
        pc.lathe("seal handle", [(0, 0), (.006, 0), (.0075, .015), (.0055, .03), (.009, .05), (.0085, .06), (0, .062)],
                 M["walnut"], None, segs=16, uvsize=.04)
        m.cyl("seal head", (0, 0, -.006), .011, .012, M["brass"], None, verts=20, bev=.001, uv=.03)
    pc.xform(c.objs, Matrix.Translation((.052, .02, .016)) @ Matrix.Rotation(RAD(90), 4, "X") @
             Matrix.Rotation(.0, 4, "Z"), r)
    for (x, y, mk) in ((.05, -.028, "wax_red"),):
        pc.lathe("wax seal", [(0, 0), (.015, 0), (.0165, .001), (.014, .003), (.011, .0035), (0, .0035)], M[mk], r,
                 segs=18, loc=(x, y, .005), uvsize=.03)
        rel = pc.text_relief("seal letter", "G", .011, .001, M[mk], M[mk], None, "serif", 0, False, 2)
        pc.xform([rel], Matrix.Translation((x, y, .0085)), r)
    return r


# ---------------------------------------------------------------- props

def paper_stack_ruled(A):
    r = root("paper_stack_ruled")
    rng = np.random.default_rng(17)
    z = 0
    items = []
    for i in range(14):
        items.append(((rng.uniform(-.003, .003), rng.uniform(-.003, .003), z + .0002), (.21, .297, .0004),
                      rng.uniform(-.03, .03)))
        z += .00045
    pc.boxes("sheets", items, M["paper"], r, uv=.1)
    pc.quad("top sheet", (items[-1][0][0], items[-1][0][1], z + .0002), (.209, .296), A.mat, r, A.uv("ruled"),
            rot=(0, 0, items[-1][2]))
    with pc.Collect() as c:
        pc.quad("loose sheet", (0, 0, 0), (.209, .296), A.mat, None, A.uv("ruled"))
    pc.xform(c.objs, Matrix.Translation((.03, -.02, z + .003)) @ Matrix.Rotation(.35, 4, "Z") @ Matrix.Rotation(.03, 4, "X"), r)
    return r


def type_spacing_bits(A):
    r = root("type_spacing_bits")
    rng = np.random.default_rng(23)
    leads, quads, furn = [], [], []
    for i in range(6):
        leads.append(((rng.uniform(-.03, .03), rng.uniform(-.02, .02), .0004 + i * .0008), (rng.choice([.06, .08, .1]), .012, .0007),
                      rng.uniform(-.4, .4)))
    for i in range(10):
        quads.append(((rng.uniform(-.06, .06), rng.uniform(-.04, .04), .003), (rng.uniform(.004, .012), .0042, .006),
                      rng.uniform(0, 3)))
    for i in range(3):
        furn.append(((rng.uniform(-.04, .04), .03 + i * .02, .006), (rng.choice([.08, .1, .12]), .018, .012), rng.uniform(-.2, .2)))
    pc.boxes("leads and slugs", leads, M["lead"], r, uv=.02)
    pc.boxes("quads", quads, M["lead"], r, uv=.02)
    pc.boxes("wood furniture", furn, M["maple"], r, uv=.04)
    return r


def string_ball(A):
    r = root("string_ball")
    R = .04
    m.sphere("twine ball", (0, 0, R), R, M["twine"], r, seg=16, uv=.03)
    rng = np.random.default_rng(29)
    for k in range(9):
        ax = Vector(rng.normal(size=3)).normalized()
        u = ax.orthogonal().normalized()
        v = ax.cross(u)
        pts = [tuple(Vector((0, 0, R)) + (u * math.cos(a) + v * math.sin(a)) * (R + .001)) for a in np.linspace(0, math.tau, 25)[:-1]]
        pc.polyline_tube("twine wrap", pts, .0016, M["twine"], r, sides=4, closed=True)
    pc.polyline_tube("loose end", [(R * .7, -R * .5, R * .5), (R * 1.1, -R * .9, .015), (R * 1.6, -R * 1.2, .002),
                                   (R * 2.4, -R * 1.0, .0016)], .0016, M["twine"], r, sides=5)
    return r


# ---------------------------------------------------------------- manifest + main

def clip(v, action, trigger, label):
    return {"name": f"{K}.{v}:{action}", "trigger": trigger, "label": label}


SH = ["shelf", "counter", "table"]
SPECS = [
    ("typewriter_portable", typewriter_portable, "hero", "휴대용 타자기", SH,
     [("key_press", "click", "타자 치기"), ("carriage_return", "click", "줄 바꾸기")]),
    ("type_case_drawer", type_case_drawer, "hero", "활자 케이스 서랍", ["counter", "table", "shelf"],
     [("pull", "toggle", "서랍 열기")]),
    ("composing_stick", composing_stick, "hero", "조판 스틱", SH, [("adjust", "click", "폭 조절")]),
    ("label_maker", label_maker, "hero", "엠보싱 라벨기", SH, [("squeeze", "click", "글자 찍기")]),
    ("wood_type_letter_A", None, "item", "나무 활자 A", SH, []),
    ("wood_type_letter_G", None, "item", "나무 활자 G", SH, []),
    ("wood_type_letter_R", None, "item", "나무 활자 R", SH, []),
    ("wood_type_ampersand", None, "item", "나무 활자 &", SH, []),
    ("metal_sort_tray", metal_sort_tray, "item", "납 활자 판", SH, []),
    ("rubber_stamp_set", rubber_stamp_set, "item", "고무 도장 세트", SH, []),
    ("date_stamp", date_stamp, "item", "날짜 도장", SH, []),
    ("ink_pad_tin", ink_pad_tin, "item", "스탬프 잉크패드", SH, []),
    ("specimen_book", specimen_book, "item", "활자 견본집", SH, []),
    ("stencil_letters", stencil_letters, "item", "황동 스텐실 글자", SH, []),
    ("fountain_pen_case", fountain_pen_case, "item", "만년필 케이스", SH, []),
    ("pencil_cup", pencil_cup, "item", "연필꽂이", SH, []),
    ("letter_scale", letter_scale, "item", "편지 저울", SH, [("weigh", "click", "무게 달기")]),
    ("sealing_wax_set", sealing_wax_set, "item", "봉랍 세트", SH, []),
    ("paper_stack_ruled", paper_stack_ruled, "prop", "줄 노트 종이 더미", SH, []),
    ("type_spacing_bits", type_spacing_bits, "prop", "조판 공목", SH, []),
    ("string_ball", string_ball, "prop", "노끈 뭉치", SH, []),
]
WOOD = {"wood_type_letter_A": ("A", .085, "maple", "eg_maple", .0),
        "wood_type_letter_G": ("G", .1, "cherry", "eg_cherry", .0),
        "wood_type_letter_R": ("R", .072, "maple", "eg_maple", .0),
        "wood_type_ampersand": ("&", .095, "cherry", "eg_cherry", .0)}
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
        if fn is None:
            ch, cap, wk, ek, off = WOOD[v]
            rt = wood_type(v, ch, cap, M[wk], M[ek], off)
        else:
            rt = fn(A)
        pc.finalize(rt)
        roots.append(rt)
        e = {"label": label, "role": role, "display": disp, "tris": pc.tris(rt)}
        if clips:
            e["clips"] = [clip(v, *c) for c in clips]
        man[rt.name] = e
    snap = pc.snapshot_parts()
    manifest, step, cols = m.export(KIT, roots, man, meta={"feature": "type"})
    pc.restore_parts(snap)
    for v in manifest["variants"]:
        print(f"VAR {v['node']:<36} {v['role']:<5} tris={v['tris']:>6} size={v['size']} parts={len(v['parts'])}")
    if "sheet" in a:
        pc.sheet(KIT, [rt.name for rt in roots], cols=6, cell=(340, 290), samples=12)
    if "close" in a:
        pc.closeups(KIT, HEROES, res=(800, 640), samples=18)
    if "open" in a:
        pc.set_frame_pose(24)
        pc.closeups(KIT, [f"{K}.type_case_drawer"], res=(800, 640), samples=16, suffix="_anim")
        pc.set_frame_pose(5)
        pc.closeups(KIT, [f"{K}.typewriter_portable"], res=(800, 640), samples=16, suffix="_anim")
    if "preview" in a:
        bpy.context.scene.frame_set(1)
        m.preview(KIT, step, cols, res=(1400, 900), samples=16)


main()
