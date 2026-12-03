"""env_cover — 표지(01-cover) 구도용 소품 키트 (상표 없음).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/env_cover.py

모듈: 큰 법랑 스탠드, 빨간 협탁+레이스, 헌책 3권, 빙렬 화병+꽃가지, 손편지, 황동 주전자,
녹슨 옷걸이 윗부분, 금박 빈 액자, 찢어진 얇은 천, 빨간 물결 차양 모서리.
카메라·컴퓨터는 다른 키트에서 온다.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import bpy
from mathutils import Vector, Matrix
import market_core as m
import env_common as E

KIT = "env_cover"
m.reset()

M = {}
M["enamel"] = E.mat("cover lamp enamel", "enamel_rusty", (.90, .88, .82), 512, 501, normal=.8)
M["rust"] = E.mat("cover rust", "rust_iron", (.22, .11, .06), 512, 502, metallic=.2, normal=.8)
M["iron"] = E.mat("cover cast iron", "sheet_paint", (.07, .068, .064), 256, 503, normal=.5)
M["red"] = E.mat("cover red paint", "paint_worn", (.58, .09, .07), 512, 504, normal=.8)
M["paper"] = E.mat("cover page edge", "paper", (.84, .78, .62), 256, 505, normal=.3)
M["crackle"] = E.mat("cover crackle", "crackle", (.90, .88, .82), 512, 506, normal=.5)
M["brass"] = E.mat("cover brass", "brass_old", (.62, .47, .23), 512, 507, metallic=.9, normal=.4)
M["gilt"] = None
M["canvas"] = E.mat("cover awning", "canvas", (.66, .17, .14), 512, 508, normal=.5)
M["bark"] = E.flat("cover bark", (.16, .11, .08), 0, .85)
M["blossom"] = E.flat("cover blossom", (.92, .74, .12), 0, .6)
M["blossom2"] = E.flat("cover blossom deep", (.86, .62, .08), 0, .6)
M["black"] = E.flat("cover black", (.03, .03, .03), 0, .5)
M["bulb"] = E.flat("cover bulb", (1.0, .93, .80), 0, .1, alpha=.6, emission=((1.0, .80, .52), 6.0))
M["filament"] = E.flat("cover filament", (1, .6, .25), 0, .5, emission=((1.0, .58, .22), 40))
M["gold_line"] = E.flat("cover spine gilt", (.70, .55, .25), .9, .35)


# ---------------------------------------------------------------- generated textures

def lace_mat():
    """Cotton lace with flower rosettes in a net and a scalloped, pierced border (UV 0..1 = whole cloth)."""
    n = 1024
    rng = np.random.default_rng(510)
    ii, jj = np.mgrid[0:n, 0:n]
    u, v = jj / n, ii / n
    cell = 1 / 14
    cu, cv = (u % cell) / cell - .5, (v % cell) / cell - .5
    rr = np.sqrt(cu * cu + cv * cv)
    ang = np.arctan2(cv, cu)
    petal = .28 + .1 * np.cos(ang * 6)
    rosette = (rr < petal).astype(float) * (rr > .07)
    ring = (np.abs(rr - .42) < .04).astype(float)
    net = ((np.abs(((u * 140) % 1) - .5) < .12) | (np.abs(((v * 140) % 1) - .5) < .12)).astype(float)
    solid = np.clip(rosette + ring + net * .9, 0, 1)
    # border: 6 % band, scallops cut at the very edge, pierced eyelets
    e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    along = np.where(np.minimum(u, 1 - u) < np.minimum(v, 1 - v), v, u)
    sc = .012 + .012 * np.abs(np.sin(along * math.pi * 26))
    band = (e < .06).astype(float)
    eyelet = (np.sqrt((((along * 52) % 1) - .5) ** 2 + ((e - .035) * 52) ** 2) < .22).astype(float)
    solid = np.where(band > 0, 1 - eyelet, solid)
    solid = np.where(e < sc, 0, solid)
    alb = np.ones((n, n, 3)) * np.array((.90, .87, .79))
    yel = m.fbm(n, 3, rng, 4)
    alb = alb * (1 - .12 * yel[..., None]) - np.array((0, .02, .06)) * yel[..., None]
    h = solid * .5 + rosette * .3
    return E.mat_arrays("cover lace", alb, np.full((n, n), .9), h, normal=.6, alpha=solid, clip=True)


def sheer_mat():
    """Sheer gauze: translucent weave, frayed torn bottom, a few holes (alpha blend)."""
    n = 512
    rng = np.random.default_rng(520)
    ii, jj = np.mgrid[0:n, 0:n]
    u, v = jj / n, 1 - ii / n
    weave = (np.sin(jj * 1.9) * .5 + .5) * .5 + (np.sin(ii * 1.9) * .5 + .5) * .5
    tear_line = .1 + .1 * m.fbm(n, 3, rng, 4)[0][None, :] + .05 * np.sin(u * 23)
    alpha = .38 + .18 * weave + .1 * m.fbm(n, 6, rng, 4)
    alpha = np.where(v < tear_line, 0, alpha)
    fray = (v < tear_line + .03) & (((jj % 7) < 2))
    alpha = np.where(fray & (v >= tear_line - .03), .7, alpha)
    holes = m._smooth(m.fbm(n, 5, rng, 5), .74, .76)
    alpha = alpha * (1 - holes)
    alb = np.ones((n, n, 3)) * np.array((.93, .90, .84))
    stain = m._smooth(m.fbm(n, 3, rng, 4), .55, .8)
    alb = alb * (1 - .15 * stain[..., None])
    return E.mat_arrays("cover sheer", alb, np.full((n, n), .95), weave * .2, normal=.3, alpha=np.clip(alpha, 0, 1))


def letter_mat():
    """Aged writing paper with illegible cursive scribbles (procedural, no real text)."""
    n = 1024
    rng = np.random.default_rng(530)
    alb, rough, h = E.preset_arrays("paper", n, 531, (.88, .83, .70))
    ink = (.16, .12, .10)
    y = 170
    while y < n - 140:
        x = 110 + (60 if rng.random() < .25 else 0)
        end = n - rng.integers(90, 260)
        while x < end:
            wl = int(rng.integers(50, 170))
            t = np.linspace(0, 1, wl * 4)
            freq = rng.uniform(.055, .075)
            amp = rng.uniform(13, 17) * (1 + .5 * (np.sin(t * wl * .013 + rng.random() * 6) > .8))
            ph = t * wl * freq * 2 * math.pi
            xs = x + t * wl + 6.5 * np.cos(ph)
            ys = y - amp * (np.sin(ph) * .5 + .5) + np.sin(t * 2.5) * 2.5
            E.draw_stroke(alb, list(zip(xs, ys)), 2.0, ink, .85)
            x += wl + int(rng.integers(18, 34))
        y += int(rng.integers(64, 74))
    stain = m._smooth(m.fbm(n, 3, rng, 4), .6, .8)
    alb = alb * (1 - .2 * stain[..., None])
    return E.mat_arrays("cover letter", alb, rough, h, normal=.3)


def gilt_mat():
    n = 512
    rng = np.random.default_rng(540)
    alb, rough, h = E.preset_arrays("gilt", n, 541, (.74, .56, .26))
    ii, jj = np.mgrid[0:n, 0:n]
    cell = n / 8
    cu, cv = (jj % cell) / cell - .5, (ii % cell) / cell - .5
    rr = np.sqrt(cu * cu + cv * cv)
    ang = np.arctan2(cv, cu)
    orn = m._smooth(.3 + .08 * np.cos(ang * 8) - rr, 0, .06) + .6 * m._smooth(.08 - rr, 0, .03)
    alb = alb * (1 - .25 * (1 - orn)[..., None] * .5)
    return E.mat_arrays("cover gilt", alb, rough, h + orn * 1.2, metallic=.85, normal=.9)


def book_cloth(name, color, seed):
    alb, rough, h = E.preset_arrays("cloth", 256, seed, color)
    rng = np.random.default_rng(seed)
    wear = m._smooth(m.fbm(256, 4, rng, 4), .62, .75)
    alb = alb * (1 - wear[..., None] * .3) + np.array((.25, .2, .15)) * wear[..., None] * .3
    return E.mat_arrays(name, alb, rough, h, normal=.5)


M["lace"] = lace_mat()
M["sheer"] = sheer_mat()
M["letter"] = letter_mat()
M["gilt"] = gilt_mat()
M["books"] = [book_cloth("cover book green", (.20, .30, .22), 550), book_cloth("cover book brown", (.38, .24, .14), 551),
              book_cloth("cover book red", (.42, .10, .08), 552)]


# ---------------------------------------------------------------- modules

def desk_lamp():
    r = m.empty("ENV.cover_desk_lamp")
    E.lathe("lamp base", [(0, 0), (.17, 0), (.175, .012), (.165, .04), (.06, .06), (.04, .09), (0, .09)], M["iron"], r,
            segs=28)
    E.rod("lamp post", (0, 0, .08), (0, 0, .62), .016, M["rust"], r, verts=12)
    E.m.cyl("post knuckle", (0, 0, .63), .026, .06, M["iron"], r, axis="X", verts=12)
    arm_end = Vector((0, -.34, .86))
    E.rod("lamp arm", (0, 0, .63), arm_end, .013, M["rust"], r, verts=10)
    E.m.cyl("arm knuckle", tuple(arm_end), .024, .055, M["iron"], r, axis="X", verts=12)
    head = m.empty("ENV.cover_desk_lamp.head", tuple(arm_end), r)
    # dome shade: outer enamel, rolled rim, inner surface (opening along -Z of the head)
    prof = [(.0, .03), (.03, .03), (.035, .02), (.09, .005), (.15, -.04), (.2, -.11), (.235, -.19), (.252, -.25),
            (.258, -.265), (.252, -.272), (.244, -.262), (.226, -.2), (.19, -.12), (.14, -.058), (.08, -.02),
            (.034, .008), (.0, .012)]
    E.lathe("dome shade", prof, M["enamel"], head, segs=40, loc=(0, 0, -.02))
    E.lathe("lamp socket", [(.0, -.02), (.03, -.02), (.032, -.09), (.026, -.1), (0, -.1)], M["iron"], head, segs=14)
    E.lathe("lamp bulb", [(.016, -.1), (.03, -.12), (.048, -.16), (.05, -.19), (.04, -.225), (.02, -.24), (0, -.243)],
            M["bulb"], head, segs=18)
    E.m.tube("lamp filament", [(-.012, 0, -.17), (-.004, .003, -.185), (.004, -.003, -.185), (.012, 0, -.17)], .0016,
             M["filament"], head, res=3)
    head.rotation_euler = (math.radians(-38), 0, 0)
    E.m.tube("lamp cord", [(0, .02, .64), (.03, .12, .45), (.06, .2, .1), (.08, .3, .0)], .004, M["black"], r, res=5)
    return r


def side_table():
    rng = np.random.default_rng(560)
    r = m.empty("ENV.cover_side_table")
    w, d, h = .56, .46, .74
    red = M["red"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            E.blk("leg", (sx * w / 2 - (.045 if sx > 0 else 0), sy * d / 2 - (.045 if sy > 0 else 0), 0),
                  (sx * w / 2 + (.0 if sx > 0 else .045), sy * d / 2 + (0 if sy > 0 else .045), h - .03), red, r,
                  bev=.006)
    E.blk("carcass", (-w / 2 + .02, -d / 2 + .02, .12), (w / 2 - .02, d / 2 - .02, h - .03), red, r, bev=.006)
    E.blk("top", (-w / 2 - .02, -d / 2 - .02, h - .03), (w / 2 + .02, d / 2 + .02, h), red, r, bev=.008)
    E.blk("drawer", (-w / 2 + .05, -d / 2 + .0, h - .17), (w / 2 - .05, -d / 2 + .025, h - .05), red, r, bev=.006)
    kn = E.lathe("drawer knob", [(0, 0), (.014, 0), (.018, .012), (.01, .02), (0, .022)], M["brass"], r, segs=10)
    kn.location = (0, -d / 2, h - .11)
    kn.rotation_euler = (math.radians(90), 0, 0)
    E.blk("door", (-w / 2 + .05, -d / 2 + .0, .16), (w / 2 - .05, -d / 2 + .025, h - .2), red, r, bev=.006)
    E.blk("door panel", (-w / 2 + .1, -d / 2 - .006, .22), (w / 2 - .1, -d / 2 + .004, h - .26), red, r, bev=.01)
    E.blk("keyhole", (.16, -d / 2 - .008, .4), (.19, -d / 2 - .004, .44), M["brass"], r, bev=.002)
    # lace runner draped over the top
    top = h + .002
    hw, hd = w / 2 + .02, d / 2 + .02
    S = 1.0

    def fn(uu, vv):
        x, y = (uu - .5) * S, (vv - .5) * S * .9
        px, py = max(-hw, min(hw, x)), max(-hd, min(hd, y))
        dx, dy = abs(x) - hw, abs(y) - hd
        dd = math.hypot(max(dx, 0), max(dy, 0))
        if dd <= 0:
            return (x, y, top + .002 * math.sin(x * 20) * math.sin(y * 17))
        nx, ny = (x - px), (y - py)
        ln = math.hypot(nx, ny) or 1
        nx, ny = nx / ln, ny / ln
        fold = .012 * math.sin((uu + vv) * 60) * min(1, dd * 6)
        out = .01 + .03 * math.sin(min(dd / .06, 1) * math.pi / 2)
        corner = dx > 0 and dy > 0
        drop = dd * (1.0 if not corner else .85)
        return (px + nx * (out + fold), py + ny * (out + fold), top - drop - .012 * corner)
    E.surface("lace cloth", 48, 44, fn, M["lace"], r, uvscale=(1, 1))
    return r


def books():
    rng = np.random.default_rng(570)
    r = m.empty("ENV.cover_books")
    specs = [(.26, .19, .042, 0), (.23, .165, .05, .07), (.215, .155, .036, -.05)]
    z = 0
    for i, (L, W, T, rot) in enumerate(specs):
        b = m.empty(f"ENV.cover_books.book_{i}", (rng.uniform(-.01, .01), rng.uniform(-.01, .01), z), r, rot=(0, 0, rot))
        cm = M["books"][i]
        bt = .0035
        E.blk("cover low", (-L / 2, -W / 2, 0), (L / 2 - .004, W / 2, bt), cm, b, bev=.0015, uv=.25)
        E.blk("cover high", (-L / 2, -W / 2, T - bt), (L / 2 - .004, W / 2, T), cm, b, bev=.0015, uv=.25)
        E.blk("page block", (-L / 2 + .004, -W / 2 + .006, bt), (L / 2 - .012, W / 2 - .006, T - bt), M["paper"], b,
              bev=.002, uv=.1)
        # rounded spine along +X
        def sp(u, v, L=L, W=W, T=T):
            a = math.pi * (u - .5)
            return (L / 2 - .006 + math.cos(a) * .009, -W / 2 + v * W, T / 2 + math.sin(a) * T / 2)
        E.surface("spine", 8, 2, sp, cm, b, uvscale=(.3, 1))
        for zz in (.25, .75):
            E.blk("spine gilt", (L / 2 + .002, -W / 2 + .02, T * zz - .0015), (L / 2 + .0035, W / 2 - .02, T * zz + .0015),
                  M["gold_line"], b, bev=0)
        z += T
    return r


def vase_branch():
    rng = np.random.default_rng(580)
    r = m.empty("ENV.cover_vase_branch")
    prof = [(0, 0), (.05, 0), (.055, .006), (.075, .04), (.09, .09), (.088, .14), (.07, .18), (.045, .21), (.034, .235),
            (.038, .255), (.043, .262), (.036, .264), (.03, .25), (.028, .2)]
    E.lathe("vase", prof, M["crackle"], r, segs=32, uvsize=.12)
    # branch: main stem + twigs with small yellow blossoms (winter-jasmine like)
    tips = []

    def twig(p0, d, length, depth):
        pts = [p0]
        p = Vector(p0)
        dd = Vector(d).normalized()
        for k in range(5):
            dd = (dd + Vector((rng.normal(0, .25), rng.normal(0, .25), rng.normal(0, .15)))).normalized()
            p = p + dd * length / 5
            pts.append(Vector(p))
        E.m.tube("twig", [tuple(q) for q in pts], .0032 * (1 - depth * .3), M["bark"], r, res=2)
        tips.append(pts)
        if depth < 2:
            for k in range(2 if depth == 0 else 1):
                i = int(rng.integers(2, 5))
                nd = dd + Vector((rng.normal(0, .8), rng.normal(0, .8), .4))
                twig(tuple(pts[i]), nd, length * rng.uniform(.4, .65), depth + 1)
    for k in range(3):
        a = k * 2.1 + rng.uniform(-.3, .3)
        twig((0, 0, .2), (math.cos(a) * .35, math.sin(a) * .35, 1), rng.uniform(.38, .55), 0)
    for pts in tips:
        for q in pts[1:]:
            for b in range(int(rng.integers(2, 5))):
                c = q + Vector((rng.normal(0, .012), rng.normal(0, .012), rng.normal(0, .01)))
                rad = rng.uniform(.006, .011)
                tilt = Vector((rng.normal(0, .5), rng.normal(0, .5), 1)).normalized()
                t1 = tilt.orthogonal().normalized(); t2 = tilt.cross(t1)
                vs = [tuple(c + tilt * .002)]
                for p in range(10):
                    aa = p / 10 * 2 * math.pi
                    rr = rad if p % 2 == 0 else rad * .4
                    vs.append(tuple(c + (t1 * math.cos(aa) + t2 * math.sin(aa)) * rr))
                E.mesh("blossom", vs, [(0, p + 1, (p + 1) % 10 + 1) for p in range(10)],
                       M["blossom"] if rng.random() < .7 else M["blossom2"], r, uv=.05)
    return r


def letter():
    r = m.empty("ENV.cover_letter")
    W, Hh = .21, .28

    def fn(u, v):
        x, y = (u - .5) * W, (v - .5) * Hh
        curl = max(0, (u - .62) / .38)
        lift = max(0, (v - .7) / .3)
        z = .002 + .045 * curl ** 2.2 + .012 * lift ** 2 + .003 * math.sin(v * 9) * math.sin(u * 5)
        xx = x - .02 * curl ** 3
        return (xx, y, z)
    E.surface("letter sheet", 18, 22, fn, M["letter"], r, uvscale=(1, 1))
    return r


def teapot():
    r = m.empty("ENV.cover_teapot")
    br = M["brass"]
    body = [(0, 0), (.055, 0), (.06, .006), (.058, .012), (.075, .03), (.095, .07), (.098, .1), (.09, .13), (.07, .155),
            (.052, .165), (.05, .172), (.044, .172), (.044, .16), (0, .16)]
    E.lathe("pot body", body, br, r, segs=32, uvsize=.3)
    E.lathe("pot lid", [(0, .19), (.012, .19), (.016, .182), (.012, .178), (.02, .175), (.046, .172), (.05, .168),
                        (.04, .164), (0, .164)], br, r, segs=24, uvsize=.15)
    E.lathe("lid knob", [(0, .19), (.01, .19), (.016, .2), (.012, .212), (0, .216)], br, r, segs=14)
    # spout: tapered tube along a curve
    path = [Vector((.08, 0, .05)), Vector((.115, 0, .08)), Vector((.14, 0, .12)), Vector((.165, 0, .165)),
            Vector((.185, 0, .19))]
    rads = [.024, .018, .013, .01, .0085]

    def sp(u, v):
        t = v * (len(path) - 1)
        i = min(int(t), len(path) - 2)
        f = t - i
        c = path[i].lerp(path[i + 1], f)
        rr = rads[i] + (rads[i + 1] - rads[i]) * f
        tang = (path[i + 1] - path[i]).normalized()
        n1 = Vector((0, 1, 0)); n2 = tang.cross(n1)
        a = u * 2 * math.pi
        return tuple(c + (n1 * math.cos(a) + n2 * math.sin(a)) * rr)
    E.surface("spout", 14, 10, sp, br, r, uvscale=(.4, 1), weld=True)
    E.m.tube("handle", [(-.085, 0, .14), (-.13, 0, .155), (-.155, 0, .12), (-.15, 0, .07), (-.12, 0, .04),
                        (-.09, 0, .035)], .008, br, r, res=6)
    E.m.cyl("handle wrap", (-.152, 0, .1), .012, .04, M["black"], r, verts=10)
    return r


def coat_hook():
    r = m.empty("ENV.cover_coat_hook")
    rs = M["rust"]
    E.rod("stand pole", (0, 0, 0), (0, 0, .62), .022, rs, r, verts=14)
    E.lathe("pole collar", [(.022, .38), (.032, .39), (.032, .42), (.022, .43)], rs, r, segs=14)
    E.lathe("finial", [(0, .62), (.026, .62), (.03, .635), (.022, .65), (.03, .675), (.034, .695), (.02, .72),
                       (.008, .74), (0, .745)], rs, r, segs=16)
    for k in range(4):
        a = k / 4 * 2 * math.pi + .4
        c, s = math.cos(a), math.sin(a)

        def P(rad, z):
            return (c * rad, s * rad, z)
        # large upper hook: out, up, curl back (S-scroll)
        E.m.tube("hook big", [P(.02, .41), P(.08, .44), P(.13, .52), P(.15, .6), P(.125, .655), P(.095, .645),
                              P(.098, .615)], .007, rs, r, res=6)
        E.m.sphere("hook ball", P(.1, .614), .011, rs, r, seg=8)
        # small lower hook: down-out then up
        E.m.tube("hook small", [P(.02, .4), P(.06, .36), P(.09, .31), P(.1, .27), P(.09, .245), P(.075, .255)], .006,
                 rs, r, res=5)
        E.m.sphere("hook ball", P(.074, .258), .009, rs, r, seg=8)
    return r


def frame_moulding(r, ow, oh, prof, mat_, depth_base=0.0):
    """Mitred moulding: prof = [(w across from outer edge, d forward(-Y))]; frame in XZ plane, faces -Y."""
    corners = [(-ow / 2, 0), (ow / 2, 0), (ow / 2, oh), (-ow / 2, oh)]
    verts, faces, uvs = [], [], []
    for k in range(4):
        a = Vector((*corners[k], 0)); b = Vector((*corners[(k + 1) % 4], 0))
        along = (b - a).normalized()
        inward = Vector((-along.y, along.x, 0))   # points to frame centre (CCW corners)
        L = (b - a).length
        base = len(verts)
        for j, (w, d) in enumerate(prof):
            for end, p in enumerate((a, b)):
                q = p + inward * w + (along * w if end == 0 else -along * w)
                verts.append((q.x, -d, q.y))
                uvs.append(((w + (0 if end == 0 else L)) / .2, w / .2 + d / .2))
        for j in range(len(prof) - 1):
            i0 = base + j * 2
            faces.append((i0, i0 + 1, i0 + 3, i0 + 2))
    return E.mesh("moulding", verts, faces, mat_, r, uvs=uvs, smooth=True)


def picture_frame():
    r = m.empty("ENV.cover_frame")
    ow, oh = .56, .72
    prof = [(0, 0), (0, .02), (.004, .028), (.012, .032), (.02, .028), (.026, .02), (.03, .024), (.04, .03),
            (.05, .03), (.056, .026), (.06, .03), (.066, .034), (.07, .028), (.072, .01), (.074, .006), (.074, 0)]
    frame_moulding(r, ow, oh, prof, M["gilt"])
    E.blk("frame back", (-ow / 2 + .01, .0, .01), (ow / 2 - .01, .012, .07), M["iron"], r, bev=0)
    E.blk("frame back", (-ow / 2 + .01, .0, oh - .07), (ow / 2 - .01, .012, oh - .01), M["iron"], r, bev=0)
    for sx in (-1, 1):
        E.blk("frame side", (sx * (ow / 2 - .01) - (.06 if sx > 0 else 0), .0, .07),
              (sx * (ow / 2 - .01) + (0 if sx > 0 else .06), .012, oh - .07), M["iron"], r, bev=0)
    return r


def cloth_hanging():
    """Origin = top mount (rod centre). Sheer torn panel hangs down ~1.5 m."""
    rng = np.random.default_rng(590)
    r = m.empty("ENV.cover_cloth_hanging")
    W, Hh = .75, 1.5
    ph = rng.random(4) * 6

    def fn(u, v):
        x = (u - .5) * W * (1 - .12 * v)
        fold = (.03 + .02 * v) * math.sin(u * math.pi * 7 + ph[0] + v * 1.5) + .01 * math.sin(u * 23 + ph[1])
        twist = .05 * v * v * math.sin(ph[2])
        z = -v * Hh - .04 * math.sin(u * math.pi) * v
        return (x + twist * (u - .5), fold + .08 * v * v * math.sin(u * 4 + ph[3]), z)
    E.surface("sheer panel", 30, 30, fn, M["sheer"], r, uvscale=(1, 1))
    E.rod("hang cord", (-W / 2 - .15, 0, .01), (W / 2 + .15, 0, .01), .004, E.flat("cover cord", (.55, .48, .38), 0, .9),
          r, verts=6)
    for x in np.linspace(-W / 2 + .02, W / 2 - .02, 6):
        E.m.torus("cloth ring", (x, 0, .0), .012, .002, M["rust"], r, axis="Y", seg=8)
    return r


def awning_corner():
    """Scalloped red awning corner: 2.4 m front with a side return. Origin = wall-mount line centre."""
    r = m.empty("ENV.cover_awning_red")
    w, proj, drop, val, nsc = 2.4, 1.2, .38, .24, 7

    def top(u, t):
        x = -w / 2 + u * w
        sag = (.05 * abs(math.sin(u * math.pi * 2)) + .02) * math.sin(math.pi * min(t, 1)) ** .8
        return Vector((x, -proj * t, -drop * t - sag + .004 * math.sin(u * 40 + t * 6)))

    def fn(u, v):
        if v <= .8:
            return tuple(top(u, v / .8))
        t = (v - .8) / .2
        p = top(u, 1)
        s = (u * nsc) % 1
        edge = val - .08 + .08 * math.sqrt(max(0, 1 - (2 * s - 1) ** 2))
        return (p.x, p.y - .03 * t * t, p.z - edge * t)
    E.surface("awning fabric", nsc * 10, 20, fn, M["canvas"], r,
              uvfn=lambda u, v: (u * w / 1.5, (min(v, .8) / .8 * 1.3 + max(0, v - .8) / .2 * val) / 1.5))

    def side(u, v):     # side return (triangle-ish valance under the right edge)
        t = u
        p = top(1, t)
        hgt = val * .8
        s = (t * 4) % 1
        edge = hgt - .06 + .06 * math.sqrt(max(0, 1 - (2 * s - 1) ** 2))
        return (p.x + .003, p.y, p.z - edge * v * (.3 + .7 * t))
    E.surface("awning side", 32, 4, side, M["canvas"], r, uvscale=(1.2 / 1.5, .3))
    E.rod("awning rail", (-w / 2, 0, -.03), (w / 2, 0, -.03), .02, M["rust"], r, verts=10)
    E.rod("awning front bar", (-w / 2 + .03, -proj + .02, -drop - .05), (w / 2 - .02, -proj + .02, -drop - .05), .014,
          M["rust"], r, verts=8)
    for x in (-w / 2 + .05, w / 2 - .05):
        E.rod("awning arm", (x, 0, -.7), (x, -proj + .03, -drop - .06), .012, M["rust"], r, verts=8)
    return r


roots = [desk_lamp(), side_table(), books(), vase_branch(), letter(), teapot(), coat_hook(), picture_frame(),
         cloth_hanging(), awning_corner()]
for rt in roots:
    E.finalize(rt)

LABELS = {
    "ENV.cover_desk_lamp": ("큰 법랑 스탠드", ["table"], {"bulb_part": "ENV.cover_desk_lamp.head"}),
    "ENV.cover_side_table": ("빨간 협탁과 레이스", ["floor"], {"top_z": .74}),
    "ENV.cover_books": ("헌책 세 권", ["table", "shelf"], {}),
    "ENV.cover_vase_branch": ("빙렬 화병과 꽃가지", ["table", "shelf"], {}),
    "ENV.cover_letter": ("손편지", ["table"], {}),
    "ENV.cover_teapot": ("황동 주전자", ["table", "shelf"], {}),
    "ENV.cover_coat_hook": ("녹슨 옷걸이 윗부분", ["floor"], {}),
    "ENV.cover_frame": ("금박 빈 액자", ["table", "wall"], {}),
    "ENV.cover_cloth_hanging": ("찢어진 얇은 천", ["hang"], {"origin": "top mount"}),
    "ENV.cover_awning_red": ("빨간 물결 차양 모서리", ["wall"], {"origin": "mount line (top)"}),
}
man_v = {}
for rt in roots:
    lab, disp, extra = LABELS[rt.name]
    man_v[rt.name] = E.manifest_entry(rt, lab, disp, **extra)
    print("TRIS", rt.name, man_v[rt.name]["tris"], flush=True)
man, step, cols = m.export(KIT, roots, man_v, meta={"notes": "see assets-src/market/ENV_NOTES.md"})
print("GLB bytes", man["bytes"], flush=True)
