"""Side-by-side comparison sheets for the COLOR / ICON image-reference kits (plain Python + Pillow).

    python assets-src/market/vs_ref_ci.py [kit ...] [--suffix _ref]

For each kit: every module render (previews/<kit>__<short><suffix>.png) next to its cropped reference cell
(design/asset-refs/<shop>/prop-reference-sheet.png, 4x3 grid, cells counted left->right, top->bottom).
Writes previews/<kit>__vs_ref.png (or <kit>__vs_ref<suffix>.png for dev renders).
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PREV = ROOT / "previews"
REFS = Path("C:/Users/user/Desktop/AIA/ref_prototype/design/asset-refs")

KITS = {
    "props_color_c": ("color", [(1, "bench_scale"), (2, "brush_roll"), (3, "roller_tray"), (4, "mortar_pestle")]),
    "stock_color_b": ("color", [(5, "spray_can_row"), (6, "roller_cover_bundle"), (7, "pigment_sacks"),
                                (8, "stir_stick_bundles"), (9, "tube_box_open"), (10, "empty_jars"),
                                (11, "brush_cup"), (12, "tester_pot_row")]),
    "props_icon_c": ("icon", [(1, "neon_arrow"), (2, "pictogram_lightbox"), (3, "sign_bracket"), (4, "door_number_set")]),
    "stock_icon_b": ("icon", [(5, "acrylic_sheets"), (6, "reflective_rolls"), (7, "rivet_boxes"),
                              (8, "bracket_bundle"), (9, "chain_coil"), (10, "enamel_plate_stack"),
                              (11, "lettering_brush_jar"), (12, "s_hook_rail")]),
}
CELL = 362


def ref_cell(shop, idx):
    im = Image.open(REFS / shop / "prop-reference-sheet.png").convert("RGB")
    cols, rows = 4, 3
    w, h = im.size[0] / cols, im.size[1] / rows
    i = idx - 1
    x, y = (i % cols) * w, (i // cols) * h
    return im.crop((int(x), int(y), int(x + w), int(y + h))).resize((CELL, CELL))


def sheet(kit, suffix="_ref"):
    shop, cells = KITS[kit]
    pairs = 2 if len(cells) > 4 else 2
    rows = (len(cells) + pairs - 1) // pairs
    pad, lab = 10, 22
    W = pairs * (2 * CELL + 3 * pad) + pad
    H = rows * (CELL + lab + pad) + pad
    out = Image.new("RGB", (W, H), (245, 243, 238))
    d = ImageDraw.Draw(out)
    for k, (idx, short) in enumerate(cells):
        r, cc = divmod(k, pairs)
        x0 = pad + cc * (2 * CELL + 3 * pad)
        y0 = pad + r * (CELL + lab + pad)
        out.paste(ref_cell(shop, idx), (x0, y0 + lab))
        p = PREV / f"{kit}__{short}{suffix}.png"
        if p.exists():
            im = Image.open(p).convert("RGB")
            s = min(im.size)
            im = im.crop(((im.size[0] - s) // 2, (im.size[1] - s) // 2, (im.size[0] + s) // 2, (im.size[1] + s) // 2))
            out.paste(im.resize((CELL, CELL)), (x0 + CELL + pad, y0 + lab))
        else:
            d.rectangle((x0 + CELL + pad, y0 + lab, x0 + 2 * CELL + pad, y0 + lab + CELL), outline=(200, 0, 0))
        d.text((x0, y0 + 4), f"cell {idx}  reference", fill=(60, 60, 60))
        d.text((x0 + CELL + pad, y0 + 4), f"{kit}  {short}", fill=(60, 60, 60))
    dst = PREV / (f"{kit}__vs_ref.png" if suffix == "_ref" else f"{kit}__vs_ref{suffix}.png")
    out.save(dst)
    print("SHEET", dst)


if __name__ == "__main__":
    a = sys.argv[1:]
    suffix = "_ref"
    if "--suffix" in a:
        i = a.index("--suffix"); suffix = a[i + 1]; a = a[:i] + a[i + 2:]
    for k in (a or list(KITS)):
        sheet(k, suffix)
