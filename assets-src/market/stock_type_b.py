"""STOCK TYPE B — 활판 공방 재고, 이미지 레퍼런스 5~12칸 (stock_type_b). See IMAGE_ASSETS.md / STOCK.md.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_type_b.py [-- vs]

레퍼런스: ref_prototype/design/asset-refs/type/prop-reference-sheet.png
5 노끈으로 세워 묶은 나무 공목 다발 3개   6 민무늬 둥근 잉크 깡통 3개 (검정 · 함석 · 황동)
7 노끈 타래 3개                         8 집게로 집어 못에 건 교정지 (작은 받침대째 — 걸어 두는 재고 규칙)
9 크래프트지로 싸서 노끈 묶은 활자 꾸러미 10 부채꼴로 펼친 크림색 압지
11 황동 괘선이 담긴 얕은 나무 쟁반        12 쿼인이 든 납작한 유리병
글자 없음 (교정지에는 잉크 얼룩만). 색이 다른 부분은 ' tint' 재질 (밝은 회색 결 텍스처 x 대표 색).
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import bpy  # noqa: E402
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402
import stock_common_ugt as S  # noqa: E402
import tmc_common as tc  # noqa: E402

R = math.radians
kit = tc.StockKitB("type")
RNG = np.random.default_rng(9100)

# ---------------------------------------------------------------- materials (6 texture sets)
WV = tc._transposed("wood_weathered")      # grain along V: upright strips, post, tray boards
SPACER = kit.tint("spacer wood", (.50, .33, .19), WV, seed=901, rough_scale=.9, normal=.6)
SPACER_D = kit.tint("spacer dark wood", (.34, .22, .13), WV, seed=901, rough_scale=.9, normal=.6)
STAND = kit.tint("stand wood", (.42, .27, .15), WV, seed=901, rough_scale=.85, normal=.6)
TRAY = kit.tint("tray wood", (.30, .20, .12), WV, seed=901, rough_scale=.8, normal=.6)
KRAFT = kit.tint("kraft wrap", (.62, .47, .30), "ugt_kraft", seed=902, rough=.9, normal=.6)
TIN_K = kit.tint("tin black", (.10, .095, .09), "ugt_brushed", seed=904, metal=.35, rough_scale=1.4, normal=.3)
TIN_S = kit.tint("tin silver", (.66, .66, .64), "ugt_brushed", seed=904, metal=1.0, rough_scale=1.2, normal=.3)
TIN_B = kit.tint("tin brass", (.55, .45, .27), "ugt_brushed", seed=904, metal=1.0, rough_scale=1.2, normal=.3)
LID = kit.tint("jar lid", (.40, .39, .37), "ugt_brushed", seed=904, metal=.8, rough_scale=1.3, normal=.3)
TW_J = kit.tint("twine jute", (.60, .49, .32), "tmc_twine", seed=905, rough=.9, normal=.7)
TW_C = kit.tint("twine cream", (.84, .79, .68), "tmc_twine", seed=905, rough=.9, normal=.7)
TW_B = kit.tint("twine brown", (.38, .27, .17), "tmc_twine", seed=905, rough=.9, normal=.7)
BLOT = kit.tint("blotter", (.87, .79, .62), "ugt_clean_paper", seed=906, rough=.95, normal=.4)

TIE = kit.flat("tie twine", (.62, .52, .36), 0, .9)
CORE = kit.flat("spool core", (.50, .38, .24), 0, .8)
HOLE = kit.flat("dark hole", (.03, .025, .02), 0, .9)
BRASS = kit.flat("brass rule", (.62, .48, .24), 1.0, .38)
STEEL = kit.flat("quoin steel", (.50, .50, .52), .85, .45)
CLIP = kit.flat("clip black", (.03, .03, .032), .6, .35)
WIRE = kit.flat("clip wire", (.62, .60, .56), 1.0, .3)
NAIL = kit.flat("nail iron", (.25, .22, .19), .7, .55)
GLASS = kit.flat("jar glass", (.86, .92, .89), 0, .05, alpha=.1)

# proof-sheet atlas: cream sheets with ink smudges only (no marks that read as text)
AT = kit.atlas("proof atlas", 256, bg=(.86, .81, .68))


def proof_face(seed, heavy):
    img, uv = AT.region(120, 160)
    rng = np.random.default_rng(seed)
    n = 160
    base = m.fbm(n, 30, rng, 3, sx=3, sy=.5)[:160, :120]
    img[:] = np.array((.87, .82, .69)) * (.94 + .08 * base[..., None])
    fox = m._smooth(m.fbm(n, 6, rng, 4)[:160, :120], .62, .78)
    S.blend(img, fox * .35, (.66, .55, .38))
    sm = m.fbm(n, 5, rng, 5)[:160, :120]
    fine = m.fbm(n, 40, rng, 2)[:160, :120]
    ink = m._smooth(sm * .8 + fine * .2, .64 - heavy * .05, .78) * .6
    S.blend(img, ink, (.16, .15, .15))
    for _ in range(6):
        S.disc(img, rng.uniform(10, 110), rng.uniform(10, 150), rng.uniform(1, 4), (.2, .19, .18), .5)
    S.rect(img, 0, 0, 120, 2, (.6, .55, .45), .5)
    return uv


PF = [proof_face(9111, 1.0), proof_face(9112, .5)]
PLAIN, _ = AT.region(16, 16)
PLAIN_UV = (_[0] + .002, _[1] + .002, _[2] - .002, _[3] - .002)
PROOF = AT.material(rough=.88)


# ---------------------------------------------------------------- helpers

def loop_xy(p, cx, cy, hw, hd, z, r=.0016, M=None, rad=.004):
    pts = pc.loop_rect(cx, cy, hw, hd, rad, 1, "XY", z)
    p.tube(pts, r, sides=3, closed=True, M=M)


def bow(p, c, M=None, s=1.0):
    rng = RNG
    for sx in (-1, 1):
        p.torus((c[0] + sx * .007 * s, c[1], c[2] + .002), .006 * s, .0013, seg=6, sides=3,
                rot=(R(70), 0, R(sx * 25)), M=M)
        p.tube([(c[0], c[1], c[2]), (c[0] + sx * .008 * s, c[1] - .01 * s, c[2] - .004),
                (c[0] + sx * (.012 + rng.random() * .006) * s, c[1] - .02 * s, c[2] - .012)], .0012, sides=3, M=M)


# ---------------------------------------------------------------- 5 spacer bundles

def spacer_bundles():
    md = kit.module("spacer_bundles", "묶은 나무 공목 다발", ["back", "shelf"], (.22, .30, .09), 800)
    pw, pd, pt = md.p(SPACER, .12), md.p(SPACER_D, .12), md.p(TIE, .05)
    for bx, by, h in ((-.072, .014, .30), (.0, -.008, .22), (.068, .004, .15)):
        for i in range(5):
            for j in range(2):
                hh = h - RNG.uniform(0, .014)
                part = pd if RNG.random() < .3 else pw
                part.box((bx + (i - 2) * .0106, by + (j - .5) * .0196, hh / 2), (.0100, .0188, hh), skip=("-z",))
        zz = h * (.36 if h > .2 else .45)
        loop_xy(pt, bx, by, .028, .021, zz)
        bow(pt, (bx, by - .022, zz + .002), s=.9)
    return md.finish()


# ---------------------------------------------------------------- 6 ink tins

def ink_tins():
    md = kit.module("ink_tin_row", "잉크 깡통 줄", ["shelf", "counter"], (.24, .06, .08), 600)
    for x, mat, h in ((-.081, TIN_K, .058), (0, TIN_S, .062), (.081, TIN_B, .057)):
        p = md.p(mat, .08)
        r = .0395
        p.cyl((x, 0, (h - .011) / 2), r, h - .011, n=16, top=False, bottom=False)
        p.cyl((x, 0, h - .0065), r + .0016, .013, n=16, bottom=True)
        p.cyl((x, 0, h - .013), r + .0004, .002, n=16, top=False, bottom=False)
    return md.finish()


# ---------------------------------------------------------------- 7 twine spools

def twine_spools():
    md = kit.module("twine_spools", "노끈 타래", ["shelf", "counter"], (.17, .135, .15), 800)
    pc_, ph = md.p(CORE, .05), md.p(HOLE, .05)
    for x, y, r, h, mat in ((-.035, .02, .046, .135, TW_J), (.052, .026, .037, .112, TW_C),
                            (.004, -.04, .031, .088, TW_B)):
        p = md.p(mat, .07)
        p.cyl((x, y, .004), r * .93, .008, n=16, r2=r, bottom=True, top=False)
        p.cyl((x, y, h / 2), r, h - .016, n=16, top=False, bottom=False)
        p.cyl((x, y, h - .004), r, .008, n=16, r2=r * .93, top=False, bottom=False)
        p.disc((x, y, h), r * .93, n=16)
        pc_.cyl((x, y, h + .0015), .016, .003, n=12, bottom=False)
        ph.disc((x, y, h + .0031), .011, n=10)
        # loose end
        a = RNG.uniform(-.6, .6)
        p.tube([(x + r * math.cos(a - 1.6), y + r * math.sin(a - 1.6), h * .55),
                (x + (r + .006) * math.cos(a - 1.3), y + (r + .006) * math.sin(a - 1.3), h * .35),
                (x + (r + .012) * math.cos(a - 1.1), y + (r + .012) * math.sin(a - 1.1), .002)], .0016, sides=3)
    return md.finish()


# ---------------------------------------------------------------- 8 proof sheets hung on a nail (own stand)

def proof_sheets_hung():
    md = kit.module("proof_sheets_hung", "걸어 둔 교정지 묶음", ["back", "shelf", "counter"], (.18, .31, .09), 800)
    ps, pp, pk, pw, pn = md.p(STAND, .12), md.p(PROOF), md.p(CLIP, .03), md.p(WIRE, .03), md.p(NAIL, .03)
    ps.box((0, 0, .008), (.16, .085, .016))
    ps.box((0, .028, .016 + .147), (.026, .02, .294), skip=("-z",))
    ps.box((0, .028, .312), (.03, .024, .006))
    # nail + binder clip + its wire handles
    pn.cyl((0, .006, .286), .0018, .03, n=6, rot=(R(90), 0, 0), bottom=False)
    pn.cyl((0, -.0095, .286), .0042, .002, n=8, rot=(R(90), 0, 0))
    ZT = .262
    pk.prism([(-.0075, ZT - .016), (.0075, ZT - .016), (.0025, ZT), (-.0025, ZT)], -.019, .019, axis="X")
    for sx in (-1, 1):
        pw.tube([(sx * .012, -.002, ZT - .002), (sx * .01, -.006, ZT + .012), (sx * .004, -.008, .284),
                 (0, -.009, .2875)], .0011, sides=3)
    # hanging sheets, fanned a little, front one with smudges
    for k in range(5):
        y = -.0005 - k * .0016
        rz = R((k - 2) * 1.5)
        ry = R((2 - k) * 1.8 + RNG.uniform(-1, 1))
        uv = {f: PLAIN_UV for f in ("-y", "+y", "+x", "-x", "+z", "-z")}
        if k == 4:
            uv["-y"] = PF[0]
        elif k == 3:
            uv["-y"] = PF[1]
        h = .215 - k * .004
        pp.box((RNG.uniform(-.004, .004), y, ZT - .006 - h / 2), (.165 - k * .002, .0011, h), rot=(0, ry, rz),
               uvs=uv)
    return md.finish()


# ---------------------------------------------------------------- 9 kraft type packets

def packet(pk, pt, c, size, rz):
    M = S.T(c, (0, 0, rz))
    w, d, h = size
    pk.box((0, 0, h / 2), (w, d, h), M=M, skip=("-z",))
    for sx in (-1, 1):
        x = sx * (w / 2 + .0006)
        f = pk.face([M @ m.Vector((x, -d / 2 * sx, h * .98)), M @ m.Vector((x, d / 2 * sx, h * .98)),
                     M @ m.Vector((x, 0, h * .42))])
        f = pk.face([M @ m.Vector((x, d / 2 * sx, h * .03)), M @ m.Vector((x, -d / 2 * sx, h * .03)),
                     M @ m.Vector((x, 0, h * .5))])
    pt.tube(pc.loop_rect(0, h / 2, d / 2 + .0012, h / 2 + .0012, .003, 1, "YZ", 0), .0014, sides=4, closed=True, M=M)
    pt.tube(pc.loop_rect(0, h / 2, w / 2 + .0012, h / 2 + .0012, .003, 1, "XZ", 0), .0014, sides=4, closed=True, M=M)
    bow(pt, (0, -.004, h + .002), M=M, s=.7)


def kraft_packets():
    md = kit.module("kraft_type_packets", "노끈 묶은 활자 꾸러미", ["shelf", "counter"], (.22, .11, .08), 800)
    pk, pt = md.p(KRAFT, .1), md.p(TIE, .05)
    packet(pk, pt, (-.053, .002, 0), (.102, .07, .055), R(3))
    packet(pk, pt, (.055, .006, 0), (.1, .068, .054), R(-5))
    packet(pk, pt, (.002, -.004, .055), (.096, .066, .05), R(9))
    return md.finish()


# ---------------------------------------------------------------- 10 fanned blotting paper

def blotting_fan():
    md = kit.module("blotting_fan", "펼친 압지", ["shelf", "counter"], (.24, .01, .24), 800)
    p = md.p(BLOT, .2)
    W, D, T = .15, .2, .0016
    nx, ny = 4, 5
    piv = m.Vector((-.06, -.085, 0))
    for k in range(4):
        rz = R(-6 + k * 9)
        M = S.T(piv, (0, 0, rz)) @ S.T((-piv.x + .0, -piv.y + .0, 0))
        z0 = k * (T + .0004)
        top, pts = [], []
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / ny
                wav = .0018 * math.sin(u * 3.1 + k) * math.sin(v * 2.4 + k * .7) + RNG.uniform(-.0004, .0004)
                edge = 0 if i in (0, nx) or j in (0, ny) else 1
                x = -W / 2 + u * W + (RNG.uniform(-.002, .002) if not edge else 0)
                y = -D / 2 + v * D
                pts.append(M @ m.Vector((x, y, z0 + T + max(0, wav) * edge + .0004 * (1 - edge))))
        polys = []
        for j in range(ny):
            for i in range(nx):
                a = j * (nx + 1) + i
                polys.append((a, a + 1, a + nx + 2, a + nx + 1))
        # skirt along the outline down to the sheet bottom
        ring = [(0, i) for i in range(nx + 1)] + [(j, nx) for j in range(1, ny + 1)] + \
               [(ny, i) for i in range(nx - 1, -1, -1)] + [(j, 0) for j in range(ny - 1, 0, -1)]
        base = len(pts)
        for (j, i) in ring:
            q = pts[j * (nx + 1) + i]
            pts.append(m.Vector((q.x, q.y, z0)))
        nr = len(ring)
        for t in range(nr):
            a, b = ring[t], ring[(t + 1) % nr]
            ia, ib = a[0] * (nx + 1) + a[1], b[0] * (nx + 1) + b[1]
            polys.append((ib, ia, base + t, base + (t + 1) % nr))
        p.faces_shared(pts, polys, smooth=True)
    return md.finish()


# ---------------------------------------------------------------- 11 tray of brass rules

def brass_rule_tray():
    md = kit.module("brass_rule_tray", "황동 괘선 쟁반", ["shelf", "counter"], (.25, .035, .17), 600)
    pt, pb = md.p(TRAY, .12), md.p(BRASS, .05)
    W, D, H, T = .25, .17, .036, .011
    pt.tray((0, 0, 0), W, D, H, T, bottom=False)
    lens = (.21, .17, .2, .15, .19, .205, .16)
    for i, L in enumerate(lens):
        y = -.058 + i * .0193
        x = (W - 2 * T - L) / 2 * RNG.uniform(-1, 1) * .7
        pb.box((x, y, T + .0013 + (.0026 if i in (2, 5) else 0)), (L, .0062, .0026), rot=(0, 0, R(RNG.uniform(-1.5, 1.5))),
               skip=("-z",))
    return md.finish()


# ---------------------------------------------------------------- 12 glass jar of quoins

def quoin_jar():
    md = kit.module("quoin_jar", "쿼인 담은 유리병", ["shelf", "back"], (.12, .12, .12), 800)
    pg, pl, pq = md.p(GLASS, .1), md.p(LID, .06), md.p(STEEL, .03)
    RJ = .057
    prof = [(RJ * .9, 0), (RJ, .008), (RJ, .078), (RJ * .82, .093), (RJ * .8, .1)]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        pg.cyl((0, 0, (z0 + z1) / 2), r0, z1 - z0, n=18, r2=r1, top=False, bottom=False)
    pg.disc((0, 0, .001), RJ * .9, n=18)
    pl.cyl((0, 0, .1 + .009), RJ * .86, .018, n=18, bottom=False)
    pl.cyl((0, 0, .1 + .0185), RJ * .8, .002, n=18, bottom=False)
    # quoins: small steel wedges / bars heaped inside
    k = 0
    for layer in range(5):
        z = .006 + layer * .0135
        for _ in range(7 if layer < 4 else 4):
            a = RNG.uniform(0, math.tau)
            rr = RNG.uniform(0, RJ * .6)
            L = RNG.uniform(.028, .04)
            pq.box((rr * math.cos(a), rr * math.sin(a), z + .006), (L, .013, .01),
                   rot=(RNG.uniform(-.5, .5), RNG.uniform(-.3, .3), RNG.uniform(0, math.pi)))
            k += 1
    return md.finish()


for fn in (spacer_bundles, ink_tins, twine_spools, proof_sheets_hung, kraft_packets, blotting_fan, brass_rule_tray,
           quoin_jar):
    fn()
res, roots = kit.export()
bpy.context.scene.frame_set(1)
tc.overview(kit.kit, roots)
if "vs" in tc.args():
    tc.compare(kit.kit, "type", [(r.name, i + 5) for i, r in enumerate(roots)])
