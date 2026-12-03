"""STOCK TYPE — 활판 공방 배경 재고 키트 (stock_type). See STOCK.md.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_type.py [-- --sheet=<dir>]

Roots STOCK.type.<name>, origin bottom centre, front -Y (glTF +Z). Bulk letterpress stock: stacked type
cases, tied type pages, a tray of wood type, ink tins + brayer + rag, twine-tied paper, case / crate piles.
Type faces carry ONE mirrored glyph each (or are blank / solid inked); letters never sit next to each other,
so no words can form. Labels carry meaningless numbers only. Colour comes from the real materials: dark oak,
pale maple and pine, grey type metal, cream paper, black ink, brass, a grey-green steel case, red / blue lids.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import stock_common_ugt as S  # noqa: E402
from stock_common_ugt import T  # noqa: E402

R = math.radians
kit = S.Kit("type")

# ---------------------------------------------------------------- materials (5 pbr + 1 atlas)
OAK = kit.pbr("case oak", "wood_varnish", (.42, .26, .13), seed=601, size=512, normal=.5)
PINE = kit.pbr("crate pine", "ugt_pine", (.74, .60, .42), seed=602, size=256, normal=.5)
MAPLE = kit.pbr("maple", "wood", (.76, .60, .40), seed=603, size=256, normal=.4)
LEAD = kit.pbr("type metal", "ugt_brushed", (.46, .46, .48), seed=604, size=256, metallic=.75, normal=.3)
PAPER = kit.pbr("paper", "ugt_clean_paper", (.91, .88, .79), seed=605, size=256, normal=.3)

BRASS = kit.flat("brass", (.72, .54, .25), 1.0, .35)
STEEL = kit.flat("steel", (.60, .60, .59), 1.0, .35)
TIN = kit.flat("tinplate", (.66, .66, .64), 1.0, .35)
RUBBER = kit.flat("roller rubber", (.06, .06, .065), 0, .55)
INKF = kit.flat("ink black", (.025, .025, .03), 0, .2)
CORD = kit.flat("page cord", (.78, .74, .64), 0, .8)
TWINE = kit.flat("twine", (.68, .57, .40), 0, .9)
RAG = kit.flat("rag", (.30, .38, .50), 0, .95)
STEELCASE = kit.flat("green steel case", (.30, .38, .34), .3, .5)
LID = {"red": kit.flat("lid red", (.60, .10, .07), 0, .35), "blue": kit.flat("lid blue", (.12, .24, .48), 0, .35),
       "black": kit.flat("lid black", (.05, .05, .055), 0, .3)}

# ---------------------------------------------------------------- print atlas (512)
AT = kit.atlas("print atlas", 512, bg=(.5, .45, .38))
arng = np.random.default_rng(6107)
INK = (.04, .04, .05)


def type_face(ch, font="bold", seed=0, ink=.45):
    """End-grain wood type face, ink haze, one MIRRORED glyph (ch=None → blank face, ch='#' → solid inked)."""
    img, uv = AT.region(64, 64)
    rng = np.random.default_rng(seed)
    xs, ys = S._grid(img)
    cx, cy = rng.uniform(-60, 120), rng.uniform(-60, 120)
    wob = S.m.fbm(64, 3, rng, 3)
    rings = .5 + .5 * np.sin(np.hypot(xs - cx, ys - cy) * .8 + wob * 5)
    img[:] = np.array((.74, .58, .38)) * (.86 + .14 * rings)[..., None]
    haze = ink * (.6 + .4 * S.m.fbm(64, 4, rng, 3))
    S.blend(img, haze, (.15, .12, .10))
    if ch == "#":
        S.rect(img, 5, 5, 59, 59, INK, .92)
    elif ch:
        S.glyph(img, ch, 58, INK, font=font, mirror=True)
    S.rect(img, 0, 0, 64, 1.5, (0, 0, 0), .4)
    S.rect(img, 0, 62.5, 64, 64, (0, 0, 0), .4)
    S.rect(img, 0, 0, 1.5, 64, (0, 0, 0), .4)
    S.rect(img, 62.5, 0, 64, 64, (0, 0, 0), .4)
    return uv


LETTERS = {c: type_face(c, f, i) for i, (c, f) in enumerate((("R", "bold"), ("G", "serif_b"), ("K", "bold"),
                                                             ("E", "serif_b"), ("Q", "bold"), ("N", "cond"),
                                                             ("F", "bold"), ("B", "serif_b")))}
SYMBOLS = {c: type_face(c, f, 20 + i) for i, (c, f) in enumerate((("&", "serif_b"), ("?", "bold"), ("7", "bold"),
                                                                  ("3", "serif_b"), ("%", "bold")))}
BLANK = {"bare": type_face(None, seed=40, ink=.12), "inked": type_face("#", seed=41, ink=.5),
         "hazy": type_face(None, seed=42, ink=.6)}


def slug_top(seed):
    """Top of a tied page of metal type: rows of small dark marks (illegible, no letterforms)."""
    img, uv = AT.region(96, 64)
    rng = np.random.default_rng(seed)
    img[:] = (.50, .50, .52)
    img *= (.88 + .18 * S.m.fbm(96, 6, rng, 3)[:64, :96])[..., None]
    y = 3
    while y < 62:
        x = 3 + rng.random() * 4
        while x < 92:
            L = rng.integers(2, 9)
            for k in range(L):
                if rng.random() < .8:
                    S.rect(img, x + k * 1.6, y, x + k * 1.6 + 1.1, y + 1.5 + rng.random(), (.16, .16, .17),
                           .45 + .3 * rng.random())
            x += L * 1.6 + 2.2
        y += 3.2
    S.rect(img, 0, 0, 96, 1.5, (.2, .2, .2), .5)
    return uv


SLUG = [slug_top(50 + k) for k in range(3)]


def sorts(seed, dividers=False):
    """Inside of a type case: dark wood with piles of grey sorts (optionally with divider lines drawn)."""
    img, uv = AT.region(128, 96)
    rng = np.random.default_rng(seed)
    img[:] = (.11, .075, .05)
    for _ in range(40):
        px, py, pr = rng.random() * 128, rng.random() * 96, 4 + rng.random() * 6
        for _ in range(int(pr * pr * .8)):
            a, rr = rng.random() * 6.283, pr * np.sqrt(rng.random())
            x, y = px + np.cos(a) * rr, py + np.sin(a) * rr
            c = np.array((.46, .46, .48)) * (.55 + .5 * rng.random())
            S.rect(img, x, y, x + 1.2 + rng.random() * 1.3, y + 1.4 + rng.random() * 1.6, c, .95)
    if dividers:
        for x in (20, 38, 52, 70, 86, 104):
            S.rect(img, x, 0, x + 2.2, 96, (.62, .46, .28))
        for y in (24, 48, 72):
            S.rect(img, 0, y, 128, y + 2.2, (.62, .46, .28))
        S.rect(img, 0, 0, 128, 4, (.42, .26, .13))
        S.rect(img, 0, 92, 128, 96, (.42, .26, .13))
        S.rect(img, 0, 0, 4, 96, (.42, .26, .13))
        S.rect(img, 124, 0, 128, 96, (.42, .26, .13))
    S.grime(img, rng, .12, 4)
    return uv


SORTS = sorts(60)
CASEFACE = sorts(61, dividers=True)


def page_edges(seed):
    img, uv = AT.region(128, 32)
    rng = np.random.default_rng(seed)
    y = 0
    while y < 32:
        th = int(rng.integers(1, 3))
        img[y:y + th] = np.array((.90, .87, .78)) * (.9 + .12 * rng.random())
        img[y] *= .8
        y += th
    S.grime(img, rng, .08, 3)
    return uv


EDGES = page_edges(70)


def card(num):
    img, uv = AT.region(48, 20)
    img[:] = (.72, .54, .25)
    S.rect(img, 3, 3, 45, 17, (.92, .89, .80))
    S.text(img, num, 24, 14.5, 12, INK)
    return uv


CARD = [card(s) for s in ("3", "12", "24", "8", "36", "16", "5", "40", "21")]


def tin_label(ink, num, seed):
    img, uv = AT.region(128, 32)
    rng = np.random.default_rng(seed)
    img[:] = (.90, .87, .78)
    S.rect(img, 0, 0, 128, 8, ink)
    S.rect(img, 0, 26, 128, 32, ink)
    for x in (24, 88):
        S.rect(img, x - 8, 11, x + 8, 23, ink)
        S.text(img, num, x + 21, 21, 10, INK)
    for _ in range(5):
        x = rng.random() * 128
        S.seg(img, x, 7, x, 9 + rng.random() * 14, 2.4, INK)
    S.grime(img, rng, .14, 3)
    return uv


TIN_LABEL = {"black": tin_label((.08, .08, .09), "1", 81), "red": tin_label((.60, .10, .07), "4", 82)}


def tag(num):
    img, uv = AT.region(64, 40)
    img[:] = (.88, .84, .72)
    S.disc(img, 8, 20, 3.5, (.3, .25, .2))
    S.text(img, num, 38, 30, 24, INK)
    S.grime(img, arng, .15, 3)
    return uv


TAG = tag("07")
ATM = AT.material(rough=.75)


# ---------------------------------------------------------------- builders

def case_closed(md, M, w, d, h, mat, label_uv, bottom=False):
    md.p(mat, .25).box((0, 0, h / 2), (w, d, h), M=M, skip=() if bottom else ("-z",))
    md.p(BRASS).box((w * .12, -d / 2 - .004, h * .45), (.05, .008, .011), M=M, skip=("+y",))
    md.p(ATM).quad((-w * .2, -d / 2 - .0006, h * .5), .034, .015, "-y", M=M, uv=label_uv)


def type_bundle(md, M, w, d, h, slug_uv, rng, knot=True):
    md.p(LEAD, .08).box((0, 0, h / 2), (w, d, h), M=M, skip=("-z", "+z"))
    md.p(ATM).quad((0, 0, h + .0002), w, d, "+z", M=M, uv=slug_uv)
    for z in (h * .3, h * .62):
        md.p(CORD).box((0, 0, z), (w + .0024, d + .0024, .0016), M=M, skip=("-z", "+z"))
    if knot:
        md.p(CORD).lump((w / 2 + .002, -d / 2 + .006, h * .45), (.007, .007, .006), rng, M=M, sub=1, jitter=.2,
                        flatten=-1)


def paper_bundle(md, M, w, d, h, rng, tx=.05):
    md.p(PAPER, .2).quad((0, 0, h), w, d, "+z", M=M)
    md.p(ATM).box((0, 0, h / 2), (w, d, h), M=M, only=("-y", "+y", "+x", "-x"),
                  uvs={k: EDGES for k in ("-y", "+y", "+x", "-x")})
    md.p(TWINE).box((0, 0, h / 2), (w + .003, .005, h + .003), M=M, skip=("-z", "-y", "+y"))
    md.p(TWINE).box((tx, 0, h / 2), (.005, d + .003, h + .003), M=M, skip=("-z", "-x", "+x"))
    md.p(TWINE).lump((tx, 0, h + .002), (.012, .012, .007), rng, M=M, sub=1, jitter=.25, flatten=-1)


def crate(md, M, w, d, h, slats=3, mat=None):
    """Open slatted pine crate: corner posts, `slats` boards per wall, floor."""
    mat = mat or PINE
    t, post = .012, .02
    sh = (h - .006 * (slats - 1)) / slats
    for sx in (-1, 1):
        for sy in (-1, 1):
            md.p(mat, .3).box((sx * (w / 2 - post / 2 - t), sy * (d / 2 - post / 2 - t), h / 2),
                              (post, post, h), M=M, skip=("-z",))
    for k in range(slats):
        z = sh / 2 + k * (sh + .006)
        for sy in (-1, 1):
            md.p(mat, .3).box((0, sy * (d / 2 - t / 2), z), (w, t, sh), M=M, skip=("-z",))
        for sx in (-1, 1):
            md.p(mat, .3).box((sx * (w / 2 - t / 2), 0, z), (t, d - 2 * t, sh), M=M, skip=("-z", "-y", "+y"))
    md.p(mat, .3).box((0, 0, .005), (w - 2 * t, d - 2 * t, .01), M=M, only=("+z",))


def tin(md, M, r, h, lid, label=True, bottom=False):
    md.p(TIN, .1).cyl((0, 0, h / 2), r, h, 16, M=M, top=False, bottom=bottom)
    if label:
        md.p(ATM).cyl((0, 0, h * .5), r + .0006, h * .6, 16, M=M, top=False, bottom=False, side_uv=TIN_LABEL[lid])
    md.p(LID[lid], .05).cyl((0, 0, h + .003), r + .0012, .006, 16, M=M, bottom=False)


# ---------------------------------------------------------------- modules

def case_stack():
    md = kit.module("case_stack", "활자 케이스 더미", ["shelf", "counter"], (.35, .12, .22), 800)
    w, d, h = .35, .22, .038
    for i, (dx, dy, rz) in enumerate(((0, 0, 0), (-.006, .004, -1.2), (.008, -.003, 1.5))):
        M = T((dx, dy, i * h), (0, 0, R(rz)))
        if i < 2:
            case_closed(md, M, w, d, h, OAK, CARD[i], bottom=(i == 0))
        else:     # open top case: dividers, sorts in the compartments
            md.p(OAK, .25).tray((0, 0, 0), w, d, h, .008, M=M, floor=False)
            md.p(ATM).quad((0, 0, .014), w - .016, d - .016, "+z", M=M, uv=SORTS)
            for x in (-.125, -.08, -.04, .005, .045, .09, .128):
                md.p(MAPLE, .1).box((x, 0, .014 + .0045), (.003, d - .016, .009), M=M, skip=("-z", "-y", "+y"))
            for y in (-.052, 0, .052):
                md.p(MAPLE, .1).box((0, y, .014 + .0045), (w - .016, .003, .009), M=M, skip=("-z", "-x", "+x"))
            md.p(BRASS).box((w * .12, -d / 2 - .004, h * .45), (.05, .008, .011), M=M, skip=("+y",))
            md.p(ATM).quad((-w * .2, -d / 2 - .0006, h * .5), .034, .015, "-y", M=M, uv=CARD[2])
    return md.finish()


def slug_bundles():
    md = kit.module("slug_bundles", "묶은 활자 덩어리", ["shelf", "counter"], (.20, .06, .12), 800)
    rng = S.rnd("type slug_bundles")
    h = .026
    for k, (x, y, z, w, d, rx, rz) in enumerate(((-.066, -.026, 0, .058, .042, 0, 3), (0, -.03, 0, .062, .040, 0, -2),
                                                 (.066, -.024, 0, .056, .044, 0, 4), (-.03, .03, 0, .072, .046, 0, -1),
                                                 (.006, -.012, h, .07, .044, 0, 14))):
        type_bundle(md, T((x, y, z), (R(rx), 0, R(rz))), w, d, h, SLUG[k % 3], rng)
    M = T((.058, .015, 0), (R(62), 0, R(-6))) @ T((0, .02, 0))
    type_bundle(md, M, .06, .04, h, SLUG[1], rng, knot=False)
    return md.finish()


def wood_type_tray():
    md = kit.module("wood_type_tray", "나무 활자 쟁반", ["shelf", "counter"], (.25, .08, .18), 800)
    rng = S.rnd("type wood_type_tray")
    W, D, TH, th = .25, .18, .03, .006
    md.p(OAK, .2).tray((0, 0, 0), W, D, TH, th, floor=True)
    hi = .0233
    # lying blocks, face up, two rows, random quarter turns; letters never next to each other
    rows = (((-.112, -.052), [("R", .040, .036), ("bare", .030, .036), ("&", .034, .034), ("G", .046, .036),
                              ("inked", .028, .034), ("E", .036, .036), ("7", .030, .03)]),
            ((-.112, -.012), [("hazy", .032, .034), ("K", .042, .036), ("?", .030, .034), ("Q", .040, .036),
                              ("bare", .034, .036), ("N", .036, .032), ("%", .028, .03)]),
            ((-.112, .028), [("inked", .030, .034), ("F", .038, .036), ("bare", .028, .030), ("B", .044, .036),
                             ("3", .030, .032), ("hazy", .034, .034)]))
    for (x0, y0), blocks in rows:
        x = x0
        for name, w, d in blocks:
            if x + w > .118:
                break
            uv = LETTERS.get(name) or SYMBOLS.get(name) or BLANK[name]
            q = rng.choice((0, 180)) if w != d else rng.choice((0, 90, 180, 270))
            rot = (0, 0, R(q + rng.uniform(-3, 3)))
            c = (x + w / 2, y0 + rng.uniform(-.002, .002), th + hi / 2)
            md.p(MAPLE, .06).box(c, (w, d, hi), rot=rot, skip=("-z", "+z"))
            md.p(ATM).quad((c[0], c[1], th + hi + .0002), w, d, "+z", rot=rot, uv=uv)
            x += w + .003
    # standing row against the back wall, faces to the front (mirrored glyphs read as real type)
    x = -.11
    for name, w, h in (("R", .042, .058), ("?", .034, .05), ("G", .05, .064), ("7", .034, .048), ("K", .044, .06)):
        M = T((x + w / 2, D / 2 - th, th), (R(-6), 0, R(rng.uniform(-2, 2))))
        md.p(MAPLE, .06).box((0, -hi / 2, h / 2), (w, hi, h), M=M, skip=("-z", "-y"))
        uv = LETTERS.get(name) or SYMBOLS.get(name)
        md.p(ATM).quad((0, -hi - .0002, h / 2), w, h, "-y", M=M, uv=uv)
        x += w + .003
    return md.finish()


def ink_kit():
    md = kit.module("ink_kit", "잉크 롤러·깡통", ["shelf", "counter"], (.22, .10, .14), 800)
    rng = S.rnd("type ink_kit")
    tin(md, T((-.074, .018, 0), (0, 0, R(20))), .032, .064, "black")
    tin(md, T((-.022, .036, 0), (0, 0, R(-40))), .025, .046, "red")
    # brayer: rubber roller, steel yoke, maple handle rising to the back
    cx, cy, rr, L = .045, -.04, .016, .085
    md.p(RUBBER, .05).cyl((cx, cy, rr), rr, L, 12, rot=(0, R(90), 0))
    for sx in (-1, 1):
        md.p(STEEL).box((cx + sx * (L / 2 + .003), cy + .009, rr + .012), (.003, .006, .036), rot=(R(-35), 0, 0))
    base = (cx, cy + .02, rr + .028)
    md.p(STEEL).box(base, (L + .01, .007, .006))
    d = (0, math.cos(R(32)), math.sin(R(32)))
    hl = .075
    md.p(MAPLE, .05).cyl((base[0], base[1] + d[1] * hl / 2, base[2] + d[2] * hl / 2), .0085, hl, 12,
                         rot=(R(-(90 - 32)), 0, 0))
    # ink-stained rag
    md.p(RAG, .1).lump((.072, .036, .0039), (.08, .064, .026), rng, sub=2, jitter=.35, flatten=-.3)
    md.p(INKF).lump((.062, .03, .014), (.032, .026, .01), rng, sub=1, jitter=.3, flatten=-.2)
    return md.finish()


def paper_bundle_mod():
    md = kit.module("paper_bundle", "노끈 묶은 종이 다발", ["shelf", "back"], (.28, .14, .20), 800)
    rng = S.rnd("type paper_bundle")
    paper_bundle(md, T((0, 0, 0)), .27, .166, .062, rng, tx=.06)
    paper_bundle(md, T((.006, -.002, .0625), (0, 0, R(2.2))), .26, .16, .058, rng, tx=-.07)
    return md.finish()


def top_cases():
    md = kit.module("top_cases", "활자 케이스·상자 더미", ["top"], (.50, .60, .30), 1500)
    rng = S.rnd("type top_cases")
    w, d, h = .48, .28, .045
    mats = (OAK, OAK, STEELCASE, OAK, STEELCASE, OAK)
    for i, mat in enumerate(mats):
        M = T((rng.uniform(-.008, .008), rng.uniform(-.004, .004), i * h), (0, 0, 0))
        case_closed(md, M, w, d, h, mat, CARD[3 + i], bottom=(i == 0))
    z = len(mats) * h
    # closed pine box with rope handles
    M = T((-.01, .0, z), (0, 0, R(2)))
    md.p(PINE, .3).box((0, 0, .065), (.44, .26, .13), M=M, skip=("-z",))
    md.p(OAK, .3).box((0, 0, .127), (.445, .265, .016), M=M, skip=("-z",))
    for sx in (-1, 1):
        md.p(TWINE).tube([(sx * .221, -.04, .085), (sx * .236, -.03, .07), (sx * .236, .03, .07), (sx * .221, .04, .085)],
                         .005, sides=4, M=M)
    md.p(ATM).quad((.12, -.1306, .07), .06, .038, "-y", M=M, uv=TAG)
    z += .135
    # open crate on top: a type case standing in it, a tied paper bundle
    M = T((.02, .005, z), (0, 0, R(-3)))
    crate(md, M, .34, .24, .14, slats=2)
    md.p(PAPER, .3).quad((0, 0, .09), .31, .21, "+z", M=M)   # packed old paper filling the crate
    md.p(OAK, .25).box((0, 0, .0), (.28, .036, .2), M=M @ T((0, .05, .01), (R(-10), 0, 0)) @ T((0, 0, .1)),
                       skip=("-z",))
    paper_bundle(md, M @ T((-.01, -.045, .09), (R(14), 0, R(4))), .24, .12, .05, rng, tx=.06)
    return md.finish()


def floor_crate():
    md = kit.module("floor_crate", "활자 상자 더미", ["floor"], (.50, .50, .40), 2500)
    rng = S.rnd("type floor_crate")
    W, D, H = .50, .40, .30
    crate(md, T(), W, D, H, slats=3)
    md.p(ATM).quad((.13, -D / 2 - .0005, .2), .07, .044, "-y", uv=TAG)
    fz = .17     # packed filler (old paper) under the contents
    md.p(PAPER, .3).quad((0, 0, fz), W - .03, D - .03, "+z")
    for k, (x, y, lean) in enumerate(((-.01, .135, -9), (.006, .09, -7), (-.004, .045, -4))):
        M = T((x, y, fz), (R(lean), 0, R(rng.uniform(-1.5, 1.5))))
        mat = STEELCASE if k == 1 else OAK
        md.p(mat, .25).box((0, -.019, .145), (.44, .038, .29), M=M, skip=("-z", "-y"))
        md.p(ATM).quad((0, -.0382, .145), .44, .29, "-y", M=M, uv=CASEFACE)
    paper_bundle(md, T((-.07, -.09, fz), (0, 0, R(3))), .26, .16, .06, rng, tx=.05)
    paper_bundle(md, T((.06, -.1, fz + .06), (R(10), R(-6), R(-8))), .22, .14, .05, rng, tx=-.04)
    return md.finish()


for fn in (case_stack, slug_bundles, wood_type_tray, ink_kit, paper_bundle_mod, top_cases, floor_crate):
    fn()
kit.export(S.sheet_arg())
