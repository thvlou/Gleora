"""COLOR image-reference items (props_color_c) — reference sheet cells 1-4.

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_color_c.py                 # build + export + previews
    ... -- dev bench_scale f=20                                      # quick look, no export

Cells (design/asset-refs/color/prop-reference-sheet.png):
 1 COLOR.bench_scale   — cream enamel mixing scale, steel pan + beam with sliding poise   (click: weigh)
 2 COLOR.brush_roll    — open canvas brush roll, brushes in loops, loose strap           (toggle: flap)
 3 COLOR.roller_tray   — galvanised tray with a paint roller in the well                 (click: roll)
 4 COLOR.mortar_pestle — thick glass mortar, vermilion pigment, leaning glass pestle     (click: grind)
No writing anywhere (no numerals on the scale beam).
"""
import sys, math
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402
import ci_c_common as ci  # noqa: E402

KIT = "props_color_c"
TAU = math.tau
P = "color c "
lin = ci.lin
RNG = ci.RNG


# ---------------------------------------------------------------- materials

def canvas_tex(name, w, h, seed, base=(.80, .74, .61), pockets=0):
    rng = RNG(seed)
    n = max(w, h)
    alb, rough, hh = m.PRESETS["canvas"](n, rng, base)
    cv = c.Canvas(w, h, rough=.9)
    cv.rgb = alb[:h, :w] * .5 + np.array(base) * .5 * (.9 + .15 * c.noise(h, w, 3, rng, 4))[..., None]
    cv.rough = np.full((h, w), .92)
    cv.hgt = hh[:h, :w]
    paint = [(.20, .32, .62), (.72, .16, .12), (.90, .70, .16), (.20, .48, .30), (.45, .30, .20), (.30, .30, .34)]
    ci.splatter(cv, rng, paint, 26, 2.5, 7, opacity=.75, rough=.5, h=.1)
    ci.splatter(cv, rng, paint, 12, 8, 16, opacity=.25, rough=.6, h=0)
    if pockets:
        for k in range(1, pockets):
            x = w * k / pockets
            cv.paint(cv.capsule((x, 0), (x, h), 1.6), (.38, .34, .28), h=-.4, opacity=.8)
        for y in (h * .06, h * .11):
            cv.paint(cv.capsule((0, y), (w, y), 1.0), (.45, .40, .32), h=-.3, opacity=.7)
    cv.grime(rng, .25, 3)
    return c.canvas_mat(P + name, cv, normal=.6)


def tray_tex():
    rng = RNG(311)
    n = 512
    alb, rough, hh = m.PRESETS["galvanized"](n, rng, (.70, .71, .70))
    cv = c.Canvas(n, n, rough=.5, metal=.55)
    cv.rgb, cv.rough, cv.hgt = alb * 1.05, rough, hh
    ci.splatter(cv, rng, [(.88, .74, .30), (.82, .80, .68), (.90, .66, .22), (.32, .42, .64)], 70, 2, 8,
                rough=.55, h=.15)
    cv.paint(c.noise(n, n, 5, rng, 4) > .62, (.70, .62, .40), opacity=.25, rough=.6)
    cv.metal = np.where(cv.rgb.mean(-1) > .66, .2, .55)
    cv.grime(rng, .3, 3)
    return c.canvas_mat(P + "tray galvanised", cv, normal=.5)


def nap_tex():
    rng = RNG(312)
    w, h = 512, 256
    cv = c.Canvas(w, h, bg=(.88, .83, .70), rough=.97)
    fl = c.noise(h, w, 60, rng, 3)
    cv.rgb = cv.rgb * (.82 + .25 * fl)[..., None]
    cv.hgt = fl * .9 + .3 * c.noise(h, w, 14, rng, 3)
    X, Y = cv.X, cv.Y
    for k, col in ((0, (.78, .30, .24)), (1, (.84, .45, .30)), (2, (.74, .26, .22)), (3, (.40, .44, .66))):
        s = ((X + Y * 1.3) / w * 2 + k * .25) % 1
        d = np.abs(s - .5) * w / 2
        band = np.clip(1.6 - d / 3.0, 0, 1) * smooth(c.noise(h, w, 30, rng, 2), .25, .55)
        cv.paint(band, col, opacity=.9)
    dirt = smooth(c.noise(h, w, 3, rng, 4), .55, .85)
    cv.rgb *= (1 - .18 * dirt)[..., None]
    return c.canvas_mat(P + "roller nap", cv, normal=1.2)


smooth = m._smooth


def powder_tex():
    rng = RNG(313)
    n = 256
    cv = c.Canvas(n, n, bg=(.80, .13, .02), rough=.97)
    g = c.noise(n, n, 50, rng, 3)
    cv.rgb = cv.rgb * (.75 + .4 * g)[..., None]
    sp = smooth(c.noise(n, n, 90, rng, 2), .7, .78)
    cv.paint(sp, (.95, .36, .08), opacity=.6)
    cv.paint(smooth(c.noise(n, n, 80, rng, 2), .72, .8), (.55, .10, .03), opacity=.6)
    cv.hgt = g * .8
    return c.canvas_mat(P + "vermilion powder", cv, normal=.9)


def enamel_tex():
    rng = RNG(315)
    n = 512
    cv = c.Canvas(n, n, bg=(.86, .82, .69), rough=.35)
    cv.rgb = cv.rgb * (.90 + .14 * c.noise(n, n, 5, rng, 4))[..., None]
    cv.rgb = cv.rgb * (1 - .10 * smooth(c.noise(n, n, 2, rng, 4), .4, .8))[..., None] + np.array((.05, .03, 0)) * .5
    v = c.noise(n, n, 12, rng, 6)
    chip = smooth(v, .70, .715)
    halo = np.clip(smooth(v, .665, .70) - chip, 0, 1)
    cv.paint(halo, (.62, .50, .36), opacity=.55)
    cv.paint(chip, (.20, .14, .10), h=-.6, rough=.8)
    ci.splatter(cv, rng, [(.16, .12, .09), (.36, .22, .12)], 90, .7, 2.0, rough=.7, h=-.3)
    sc = m._scratches(n, rng, 40)
    cv.paint(sc, (.45, .40, .33), opacity=.5)
    cv.grime(rng, .35, 3)
    return c.canvas_mat(P + "scale enamel", cv, normal=.5)


def bristle_detail():
    rng = RNG(314)
    n = 128
    g = .78 + .25 * c.noise(n, n, 30, rng, 2, sx=6, sy=.2)
    return c.save_img("color_c_bristle_detail", np.clip(g, 0, 1))


def materials():
    M = {}
    M["enamel"] = enamel_tex()
    M["iron"] = c.pmat(P + "cast iron", "rust_iron", (.14, .13, .12), 256, 402, metal=.5, normal=.5)
    M["pan"] = c.pmat(P + "pan steel", "chrome", (.46, .45, .43), 512, 403, metal=.9, rough_scale=2.0, normal=.4)
    M["steel"] = c.pmat(P + "beam steel", "chrome", (.62, .62, .60), 256, 404, metal=1, rough_scale=1.7, normal=.3)
    M["rubber"] = c.flat(P + "rubber", lin((.05, .05, .05)), 0, .75)
    M["canvas"] = canvas_tex("canvas roll", 512, 512, 405, base=(.70, .60, .45))
    M["pockets"] = canvas_tex("canvas pockets", 512, 256, 406, base=(.72, .62, .47), pockets=10)
    M["trim"] = c.pmat(P + "canvas binding", "fabric", (.36, .40, .47), 256, 407, normal=.5)
    M["strap"] = c.pmat(P + "strap", "fabric", (.70, .62, .50), 256, 408, normal=.5)
    wd = ci.detail_wood("color_c_handle_detail", 256, 409)
    M["h_red"] = c.tint(P + "handle red", lin((.62, .16, .12)), .5, detail=wd)
    M["h_wood"] = c.tint(P + "handle wood", lin((.66, .46, .28)), .55, detail=wd)
    M["h_black"] = c.tint(P + "handle black", lin((.10, .09, .08)), .4, detail=wd)
    M["h_blue"] = c.tint(P + "handle blue", lin((.25, .36, .55)), .5, detail=wd)
    M["h_brown"] = c.tint(P + "handle brown", lin((.36, .20, .12)), .45, detail=wd)
    M["ferrule"] = c.pmat(P + "ferrule", "chrome", (.66, .64, .60), 256, 410, metal=1, rough_scale=1.5, normal=.3)
    M["ferrule_b"] = c.pmat(P + "ferrule brass", "brass_old", None, 256, 411, metal=1, normal=.3)
    bd = bristle_detail()
    M["b_light"] = c.tint(P + "bristle light", lin((.62, .50, .34)), .85, detail=bd)
    M["b_dark"] = c.tint(P + "bristle dark", lin((.24, .17, .11)), .8, detail=bd)
    M["b_sable"] = c.tint(P + "bristle sable", lin((.48, .30, .16)), .8, detail=bd)
    M["tray"] = tray_tex()
    M["nap"] = nap_tex()
    M["roller_handle"] = c.pmat(P + "roller handle", "paint_worn", (.64, .15, .11), 256, 412, normal=.5)
    M["cap"] = c.flat(P + "roller end cap", lin((.55, .55, .53)), .3, .45)
    M["glass"] = c.glass(P + "glass", lin((.50, .60, .58)), .20, .03)
    M["glass_rod"] = c.glass(P + "glass rod", lin((.66, .76, .74)), .30, .03)
    M["powder"] = powder_tex()
    return M


# ---------------------------------------------------------------- shared bits

def brush(name, parent, M, kind, L, rh, hmat, bmat, fmat, mtx):
    """Paint brush built along +Z from the handle end (origin), then placed with matrix mtx (local to parent).
    kind: 'round' (pointed) | 'flat' (chisel). rh = handle radius."""
    out = []
    f0, f1 = .60 * L, .76 * L
    hp = [(0, 0), (rh * .7, 0), (rh * .95, .008), (rh * 1.12, .45 * L), (rh * 1.05, f0)]
    out.append(c.lathe(name + " handle", hp, hmat, None, segs=12, uvsize=.05))
    if kind == "flat":
        sq = (2.0, .55)
        rf = rh * 1.2
        out.append(c.lathe(name + " ferrule", [(rh * 1.0, f0 - .002), (rf, f0 + .006), (rf, f1), (rf * .96, f1 + .002)],
                           fmat, None, segs=12, uvsize=.05, squash=sq))
        out.append(c.lathe(name + " bristle", [(rf * .95, f1), (rf * 1.06, f1 + .02 * L / .2), (rf * 1.1, L - .004),
                                               (rf * .9, L), (0, L)], bmat, None, segs=12, uvsize=.05, squash=sq))
    else:
        rf = rh * .85
        out.append(c.lathe(name + " ferrule", [(rh * 1.0, f0 - .002), (rf * 1.05, f0 + .004), (rf, f1), (rf * .9, f1 + .002)],
                           fmat, None, segs=12, uvsize=.05))
        out.append(c.lathe(name + " bristle", [(rf * .92, f1), (rf * 1.30, f1 + (L - f1) * .35), (rf * .70, L - (L - f1) * .2),
                                               (.0006, L)], bmat, None, segs=12, uvsize=.05))
    for o in out:
        o.matrix_basis = mtx
        o.parent = parent
    return out


def place(loc, rot):
    return Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4()


# ---------------------------------------------------------------- 1 bench scale

def bench_scale(M):
    R = m.empty("COLOR.bench_scale")
    clip = "COLOR.bench_scale:weigh"
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.cyl("feet", (sx * .112, sy * .036, .0055), .012, .011, M["rubber"], R, verts=16, bev=.002)
    c.blk("plinth", (-.136, -.052, .010), (.136, .052, .040), M["enamel"], R, bev=.009, uv=.12)
    c.blk("body", (-.118, -.043, .039), (.118, .043, .062), M["enamel"], R, bev=.007, uv=.12)
    c.blk("left housing", (-.114, -.031, .061), (-.058, .031, .092), M["enamel"], R, bev=.006, uv=.12)
    c.blk("right pillar", (.048, -.024, .061), (.088, .024, .113), M["enamel"], R, bev=.005, uv=.12)
    c.blk("pillar slot", (.060, -.025, .118 - .012), (.076, .025, .114), M["iron"], R, bev=.001)
    # fulcrum stand (dark cast iron) with two cheeks
    for sy in (-1, 1):
        c.blk("cheek", (-.056, sy * .010 - .003, .061), (-.034, sy * .010 + .003, .133), M["iron"], R, bev=.002)
    c.blk("fulcrum base", (-.060, -.016, .061), (-.030, .016, .072), M["iron"], R, bev=.002)
    for sy in (-1, 1):
        c.cyl("knob", (-.086, sy * .036, .080), .008, .010, M["iron"], R, axis="Y", verts=14, bev=.002)
    c.cyl("knob screw", (-.016, -.044, .051), .005, .006, M["steel"], R, axis="Y", verts=12)
    c.cyl("knob screw", (.016, -.044, .051), .005, .006, M["steel"], R, axis="Y", verts=12)
    # pan on its stem
    pan = m.empty("COLOR.bench_scale.pan", (-.086, 0, .092), R)
    c.cyl("stem", (0, 0, .040), .0055, .080, M["steel"], pan, verts=12)
    c.cyl("stem collar", (0, 0, .006), .010, .012, M["iron"], pan, verts=14, bev=.002)
    c.cyl("spider", (0, 0, .080), .022, .006, M["iron"], pan, verts=18, bev=.002)
    prof = [(0, .082), (.030, .082), (.054, .087), (.068, .099), (.073, .106), (.0725, .1085), (.069, .107),
            (.064, .101), (.050, .092), (.030, .0875), (0, .0870)]
    c.lathe("pan dish", prof, M["pan"], pan, segs=48, uvsize=.12)
    # beam (pivot on the fulcrum)
    beam = m.empty("COLOR.bench_scale.beam", (-.045, 0, .125), R)
    c.blk("upper beam", (-.030, -.0045, .002), (.195, .0045, .017), M["steel"], beam, bev=.0015, uv=.1)
    c.rod("lower rod", (-.020, 0, -.007), (.192, 0, -.007), .0035, M["steel"], beam, verts=10)
    c.blk("end weight", (.183, -.010, -.014), (.205, .010, .022), M["iron"], beam, bev=.002)
    c.blk("hanger", (-.044, -.004, -.004), (-.026, .004, .016), M["iron"], beam, bev=.001)
    c.rod("pivot pin", (0, -.016, 0), (0, .016, 0), .003, M["steel"], beam, verts=10)
    for k in range(9):  # tick notches on the beam (no numerals)
        x = .02 + k * .018
        c.blk("tick", (x - .0007, -.0049, .010), (x + .0007, -.0044, .017), M["iron"], beam, bev=0)
    poise = m.empty("COLOR.bench_scale.poise", (.060, 0, .009), beam)
    c.blk("poise", (-.011, -.010, -.010), (.011, .010, .016), M["steel"], poise, bev=.002, uv=.08)
    c.cyl("poise screw", (0, 0, .019), .004, .006, M["iron"], poise, verts=10)
    # clip: load the pan, slide the poise to balance, slide back
    p0 = Vector(pan.location)
    m.anim(pan, "location", [(1, tuple(p0)), (10, tuple(p0 - Vector((0, 0, .006)))), (26, tuple(p0)), (50, tuple(p0))], clip)
    a = math.radians(3)
    m.anim(beam, "rotation_euler", [(1, (0, 0, 0)), (10, (0, -a, 0)), (26, (0, 0, 0)), (50, (0, 0, 0))], clip)
    q0 = Vector(poise.location)
    m.anim(poise, "location", [(1, tuple(q0)), (10, tuple(q0)), (26, tuple(q0 + Vector((.065, 0, 0)))),
                               (34, tuple(q0 + Vector((.065, 0, 0)))), (50, tuple(q0))], clip)
    return R, {"label": "페인트 계량 저울", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "저울질"}], "ref_cell": 1}


# ---------------------------------------------------------------- 2 brush roll

def brush_roll(M):
    R = m.empty("COLOR.brush_roll")
    clip = "COLOR.brush_roll:flap"
    W, Y0, Y1 = .34, -.125, .120
    c.blk("base panel", (-W / 2, Y0, 0), (W / 2, Y1, .0035), M["canvas"], R, bev=.001, uv=.3)
    for sx in (-1, 1):
        c.blk("side binding", (sx * W / 2 - .005, Y0, 0), (sx * W / 2 + .005, Y1, .0045), M["trim"], R, bev=.0015)
    c.blk("front binding", (-W / 2 - .005, Y0 - .005, 0), (W / 2 + .005, Y0 + .004, .0045), M["trim"], R, bev=.0015)
    # brushes lying in the loops, heads toward the flap
    N = 10
    xs = [-.143 + k * .0318 for k in range(N)]
    specs = [("flat", .220, .0068, "h_red", "b_light", "ferrule"), ("flat", .215, .0066, "h_wood", "b_dark", "ferrule"),
             ("flat", .205, .0060, "h_brown", "b_light", "ferrule_b"), ("flat", .210, .0056, "h_wood", "b_light", "ferrule"),
             ("round", .220, .0058, "h_black", "b_sable", "ferrule"), ("round", .225, .0055, "h_brown", "b_sable", "ferrule_b"),
             ("round", .220, .0052, "h_wood", "b_light", "ferrule"), ("round", .230, .0050, "h_red", "b_dark", "ferrule_b"),
             ("round", .225, .0048, "h_blue", "b_sable", "ferrule"), ("round", .215, .0046, "h_black", "b_light", "ferrule")]
    rng = RNG(21)
    rad = []
    for k, (kind, L, rh, hm, bm, fm) in enumerate(specs):
        y0 = Y0 + .006
        z = .0035 + rh * 1.15
        mt = place((xs[k], y0, z), (-math.pi / 2 + math.radians(rng.uniform(-1.2, 1.2)), 0,
                                    math.radians(rng.uniform(-2, 2))))
        # lathe axis Z -> rotate -90deg about X so +Z points to +Y
        brush(f"brush{k}", R, M, kind, L, rh, M[hm], M[bm], M[fm], mt)
        rad.append(rh)
    # pocket strip: bulges over each handle, slightly wavy top edge
    PY0, PY1 = Y0 + .002, Y0 + .118

    def fn(u, v):
        x = -W / 2 + .004 + u * (W - .008)
        z = .0045
        for xk, rk in zip(xs, rad):
            t = (x - xk) / .016
            if abs(t) < 1:
                z = max(z, .0035 + (rk * 2.35 + .0008) * math.cos(t * math.pi / 2) ** 1.3)
        y = PY0 + v * (PY1 - PY0) + .002 * math.sin(u * TAU * 5) * v
        return (x, y, z * (1 - .25 * v * v))
    c.grid_surface("pockets", 120, 4, fn, M["pockets"], R)
    c.blk("pocket hem", (-W / 2, PY1 - .004, .0035), (W / 2, PY1 + .002, .006), M["trim"], R, bev=.001)
    # loose strap from the left edge, lying in a loop in front
    pts = [(.168, -.060, .004), (.192, -.078, .0022), (.204, -.120, .0016), (.186, -.160, .0014), (.120, -.178, .0014),
           (.030, -.176, .0014), (-.040, -.166, .0014), (-.070, -.150, .0016)]
    pts = c.spline(pts, 6)
    ups = []
    for i, p in enumerate(pts):
        a = Vector(pts[max(i - 1, 0)]); b = Vector(pts[min(i + 1, len(pts) - 1)])
        d = (b - a).normalized()
        ups.append((-d.y, d.x, 0))
    st = c.ribbon("strap", pts, ups, .016, M["strap"], R, tile=.06)
    sm = st.modifiers.new("thick", "SOLIDIFY"); sm.thickness = .0016
    # flap (hinged at the back edge)
    flap = m.empty("COLOR.brush_roll.flap", (0, Y1, .0035), R)
    FL = .118
    c.blk("flap panel", (-W / 2, 0, 0), (W / 2, FL, .003), M["canvas"], flap, bev=.001, uv=.3)
    c.blk("flap binding", (-W / 2 - .005, FL - .004, -.0005), (W / 2 + .005, FL + .005, .0038), M["trim"], flap, bev=.0015)
    for sx in (-1, 1):
        c.blk("flap side", (sx * W / 2 - .005, 0, -.0005), (sx * W / 2 + .005, FL, .0038), M["trim"], flap, bev=.0015)
    closed, opened = math.radians(165), math.radians(68)
    m.anim(flap, "rotation_euler", [(1, (closed, 0, 0)), (22, (opened, 0, 0))], clip)
    return R, {"label": "캔버스 붓 말이", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "toggle", "label": "덮개 펼치기"}], "ref_cell": 2, "ref_frame": 22,
               "ref_dir": (.05, -.62, 1.0)}


# ---------------------------------------------------------------- 3 roller in tray

def roller_tray(M):
    R = m.empty("COLOR.roller_tray")
    clip = "COLOR.roller_tray:roll"
    TW, TD, TH = .160, .120, .052        # rim half-width / half-depth / height
    BW = .148
    yW, yR, zR = -.020, .108, .034       # well end, ramp top y and z
    zf = .004
    rim = [(-TW, -TD, TH), (TW, -TD, TH), (TW, TD, TH), (-TW, TD, TH)]
    flo = [(-BW, -.108, zf), (BW, -.108, zf), (BW, yW, zf), (-BW, yW, zf), (BW, yR, zR), (-BW, yR, zR)]
    V = rim + flo
    F = [(4, 5, 6, 7), (7, 6, 8, 9),                # well floor, ramp
         (0, 1, 5, 4),                              # front wall (rim -> floor)
         (9, 8, 2, 3),                              # back wall
         (0, 4, 7, 9, 3), (1, 2, 8, 6, 5)]          # side walls
    t = c.mesh("tray", V, F, M["tray"], R, uv=.25, weld=True)
    import bmesh as _bm
    bm = _bm.new(); bm.from_mesh(t.data)
    _bm.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.faces.ensure_lookup_table()
    if bm.faces[0].normal.z < 0:  # well floor must face up -> the whole sheet faces inward
        for f in bm.faces:
            f.normal_flip()
    bm.to_mesh(t.data); bm.free()
    sm = t.modifiers.new("sheet", "SOLIDIFY"); sm.thickness = .0016; sm.offset = -1
    m.bevel(t, .002, 1)
    # rolled rim
    rr = c.rounded_rect(2 * TW, 2 * TD, .012, 3)
    rp = [(x, y, TH) for x, y in rr] + [(rr[0][0], rr[0][1], TH)]
    S_sweep(rp, .0035, M["tray"], R)
    # ramp ribs
    def zr(y):
        return zf + (y - yW) / (yR - yW) * (zR - zf) + .0012
    for k in range(9):
        for sx in (-1, 1):
            y = yW + .016 + k * .010
            x0, x1 = sx * .012, sx * (BW - .016)
            y1 = y + .022
            if y1 > yR - .008:
                continue
            c.rod("rib", (x0, y, zr(y)), (x1, y1, zr(y1)), .0016, M["tray"], R, verts=6)
    # roller: sleeve rests in the well
    r0 = .034
    P0 = Vector((-.022, -.064, zf + .0016 + r0))
    rol = m.empty("COLOR.roller_tray.roller", tuple(P0), R)
    slv = m.empty("COLOR.roller_tray.sleeve", (0, 0, 0), rol)
    hl = .090
    prof = [(.012, -hl), (r0 - .004, -hl), (r0, -hl + .004), (r0, hl - .004), (r0 - .004, hl), (.012, hl)]
    c.lathe("sleeve", prof, M["nap"], slv, segs=32, axis="X", uvsize=TAU * r0)
    for sx in (-1, 1):
        c.cyl("end cap", (sx * (hl - .001), 0, 0), .0125, .004, M["cap"], slv, axis="X", verts=16)
    # wire frame + handle (in roller space)
    ax = hl + .004
    frame = [(ax - .005, 0, 0), (ax + .014, 0, 0), (ax + .024, .006, .014), (ax + .034, .040, .050),
             (ax + .040, .082, .082), (ax + .046, .100, .094)]
    m.tube("frame", frame, .0026, M["steel"], rol, res=4)
    c.cyl("axle cap", (ax + .002, 0, 0), .006, .008, M["steel"], rol, axis="X", verts=12)
    d = (Vector(frame[-1]) - Vector(frame[-2])).normalized()
    hdir = Vector((.30, .50, .80)).normalized()
    base = Vector(frame[-1])
    q = Vector((0, 0, 1)).rotation_difference(hdir).to_matrix().to_4x4()
    hp = [(0, 0), (.0075, 0), (.0085, .006), (.0085, .016)]
    fe = c.lathe("handle ferrule", hp, M["steel"], None, segs=14, uvsize=.05)
    hh = [(.0080, .014), (.0105, .030), (.0118, .070), (.0105, .100), (.0075, .108), (0, .110)]
    hd = c.lathe("handle", hh, M["roller_handle"], None, segs=14, uvsize=.06)
    for o in (fe, hd):
        o.matrix_basis = Matrix.Translation(base) @ q
        o.parent = rol
    # clip: roll up the ramp and back
    dy = .070
    yr = P0.y + dy
    zr = zf + .0016 + (yr - yW) / (yR - yW) * (zR - zf) + r0 * 1.03
    P1 = Vector((P0.x, yr, zr))
    m.anim(rol, "location", [(1, tuple(P0)), (20, tuple(P1)), (40, tuple(P0))], clip)
    m.anim(slv, "rotation_euler", [(1, (0, 0, 0)), (20, (-dy / r0, 0, 0)), (40, (0, 0, 0))], clip)
    return R, {"label": "롤러와 페인트 트레이", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "롤러 굴리기"}], "ref_cell": 3}


def S_sweep(pts, r, mat, parent):
    import stock_common_mci as S
    return S.sweep("rim", pts, r, mat, parent, (0, 0, 8, 1), sides=8)


# ---------------------------------------------------------------- 4 mortar & pestle

ZS = 1.35


def mortar_pestle(M):
    R = m.empty("COLOR.mortar_pestle")
    clip = "COLOR.mortar_pestle:grind"
    prof = [(0, 0), (.050, 0), (.054, .003), (.056, .011), (.053, .016), (.060, .026), (.071, .048), (.077, .068),
            (.0785, .079), (.0755, .0835), (.0705, .081), (.066, .070), (.058, .053), (.045, .039), (.026, .031), (0, .029)]
    prof = [(r, z * ZS) for r, z in prof]
    mo = c.lathe("mortar", prof, M["glass"], R, segs=56, uvsize=.2)
    # pouring lip toward -X
    for v in mo.data.vertices:
        if v.co.z > .058 * ZS:
            a = math.atan2(v.co.y, v.co.x)
            w = max(0.0, math.cos(a - math.pi)) ** 10
            k = (v.co.z - .058 * ZS) / (.026 * ZS)
            rv = Vector((v.co.x, v.co.y, 0))
            if rv.length > 1e-6:
                rv = rv.normalized()
                v.co.x += rv.x * .013 * w * k
                v.co.y += rv.y * .013 * w * k
            v.co.z += .004 * w * k
    # pigment fill (closed: mound on top, follows the cavity below)
    pf = [(0, .067), (.012, .066), (.026, .062), (.040, .0565), (.050, .0535), (.0590, .0535), (.0575, .0505),
          (.045, .040), (.027, .0325), (0, .0305)]
    pf = [(r, z * ZS) for r, z in pf]
    pg = c.lathe("pigment", pf, M["powder"], R, segs=40, uvsize=.06)
    # dust ring on the glass wall above the powder
    pw = c.lathe("pigment heap", [(.0592, .0525 * ZS), (.0630, .060 * ZS), (.0650, .064 * ZS)], M["powder"], R, segs=40,
                 uvsize=.06)
    rng = RNG(44)
    for o in (pg, pw):
        for v in o.data.vertices:
            if v.co.z > .05 * ZS:
                a = math.atan2(v.co.y, v.co.x)
                v.co.z += .0035 * math.sin(3 * a + 1) * math.sin(5 * a) * min(1, math.hypot(v.co.x, v.co.y) / .03)                     + .0012 * (rng.random() - .5)
    # pestle (pivot = grinding end in the powder)
    pe = m.empty("COLOR.mortar_pestle.pestle", (.004, .002, .046 * ZS), R)
    pp = [(0, 0), (.011, .002), (.0165, .010), (.0175, .020), (.0145, .034), (.0105, .050), (.0090, .075),
          (.0092, .128), (.0112, .138), (.0138, .148), (.0128, .158), (.0085, .163), (0, .1645)]
    po = c.lathe("pestle", pp, M["glass_rod"], None, segs=24, uvsize=.2)
    coat = c.lathe("pestle coat", [(0, -.0008), (.0118, .0012), (.0173, .010), (.0183, .020), (.0152, .031), (.0128, .037)],
                   M["powder"], None, segs=24, uvsize=.06)
    lean = Euler((math.radians(-8), math.radians(36), 0), "XYZ").to_matrix().to_4x4()
    for o in (po, coat):
        o.matrix_basis = lean
        o.parent = pe
    m.anim(pe, "rotation_euler", [(1, (0, 0, 0)), (24, (0, 0, TAU)), (48, (0, 0, 2 * TAU))], clip)
    return R, {"label": "유리 막자사발과 안료", "role": "hero", "display": ["shelf", "counter", "table"],
               "clips": [{"name": clip, "trigger": "click", "label": "안료 빻기"}], "ref_cell": 4}


ORDER = [bench_scale, brush_roll, roller_tray, mortar_pestle]


def build(only=None):
    m.reset()
    import bpy
    bpy.context.scene.render.fps = 30
    M = materials()
    roots, man = [], {}
    for fn in ORDER:
        if only and fn.__name__ not in only:
            continue
        root, entry = fn(M)
        c.finalize(root)
        entry["tris"] = c.tris(root)
        roots.append(root)
        man[root.name] = entry
        print("VARIANT", root.name, entry["tris"], flush=True)
    return roots, man


def ref_renders(roots, man, suffix="_ref"):
    for rt in roots:
        back = ci.isolate(roots, rt.name)
        ci.ref_shot(KIT, rt.name, frame=man[rt.name].get("ref_frame", 1), suffix=suffix,
                    dirv=man[rt.name].get("ref_dir", (.30, -1.0, .62)))
        back()


def main():
    a = c.args()
    if a and a[0] == "dev":
        only = [s for s in a[1:] if not s.startswith("f=")] or None
        roots, man = build(only)
        c.studio_dev()
        import bpy
        x = 0
        for rt in roots:
            rt.location.x = x
            x += .8
        bpy.context.view_layer.update()
        ref_renders(roots, man, "_dev")
        return
    roots, man = build()
    refs = {k: (v.pop("ref_cell"), v.pop("ref_frame", 1), v.pop("ref_dir", (.30, -1.0, .62))) for k, v in man.items()}
    meta = {"shop": "COLOR", "notes": "image-reference items (cells 1-4) — see assets-src/market/IMAGE_ASSETS.md"}
    snap = c.snapshot(roots)
    man_out, step, cols = m.export(KIT, roots, man, meta)
    c.restore(snap, KIT)
    c.threads(8)
    m.preview(KIT, step, cols, res=(1400, 900), samples=20)
    for k, (cell, fr, dv) in refs.items():
        man[k]["ref_frame"] = fr
        man[k]["ref_dir"] = dv
    ref_renders(roots, man)
    for v in man_out["variants"]:
        print("SUMMARY", v["node"], v["size"], v["tris"], v["display"], v["clips"], flush=True)


if __name__ == "__main__":
    main()
