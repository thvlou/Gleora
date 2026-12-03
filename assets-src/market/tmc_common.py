"""Shared helpers for the image-reference kits of TYPE and MOTION
(props_type_c, stock_type_b, props_motion_c, stock_motion_b). See IMAGE_ASSETS.md.

Built on market_core / print_common / mci_common / stock_common_ugt (imported read-only, never modified):
- tint_mat(): stock materials whose name ends with ' tint' — a light-grey detail texture (brightness and grain
  only) multiplied by the representative colour (exported as baseColorTexture x baseColorFactor), so the
  runtime can re-colour the factor per instance. Detail / ORM / normal images are shared per (kind, seed).
- StockKitB: stock kit `stock_<shop>_b` on the stock_common_ugt module builder (one mesh per material),
  material prefix 'stock <shop> b ', budget / slot checks, manifest with the tint material list.
- compare(): renders every module alone and pastes it next to its cropped reference cell
  → previews/<kit>__vs_ref.png.
"""
import sys, math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402
import mci_common as c  # noqa: E402
import stock_common_ugt as S  # noqa: E402

REFS = Path("C:/Users/user/Desktop/AIA/ref_prototype/design/asset-refs")
PREV = m.ROOT / "previews"


# ---------------------------------------------------------------- presets (tmc_ prefix, registration only)

def _reg(fn):
    m.PRESETS.setdefault("tmc_" + fn.__name__, fn)
    return fn


@_reg
def crinkle(n, rng, color=(.04, .037, .034)):
    """Old office-machine crinkle finish: fine wrinkle bumps, small rubbed-through bronze chips, dust in the grain."""
    f = m.fbm
    wr = f(n, 70, rng, 2)
    paint = m._col(color) * (.85 + .3 * wr[..., None])
    wv = f(n, 16, rng, 5) * .7 + f(n, 4, rng, 4) * .3
    worn = m._smooth(wv, .64, .7)
    edge = np.clip(m._smooth(wv, .6, .64) - worn, 0, 1)
    metal = m._mix(m._col((.13, .09, .05)), m._col((.24, .17, .09)), f(n, 25, rng, 3))
    dust = m._smooth(f(n, 4, rng, 4), .45, .85)
    alb = m._mix(paint, metal, worn * .85) + m._col((.03, .025, .02)) * edge[..., None]
    alb = alb + m._col((.07, .062, .052)) * (dust * (1 - wr) * 1.0)[..., None]
    sc = m._scratches(n, rng, 40)
    alb = alb + .04 * sc[..., None]
    rough = .55 + .2 * wr - .12 * worn + .15 * dust
    return alb, rough, wr * .7 - worn * .4 - sc * .1


@_reg
def aged_brass(n, rng, color=(.58, .44, .21)):
    """Handled brass: brushed streaks, soft brown tarnish in broad clouds, small dark grime flecks, scratches."""
    f = m.fbm
    st = f(n, 60, rng, 3, sx=.1, sy=6)
    tar = m._smooth(f(n, 3, rng, 5), .4, .85)
    fl = m._smooth(f(n, 60, rng, 2), .8, .86)
    alb = m._col(color) * (.88 + .18 * st[..., None])
    alb = m._mix(alb, m._col((.28, .21, .10)), tar * .6)
    alb = alb * (1 - .25 * fl[..., None])
    sc = m._scratches(n, rng, 70)
    alb = alb + m._col((.15, .12, .06)) * sc[..., None]
    return alb, .42 + .15 * tar + .15 * fl - .1 * sc + .06 * st, st * .2 - sc * .2


@_reg
def black_slab(n, rng, color=(.05, .045, .04)):
    """Black-painted wooden block, heavily used: rubbed to tan wood, ink flecks, scratches, dents."""
    f = m.fbm
    grain = f(n, 3, rng, 5, sx=.2, sy=5)
    wood = m._mix(m._col((.34, .24, .15)), m._col((.20, .14, .08)), grain)
    v = f(n, 9, rng, 6) * .7 + f(n, 3, rng, 3) * .3
    worn = m._smooth(v, .63, .7)
    paint = m._col(color) * (.8 + .4 * f(n, 30, rng, 3)[..., None])
    fleck = m._smooth(f(n, 80, rng, 2), .7, .76)
    alb = m._mix(paint, wood, worn * .85)
    alb = alb * (1 - .6 * fleck[..., None])
    alb = alb * (1 - .25 * m._smooth(f(n, 3, rng, 4), .45, .8)[..., None])
    sc = m._scratches(n, rng, 90)
    alb = alb + m._col((.12, .09, .06)) * sc[..., None]
    rough = .62 + .2 * worn - .2 * fleck
    return alb, rough, (1 - worn) * .35 - sc * .25 + grain * .1


@_reg
def hammertone(n, rng, color=(.24, .25, .26)):
    """Hammertone machine paint, lightly used: fine mottling, sparse bright specks of bare metal,
    a few short scratches, soft grime. No large chips."""
    f = m.fbm
    ham = f(n, 44, rng, 2)
    paint = m._col(color) * (.86 + .24 * ham[..., None]) * (.93 + .12 * f(n, 6, rng, 4)[..., None])
    sp = m._smooth(f(n, 70, rng, 2), .76, .8) * m._smooth(f(n, 5, rng, 3), .45, .65)
    rub = m._smooth(f(n, 9, rng, 5), .68, .74) * .5
    bare = m._col((.55, .54, .50))
    alb = m._mix(paint, bare, np.clip(sp * .85 + rub * .5, 0, 1))
    grime = m._smooth(f(n, 3, rng, 4), .5, .9)
    alb = alb * (1 - .2 * grime[..., None])
    sc = m._scratches(n, rng, 35)
    alb = alb + .08 * sc[..., None]
    return alb, .44 + .12 * grime - .12 * sp - .06 * ham, ham * .4 - sp * .3 - sc * .1


@_reg
def twine(n, rng, color=(.62, .52, .36)):
    """Wound twine / string: tight near-horizontal wraps (tileable), fibre fuzz, a few darker strands."""
    yy, xx = np.mgrid[0:n, 0:n] / n
    wob = m.fbm(n, 6, rng, 3)
    wrap = np.sin(2 * math.pi * (xx * 2 + yy * 48) + wob * 3) * .5 + .5
    fib = m.fbm(n, 50, rng, 2, sx=4, sy=.5)
    dark = m._smooth(m.fbm(n, 12, rng, 3, sx=.3, sy=6), .62, .7)
    alb = m._col(color) * (.72 + .3 * wrap[..., None]) * (.9 + .15 * fib[..., None]) * (1 - .25 * dark[..., None])
    return alb, .85 + .1 * fib, wrap * .8 + fib * .2


@_reg
def wicker(n, rng, color=(.62, .47, .28)):
    """Woven cane basket: over-under weave (tileable), each strand shaded across, darker gaps, wear."""
    yy, xx = np.mgrid[0:n, 0:n] / n
    k = 12
    u, v = xx * k, yy * k
    cu, cv = np.floor(u), np.floor(v)
    fu, fv = u - cu, v - cv
    odd = ((cu + cv) % 2).astype(bool)
    across = np.where(odd, np.sin(math.pi * fv), np.sin(math.pi * fu))
    gap = np.where(odd, m._smooth(np.abs(fu - .5), .44, .5), m._smooth(np.abs(fv - .5), .44, .5))
    tone = .85 + .25 * m.fbm(n, 20, rng, 3)
    alb = m._col(color) * (tone * (.55 + .45 * across) * (1 - .6 * gap))[..., None]
    return alb, .75 + .15 * gap, across * .7 - gap * .5


# ---------------------------------------------------------------- tint materials

_DET = {}


def lin(col):
    """sRGB colour (the convention of market_core.pbr preset colours) -> linear factor."""
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in col)


def _transposed(kind):
    """Register `<kind>_v`: the same preset with its grain turned to run along texture V (upright boards)."""
    name = kind + "_v"
    if name not in m.PRESETS:
        base = m.PRESETS[kind]

        def fn(n, rng, color=None):
            alb, rough, h = base(n, rng, color) if color is not None else base(n, rng)
            return np.swapaxes(alb, 0, 1), rough.T, h.T
        m.PRESETS[name] = fn
    return name


def _detail(tag, kind, seed, size, normal):
    key = (tag, kind, seed, size)
    if key not in _DET:
        rng = np.random.default_rng(seed)
        alb, rough, h = m.PRESETS[kind](size, rng, (.75, .75, .75))
        lum = np.asarray(alb, float) @ np.array([.2126, .7152, .0722])
        lum = np.clip(.93 * lum / max(lum.mean(), 1e-4), .4, 1.0)
        det = c.save_img(f"{tag}_{kind}_{seed}_detail", np.repeat(lum[..., None], 3, -1))
        nrm = c.normal_img(f"{tag}_{kind}_{seed}", h, normal) if normal else None
        _DET[key] = (det, np.clip(rough, .04, 1), nrm)
    return _DET[key]


_ORM = {}


def tint_mat(name, color, kind=None, tag="tmc", seed=1, size=256, metal=0.0, rough=.6, rough_scale=1.0,
             normal=.5, alpha=None):
    """Re-colourable material (colour given in sRGB, like preset colours). kind=None → plain colour."""
    assert name.endswith(" tint"), name
    color = lin(color)
    if kind is None:
        return c.tint(name, color, rough, metal, alpha=alpha)
    det, r, nrm = _detail(tag, kind, seed, size, normal)
    mt, nt, bs = c._bsdf(name)
    it = c._tex(nt, det)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    a = [s for s in mix.inputs if s.identifier == "A_Color"][0]
    b = [s for s in mix.inputs if s.identifier == "B_Color"][0]
    b.default_value = (*color, 1)
    nt.links.new(it.outputs["Color"], a)
    nt.links.new([s for s in mix.outputs if s.identifier == "Result_Color"][0], bs.inputs["Base Color"])
    okey = (tag, kind, seed, size, round(rough_scale, 3), round(metal, 3))
    if okey not in _ORM:
        rr = np.clip(r * rough_scale, .04, 1)
        orm = np.ones(rr.shape + (3,))
        orm[..., 1] = rr
        orm[..., 2] = metal
        _ORM[okey] = c.save_img(f"{tag}_{kind}_{seed}_{len(_ORM)}_orm", orm, True)
    t = c._tex(nt, _ORM[okey])
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t.outputs["Color"], sp.inputs[0])
    nt.links.new(sp.outputs[1], bs.inputs["Roughness"])
    nt.links.new(sp.outputs[2], bs.inputs["Metallic"])
    if nrm is not None:
        inn = c._tex(nt, nrm)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    if alpha is not None:
        bs.inputs["Alpha"].default_value = alpha
        c._blend(mt)
    mt.diffuse_color = (*color, 1)
    return mt


# ---------------------------------------------------------------- stock kit (stock_<shop>_b)

class StockKitB:
    def __init__(self, shop):
        self.shop = shop                 # root names STOCK.<shop>.<name> (S.Module uses kit.shop)
        self.kit = f"stock_{shop}_b"
        self.prefix = f"stock {shop} b "
        self.tag = f"stock_{shop}_b"
        self.mods = []
        self.npbr = 0
        self._flat = {}
        m.reset()
        bpy.context.scene.render.fps = 30

    def pbr(self, name, kind, color=None, seed=1, size=256, metallic=0.0, normal=.5, rough=1.0):
        self.npbr += 1
        mm = m.pbr(self.prefix + name, kind, color=color, metallic=metallic, seed=seed, size=size,
                   normal=normal, rough_scale=rough)
        S.jpeg_all(mm)
        return mm

    def flat(self, name, color, metallic=0.0, rough=.5, alpha=None):
        key = self.prefix + name
        if key not in self._flat:
            self._flat[key] = m.flat(key, lin(color), metallic, rough, alpha)
        return self._flat[key]

    def tint(self, name, color, kind=None, seed=1, size=256, metal=0.0, rough=.6, rough_scale=1.0, normal=.5,
             alpha=None):
        if kind is not None and (kind, seed, size) not in {k[1:] for k in _DET if k[0] == self.tag}:
            self.npbr += 1
        return tint_mat(self.prefix + name + " tint", color, kind, self.tag, seed, size, metal, rough, rough_scale,
                        normal, alpha)

    def atlas(self, name, n=256, bg=(.5, .5, .5)):
        self.npbr += 1
        return S.Atlas(self.prefix + name, n, bg)

    def module(self, name, label, display, spec, budget=800):
        md = S.Module(self, name, label, display, spec, budget)
        self.mods.append(md)
        return md

    def export(self):
        roots = [md.root for md in self.mods]
        man = {}
        for md in self.mods:
            tints = sorted({mt.name for o in md.root.children_recursive if o.type == "MESH"
                            for mt in o.data.materials if mt and mt.name.endswith(" tint")})
            md.tints = tints
            man[md.root.name] = {"label": md.label, "role": "prop", "display": md.display, "tris": md.tri_count,
                                 "tint": tints}
        res, step, cols = m.export(self.kit, roots, man)
        print(f"\n==== {self.kit}: {res['bytes']} bytes, {len(roots)} modules, texture sets {self.npbr}")
        ok = True
        for md, v in zip(self.mods, res["variants"]):
            W, H, D = v["size"]
            notes = []
            if md.spec:
                for got, want, ax in zip((W, H, D), md.spec, "WHD"):
                    if not (want * .8 - 1e-4 <= got <= want * 1.2 + 1e-4):
                        notes.append(f"{ax} {got:.3f} vs {want:.3f}")
            for slot in md.display:
                hmax, dmax, wmin, wmax, hmin = S.SLOTS[slot]
                if H > hmax + 1e-4 or D > dmax + 1e-4 or W < wmin - 1e-4 or W > wmax + 1e-4 or H < hmin - 1e-4:
                    notes.append(f"slot {slot} limit")
            if md.tri_count > md.budget:
                notes.append(f"tris {md.tri_count} > {md.budget}")
            if not md.tints:
                notes.append("no tint material")
            ok &= not notes
            print(f"  {v['node']:<36} size [{W:.3f}, {H:.3f}, {D:.3f}] tris {md.tri_count:5d}/{md.budget:<5d} "
                  f"{','.join(md.display):<16} {'OK' if not notes else 'CHECK: ' + '; '.join(notes)}  {md.tints}")
        if res["bytes"] > 1.5e6:
            print("  CHECK: GLB over 1.5 MB")
        print("==== checks", "pass" if ok else "need attention", flush=True)
        return res, roots


# ---------------------------------------------------------------- previews / comparison

def overview(kit, roots, res=(1500, 950), samples=20, dirv=(.35, -1.0, .8), lens=40):
    s = pc.studio(samples)
    pts = [m.bounds(r) for r in roots]
    lo = [min(p[0][i] for p in pts) for i in range(3)]
    hi = [max(p[1][i] for p in pts) for i in range(3)]
    cen = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (hi[2] - lo[2]) * .25))
    rad = (Vector(hi) - Vector(lo)).length / 2
    d = Vector(dirv).normalized()
    fov = 2 * math.atan(18 / lens)
    pc.shot(PREV / f"{kit}.png", cen, cen + d * rad / math.sin(fov / 2) * .78, lens, res, samples)
    return s


def _load_rgb(path):
    img = bpy.data.images.load(str(path))
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return np.flipud(px.reshape(h, w, 4))[..., :3]


def ref_cell(shop, cell, cols=4, rows=3):
    """Crop reference cell (1-based, left→right, top→bottom) from <shop>/prop-reference-sheet.png."""
    a = _load_rgb(REFS / shop / "prop-reference-sheet.png")
    H, W = a.shape[:2]
    i = cell - 1
    r, cc = divmod(i, cols)
    y0, y1 = round(r * H / rows), round((r + 1) * H / rows)
    x0, x1 = round(cc * W / cols), round((cc + 1) * W / cols)
    return a[y0:y1, x0:x1]


def _fit(a, size):
    """Nearest-neighbour resize of a top-down rgb array to size (w, h)."""
    h, w = a.shape[:2]
    ys = (np.arange(size[1]) * h / size[1]).astype(int)
    xs = (np.arange(size[0]) * w / size[0]).astype(int)
    return a[ys][:, xs]


def compare(kit, shop, pairs, tile=360, samples=24, dirv=(.55, -1.0, .55), pair_cols=2, frame=1, lens=50,
            margin=.92):
    """pairs = [(root_name, cell)]. Writes previews/<kit>__vs_ref.png: [reference | render] per module."""
    s = pc.studio(samples)
    s.frame_set(frame)
    tmp = PREV / "_tmp"
    tmp.mkdir(exist_ok=True)
    tops = [o for o in s.objects if o.parent is None and o.type == "EMPTY"]
    tiles = []
    for pr in pairs:
        rn, cell = pr[0], pr[1]
        dv = pr[2] if len(pr) > 2 else dirv
        for t in tops:
            hide = t.name != rn
            for o in [t, *t.children_recursive]:
                o.hide_render = hide
        look, cam = pc.frame_root(rn, dv, lens, margin)
        p = tmp / f"{kit}_{rn.split('.')[-1]}_vs.png"
        pc.shot(p, look, cam, lens, (tile, tile), samples)
        tiles.append((_fit(ref_cell(shop, cell), (tile, tile)), _load_rgb(p)))
    for t in tops:
        for o in [t, *t.children_recursive]:
            o.hide_render = False
    gap = 6
    rows = math.ceil(len(tiles) / pair_cols)
    W = pair_cols * (2 * tile + 3 * gap)
    H = rows * (tile + gap) + gap
    out = np.full((H, W, 3), .15, np.float32)
    for i, (a, b) in enumerate(tiles):
        r, cc = divmod(i, pair_cols)
        y = gap + r * (tile + gap)
        x = cc * (2 * tile + 3 * gap) + gap
        out[y:y + tile, x:x + tile] = a
        out[y:y + tile, x + tile + gap:x + 2 * tile + gap] = b
    img = bpy.data.images.new(f"{kit}_vs_ref", W, H, alpha=False)
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., :3] = out
    img.pixels.foreach_set(np.flipud(rgba).ravel())
    img.filepath_raw = str(PREV / f"{kit}__vs_ref.png")
    img.file_format = "PNG"
    img.save()
    print("VS_REF", img.filepath_raw, flush=True)


def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
