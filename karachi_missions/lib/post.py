"""Compositor: sky, PS2-style colour grade and upscale, game HUD (clock,
health, money, 'Begum' stars, rotating minimap), mission banners, lens
splats, flashes, slow-mo and mission-fail looks, Roman Urdu subtitles.

Original HUD design (no game's assets): drawn with Pillow at 1080x1920.
"""
import json
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageEnhance

W, H = 1080, 1920
F = '/usr/share/fonts/truetype/noto/'
FONT_BI = F + 'NotoSansDisplay-BoldItalic.ttf'
FONT_B = F + 'NotoSansDisplay-Bold.ttf'
FONT_R = F + 'NotoSans-Bold.ttf'
_fc = {}

YELLOW = (255, 214, 0)
RED = (230, 40, 40)
GREEN = (60, 220, 90)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
CYAN = (90, 220, 255)
SPEAKER_COL = {'chacha': (120, 255, 120), 'vendor': (255, 190, 90), 'conductor': (140, 190, 255), 'billi': (255, 160, 60)}


def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]


def text(d, xy, s, size, fill=WHITE, path=FONT_B, stroke=6, anchor='mm', stroke_fill=BLACK):
    d.text(xy, s, font=font(path, size), fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, anchor=anchor)


def fit_size(s, path, max_w, start):
    size = start
    while size > 20 and font(path, size).getlength(s) > max_w:
        size -= 4
    return size


def wrap(s, path, size, max_w):
    words, lines, cur = s.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if font(path, size).getlength(t) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def step_value(table, f):
    v = table[0][1]
    for i, (fr, val) in enumerate(table):
        if f >= fr:
            v = val
            # linear blend toward the next key when it is close (health drain)
            if i + 1 < len(table) and table[i + 1][0] - fr <= 10 and f < table[i + 1][0]:
                nf, nv = table[i + 1]
                v = val + (nv - val) * (f - fr) / (nf - fr)
    return v


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


# ----------------------------------------------------------------------------- background / grade
def sky(size):
    w, h = size
    top, mid, low = (110, 160, 205), (190, 205, 210), (238, 214, 170)
    img = Image.new('RGB', (1, h))
    px = img.load()
    for y in range(h):
        t = y / h
        if t < 0.5:
            c = [int(top[i] + (mid[i] - top[i]) * t / 0.5) for i in range(3)]
        else:
            c = [int(mid[i] + (low[i] - mid[i]) * (t - 0.5) / 0.5) for i in range(3)]
        px[0, y] = tuple(c)
    img = img.resize((w, h))
    d = ImageDraw.Draw(img, 'RGBA')
    sx, sy, r = int(w * 0.78), int(h * 0.16), int(w * 0.09)
    for k in range(10, 0, -1):  # hazy sun
        d.ellipse((sx - r * k / 3, sy - r * k / 3, sx + r * k / 3, sy + r * k / 3), fill=(255, 240, 200, 12))
    d.ellipse((sx - r / 2, sy - r / 2, sx + r / 2, sy + r / 2), fill=(255, 250, 225, 255))
    return img


def birds(d, f, scale):
    """A few crows / cheel circling - Karachi sky staple."""
    for i in range(4):
        a = f * 0.02 + i * 1.7
        x = (200 + i * 230 + 120 * math.cos(a)) * scale
        y = (260 + 60 * i + 50 * math.sin(a * 1.3)) * scale
        flap = 8 * scale * math.sin(f * 0.5 + i)
        s = 14 * scale
        d.line((x - s, y - flap, x, y, x + s, y - flap), fill=(30, 30, 30), width=max(1, int(3 * scale)))


def grade(img, desat=0.0, slowmo=False):
    img = ImageEnhance.Contrast(img).enhance(1.08)
    img = ImageEnhance.Color(img).enhance(1.12 * (1 - desat))
    warm = Image.new('RGB', img.size, (255, 236, 200))
    img = Image.blend(img, Image.composite(img, warm, Image.new('L', img.size, 210)), 0.5)
    if slowmo:
        cool = Image.new('RGB', img.size, (140, 190, 255))
        img = Image.blend(img, cool, 0.12)
    if desat > 0:
        g = ImageOps.grayscale(img).convert('RGB')
        img = Image.blend(img, g, desat)
        red = Image.new('RGB', img.size, (150, 20, 20))
        img = Image.blend(img, red, 0.12 * desat)
    return img


def vignette(size, strength=150):
    w, h = size
    m = Image.new('L', (w // 8, h // 8), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((-w // 40, -h // 60, w // 8 + w // 40, h // 8 + h // 60), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(w // 50)).resize((w, h))
    return Image.eval(m, lambda v: 255 - int((255 - v) * strength / 255))


# ----------------------------------------------------------------------------- HUD widgets
def draw_clock(d, f, S):
    left = S.TIMER_SECONDS if f < S.TIMER_START else max(0.0, S.TIMER_SECONDS - (f - S.TIMER_START) / S.FPS)
    m, s = divmod(int(math.ceil(left)), 60)
    col = RED if left < 10 and (f // 8) % 2 == 0 else WHITE
    text(d, (1030, 112), f'{m}:{s:02d}', 74, col, FONT_B, 7, 'rm')


def draw_health(d, f, S, shake=0):
    hp = step_value(S.HEALTH, f)
    x0, y0, w, h = 640, 160, 390, 34
    d.rectangle((x0 - 4 + shake, y0 - 4, x0 + w + 4 + shake, y0 + h + 4), fill=BLACK)
    d.rectangle((x0 + shake, y0, x0 + w + shake, y0 + h), fill=(90, 14, 14))
    d.rectangle((x0 + shake, y0, x0 + int(w * hp / 100) + shake, y0 + h), fill=(225, 35, 35))
    d.rectangle((x0 + shake, y0, x0 + int(w * hp / 100) + shake, y0 + 8), fill=(255, 120, 120))
    text(d, (x0 - 14, y0 + h / 2), 'SEHAT', 30, WHITE, FONT_B, 4, 'rm')


def draw_money(d, f, S):
    v = int(step_value(S.MONEY, f))
    text(d, (1030, 240), f'Rs {v:03d}', 62, GREEN if v > 0 else RED, FONT_B, 6, 'rm')


def star(d, cx, cy, r, fill):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill, outline=BLACK, width=4)


def draw_stars(d, f, S):
    n = step_value(S.BEGUM_STARS, f)
    blink = f >= S.BEGUM_STARS[-1][0] and (f // 6) % 2
    text(d, (1030, 300), 'BEGUM KA GUSSA', 26, WHITE, FONT_B, 4, 'rm')
    for i in range(5):
        cx = 1005 - i * 52
        on = i < n
        star(d, cx, 350, 22, (255, 205, 0) if on and not blink else (60, 60, 60) if not on else (255, 255, 255))


def draw_item(d):
    """Equipped 'weapon' slot: a chai cup icon (original)."""
    x0, y0 = 40, 70
    d.rounded_rectangle((x0, y0, x0 + 150, y0 + 150), 18, fill=(20, 20, 20, 170), outline=WHITE, width=4)
    d.polygon([(x0 + 45, y0 + 50), (x0 + 105, y0 + 50), (x0 + 96, y0 + 122), (x0 + 54, y0 + 122)], fill=(245, 240, 230), outline=BLACK)
    d.rectangle((x0 + 48, y0 + 58, x0 + 102, y0 + 72), fill=(170, 100, 50))
    for k in range(3):
        d.arc((x0 + 52 + k * 16, y0 + 18, x0 + 66 + k * 16, y0 + 48), 200, 340, fill=WHITE, width=3)
    text(d, (x0 + 75, y0 + 172), 'CHAI x1', 26, WHITE, FONT_B, 4)


def draw_minimap(base, f, ev, S, cx=175, cy=1515, R_=130):
    tr = ev['track']
    key = str(f) if str(f) in tr else min(tr, key=lambda k: abs(int(k) - f))
    t = tr[key]
    px, py, h = t['p']
    ph = math.radians(h)
    fwd = (math.sin(ph), -math.cos(ph))
    right = (-math.cos(ph), -math.sin(ph))
    sc = 5.0
    lay = Image.new('RGBA', (2 * R_, 2 * R_), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)

    def m(x, y):
        dx, dy = x - px, y - py
        return (R_ + (dx * right[0] + dy * right[1]) * sc, R_ - (dx * fwd[0] + dy * fwd[1]) * sc)

    d.rectangle((0, 0, 2 * R_, 2 * R_), fill=(70, 98, 70, 235))
    for y0, y1, side in ev['lots']:
        x_in, x_out = side * 6.5, side * 14.5
        d.polygon([m(x_in, y0), m(x_out, y0), m(x_out, y1), m(x_in, y1)], fill=(150, 140, 125, 255))
    d.polygon([m(-4, 60), m(4, 60), m(4, -100), m(-4, -100)], fill=(40, 40, 44, 255))
    d.polygon([m(-6.5, 60), m(-4, 60), m(-4, -100), m(-6.5, -100)], fill=(120, 120, 120, 255))
    d.polygon([m(4, 60), m(6.5, 60), m(6.5, -100), m(4, -100)], fill=(120, 120, 120, 255))
    bx, by = m(*t['bus'])
    d.rectangle((bx - 6, by - 14, bx + 6, by + 14), fill=(250, 250, 250, 255))
    if f > 470:
        cxm, cym = m(*t['cat'])
        d.ellipse((cxm - 8, cym - 8, cxm + 8, cym + 8), fill=(255, 140, 30, 255), outline=(0, 0, 0, 255))
    tx, ty = m(*ev['target'])
    tx, ty = max(18, min(2 * R_ - 18, tx)), max(18, min(2 * R_ - 18, ty))
    d.ellipse((tx - 16, ty - 16, tx + 16, ty + 16), fill=(255, 210, 0, 255), outline=(0, 0, 0, 255), width=3)
    d.text((tx, ty), 'B', font=font(FONT_B, 22), fill=BLACK, anchor='mm')
    d.polygon([(R_, R_ - 16), (R_ - 11, R_ + 11), (R_, R_ + 5), (R_ + 11, R_ + 11)], fill=WHITE, outline=BLACK)
    mask = Image.new('L', lay.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 2 * R_, 2 * R_), fill=255)
    base.paste(lay, (cx - R_, cy - R_), Image.composite(lay.split()[3], mask, mask).point(lambda v: v))
    od = ImageDraw.Draw(base)
    od.ellipse((cx - R_ - 5, cy - R_ - 5, cx + R_ + 5, cy + R_ + 5), outline=BLACK, width=10)
    od.ellipse((cx - R_ - 2, cy - R_ - 2, cx + R_ + 2, cy + R_ + 2), outline=WHITE, width=4)
    # north tick (world -Y is "Burns Road" direction)
    text(od, (cx, cy - R_ - 2), 'N', 26, WHITE, FONT_B, 4)


# ----------------------------------------------------------------------------- banners & subtitles
def draw_banner(base, d, f, b, S):
    start, end, kind, l1, l2 = b
    t = (f - start) / 8
    pop = ease_out(t)
    out = max(0.0, min(1.0, (end - f) / 6))
    if kind == 'mission':
        d.rectangle((0, 560, W, 860), fill=(0, 0, 0, int(150 * out)))
        sz = int(118 * (0.6 + 0.4 * pop))
        text(d, (W / 2, 650), l1, sz, YELLOW, FONT_BI, 9)
        for i, line in enumerate(wrap(l2, FONT_B, 54, 960)):
            text(d, (W / 2, 760 + i * 64), line, 54, WHITE, FONT_B, 6)
    elif kind == 'objective':
        if (f - start) < 60 or (f // 15) % 2 == 0:
            text(d, (W / 2, 470), l2, 44, WHITE, FONT_B, 5)
    elif kind == 'slowmo':
        text(d, (W / 2, 460), l1, int(70 + 6 * math.sin(f * 0.3)), CYAN, FONT_BI, 7)
    elif kind == 'bonus':
        sz = int(96 * (0.5 + 0.5 * pop))
        text(d, (W / 2, 760), l1, sz, YELLOW, FONT_BI, 9)
        text(d, (W / 2, 850), l2, 50, WHITE, FONT_B, 6)
    elif kind == 'oops':
        jitter = 6 * math.sin(f * 2.1)
        text(d, (W / 2 + jitter, 650), l1, int(130 * (0.5 + 0.5 * pop)), RED, FONT_BI, 10)
        text(d, (W / 2, 760), l2, 50, WHITE, FONT_B, 6)
    elif kind == 'location':
        x = W - 60 - (1 - pop) * 400
        text(d, (x, 1010), l1, 92, (255, 235, 160), FONT_BI, 8, 'rm')
        text(d, (x, 1095), l2, 46, WHITE, FONT_BI, 6, 'rm')
    elif kind == 'alert':
        col = RED if (f // 5) % 2 == 0 else YELLOW
        size = fit_size(l1, FONT_BI, 1000, 84)
        text(d, (W / 2, 520), l1, int(size * (0.6 + 0.4 * pop)), col, FONT_BI, 8)
    elif kind == 'fail':
        a = int(170 * min(1, (f - start) / 10))
        d.rectangle((0, 400, W, 710), fill=(0, 0, 0, a))
        sz = int(150 * (1.6 - 0.6 * pop))
        text(d, (W / 2, 510), l1, sz, RED, FONT_BI, 10)
        text(d, (W / 2, 640), l2, 58, WHITE, FONT_B, 6)


def draw_endcard(base, f, start, S):
    t = ease_out((f - start) / 10)
    d = ImageDraw.Draw(base, 'RGBA')
    d.rectangle((0, 0, W, H), fill=(0, 0, 0, int(170 * t)))
    text(d, (W / 2, 700), S.SERIES, int(100 * (0.7 + 0.3 * t)), YELLOW, FONT_BI, 9)
    text(d, (W / 2, 800), S.TAGLINE, 64, WHITE, FONT_BI, 6)
    text(d, (W / 2, 1000), 'Episode 2 jald aa raha hai...', 56, (120, 255, 120), FONT_B, 6)
    text(d, (W / 2, 1090), 'Follow karo, jani!', 50, WHITE, FONT_B, 6)


def draw_subtitle(d, s, speaker, S):
    name = S.SPEAKER_NAMES.get(speaker, speaker)
    col = SPEAKER_COL.get(speaker, WHITE)
    size = 54
    lines = wrap(s, FONT_B, size, 960)
    y = 1330 - (len(lines) - 1) * 34
    text(d, (W / 2, y - 62), name.upper(), 34, col, FONT_B, 5)
    for i, line in enumerate(lines):
        text(d, (W / 2, y + i * 68), line, size, WHITE, FONT_B, 7)


def lens_splat(d, f, f0, f1):
    import random
    rnd = random.Random(5)
    fade = max(0.0, 1 - (f - f0) / (f1 - f0))
    for i in range(16):
        x, y, r = rnd.randrange(80, 1000), rnd.randrange(500, 1500), rnd.randrange(30, 90)
        if f - f0 < i // 2:
            continue
        a = int(200 * fade)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 85, 35, a))
        d.ellipse((x - r * 0.4, y - r * 0.6, x - r * 0.1, y - r * 0.3), fill=(230, 190, 150, int(a * 0.8)))
        drip = (f - f0) * 6
        d.rectangle((x - r * 0.2, y, x + r * 0.2, y + r + drip), fill=(150, 85, 35, a))


# ----------------------------------------------------------------------------- main
FLAT_MIX = 0.65   # share of the flat-lit (photo-true) face over the shaded one, as in the face test


def flat_face(bg, path):
    """Blend the flat-lit photo face pass over the frame. Everything that is not the face was rendered
    in pure magenta (so it still hides the face); key it out."""
    if not os.path.exists(path):
        return
    import numpy as np
    fl = Image.open(path).convert('RGBA')
    if fl.size != bg.size:
        fl = fl.resize(bg.size, Image.LANCZOS)
    a = np.asarray(fl).astype(np.float32)
    key = np.clip((np.minimum(a[..., 0], a[..., 2]) - a[..., 1] - 50) / 60.0, 0, 1)   # only real magenta, not pinkish-white beard
    m = a[..., 3] / 255.0 * (1 - key)
    m = (m > 0.98).astype(np.float32)               # only clean face pixels...
    mi = Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    mi = mi.point(lambda v: int(v * FLAT_MIX))        # ...with a soft, slightly shrunk edge
    bg.paste(fl.convert('RGB'), (0, 0), mi)


def composite(S, build, preview=False):
    ev = json.load(open(os.path.join(build, 'events.json')))
    timing = json.load(open(os.path.join(build, 'timing.json')))
    subs = [(t['start'], t['end'] + 12, t['speaker'], t['roman']) for t in timing.values()]
    subs += [(a, b, spk, s) for a, b, spk, s in S.CAPTIONS]
    frames_dir = os.path.join(build, 'frames')
    out_dir = os.path.join(build, 'final')
    for fn in os.listdir(out_dir):
        os.remove(os.path.join(out_dir, fn))
    frames = list(range(1, S.FRAMES + 1, 3 if preview else 1))
    sky_img = None
    vig = vignette((W, H), 120)
    black = Image.new('RGB', (W, H), BLACK)
    endcard = next((b for b in S.BANNERS if b[2] == 'endcard'), None)
    for idx, f in enumerate(frames):
        rpath = os.path.join(frames_dir, f'{f:04d}.png')
        render = Image.open(rpath).convert('RGBA')
        if sky_img is None:
            sky_img = sky(render.size).convert('RGBA')
        bg = sky_img.copy()
        bd = ImageDraw.Draw(bg)
        birds(bd, f, render.size[0] / W)
        bg.alpha_composite(render)
        flat_face(bg, os.path.join(build, 'flat', f'{f:04d}.png'))
        desat = 0.0
        if S.FREEZE_DESAT[0] <= f:
            desat = min(0.85, (f - S.FREEZE_DESAT[0]) / 8 * 0.85)
        slow = S.SLOWMO[0] <= f < S.SLOWMO[1]
        img = grade(bg.convert('RGB'), desat, slow)
        img = img.resize((W, H), Image.NEAREST)
        # mission-fail slow zoom and generic camera punch on flashes
        img = Image.composite(img, black, vig)
        base = img.convert('RGBA')
        over = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(over)
        lens_f0 = 16
        if lens_f0 <= f < lens_f0 + 36:
            lens_splat(d, f, lens_f0, lens_f0 + 36)
        if slow:
            for k in range(0, H, 6):  # PS2 interlace-ish lines during slow-mo
                d.line((0, k, W, k), fill=(0, 0, 0, 40))
        in_end = endcard and f >= endcard[0]
        if not in_end:
            shake = int(8 * math.sin(f * 3)) if any(fr <= f < fr + 12 for fr, _ in S.FLASH) else 0
            draw_item(d)
            draw_clock(d, f, S)
            draw_health(d, f, S, shake)
            draw_money(d, f, S)
            draw_stars(d, f, S)
        base.alpha_composite(over)
        if not in_end:
            draw_minimap(base, f, ev, S)
        over2 = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d2 = ImageDraw.Draw(over2)
        for b in S.BANNERS:
            if b[0] <= f < b[1] and b[2] != 'endcard':
                draw_banner(base, d2, f, b, S)
        if f < 60:
            text(d2, (W / 2, 40), f'{S.SERIES}  |  EP {S.EPISODE}: {S.TITLE.upper()}', 30, WHITE, FONT_B, 4)
        if not in_end:
            for a, b, spk, s in subs:
                if a <= f < b:
                    draw_subtitle(d2, s, spk, S)
                    break
        for fr, ln in S.FLASH:
            if fr <= f < fr + ln:
                d2.rectangle((0, 0, W, H), fill=(255, 255, 255, int(230 * (1 - (f - fr) / ln))))
        base.alpha_composite(over2)
        if in_end:
            draw_endcard(base, f, endcard[0], S)
        base.convert('RGB').save(os.path.join(out_dir, f'{idx + 1:04d}.png'), compress_level=1)
        if idx % 60 == 0:
            print(f'  post frame {f}', flush=True)
