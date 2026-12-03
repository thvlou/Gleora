# 0단계 선명도 before/after 비교 이미지: 전체 나란히(50%) + 확대 크롭(최근접 확대로 픽셀이 그대로 보이게)
import sys, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
src = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 22)
small = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 18)
BG, INK, RED = (236, 229, 215), (40, 34, 28), (240, 24, 28)

def pair(a, b, title, name, gap=16):
    w, h = a.size
    head = 44
    im = Image.new('RGB', (w * 2 + gap, h + head), BG)
    d = ImageDraw.Draw(im)
    for i, (img, lab) in enumerate([(a, '기존'), (b, '작업 후')]):
        x = i * (w + gap)
        im.paste(img, (x, head))
        d.text((x + 4, 10), lab, font=font, fill=RED if i else INK)
    d.text((w * 2 + gap - d.textlength(title, font=small) - 4, 14), title, font=small, fill=INK)
    im.save(out / name, optimize=True)

views = ['01-cover', '02-alley', '03-stall', '04-shop', '05-shelf', '06-inspect']
for v in views:
    a = Image.open(src / f'before-{v}.png').convert('RGB'); b = Image.open(src / f'after-{v}.png').convert('RGB')
    shutil.copy(src / f'before-{v}.png', out / f'before-{v}.png'); shutil.copy(src / f'after-{v}.png', out / f'after-{v}.png')
    pair(a.resize((720, 450), Image.LANCZOS), b.resize((720, 450), Image.LANCZOS), f'{v} · 1440×900 화면을 절반으로 줄임', f'compare-{v}.png')

crops = [
    ('05-shelf', (440, 460, 640, 630), 3, '삼각대 다리·선반 가장자리 (3배 확대)'),
    ('03-stall', (1060, 600, 1440, 900), 2, '비스듬히 보이는 바닥 (2배 확대)'),
    ('02-alley', (470, 0, 720, 200), 3, '전선·전구 (3배 확대)'),
    ('02-alley', (930, 150, 1230, 360), 2, 'CODE 간판·배관 가장자리 (2배 확대)'),
]
for i, (v, box, s, title) in enumerate(crops, 1):
    a = Image.open(src / f'before-{v}.png').convert('RGB').crop(box); b = Image.open(src / f'after-{v}.png').convert('RGB').crop(box)
    size = (a.width * s, a.height * s)
    pair(a.resize(size, Image.NEAREST), b.resize(size, Image.NEAREST), title, f'zoom-{i}-{v}.png')
print(sorted(p.name for p in out.iterdir()))
