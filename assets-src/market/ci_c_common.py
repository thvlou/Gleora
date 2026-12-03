"""Own helpers for the image-reference COLOR / ICON kits (props_color_c, stock_color_b, props_icon_c, stock_icon_b).

Sits on market_core + mci_common + stock_common_mci (none of them is changed):
- lin(): sRGB -> linear for flat()/tint() factors
- grey "detail" images for ` tint` materials (value / grain only, light grey) — runtime multiplies the colour
- paint splatter / drip painting on a mci_common.Canvas
- ref_shot(): per-module render for the side-by-side comparison sheet (vs_ref_ci.py builds the sheet)
"""
import sys, math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402

TAU = math.tau
smooth = m._smooth


def lin(rgb):
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in rgb)


def RNG(seed):
    return np.random.default_rng(seed)


# ---------------------------------------------------------------- grey detail images (for ` tint` materials)

def detail_plastic(name, n=256, seed=1):
    rng = RNG(seed)
    g = .90 + .07 * c.noise(n, n, 6, rng, 4) - .10 * smooth(c.noise(n, n, 3, rng, 5), .55, .85)
    sc = m._scratches(n, rng, 25)
    g = g - .08 * sc
    return c.save_img(name, np.clip(g, 0, 1))


def detail_fabric(name, n=256, seed=2):
    rng = RNG(seed)
    i = np.arange(n)
    weave = (np.sin(i[None, :] * 1.3) * .5 + .5) * (np.sin(i[:, None] * 1.3) * .5 + .5)
    fold = c.noise(n, n, 3, rng, 5, sx=1, sy=.4)
    dust = smooth(c.noise(n, n, 5, rng, 4), .55, .8)
    g = .82 + .10 * weave + .12 * (fold - .5) - .14 * smooth(c.noise(n, n, 9, rng, 4), .6, .8) + .10 * dust
    return c.save_img(name, np.clip(g, 0, 1))


def detail_wood(name, n=256, seed=3):
    rng = RNG(seed)
    grain = c.noise(n, n, 3, rng, 5, sx=.15, sy=5)
    rings = np.sin(grain * 30) * .5 + .5
    smear = smooth(c.noise(n, n, 4, rng, 5), .6, .7)
    g = .82 + .12 * rings + .06 * c.noise(n, n, 20, rng, 2) - .14 * smear
    return c.save_img(name, np.clip(g, 0, 1))


def detail_enamel(name, n=256, seed=4):
    """Enamel plate grey: yellowed gloss, chips to dark iron with rust halo (all grey; colour is multiplied)."""
    rng = RNG(seed)
    g = .95 * (.93 + .07 * c.noise(n, n, 4, rng, 4))
    v = c.noise(n, n, 14, rng, 5) + .55 * c.edge_mask(n, n, 12)
    chip = smooth(v, .82, .85)
    halo = np.clip(smooth(v, .72, .82) - chip, 0, 1)
    g = g * (1 - .35 * halo) * (1 - chip) + .22 * chip
    sp = smooth(c.noise(n, n, 40, rng, 2), .74, .8)
    g = g * (1 - .3 * sp) - .10 * m._scratches(n, rng, 30)
    cr = m._cracks(n, rng, 7, .004)
    g = g * (1 - .10 * cr)
    return c.save_img(name, np.clip(g, 0, 1))


def detail_scratch(name, n=256, seed=5):
    rng = RNG(seed)
    sc = m._scratches(n, rng, 70)
    g = .93 + .05 * c.noise(n, n, 4, rng, 3) - .12 * sc - .08 * smooth(c.noise(n, n, 3, rng, 4), .6, .85)
    return c.save_img(name, np.clip(g, 0, 1))


def detail_hex(name, n=256, cells=16, seed=6):
    """Prismatic reflective sheeting: fine hexagonal cells."""
    rng = RNG(seed)
    yy, xx = np.mgrid[0:n, 0:n] / n * cells
    q = np.stack([xx, yy * 1.1547], -1)
    g1 = np.abs((q[..., 0] + q[..., 1] * .5) % 1 - .5)
    g2 = np.abs((q[..., 1]) % 1 - .5)
    g3 = np.abs((q[..., 0] - q[..., 1] * .5) % 1 - .5)
    edge = np.minimum(np.minimum(g1, g2), g3)
    line = 1 - smooth(edge, .02, .07)
    g = .90 + .08 * c.noise(n, n, 5, rng, 3) - .22 * line - .1 * smooth(c.noise(n, n, 3, rng, 4), .6, .85)
    return c.save_img(name, np.clip(g, 0, 1))


# ---------------------------------------------------------------- painting

def splatter(cv, rng, colours, n, rmin, rmax, opacity=1.0, rough=.35, h=.15, drip=0.0):
    """Paint dots (with a few satellite droplets) in random colours; drip>0 adds short down-runs."""
    for _ in range(n):
        col = colours[rng.integers(len(colours))]
        x, y = rng.uniform(0, cv.w), rng.uniform(0, cv.h)
        r = rng.uniform(rmin, rmax)
        cov = cv.circle((x, y), r)
        for _ in range(int(rng.integers(0, 4))):
            a = rng.uniform(0, TAU); d = r * rng.uniform(1.2, 2.4)
            cov = np.maximum(cov, cv.circle((x + math.cos(a) * d, y + math.sin(a) * d), r * rng.uniform(.2, .45)))
        if drip and rng.random() < drip:
            L = r * rng.uniform(3, 8)
            cov = np.maximum(cov, cv.capsule((x, y), (x, y + L), r * .45))
        cv.paint(cov, col, h=h, rough=rough, opacity=opacity)
    return cv


def wear_grey(cv, rng, amount=.15):
    cv.grime(rng, amount, 4)
    return cv


# ---------------------------------------------------------------- comparison renders

def ref_shot(kit, root_name, frame=1, dirv=(.30, -1.0, .62), dist=.95, res=(560, 560), samples=20, look_z=.42,
             suffix="_ref"):
    """Front-elevated 3/4 shot like the reference sheets (written as previews/<kit>__<short>_ref.png)."""
    c.shot_root(kit, root_name, dirv=dirv, dist=dist, res=res, suffix=suffix, frame=frame, look_z=look_z,
                samples=samples)


def isolate(roots, keep):
    """Hide every root except `keep` for renders (returns restore fn)."""
    state = {}
    for r in roots:
        for o in [r, *r.children_recursive]:
            state[o.name] = o.hide_render
            o.hide_render = r.name != keep
    def back():
        for n, v in state.items():
            bpy.data.objects[n].hide_render = v
    return back
