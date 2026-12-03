# 가게 9곳 before/after 비교 이미지 (shops.cjs 결과로)
#   python -I tools/capture/compare_shops.py <srcDir> <outDir> [before] [after]
# - grid-<tag>-<cut>.png : 9곳을 3×3 으로 (한눈에 같은 분위기인지 다른지)
# - compare-<shop>-<cut>.jpg (분위기 비교라 JPEG 90 으로 충분하다. 픽셀 단위 비교는 compare.py 의 PNG) : 가게 하나의 기존 | 작업 후
import sys, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

src = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
B = sys.argv[3] if len(sys.argv) > 3 else 'before'
A = sys.argv[4] if len(sys.argv) > 4 else 'after'
SHOPS = 'photo,code,web,ui,graphic,type,motion,color,icon'.split(',')
font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 22)
small = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 18)
BG, INK, RED = (236, 229, 215), (40, 34, 28), (240, 24, 28)


def grid(tag, cut):
    W, Hh = 480, 300
    im = Image.new('RGB', (W * 3, Hh * 3), BG)
    for i, s in enumerate(SHOPS):
        f = src / f'{tag}-{s}-{cut}.png'
        if f.exists():
            im.paste(Image.open(f).convert('RGB').resize((W, Hh), Image.LANCZOS), ((i % 3) * W, (i // 3) * Hh))
    return im


def pair(a, b, title, name, gap=16, labels=('기존', '작업 후')):
    w, h = a.size
    head = 44
    im = Image.new('RGB', (w * 2 + gap, h + head), BG)
    d = ImageDraw.Draw(im)
    for i, (img, lab) in enumerate([(a, labels[0]), (b, labels[1])]):
        x = i * (w + gap)
        im.paste(img, (x, head))
        d.text((x + 4, 10), lab, font=font, fill=RED if i else INK)
    d.text((w * 2 + gap - d.textlength(title, font=small) - 4, 14), title, font=small, fill=INK)
    im.save(out / name.replace('.png', '.jpg'), quality=90, optimize=True)


CUTS = (('a', '입구에서 안쪽'), ('b', '가운데에서 왼쪽 진열대'), ('c', '입구 옆 왼쪽 선반 가까이'))
for cut, what in CUTS:
    if not any((src / f'{B}-{s}-{cut}.png').exists() for s in SHOPS):
        continue
    gb, ga = grid(B, cut), grid(A, cut)
    gb.save(out / f'grid-{B}-{cut}.jpg', quality=90, optimize=True)
    ga.save(out / f'grid-{A}-{cut}.jpg', quality=90, optimize=True)
    pair(gb.resize((960, 600), Image.LANCZOS), ga.resize((960, 600), Image.LANCZOS), f'{what} (왼쪽 위부터 PHOTO CODE WEB / UI GRAPHIC TYPE / MOTION COLOR ICON)', f'compare-grid-{cut}.png')
    for s in SHOPS:
        fb, fa = src / f'{B}-{s}-{cut}.png', src / f'{A}-{s}-{cut}.png'
        if not (fb.exists() and fa.exists()):
            continue
        for f in (fb, fa):
            Image.open(f).convert('RGB').save(out / f.with_suffix('.jpg').name, quality=90, optimize=True)
        pair(Image.open(fb).convert('RGB').resize((720, 450), Image.LANCZOS), Image.open(fa).convert('RGB').resize((720, 450), Image.LANCZOS), f'{s.upper()} · {what}', f'compare-{s}-{cut}.png')
print(sorted(p.name for p in out.iterdir()))
