"""Batch 9: three Christmas backgrounds.
Red and gold bokeh with snowfall, silver-blue winter sparkle, and four Advent candles glowing.
Usage: [CLIP_VERT=1] python3 pack9.py <name>[-9x16] ...   (run from an empty output folder)"""
import numpy as np, math, sys
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from pack import W, H, N, TAU, gradient, tone, encode
from xmas import splat, glowify

VERT = H > W
_masks = {}
def disc_mask(r, soft=.18):
    k = (r, soft)
    if k not in _masks:
        n = int(r * 2 + 4); yy, xx = np.mgrid[0:n, 0:n] - n / 2 + .5
        d = np.hypot(xx, yy) / r
        m = np.clip((1 - d) / soft, 0, 1) * (.75 + .25 * d ** 3)   # bright rim, like a lens bokeh
        _masks[k] = m.astype(np.float32)
    return _masks[k]

def add_disc(buf, x, y, r, col, a, soft=.18):
    r = max(2, int(round(r / 2) * 2)); m = disc_mask(r, soft) * a; n = m.shape[0]
    x0, y0 = int(x - n / 2), int(y - n / 2); x1, y1 = x0 + n, y0 + n
    sx0, sy0 = max(0, -x0), max(0, -y0); sx1, sy1 = n - max(0, x1 - W), n - max(0, y1 - H)
    if sx1 <= sx0 or sy1 <= sy0: return
    buf[y0 + sy0:y0 + sy1, x0 + sx0:x0 + sx1] += m[sy0:sy1, sx0:sx1, None] * col

def snow(rng, n, sizes=(1.2, 4.5)):
    """falling snow, looping: each flake falls an integer number of screen heights per loop"""
    x0 = rng.uniform(0, W, n); y0 = rng.uniform(0, 1, n); s = rng.uniform(*sizes, n)
    k = np.where(s > 3.2, 2, 1); sw = rng.uniform(10, 40, n); sp = rng.uniform(0, TAU, n); f = rng.integers(1, 3, n)
    def at(t):
        y = ((y0 + k * t) % 1) * (H + 40) - 20
        x = x0 + sw * np.sin(TAU * f * t + sp)
        return x, y, s
    return at

# ---------------------------------------------------------------- 1. red and gold bokeh with snowfall
def red_gold_bokeh():
    rng = np.random.default_rng(91)
    base = gradient([.36, .02, .05], [.13, .0, .02], .7)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base += (np.exp(-(((xx - W * .5) / (W * .55)) ** 2 + ((yy - H * .45) / (H * .6)) ** 2)) * .16)[..., None] * np.array([1, .25, .2], np.float32)
    nb = 60 if not VERT else 70
    bx = rng.uniform(-80, W + 80, nb); by = rng.uniform(-80, H + 80, nb); br = rng.uniform(18, 95, nb)
    bk = rng.integers(1, 3, nb); bp = rng.uniform(0, TAU, nb); bA = rng.uniform(20, 70, nb)
    pal = np.array([[1, .78, .35], [1, .62, .25], [1, .9, .6], [.95, .3, .25], [1, .5, .3]], np.float32)
    bc = pal[rng.integers(0, len(pal), nb)]; ba = rng.uniform(.08, .32, nb) * (1.4 - br / 95)
    fl = snow(rng, 420 if not VERT else 480)
    for f in range(N):
        t = f / N
        img = base.copy()
        bok = np.zeros_like(img)
        for i in range(nb):
            x = bx[i] + bA[i] * np.sin(TAU * bk[i] * t + bp[i]); y = by[i] + bA[i] * .6 * np.cos(TAU * bk[i] * t + bp[i])
            add_disc(bok, x, y, br[i], bc[i], ba[i] * (.8 + .2 * np.sin(TAU * 2 * t + bp[i])))
        img += gaussian_filter(bok, (2, 2, 0))
        sb = np.zeros_like(img); x, y, s = fl(t)
        splat(sb, x, y, np.ones((len(x), 3), np.float32), (s / 4.5) ** 1.5 * 2.2)
        img += gaussian_filter(sb, (1.4, 1.4, 0)) * 5 + gaussian_filter(sb, (5, 5, 0)) * 3
        yield np.clip(tone(img, 1.25), 0, 1)

# ---------------------------------------------------------------- 2. silver-blue winter sparkle
def silver_blue():
    rng = np.random.default_rng(92)
    base = gradient([.02, .06, .16], [.10, .24, .42], .6)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((xx - W * .5) / (W * .5)) ** 2 + ((yy + H * .05) / (H * .55)) ** 2))
    base += glow[..., None] * np.array([.25, .38, .5], np.float32) * .6
    ang = np.arctan2(yy + H * .15, xx - W * .5)
    nl = 9; ns = 360 if not VERT else 420
    fl = snow(rng, ns, (1.0, 4.0))
    sx = rng.uniform(0, W, 150); sy = rng.uniform(0, H, 150); sk = rng.integers(1, 4, 150); sp = rng.uniform(0, TAU, 150); sa = rng.uniform(.4, 1, 150)
    nb = 30; bx = rng.uniform(0, W, nb); by = rng.uniform(0, H, nb); br = rng.uniform(15, 70, nb); bp = rng.uniform(0, TAU, nb)
    for f in range(N):
        t = f / N
        rays = (.5 + .5 * np.sin(ang * nl + TAU * t)) ** 3 * (.6 + .4 * np.sin(ang * 5 - TAU * t + 1))
        img = base + (rays * glow * .22)[..., None] * np.array([.7, .85, 1], np.float32)
        bok = np.zeros_like(img)
        for i in range(nb):
            add_disc(bok, bx[i] + 30 * np.sin(TAU * t + bp[i]), by[i] + 20 * np.cos(TAU * t + bp[i]), br[i], np.array([.7, .85, 1], np.float32), .10)
        img += gaussian_filter(bok, (3, 3, 0))
        sb = np.zeros_like(img); x, y, s = fl(t)
        splat(sb, x, y, np.ones((len(x), 3), np.float32), (s / 4) ** 1.5 * 2)
        img += gaussian_filter(sb, (1.3, 1.3, 0)) * 5 + gaussian_filter(sb, (5, 5, 0)) * 3
        # twinkling four-point sparkles
        tw = np.clip(np.sin(TAU * sk * t + sp), 0, 1) ** 4 * sa
        sp_buf = np.zeros_like(img); splat(sp_buf, sx, sy, np.tile(np.array([.85, .93, 1], np.float32), (150, 1)), tw * 6)
        core = gaussian_filter(sp_buf, (1, 1, 0))
        streak = gaussian_filter(sp_buf, (0.8, 14, 0)) + gaussian_filter(sp_buf, (14, 0.8, 0))
        img += core * 1.5 + streak * 5 + gaussian_filter(sp_buf, (8, 8, 0)) * 2
        yield np.clip(tone(img, 1.2), 0, 1)

# ---------------------------------------------------------------- 3. four Advent candles
def advent():
    rng = np.random.default_rng(93)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = gradient([.05, .02, .03], [.12, .05, .04], .5)
    nb = 40; bx = rng.uniform(0, W, nb); by = rng.uniform(0, H * .7, nb); br = rng.uniform(20, 80, nb); bp = rng.uniform(0, TAU, nb)
    bc = np.array([[1, .7, .35], [1, .55, .25], [.9, .3, .2]], np.float32)[rng.integers(0, 3, nb)]
    # candles: 3 purple, 1 rose (third Sunday), on an evergreen wreath
    unit = min(W, H * 1.4) / 1920
    spacing = (300 if not VERT else 230) * (W / 1920 if not VERT else 1)
    cxs = [W / 2 + (i - 1.5) * spacing for i in range(4)]
    ch = [520, 600, 470, 560]; ch = [h * (1 if not VERT else 1.25) for h in ch]
    cw = 120 if not VERT else 105
    floor = H * (.86 if not VERT else .78)
    cols = [np.array(c, np.float32) for c in ([.42, .16, .55], [.42, .16, .55], [.92, .45, .62], [.42, .16, .55])]
    candle = np.zeros((H, W, 3), np.float32); cmask = np.zeros((H, W), np.float32)
    tops = []
    for cx, h, c in zip(cxs, ch, cols):
        top = floor - h; tops.append((cx, top))
        u = (xx - cx) / (cw / 2); inside = (np.abs(u) <= 1) & (yy >= top) & (yy <= floor)
        shade = (.55 + .45 * np.sqrt(np.clip(1 - u ** 2, 0, 1))) * (1 - .25 * np.clip(u, 0, 1))
        candle += (inside * shade)[..., None] * c; cmask = np.maximum(cmask, inside.astype(np.float32))
        lip = inside & (yy < top + 10); candle[lip] = candle[lip] * 1.35
    # warm light on the candles from their own flames
    light = np.zeros((H, W), np.float32)
    for cx, top in tops: light += np.exp(-(((xx - cx) / 260) ** 2 + ((yy - top) / 260) ** 2))
    candle *= (.55 + .9 * light)[..., None]
    # evergreen wreath along the bottom with red berries (PIL)
    wr = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(wr)
    for _ in range(4200 if not VERT else 3200):
        x = rng.uniform(-40, W + 40); y = floor + rng.normal(0, 28) + 10; a = rng.uniform(0, TAU); L = rng.uniform(25, 60)
        g = int(rng.uniform(40, 95)); d.line([(x, y), (x + L * math.cos(a), y + L * .45 * math.sin(a))], fill=(10, g, 30 + g // 4, 255), width=7)
    for _ in range(70):
        x = rng.uniform(0, W); y = floor + rng.normal(0, 22) + 8; r = rng.uniform(7, 12)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(200, 20, 30, 255)); d.ellipse([x - r * .45, y - r * .55, x - r * .05, y - r * .15], fill=(255, 140, 140, 255))
    wr = np.asarray(wr, np.float32) / 255; wa = wr[..., 3:4]; wrgb = wr[..., :3] * (.5 + .7 * light[..., None])
    wick = np.zeros((H, W, 3), np.float32)
    for cx, top in tops: wick[int(top - 22):int(top), int(cx - 2):int(cx + 2)] = .05
    fp = [(rng.uniform(0, TAU, 3)) for _ in tops]
    for f in range(N):
        t = f / N
        img = base.copy()
        bok = np.zeros_like(img)
        for i in range(nb):
            add_disc(bok, bx[i] + 25 * np.sin(TAU * t + bp[i]), by[i] + 18 * np.cos(TAU * t + bp[i]), br[i], bc[i], .10 * (.7 + .3 * np.sin(TAU * 2 * t + bp[i])))
        img += gaussian_filter(bok, (2.5, 2.5, 0))
        img = img * (1 - cmask[..., None]) + candle
        img += wick
        flames = np.zeros_like(img); halo = np.zeros((H, W), np.float32)
        for (cx, top), p in zip(tops, fp):
            fl = 1 + .08 * np.sin(TAU * 5 * t + p[0]) + .05 * np.sin(TAU * 9 * t + p[1]) + .04 * np.sin(TAU * 13 * t + p[2])
            lean = 4 * np.sin(TAU * 3 * t + p[1])
            fy = top - 40; fh = 54 * fl; fw = 15
            u = (xx - cx - lean * (fy + fh * .4 - yy) / fh) / fw; v = (yy - fy) / fh
            shape = np.exp(-(u ** 2) * (2.2 + 3 * np.clip(-v, 0, 2))) * np.exp(-np.clip(v, 0, None) ** 2 * 8) * np.exp(-np.clip(-v, 0, None) ** 2 * 1.1)
            core = np.exp(-(u ** 2) * 5 - ((v - .25) * 2.6) ** 2)
            flames += shape[..., None] * np.array([1, .62, .18], np.float32) * 1.6 + core[..., None] * np.array([1, .95, .8], np.float32) * 1.4
            blue = np.exp(-(u ** 2) * 4 - ((v - .75) * 5) ** 2); flames += blue[..., None] * np.array([.1, .15, .5], np.float32) * .5
            halo += np.exp(-(((xx - cx) / 160) ** 2 + ((yy - fy) / 160) ** 2)) * fl
        img += flames + (halo * .22)[..., None] * np.array([1, .6, .25], np.float32)
        img = img * (1 - wa) + wrgb * wa
        yield np.clip(tone(img, 1.25), 0, 1)

C = {'red-gold-bokeh-snowfall-loop': red_gold_bokeh,
     'silver-blue-winter-sparkle-loop': silver_blue,
     'advent-candles-glowing-loop': advent}

if __name__ == '__main__':
    for name in sys.argv[1:]:
        key = name[:-5] if name.endswith('-9x16') else name
        if name.endswith('-9x16') != VERT: sys.exit(f'{name}: 9x16 names need CLIP_VERT=1 (and only they do)')
        encode(name, C[key]())
        print('done', name, flush=True)
