"""Procedural textures made with Pillow: Urdu shop signs, truck art,
shutters with wall chalking. Everything is original and generated."""
import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONTS = '/usr/share/fonts/truetype/noto/'
URDU = FONTS + 'NotoNastaliqUrdu-Bold.ttf'
LATIN = FONTS + 'NotoSansDisplay-Bold.ttf'
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'generated')


def _font(path, size):
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)


def _fit(draw, text, path, max_w, max_h, start, **kw):
    size = start
    while size > 10:
        f = _font(path, size)
        b = draw.textbbox((0, 0), text, font=f, **kw)
        if b[2] - b[0] <= max_w and b[3] - b[1] <= max_h:
            return f, b
        size -= 2
    return _font(path, 10), draw.textbbox((0, 0), text, font=_font(path, 10), **kw)


def _center(draw, text, path, box, color, start=90, stroke=0, stroke_fill=None, rtl=False):
    x0, y0, x1, y1 = box
    kw = {'direction': 'rtl', 'language': 'ur'} if rtl else {}
    f, b = _fit(draw, text, path, x1 - x0, y1 - y0, start, **kw)
    w, h = b[2] - b[0], b[3] - b[1]
    draw.text((x0 + (x1 - x0 - w) / 2 - b[0], y0 + (y1 - y0 - h) / 2 - b[1]), text, font=f, fill=color,
              stroke_width=stroke, stroke_fill=stroke_fill, **kw)


def _grime(img, amount=0.25, seed=0):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img, 'RGBA')
    w, h = img.size
    for _ in range(int(40 * amount * 4)):
        x, y = rnd.randrange(w), rnd.randrange(h)
        r = rnd.randrange(4, 30)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(40, 30, 20, rnd.randrange(10, 40)))
    for _ in range(int(10 * amount * 4)):  # rain streaks
        x = rnd.randrange(w)
        d.line((x, 0, x + rnd.randrange(-6, 6), rnd.randrange(h // 3, h)), fill=(30, 25, 20, 30), width=rnd.randrange(2, 6))
    return img


def sign(name, urdu, english, bg, fg='#ffffff', accent='#ffd400', w=512, h=160, seed=0):
    path = os.path.join(OUT, f'sign_{name}.png')
    img = Image.new('RGB', (w, h), bg)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w - 1, h - 1), outline=accent, width=8)
    _center(d, urdu, URDU, (20, 4, w - 20, int(h * 0.66)), fg, start=110, rtl=True,
            stroke=3, stroke_fill='#000000')
    _center(d, english, LATIN, (30, int(h * 0.66), w - 30, h - 10), accent, start=40)
    _grime(img, 0.05, seed)
    img.save(path)
    return path


def truck_art(name='truck_art', w=512, h=256, seed=3):
    """Original panel inspired by Pakistani truck-art: bands, chevrons, flowers."""
    rnd = random.Random(seed)
    img = Image.new('RGB', (w, h), '#ffffff')
    d = ImageDraw.Draw(img)
    cols = ['#e6194b', '#ffe119', '#3cb44b', '#4363d8', '#f58231', '#911eb4', '#46f0f0', '#f032e6', '#ffffff']
    y = 0
    while y < h:
        bh = rnd.choice([12, 18, 26, 40])
        c = rnd.choice(cols)
        d.rectangle((0, y, w, y + bh), fill=c)
        kind = rnd.random()
        if kind < 0.35:  # chevrons
            c2 = rnd.choice(cols)
            for x in range(0, w, bh):
                d.polygon([(x, y + bh), (x + bh / 2, y), (x + bh, y + bh)], fill=c2)
        elif kind < 0.6:  # dots / mirrors
            c2 = rnd.choice(cols)
            for x in range(bh // 2, w, bh + 4):
                d.ellipse((x - bh / 3, y + bh / 6, x + bh / 3, y + bh * 5 / 6), fill=c2, outline='#000000')
        y += bh
    # flowers
    for _ in range(14):
        cx, cy, r = rnd.randrange(w), rnd.randrange(h), rnd.randrange(12, 26)
        pc = rnd.choice(cols)
        for k in range(6):
            import math
            a = k * math.pi / 3
            px, py = cx + math.cos(a) * r * 0.7, cy + math.sin(a) * r * 0.7
            d.ellipse((px - r / 2, py - r / 2, px + r / 2, py + r / 2), fill=pc, outline='#000000')
        d.ellipse((cx - r / 3, cy - r / 3, cx + r / 3, cy + r / 3), fill='#ffe119', outline='#000000')
    path = os.path.join(OUT, f'{name}.png')
    img.save(path)
    return path


def bus_side(route='W-11', seed=5):
    """Minibus side panel: truck art + route number + Urdu destinations."""
    base = Image.open(truck_art('bus_art', 1024, 320, seed))
    d = ImageDraw.Draw(base)
    d.rectangle((300, 110, 724, 210), fill='#ffffff', outline='#000000', width=6)
    _center(d, 'صدر  ٹاور  کیماڑی', URDU, (310, 110, 714, 210), '#c00000', start=80, rtl=True)
    d.rectangle((40, 100, 240, 220), fill='#000000')
    _center(d, route, LATIN, (45, 105, 235, 215), '#ffe119', start=90)
    path = os.path.join(OUT, 'bus_side.png')
    base.save(path)
    return path


def shutter(name, chalk, color='#8d8f91', seed=0, w=256, h=256):
    img = Image.new('RGB', (w, h), color)
    d = ImageDraw.Draw(img)
    for y in range(0, h, 10):
        d.line((0, y, w, y), fill='#6c6e70', width=3)
        d.line((0, y + 4, w, y + 4), fill='#a7a9ab', width=1)
    if chalk:
        _center(d, chalk, URDU, (10, 60, w - 10, 190), '#1a3fbf', start=70, rtl=True)
    _grime(img, 0.4, seed)
    path = os.path.join(OUT, f'shutter_{name}.png')
    img.save(path)
    return path


def street_sign(name, english, urdu):
    w, h = 512, 192
    img = Image.new('RGB', (w, h), '#0d6b2f')
    d = ImageDraw.Draw(img)
    d.rectangle((6, 6, w - 7, h - 7), outline='#ffffff', width=6)
    _center(d, english, LATIN, (20, 14, w - 20, 100), '#ffffff', start=80)
    _center(d, urdu, URDU, (20, 96, w - 20, h - 12), '#ffffff', start=80, rtl=True)
    path = os.path.join(OUT, f'street_{name}.png')
    img.save(path)
    return path


def danger_board():
    w, h = 256, 256
    img = Image.new('RGB', (w, h), '#ffd400')
    d = ImageDraw.Draw(img)
    d.rectangle((4, 4, w - 5, h - 5), outline='#d00000', width=10)
    _center(d, 'خطرہ', URDU, (20, 10, w - 20, 120), '#d00000', start=110, rtl=True)
    _center(d, '11000 VOLT', LATIN, (20, 130, w - 20, 200), '#000000', start=50)
    path = os.path.join(OUT, 'danger.png')
    img.save(path)
    return path


def poster(name, urdu, english, bg, seed=0):
    w, h = 256, 320
    img = Image.new('RGB', (w, h), bg)
    d = ImageDraw.Draw(img)
    _center(d, urdu, URDU, (10, 20, w - 10, 190), '#ffffff', start=90, rtl=True, stroke=3, stroke_fill='#000')
    _center(d, english, LATIN, (10, 200, w - 10, 300), '#ffff00', start=44)
    _grime(img, 0.6, seed)
    img = img.rotate(random.Random(seed).uniform(-3, 3), fillcolor=bg)
    path = os.path.join(OUT, f'poster_{name}.png')
    img.save(path)
    return path


def ensure_dir():
    os.makedirs(OUT, exist_ok=True)
