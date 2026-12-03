"""Shared helpers for the image-reference kits of UI and GRAPHIC (IMAGE_ASSETS.md, 2026-11-14):
props_ui_c, stock_ui_b, props_graphic_c, stock_graphic_b.

market_core / print_common / webui_common / stock_common_ugt / props_b_common_guw are imported read-only.

- tint materials: grey (brightness + grain only) textures; the representative colour sits in a Multiply node that the
  glTF exporter writes as baseColorFactor, so the runtime (shop.ts tintInstances) can swap it per instance.
- StockKit: low-poly stock modules built with stock_common_ugt.Part / Module (one mesh per material per module),
  named STOCK.<shop>.<name>, materials "stock <shop> b ...", kit stock_<shop>_b. export() → GLB + manifest + checks +
  preview + per-module square renders + side-by-side comparison sheet with the reference cells.
- compare_sheet(): previews/<kit>__vs_ref.png = [reference cell | render] pairs.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402
import stock_common_ugt as su  # noqa: E402  (Part / Module / presets, read-only use)

REF = Path("C:/Users/user/Desktop/AIA/ref_prototype/design/asset-refs")
PREV = m.ROOT / "previews"
TILE = 362                     # reference sheets are 1448x1086 = 4x3 cells of 362 px
VIEW = (.28, -1.0, .52)        # roughly the reference camera: front, a little from the right, ~25 deg above


def srgb(r, g, b):
    """sRGB 0..1 (picked from the reference image) → linear (flat colours / tint factors are linear)."""
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return (f(r), f(g), f(b))


def s255(r, g, b):
    return srgb(r / 255, g / 255, b / 255)


def fps30():
    s = bpy.context.scene
    s.render.fps = 30
    s.render.fps_base = 1.0


# ---------------------------------------------------------------- tint materials

def grey_tex(tag, kind, seed=1, size=256, color=None, normal=.5, mean=.84):
    """Preset textures reduced to brightness: albedo = luminance normalised to a bright grey (mean `mean`)."""
    rng = np.random.default_rng(seed)
    fn = m.PRESETS[kind]
    alb, rough, h = fn(size, rng, color) if color else fn(size, rng)
    lum = np.clip(alb, 0, 1) @ np.array([.2126, .7152, .0722])
    g = np.clip(lum / max(lum.mean(), 1e-4) * mean, 0, 1)
    return grey_arrays(tag, g, np.clip(rough, .04, 1), h, normal)


def grey_arrays(tag, g, rough, h=None, normal=.5):
    tag = tag.replace(" ", "_")
    out = {"alb": su._resave_jpeg(m._save(f"{tag}_albedo", np.clip(g, 0, 1), fmt="PNG"))}
    if np.ndim(rough):
        img = su._resave_jpeg(m._save(f"{tag}_rough", np.clip(rough, .04, 1), True, "PNG"))
        img.colorspace_settings.name = "Non-Color"
        out["rough"] = img
    else:
        out["rough_v"] = float(rough)
    if h is not None and normal:
        img = su._resave_jpeg(m._save(f"{tag}_normal", m._normal_from_height(h, normal), True, "PNG"))
        img.colorspace_settings.name = "Non-Color"
        out["nrm"] = img
    return out


def tex_mat(name, tex, color=(1, 1, 1), metallic=0.0, rough=None, alpha=None):
    """Material from a texture set; `color` multiplies the albedo (exported as baseColorFactor)."""
    mm = bpy.data.materials.new(name)
    mm.use_nodes = True
    nt = mm.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ia = nt.nodes.new("ShaderNodeTexImage")
    ia.image = tex["alb"]
    if tuple(color) != (1, 1, 1):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs[0].default_value = 1.0
        nt.links.new(ia.outputs["Color"], mx.inputs[6])
        mx.inputs[7].default_value = (*color, 1)
        nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
    else:
        nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    if rough is not None:
        bs.inputs["Roughness"].default_value = rough
    elif "rough" in tex:
        ir = nt.nodes.new("ShaderNodeTexImage")
        ir.image = tex["rough"]
        nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    else:
        bs.inputs["Roughness"].default_value = tex.get("rough_v", .6)
    if "nrm" in tex:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = tex["nrm"]
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value = metallic
    if alpha is not None:
        bs.inputs["Alpha"].default_value = alpha
        try:
            mm.surface_render_method = "BLENDED"
        except Exception:
            mm.blend_method = "BLEND"
    mm.diffuse_color = (*color, 1)
    return mm


def image_tex(tag, img_arr):
    """Albedo-only texture set from an RGB array (atlases)."""
    return {"alb": su._resave_jpeg(m._save(tag.replace(" ", "_") + "_albedo", np.clip(img_arr, 0, 1), fmt="PNG"))}


# ---------------------------------------------------------------- stock kit

class StockKit:
    def __init__(self, shop, ref_shop=None):
        self.shop = shop
        self.kit = f"stock_{shop}_b"
        self.pre = f"stock {shop} b "
        self.ref_shop = ref_shop or shop
        self.mods = []
        self._flat = {}
        self.textures = set()
        m.reset()
        fps30()

    # materials -------------------------------------------------------
    def pbr(self, name, kind, color=None, seed=1, size=256, metallic=0.0, normal=.5, rough=1.0):
        self.textures.add(name)
        mm = m.pbr(self.pre + name, kind, color=color, metallic=metallic, seed=seed, size=size, normal=normal,
                   rough_scale=rough)
        su.jpeg_all(mm)
        return mm

    def grey(self, name, kind, seed=1, size=256, color=None, normal=.5, mean=.84):
        self.textures.add(name)
        return grey_tex(self.pre + name, kind, seed, size, color, normal, mean)

    def tint(self, name, tex, color, metallic=0.0, rough=None):
        """Textured tint material (tex = grey texture set). Name gets the ' tint' suffix."""
        return tex_mat(f"{self.pre}{name} tint", tex, color, metallic, rough)

    def tex(self, name, tex, color=(1, 1, 1), metallic=0.0, rough=None, alpha=None):
        return tex_mat(self.pre + name, tex, color, metallic, rough, alpha)

    def flat(self, name, color, metallic=0.0, rough=.5, alpha=None, emission=None):
        key = self.pre + name
        if key not in self._flat:
            self._flat[key] = m.flat(key, color, metallic, rough, alpha, emission)
        return self._flat[key]

    def flat_tint(self, name, color, metallic=0.0, rough=.5):
        return self.flat(f"{name} tint", color, metallic, rough)

    # modules ---------------------------------------------------------
    def module(self, name, label, display, spec, budget, cell):
        md = su.Module(self, name, label, display, spec, budget)
        md.cell = cell
        self.mods.append(md)
        return md

    def export(self):
        roots = [md.root for md in self.mods]
        man = {md.root.name: {"label": md.label, "role": "prop", "display": md.display, "tris": md.tri_count}
               for md in self.mods}
        res, step, cols = m.export(self.kit, roots, man)
        print(f"\n==== {self.kit}: {res['bytes']} bytes, {len(roots)} modules, textures {sorted(self.textures)}")
        ok = True
        for md, v in zip(self.mods, res["variants"]):
            W, H, D = v["size"]
            notes = []
            sw, sh, sd = md.spec
            for got, want, ax in ((W, sw, "W"), (H, sh, "H"), (D, sd, "D")):
                if not (want * .8 - 1e-4 <= got <= want * 1.2 + 1e-4):
                    notes.append(f"{ax} {got:.3f} vs plan {want:.3f}")
            for slot in md.display:
                hmax, dmax, wmin, wmax, hmin = su.SLOTS[slot]
                if H > hmax + 1e-4 or D > dmax + 1e-4 or W < wmin - 1e-4 or W > wmax + 1e-4 or H < hmin - 1e-4:
                    notes.append(f"slot {slot} limit")
            if md.tri_count > md.budget:
                notes.append(f"tris {md.tri_count} > {md.budget}")
            mats = sorted({mm.name for o in md.root.children_recursive if o.type == "MESH" for mm in o.data.materials})
            bad = [x for x in mats if not x.startswith(self.pre)]
            if bad:
                notes.append(f"material prefix {bad}")
            tints = [x[len(self.pre):] for x in mats if x.endswith(" tint")]
            v["tint"] = tints
            ok &= not notes
            print(f"STOCKROW {v['node']:<34} [{W:.3f}, {H:.3f}, {D:.3f}] tris {md.tri_count:5d}/{md.budget:<5d} "
                  f"{','.join(md.display):<18} tint={tints} {'OK' if not notes else 'CHECK: ' + '; '.join(notes)}",
                  flush=True)
        if res["bytes"] > 1.5e6:
            print("CHECK: GLB over 1.5 MB")
            ok = False
        print("==== checks", "pass" if ok else "need attention", flush=True)
        m.preview(self.kit, step, cols)
        tiles = render_tiles(self.kit, [md.root.name for md in self.mods])
        compare_sheet(self.kit, self.ref_shop, [(md.cell, t) for md, t in zip(self.mods, tiles)])
        return res


# ---------------------------------------------------------------- renders + comparison sheet

def render_tiles(kit, root_names, dirv=VIEW, samples=24, margin=1.0, lens=50, dirs=None):
    """One square render per variant (others hidden), framed like the reference cells.
    (market_core.preview's giant floor blacks out these small renders, so it is hidden here.)"""
    s = pc.studio(samples)
    for o in s.objects:
        if o.name.startswith("preview floor"):
            o.hide_render = True
    tmp = PREV / "_tmp"
    tmp.mkdir(exist_ok=True)
    tops = [o for o in s.objects if o.parent is None and o.type == "EMPTY"]
    out = []
    for i, rn in enumerate(root_names):
        for t in tops:
            hide = t.name != rn
            for o in [t, *t.children_recursive]:
                o.hide_render = hide
        look, cam = pc.frame_root(rn, (dirs[i] if dirs and dirs[i] else dirv), lens, margin)
        p = tmp / f"{kit}_{rn.split('.')[-1]}_vs.png"
        pc.shot(p, look, cam, lens, (TILE, TILE), samples)
        out.append(p)
    for t in tops:
        for o in [t, *t.children_recursive]:
            o.hide_render = False
    return out


def _load_rgb(path):
    img = bpy.data.images.load(str(path))
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return np.flipud(a.reshape(h, w, 4))[..., :3]     # row 0 = top


def compare_sheet(kit, shop, pairs, per_row=2, gap=10):
    """pairs = [(cell_number 1..12, render_png)] → previews/<kit>__vs_ref.png ([ref | render] per pair)."""
    ref = _load_rgb(REF / shop / "prop-reference-sheet.png")
    H, W = ref.shape[:2]
    cw, ch = W / 4, H / 3
    blocks = []
    for cell, png in pairs:
        r, c = divmod(cell - 1, 4)
        crop = ref[int(round(r * ch)):int(round(r * ch)) + TILE, int(round(c * cw)):int(round(c * cw)) + TILE]
        pad = np.ones((TILE, TILE, 3), dtype=np.float32)
        pad[:crop.shape[0], :crop.shape[1]] = crop
        rend = _load_rgb(png)
        blk = np.ones((TILE, 2 * TILE + 4, 3), dtype=np.float32) * .2
        blk[:, :TILE] = pad
        blk[:, TILE + 4:] = rend[:TILE, :TILE]
        blocks.append(blk)
    rows = math.ceil(len(blocks) / per_row)
    bw, bh = 2 * TILE + 4, TILE
    out = np.ones((rows * bh + (rows + 1) * gap, per_row * bw + (per_row + 1) * gap, 3), dtype=np.float32)
    for i, b in enumerate(blocks):
        r, c = divmod(i, per_row)
        y0, x0 = gap + r * (bh + gap), gap + c * (bw + gap)
        out[y0:y0 + bh, x0:x0 + bw] = b
    oh, ow = out.shape[:2]
    rgba = np.ones((oh, ow, 4), dtype=np.float32)
    rgba[..., :3] = np.flipud(out)
    img = bpy.data.images.new(f"{kit} vs ref", ow, oh, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(PREV / f"{kit}__vs_ref.png")
    img.file_format = "PNG"
    img.save()
    print("VS_REF", img.filepath_raw, flush=True)


def props_compare(kit, shop, cells):
    """After cg.run(): cells = [(cell_number, root_name[, view_dir])]."""
    bpy.context.scene.frame_set(1)
    tiles = render_tiles(kit, [c[1] for c in cells], samples=28, dirs=[c[2] if len(c) > 2 else None for c in cells])
    compare_sheet(kit, shop, [(c[0], t) for c, t in zip(cells, tiles)])
