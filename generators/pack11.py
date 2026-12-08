"""Batch 11: Advent and New Year motion backgrounds.
Advent calendar (24 doors opening in turn), star of Bethlehem, Santa's sleigh across the moon (loops, 8 s);
clock striking midnight (12 s) and calendar flip from Dec 31 2026 to Jan 1 2027 (8 s), which play once;
"Goodbye 2026, Hello 2027" in gold, and gold and silver streamers falling (plus a green-screen version) (loops, 8 s).
Usage: [CLIP_VERT=1] python3 pack11.py <name>[-9x16] ...   (run from an empty output folder)
       [CLIP_VERT=1] python3 pack11.py --still <name> <frame>"""
import numpy as np, math, sys, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter
from pack import W, H, N, FPS, TAU, gradient, blob, tone, encode
from pack2 import encode_raw, GREEN
from pack3 import bokeh_bg
from xmas import splat, glowify

VERT = H > W
R = min(W, H) / 1080                       # size unit: 1.0 at 1080 px on the short side
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
GF = '/usr/share/fonts/truetype/google-fonts/'
POPB, POPM = GF + 'Poppins-Bold.ttf', GF + 'Poppins-Medium.ttf'
LORA_I = GF + 'Lora-Italic-Variable.ttf'
GOLD = np.array([1.0, .78, .34], np.float32)
u8 = lambda a: (np.clip(a, 0, 1) * 255).astype(np.uint8)
smooth = lambda x: (lambda c: c * c * (3 - 2 * c))(min(max(x, 0.0), 1.0))

def font(p, s, wt=None):
    f = ImageFont.truetype(p, int(s))
    if wt: f.set_variation_by_axes([wt])
    return f

def text_mask(lines):
    """lines: (text, font, x, y) in pixels -> float mask H x W"""
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for s, f, x, y in lines: d.text((x, y), s, font=f, anchor='mm', fill=255)
    return np.asarray(m, np.float32) / 255

def gold_fill(y0, y1):
    """vertical gold gradient, bright at the top of the letters"""
    g = np.clip((yy - y0) / max(y1 - y0, 1), 0, 1)
    return np.stack([np.ones_like(g), .92 - .30 * g, .62 - .42 * g], -1)

def shine_at(t, width=.05):
    return np.exp(-(((xx - yy * .5) / W - (t % 1) * 1.8 + .4) / width) ** 2)

def twinkles(rng, n, box=(0, 1, 0, 1)):
    return [(rng.uniform(box[0], box[1]) * W, rng.uniform(box[2], box[3]) * H, rng.uniform(1.5, 4.5) * R,
             int(rng.integers(1, 4)), rng.uniform(0, TAU)) for _ in range(n)]

def draw_twinkles(img, pts, t, col=(1, .9, .6), k=1.4):
    for x, y, r, kk, ph in pts:
        s = max(0., math.sin(TAU * kk * t + ph)) ** 3
        if s > .03: blob(img, x, y, r, np.array(col), s * k, edge=.6, glow=1.2, rim=0)

# ---------------------------------------------------------------- 1. Advent calendar
def advent():
    """24 doors in a grid; each opens in turn (1 to 24) and closes again later, so the loop has no end"""
    rng = np.random.default_rng(1101)
    base = bokeh_bg([.03, .07, .05], [.10, .03, .04], [[1, .8, .35], [1, .3, .25], [.3, .8, .4]], 1102, 45, .10)
    cols_, rows_ = (4, 6) if VERT else (6, 4)
    mx, my = (W * .07, H * .13) if VERT else (W * .14, H * .12)
    gap = 18 * R
    cw = (W - 2 * mx - (cols_ - 1) * gap) / cols_; ch = (H - 2 * my - (rows_ - 1) * gap) / rows_
    order = list(range(24)); rng.shuffle(order)               # numbers placed in a mixed order, like a real calendar
    fills = [(150, 28, 34), (24, 92, 56), (232, 220, 196), (178, 40, 44), (20, 74, 48), (210, 168, 90)]
    fnum = font(POPB, min(cw, ch) * .42)
    icons = ['star', 'tree', 'bell', 'gift', 'heart', 'candle']
    cells = []
    for i in range(24):
        r, c = divmod(i, cols_)
        x0 = mx + c * (cw + gap); y0 = my + r * (ch + gap)
        num = order[i] + 1
        cells.append((x0, y0, num, fills[(i * 7 + r) % len(fills)], icons[num % len(icons)]))
    bgim = Image.fromarray(u8(base))
    # recess behind every door: warm glow and a small gold picture
    rec = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(rec)
    for x0, y0, num, fc, ic in cells:
        d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=10 * R, fill=(46, 22, 12, 255))
    rec = Image.alpha_composite(bgim.convert('RGBA'), rec)
    rec_a = np.asarray(rec.convert('RGB'), np.float32) / 255
    glow = np.zeros((H, W), np.float32)
    for x0, y0, *_ in cells:
        glow += np.exp(-(((xx - x0 - cw / 2) / (cw * .45)) ** 2 + ((yy - y0 - ch / 2) / (ch * .45)) ** 2))
    rec_a = rec_a + glow[..., None] * np.array([.55, .38, .12]) * .9
    pic = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(pic)
    for x0, y0, num, fc, ic in cells:
        cx, cy, s = x0 + cw / 2, y0 + ch / 2, min(cw, ch) * .28; g = (255, 214, 110, 255)
        if ic == 'star':
            d.polygon([(cx + s * (1 if k % 2 == 0 else .42) * math.sin(k * math.pi / 5), cy - s * (1 if k % 2 == 0 else .42) * math.cos(k * math.pi / 5)) for k in range(10)], fill=g)
        elif ic == 'tree':
            d.polygon([(cx, cy - s), (cx + s * .8, cy + s * .7), (cx - s * .8, cy + s * .7)], fill=(80, 200, 110, 255)); d.rectangle([cx - s * .12, cy + s * .7, cx + s * .12, cy + s], fill=(150, 90, 40, 255))
        elif ic == 'bell':
            d.pieslice([cx - s * .7, cy - s, cx + s * .7, cy + s * .6], 180, 360, fill=g); d.rectangle([cx - s * .7, cy - s * .2, cx + s * .7, cy + s * .5], fill=g); d.ellipse([cx - s * .18, cy + s * .45, cx + s * .18, cy + s * .8], fill=g)
        elif ic == 'gift':
            d.rectangle([cx - s * .75, cy - s * .4, cx + s * .75, cy + s * .8], fill=(220, 60, 60, 255)); d.rectangle([cx - s * .12, cy - s * .4, cx + s * .12, cy + s * .8], fill=g); d.rectangle([cx - s * .85, cy - s * .65, cx + s * .85, cy - s * .35], fill=(235, 80, 80, 255))
        elif ic == 'heart':
            d.ellipse([cx - s * .8, cy - s * .7, cx, cy + s * .1], fill=(235, 70, 90, 255)); d.ellipse([cx, cy - s * .7, cx + s * .8, cy + s * .1], fill=(235, 70, 90, 255)); d.polygon([(cx - s * .78, cy - s * .2), (cx + s * .78, cy - s * .2), (cx, cy + s * .8)], fill=(235, 70, 90, 255))
        else:
            d.rectangle([cx - s * .22, cy - s * .2, cx + s * .22, cy + s * .9], fill=(245, 235, 215, 255)); d.ellipse([cx - s * .16, cy - s * .75, cx + s * .16, cy - s * .2], fill=g)
    rec_a = np.asarray(Image.alpha_composite(Image.fromarray(u8(rec_a)).convert('RGBA'), pic).convert('RGB'), np.float32) / 255
    recess = Image.fromarray(u8(rec_a))
    # one door sprite per cell (closed)
    doors = []
    for x0, y0, num, fc, ic in cells:
        im = Image.new('RGBA', (int(cw), int(ch)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        light = sum(fc) > 450
        d.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=10 * R, fill=fc + (255,), outline=(240, 200, 110, 255), width=max(2, int(3 * R)))
        d.rounded_rectangle([7 * R, 7 * R, cw - 8 * R, ch - 8 * R], radius=7 * R, outline=(240, 200, 110, 150) if not light else (170, 120, 50, 160), width=max(1, int(1.5 * R)))
        d.text((cw / 2, ch / 2), str(num), font=fnum, anchor='mm', fill=(150, 34, 38, 255) if light else (255, 226, 150, 255))
        d.ellipse([cw - 20 * R, ch / 2 - 5 * R, cw - 10 * R, ch / 2 + 5 * R], fill=(240, 200, 110, 255))   # little knob
        doors.append(im)
    open_len = .42
    for f in range(N):
        t = f / N; c = recess.copy().convert('RGBA')
        for (x0, y0, num, fc, ic), dim in zip(cells, doors):
            ts = ((t - (num - 1) / 24) % 1)                       # time since this door started to open
            a = smooth(ts / .06) if ts < open_len else 1 - smooth((ts - open_len) / .06)
            wv = max(1, int(cw * (1 - .86 * a)))                  # door swings on its left hinge
            dd = dim.resize((wv, int(ch)), Image.LANCZOS)
            if a > 0:
                shade = Image.new('RGBA', dd.size, (0, 0, 0, int(110 * a))); dd = Image.alpha_composite(dd, Image.new('RGBA', dd.size, (0, 0, 0, 0)))
                dd = Image.composite(Image.alpha_composite(dd, shade), dd, dd.split()[3])
            c.alpha_composite(dd, (int(x0), int(y0)))
        img = np.asarray(c.convert('RGB'), np.float32) / 255
        yield img

# ---------------------------------------------------------------- 2. Star of Bethlehem
def bethlehem():
    rng = np.random.default_rng(1111)
    sky = gradient([.01, .02, .08], [.06, .08, .22], .35)
    cx, cy = W * .5, H * (.24 if VERT else .26)
    dx, dy = xx - cx, yy - cy; rr = np.sqrt(dx * dx + dy * dy) / R + 1e-3; ang = np.arctan2(dy, dx)
    stars = [(rng.uniform(0, W), rng.uniform(0, H * .75), rng.uniform(.6, 2.0) * R, int(rng.integers(1, 4)), rng.uniform(0, TAU)) for _ in range(int(260 * (W * H) / (1920 * 1080)))]
    # hills and a small town at the bottom
    hm = Image.new('L', (W, H), 0); d = ImageDraw.Draw(hm)
    base_y = H * (.84 if VERT else .80)
    pts = [(x, base_y + 40 * R * math.sin(x / W * 5.1 + .7) + 25 * R * math.sin(x / W * 11 + 2)) for x in np.linspace(0, W, 80)]
    d.polygon(pts + [(W, H), (0, H)], fill=255)
    hx = W * .56; hw = 26 * R
    for i, (ox, bw, bh) in enumerate([(-140, 60, 46), (-80, 44, 62), (-30, 70, 40), (40, 52, 54), (95, 40, 70), (130, 64, 44)]):
        x0 = hx + ox * R; yb = base_y + 40 * R * math.sin(x0 / W * 5.1 + .7) + 25 * R * math.sin(x0 / W * 11 + 2) + 6 * R
        d.rectangle([x0, yb - bh * R, x0 + bw * R, yb + 20 * R], fill=255)
        if i % 2 == 0: d.ellipse([x0 + bw * R * .2, yb - bh * R - bw * R * .3, x0 + bw * R * .8, yb - bh * R + bw * R * .3], fill=255)
    hill = np.asarray(hm.filter(ImageFilter.GaussianBlur(1)), np.float32)[..., None] / 255
    win = np.zeros((H, W, 3), np.float32)
    for ox, oy in [(-128, -18), (-66, -30), (-14, -14), (52, -24), (104, -36), (146, -16)]:
        x0 = hx + ox * R; yb = base_y + 40 * R * math.sin(x0 / W * 5.1 + .7) + 25 * R * math.sin(x0 / W * 11 + 2)
        blob(win, x0, yb + oy * R, 4 * R, np.array([1, .7, .3]), 1.2, edge=.4, glow=.8, rim=0)
    beam = np.exp(-(dx / (W * .05 + .25 * np.clip(dy, 0, None))) ** 2) * np.clip(dy / (H * .05), 0, 1) * np.exp(-np.clip(dy, 0, None) / (H * .9))
    for f in range(N):
        t = f / N; img = sky.copy()
        for x, y, r, k, ph in stars:
            blob(img, x, y, r, np.array([.85, .9, 1]), .35 + .35 * math.sin(TAU * k * t + ph), edge=.6, glow=.5, rim=0)
        rot = TAU * t / 4                                       # turns one symmetry step (90 degrees) per loop
        a = ang - rot
        long_rays = np.exp(-((np.sin(2 * a)) / .035) ** 2) * np.exp(-rr / 520)       # 4 long rays
        short_rays = np.exp(-((np.cos(2 * a)) / .05) ** 2) * np.exp(-rr / 190)        # 4 short ones between
        pulse = .92 + .08 * math.sin(TAU * 2 * t)
        core = np.exp(-(rr / 22) ** 2) * 2.2 + np.exp(-rr / 90) * .9 + np.exp(-rr / 320) * .35
        light = (core + long_rays * 1.1 + short_rays * .7) * pulse
        img = img + light[..., None] * np.array([1, .9, .68]) + beam[..., None] * np.array([.55, .5, .38]) * (.85 + .15 * math.sin(TAU * t))
        img = img * (1 - hill) + hill * (np.array([.02, .025, .06]) + .10 * beam[..., None] * np.array([.6, .55, .4])) + win
        yield np.clip(tone(img, 1.25), 0, 1)

# ---------------------------------------------------------------- 3. Santa's sleigh across the moon
def reindeer(d, x, y, s, ph):
    """simple running reindeer silhouette facing right; (x, y) = body centre"""
    k = math.sin(ph)
    d.ellipse([x - 34 * s, y - 13 * s, x + 30 * s, y + 13 * s], fill=0)                        # body
    d.polygon([(x + 22 * s, y - 6 * s), (x + 40 * s, y - 30 * s), (x + 48 * s, y - 26 * s), (x + 34 * s, y + 2 * s)], fill=0)   # neck
    d.ellipse([x + 38 * s, y - 38 * s, x + 60 * s, y - 24 * s], fill=0)                        # head
    d.polygon([(x + 54 * s, y - 34 * s), (x + 70 * s, y - 30 * s), (x + 68 * s, y - 25 * s), (x + 54 * s, y - 26 * s)], fill=0)
    for bx, by, ex, ey in [(44, -36, 34, -62), (38, -50, 26, -54), (36, -57, 40, -66), (48, -38, 52, -64), (51, -52, 60, -58)]:
        d.line([(x + bx * s, y + by * s), (x + ex * s, y + ey * s)], fill=0, width=max(2, int(3.2 * s)))
    for hx, sw in [(-26, 1), (-16, -1), (18, -1), (26, 1)]:                                  # legs, galloping
        a = .7 * k * sw
        kx, ky = x + hx * s + 16 * s * math.sin(a), y + 8 * s + 16 * s * math.cos(a)
        d.line([(x + hx * s, y + 6 * s), (kx, ky), (kx + 12 * s * math.sin(a * 1.6 + .5 * sw), ky + 16 * s)], fill=0, width=max(2, int(4.5 * s)))
    d.polygon([(x - 34 * s, y - 6 * s), (x - 44 * s, y - 14 * s), (x - 36 * s, y + 2 * s)], fill=0)

def sleigh_shape(d, x, y, s):
    """sleigh with Santa and a sack, facing right; (x, y) = runner front"""
    d.line([(x - 150 * s, y), (x - 10 * s, y)], fill=0, width=max(2, int(5 * s)))
    d.arc([x - 30 * s, y - 40 * s, x + 10 * s, y], 270, 90, fill=0, width=max(2, int(5 * s)))
    for px in (-130, -60):
        d.line([(x + px * s, y), (x + px * s, y - 18 * s)], fill=0, width=max(2, int(4 * s)))
    d.polygon([(x - 150 * s, y - 18 * s), (x - 20 * s, y - 18 * s), (x - 6 * s, y - 50 * s), (x - 40 * s, y - 44 * s), (x - 60 * s, y - 30 * s),
               (x - 130 * s, y - 34 * s), (x - 160 * s, y - 70 * s), (x - 170 * s, y - 40 * s)], fill=0)
    d.ellipse([x - 100 * s, y - 92 * s, x - 62 * s, y - 40 * s], fill=0)                      # Santa's body
    d.ellipse([x - 90 * s, y - 112 * s, x - 68 * s, y - 88 * s], fill=0)                      # head
    d.polygon([(x - 92 * s, y - 104 * s), (x - 66 * s, y - 104 * s), (x - 96 * s, y - 128 * s)], fill=0)   # hat
    d.ellipse([x - 102 * s, y - 132 * s, x - 92 * s, y - 122 * s], fill=0)
    d.line([(x - 66 * s, y - 72 * s), (x - 20 * s, y - 66 * s)], fill=0, width=max(2, int(4 * s)))   # arm holding the reins
    d.ellipse([x - 160 * s, y - 104 * s, x - 104 * s, y - 40 * s], fill=0)                    # sack

def sleigh():
    rng = np.random.default_rng(1121)
    sky = gradient([.01, .02, .07], [.06, .07, .20], .35)
    mx, my, mr = W * .66, H * .36, H * .25
    md = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2) / mr
    tex = gaussian_filter(np.random.default_rng(5).normal(0, 1, (H, W)).astype(np.float32), 9 * R)
    moon = np.clip((1 - md) / .01, 0, 1)
    moon_col = (np.array([.98, .95, .84]) * (.9 + .9 * tex[..., None] * .06 - .10 * md[..., None] ** 2))
    halo = np.exp(-np.clip(md - 1, 0, None) / .55) * .35 * (md > .98)
    base = sky * (1 - moon[..., None]) + moon_col * moon[..., None] + halo[..., None] * np.array([.6, .65, .8])
    stars = [(rng.uniform(0, W), rng.uniform(0, H * .7), rng.uniform(.6, 2.0) * R, int(rng.integers(1, 4)), rng.uniform(0, TAU)) for _ in range(220)]
    # snowy rooftops and a tree line along the bottom
    rm = Image.new('L', (W, H), 0); d = ImageDraw.Draw(rm); gy = H * .86
    d.rectangle([0, gy, W, H], fill=255); x = -20
    while x < W + 40:
        bw = rng.uniform(90, 170) * R; bh = rng.uniform(60, 140) * R
        if rng.random() < .3:
            th = rng.uniform(110, 200) * R
            d.polygon([(x, gy), (x + bw * .5, gy - th), (x + bw, gy)], fill=255)
        else:
            d.rectangle([x, gy - bh, x + bw, gy], fill=255); d.polygon([(x - 8 * R, gy - bh), (x + bw / 2, gy - bh - bw * .45), (x + bw + 8 * R, gy - bh)], fill=255)
            if rng.random() < .5: d.rectangle([x + bw * .7, gy - bh - bw * .45, x + bw * .82, gy - bh - bw * .15], fill=255)
        x += bw + rng.uniform(0, 30) * R
    roofs = np.asarray(rm.filter(ImageFilter.GaussianBlur(1)), np.float32)[..., None] / 255
    edge = np.clip(gaussian_filter(roofs[..., 0], 2) - gaussian_filter(roofs[..., 0], 2, mode='nearest') * 0, 0, 1)
    snowcap = np.clip(roofs[..., 0] - np.roll(roofs[..., 0], int(7 * R), axis=0), 0, 1)[..., None]
    town = np.array([.025, .03, .07])
    wins = np.zeros((H, W, 3), np.float32)
    for _ in range(40):
        wx, wy = rng.uniform(0, W), rng.uniform(gy - 110 * R, gy - 20 * R)
        if rm.getpixel((int(min(wx, W - 1)), int(wy))) > 200: blob(wins, wx, wy, 5 * R, np.array([1, .75, .35]), .9, edge=.3, glow=.5, rim=0)
    flakes = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 3) * R, int(rng.integers(1, 3)), rng.uniform(0, TAU)) for _ in range(140)]
    s = 1.05 * R
    for f in range(N):
        t = f / N; img = base.copy()
        for x0, y0, r, k, ph in stars:
            blob(img, x0, y0, r, np.array([.85, .9, 1]), .3 + .3 * math.sin(TAU * k * t + ph), edge=.6, glow=.5, rim=0)
        # the sleigh crosses from off-screen left to off-screen right once per loop, rising gently past the moon
        span = W + 900 * s
        lx = -460 * s + span * t
        ly = my + mr * .55 - mr * .9 * t + 18 * R * math.sin(TAU * 2 * t)
        sil = Image.new('L', (W, H), 255); d = ImageDraw.Draw(sil)
        sleigh_shape(d, lx, ly + 34 * s, s)
        for j in range(4):
            reindeer(d, lx + (100 + 118 * j) * s, ly - 10 * s - 10 * j * s * .9, s * .95, TAU * 3 * t * 2 + j * 1.1)
            d.line([(lx - 10 * s + 118 * j * s, ly - 6 * s - 9 * j * s), (lx + (118 + 118 * j) * s, ly - 20 * s - 9 * j * s)], fill=0, width=max(1, int(2 * s)))
        m = 1 - np.asarray(sil.filter(ImageFilter.GaussianBlur(.8)), np.float32)[..., None] / 255
        img = img * (1 - m * .97)
        trail = np.zeros((H, W, 3), np.float32)
        tr = np.linspace(0, 1, 60)
        tx = lx - 160 * s - tr * 380 * s; ty = ly + 20 * s + tr * 70 * s + 8 * R * np.sin(tr * 9 + TAU * 3 * t)
        splat(trail, tx, ty, np.tile(np.array([1, .85, .5]), (60, 1)), (1 - tr) ** 1.5 * 1.6 * (np.sin(tr * 40 + f * .9) > -.3))
        img = img + tone(glowify(trail, 1.0, 3, 10), 1.5)
        for x0, y0, r, k, ph in flakes:
            blob(img, x0 + 15 * R * math.sin(TAU * t + ph), (y0 + k * H * t) % H, r, np.array([.95, .97, 1]), .45, edge=.5, glow=.3, rim=0)
        img = img * (1 - roofs) + roofs * (town + snowcap * .35) + wins
        yield np.clip(img, 0, 1)

# ---------------------------------------------------------------- 4. Clock striking midnight (plays once, 12 s)
def clock(n=FPS * 12):
    rng = np.random.default_rng(1131)
    bg = bokeh_bg([.02, .015, .03], [.08, .05, .03], [[1, .8, .35], [1, .9, .6]], 1132, 40, .08)
    cx, cy = W / 2, H * (.40 if VERT else .40); Rc = min(W, H) * (.36 if VERT else .28)
    face = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(face)
    d.ellipse([cx - Rc * 1.08, cy - Rc * 1.08, cx + Rc * 1.08, cy + Rc * 1.08], fill=(150, 104, 40, 255))
    d.ellipse([cx - Rc * 1.03, cy - Rc * 1.03, cx + Rc * 1.03, cy + Rc * 1.03], fill=(236, 190, 96, 255))
    d.ellipse([cx - Rc, cy - Rc, cx + Rc, cy + Rc], fill=(20, 16, 22, 255))
    fr = font(POPM, Rc * .16)
    for k, s in enumerate(['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']):
        a = TAU * k / 12; d.text((cx + Rc * .78 * math.sin(a), cy - Rc * .78 * math.cos(a)), s, font=fr, anchor='mm', fill=(240, 200, 120, 255))
    for k in range(60):
        a = TAU * k / 60; r0 = Rc * (.90 if k % 5 else .87)
        d.line([(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + Rc * .95 * math.sin(a), cy - Rc * .95 * math.cos(a))], fill=(240, 200, 120, 255), width=max(1, int((4 if k % 5 == 0 else 2) * R)))
    face_a = np.asarray(face, np.float32) / 255
    al = face_a[..., 3:4]
    base = bg * (1 - al) + face_a[..., :3] * al
    big = font(POPB, min(W, H) * (.092 if VERT else .10)); small = font(POPM, min(W, H) * .045)
    ty = cy + Rc * (1.42 if VERT else 1.36)
    tm = text_mask([('HAPPY NEW YEAR', big, W / 2, ty)])
    tm2 = text_mask([('2027', small, W / 2, ty + min(W, H) * .10)])
    gfill = gold_fill(ty - 60 * R, ty + 60 * R)
    bursts = []
    for i in range(160):
        a = rng.uniform(0, TAU); sp = rng.uniform(.3, 1) ** .6 * Rc * 1.9
        bursts.append((math.cos(a) * sp, math.sin(a) * sp, rng.uniform(.6, 1.0)))
    pts = twinkles(rng, 70)
    T_STRIKE = 10.0
    for f in range(n):
        tsec = f / FPS
        img = base.copy()
        # time shown: 11:59:50 -> 12:00:00 at 10 s, then holds
        secs = min(tsec, T_STRIKE)
        sec_v = 50 + secs                                         # second hand ticks once a second with a small spring
        tick = math.floor(sec_v); fr_ = sec_v - tick; sp = smooth(fr_ / .12) + .04 * math.sin(min(fr_ / .25, 1) * math.pi) if fr_ < .25 else 1
        sec_a = TAU * ((tick + min(sp, 1.04)) % 60) / 60 if tsec < T_STRIKE else 0
        min_a = TAU * (59 + secs / 60 * (1 if tsec < T_STRIKE else 0) + (1 if tsec >= T_STRIKE else 0)) / 60
        hr_a = TAU * (11 + (59 + secs / 60) / 60 if tsec < T_STRIKE else 12) / 12
        hands = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(hands)
        for a, ln, wd, col in [(hr_a, .50, 14, (250, 214, 130, 255)), (min_a, .74, 9, (250, 214, 130, 255)), (sec_a, .82, 3, (230, 70, 60, 255))]:
            d.line([(cx - Rc * .12 * math.sin(a), cy + Rc * .12 * math.cos(a)), (cx + Rc * ln * math.sin(a), cy - Rc * ln * math.cos(a))], fill=col, width=max(2, int(wd * R)))
        d.ellipse([cx - 14 * R, cy - 14 * R, cx + 14 * R, cy + 14 * R], fill=(250, 214, 130, 255))
        ha = np.asarray(hands, np.float32) / 255
        img = img * (1 - ha[..., 3:4]) + ha[..., :3] * ha[..., 3:4]
        if tsec < T_STRIKE:
            # last seconds: the ring around the clock warms up
            heat = smooth((tsec - 6) / 4)
            ring = np.exp(-((np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) - Rc * 1.06) / (14 * R)) ** 2)
            img = img + ring[..., None] * np.array([1, .75, .3]) * .6 * heat * (.7 + .3 * math.sin(TAU * tsec))
        else:
            ts = tsec - T_STRIKE
            flash = math.exp(-ts / .25)
            buf = np.zeros((H, W, 3), np.float32)
            dr = 1 - math.exp(-2.2 * ts)
            bx = np.array([cx + vx * dr for vx, vy, b in bursts]); by = np.array([cy + vy * dr + 120 * R * ts * ts for vx, vy, b in bursts])
            splat(buf, bx, by, np.tile(np.array([1, .85, .5]), (len(bursts), 1)), np.array([b for *_, b in bursts]) * 2.6 * max(0, 1 - ts / 2.2))
            img = img + tone(glowify(buf), 1.4) + np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (Rc * 1.4) ** 2))[..., None] * np.array([1, .85, .55]) * flash * .8
            a = smooth(ts / .5)
            img = img * (1 - tm[..., None] * a) + tm[..., None] * gfill * a * (1 + .5 * shine_at(ts / 2)[..., None])
            img = img + tm2[..., None] * np.array([1, .95, .85]) * smooth((ts - .2) / .5)
            draw_twinkles(img, pts, ts / 4)
        yield np.clip(img, 0, 1)

# ---------------------------------------------------------------- 5. Calendar flip (plays once, 8 s)
def calendar_page(month, day, year, w, h, top_col):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(22 * R), fill=(250, 246, 238, 255))
    d.rounded_rectangle([0, 0, w - 1, int(h * .26)], radius=int(22 * R), fill=top_col + (255,))
    d.rectangle([0, int(h * .18), w - 1, int(h * .26)], fill=top_col + (255,))
    d.text((w / 2, h * .13), f'{month} {year}', font=font(POPB, h * .085), anchor='mm', fill=(255, 245, 225, 255))
    d.text((w / 2, h * .60), str(day), font=font(POPB, h * .48), anchor='mm', fill=(40, 30, 34, 255))
    d.text((w / 2, h * .90), 'DECEMBER 31 · NEW YEAR’S EVE' if day == 31 else 'JANUARY 1 · NEW YEAR’S DAY', font=font(POPM, h * .045), anchor='mm', fill=(120, 100, 100, 255))
    for k in range(2):                                          # rings at the top
        x = w * (.3 + .4 * k); d.ellipse([x - 12 * R, -12 * R, x + 12 * R, 12 * R], fill=(60, 50, 50, 255))
    return im

def calendar_flip(n=FPS * 8):
    rng = np.random.default_rng(1141)
    bg = bokeh_bg([.03, .02, .05], [.10, .05, .05], [[1, .8, .35], [1, .9, .6], [.9, .4, .3]], 1142, 45, .10)
    pw = int(min(W, H) * (.78 if VERT else .70)); ph = int(pw * 1.12)
    px, py = (W - pw) // 2, int(H * (.5 if not VERT else .46)) - ph // 2
    old = calendar_page('DECEMBER', 31, 2026, pw, ph, (150, 28, 34))
    new = calendar_page('JANUARY', 1, 2027, pw, ph, (176, 132, 48))
    shadow = Image.new('L', (W, H), 0); ImageDraw.Draw(shadow).rounded_rectangle([px + 10 * R, py + 18 * R, px + pw + 10 * R, py + ph + 24 * R], radius=24 * R, fill=170)
    sh = gaussian_filter(np.asarray(shadow, np.float32) / 255, 18 * R)[..., None]
    base = Image.fromarray(u8(bg * (1 - sh * .8)))
    conf = []
    cols = [(255, 214, 110), (240, 240, 245), (220, 80, 80), (255, 190, 80)]
    for i in range(140):
        conf.append((rng.uniform(0, W), rng.uniform(-H * .6, -20), rng.uniform(160, 340) * R, rng.uniform(0, TAU), rng.uniform(2, 6), cols[i % 4], rng.uniform(7, 14) * R))
    pts = twinkles(rng, 60)
    T0, T1 = 2.6, 3.7                                             # flip starts and ends
    for f in range(n):
        ts = f / FPS
        c = base.copy().convert('RGBA')
        c.alpha_composite(new, (px, py))
        if ts < T1:
            p = smooth((ts - T0) / (T1 - T0)) if ts > T0 else 0
            ang = p * math.pi                                     # page turns up around the top edge
            hgt = abs(math.cos(ang)) * ph
            if ang < math.pi / 2 and hgt > 2:
                pg = old.resize((pw, max(2, int(hgt))), Image.LANCZOS)
                dark = Image.new('RGBA', pg.size, (0, 0, 0, int(90 * p * 2)))
                pg = Image.composite(Image.alpha_composite(pg, dark), pg, pg.split()[3])
                c.alpha_composite(pg, (px, py))
            elif hgt > 2:                                         # back of the page, above the top edge
                back = Image.new('RGBA', (pw, max(2, int(hgt * .35))), (215, 205, 195, 255))
                c.alpha_composite(back, (px, max(0, py - back.height)))
        img = np.asarray(c.convert('RGB'), np.float32) / 255
        if ts >= T1:
            tt = ts - T1
            d = ImageDraw.Draw(cim := Image.new('RGB', (W, H), (0, 0, 0)))
            for x, y0, v, ph_, sp, col, sz in conf:
                y = y0 + v * tt * 2.2; x2 = x + 30 * R * math.sin(sp * tt + ph_)
                if -20 < y < H + 20:
                    a = sp * tt + ph_; w2 = sz * abs(math.cos(a)) + 2
                    d.rectangle([x2 - w2 / 2, y - sz * .35, x2 + w2 / 2, y + sz * .35], fill=col)
            cm = np.asarray(cim, np.float32) / 255; cmask = (cm.max(-1, keepdims=True) > 0).astype(np.float32)
            img = img * (1 - cmask) + cm * cmask
            img = img + np.exp(-(((xx - W / 2) / (pw * .7)) ** 2 + ((yy - py - ph / 2) / (ph * .7)) ** 2))[..., None] * np.array([1, .85, .5]) * .35 * math.exp(-tt / .6)
            draw_twinkles(img, pts, tt / 3)
        yield np.clip(img, 0, 1)

# ---------------------------------------------------------------- 6. Goodbye 2026, Hello 2027
def goodbye_hello():
    rng = np.random.default_rng(1151)
    bg = bokeh_bg([.02, .01, .03], [.08, .05, .03], [[1, .8, .35], [1, .9, .6], [.9, .7, .3]], 1152, 45, .10)
    fs = min(W, H) / 1080
    word = font(LORA_I, (190 if not VERT else 210) * fs, 700); year = font(POPB, (300 if not VERT else 330) * fs)
    y1, y2 = H * (.36 if not VERT else .40), H * (.60 if not VERT else .56)
    A = text_mask([('Goodbye', word, W / 2, y1), ('2026', year, W / 2, y2)])
    B = text_mask([('Hello', word, W / 2, y1), ('2027', year, W / 2, y2)])
    gA = gold_fill(y1 - 120 * fs, y2 + 150 * fs) * np.array([.92, .95, 1.05])     # a cooler, silver-gold for the old year
    gA = np.clip(gA * .55 + np.array([.78, .78, .82]) * .45, 0, 1)
    gB = gold_fill(y1 - 120 * fs, y2 + 150 * fs)
    pts = twinkles(rng, 110)
    sw = [(rng.uniform(.15, .85) * W, rng.uniform(.2, .8) * H, rng.uniform(0, TAU), rng.uniform(.6, 1.4)) for _ in range(160)]
    for f in range(N):
        t = f / N
        # 0-.40 goodbye; .40-.52 change; .52-.90 hello; .90-1 change back
        if t < .40: w = 0
        elif t < .52: w = smooth((t - .40) / .12)
        elif t < .90: w = 1
        else: w = 1 - smooth((t - .90) / .10)
        mA, mB = A * (1 - w), B * w
        lift = 18 * fs * (w if t < .6 else 1 - w)
        shine = shine_at(t * 2)[..., None]
        sh = gaussian_filter(A * (1 - w) + B * w, 12 * fs)[..., None] * .6
        img = bg * (1 - sh)
        img = img * (1 - mA[..., None]) + mA[..., None] * gA * (.8 + .7 * shine)
        img = img * (1 - mB[..., None]) + mB[..., None] * gB * (.85 + .9 * shine)
        img = img + gaussian_filter((mA + mB) * shine[..., 0], 10 * fs)[..., None] * np.array([1, .85, .5]) * .7
        ch = 4 * w * (1 - w)                                        # sparkles swirl during the change
        if ch > .02:
            buf = np.zeros((H, W, 3), np.float32)
            xs = np.array([x + 160 * fs * math.cos(a + TAU * t * 3) * k for x, y, a, k in sw]); ys = np.array([y + 90 * fs * math.sin(a + TAU * t * 3) * k for x, y, a, k in sw])
            splat(buf, xs, ys, np.tile(np.array([1, .88, .55]), (len(sw), 1)), np.full(len(sw), 1.8 * ch))
            img = img + tone(glowify(buf, 1.0, 3, 10), 1.4)
        draw_twinkles(img, pts, t)
        yield np.clip(img, 0, 1.4)

# ---------------------------------------------------------------- 7. Gold and silver streamers
def streamer(col, seed, L=520, wdt=26):
    """curly ribbon sprite: a strip that twists, with light and dark sides"""
    rng = np.random.default_rng(seed); S = int(L * 1.1)
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    turns = rng.uniform(2.2, 3.6); amp = rng.uniform(.16, .26) * S; n = 220
    pts = []
    for k in range(n):
        s = k / (n - 1); a = TAU * turns * s
        pts.append((S * .5 + amp * math.sin(a) * (1 - .3 * s), S * .06 + s * S * .88, math.cos(a)))
    for k in range(n - 1):
        (x0, y0, c0), (x1, y1, c1) = pts[k], pts[k + 1]
        tw = abs(c0) ** .7                                         # the ribbon looks thinner where it twists
        b = .55 + .45 * c0
        colk = tuple(int(min(255, v * (.55 + .6 * b) + 70 * max(0, c0) ** 8)) for v in col) + (255,)
        d.line([(x0, y0), (x1, y1)], fill=colk, width=max(3, int(wdt * (.25 + .75 * tw))))
    return im.filter(ImageFilter.GaussianBlur(.7))

def streamers(green=False):
    from pack4 import fall
    cols = [(236, 186, 74), (250, 214, 120), (200, 200, 210), (232, 232, 240), (214, 160, 60), (180, 182, 196)]
    sprites = [streamer(c, 1160 + i) for i, c in enumerate(cols)]
    if green: base = Image.new('RGB', (W, H), tuple(int(v * 255) for v in GREEN))
    else: base = Image.fromarray(u8(bokeh_bg([.02, .02, .04], [.07, .05, .04], [[1, .8, .35], [.85, .85, .95]], 1171, 40, .09)))
    return fall(base, sprites, 30 if not VERT else 26, 1172, sway=(20, 70), flip=False, wobble=22, sizes=(150 * R, 300 * R))

C = {
 'advent-calendar-24-doors-loop': (advent, 0),
 'star-of-bethlehem-night-loop': (bethlehem, 0),
 'santa-sleigh-across-moon-loop': (sleigh, 0),
 'new-year-clock-striking-midnight': (clock, 2),
 'new-year-calendar-flip-2026-2027': (calendar_flip, 3),
 'goodbye-2026-hello-2027-gold-loop': (goodbye_hello, 0),
 'gold-silver-streamers-falling-loop': (streamers, 1),
 'gold-silver-streamers-green-screen-loop': (lambda: streamers(True), 1),
}
LEN = {2: FPS * 12, 3: FPS * 8}

if __name__ == '__main__':
    if sys.argv[1] == '--still':
        name, fr = sys.argv[2], int(sys.argv[3])
        for i, img in enumerate(C[name][0]()):
            if i == fr:
                a = img if img.dtype == np.uint8 else u8(np.clip(img, 0, 1) ** (1 / 1.1))
                Image.fromarray(np.asarray(a)).save(f'{name}{"-9x16" if VERT else ""}-f{fr}.png'); break
        sys.exit()
    for name in sys.argv[1:]:
        key = name[:-5] if name.endswith('-9x16') else name
        if name.endswith('-9x16') != VERT: sys.exit(f'{name}: 9x16 names need CLIP_VERT=1 (and only they do)')
        gen, mode = C[key]
        if mode == 0: encode(name, gen())
        elif mode == 1: encode_raw(name, gen())
        else:
            n = LEN[mode]
            encode_raw(name, (np.clip(fr, 0, 1) ** (1 / 1.1) for fr in gen()), n)
        print('done', name, flush=True)
