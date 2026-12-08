"""Batch 10: three theater stage backgrounds for gala nights, recognition programs and school plays.
Maroon velvet curtain with a spotlight, black and gold stage with sweeping spotlights, emerald and gold stage
with falling gold glitter. Seamless 8-second loops.
Usage: [CLIP_VERT=1] python3 pack10.py <name>[-9x16] ...   (run from an empty output folder)
       python3 pack10.py --still <name> <frame>   (one frame as PNG, for checking the look)"""
import numpy as np, sys
from PIL import Image
from scipy.ndimage import gaussian_filter
from pack import W, H, N, TAU, tone, encode
from xmas import splat, glowify

VERT = H > W
S = W / 1920 if not VERT else W / 1080           # scale for sizes in pixels
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
GOLD = np.array([1.0, .74, .30], np.float32)
GOLD_HI = np.array([1.0, .93, .66], np.float32)
FLOOR_Y = H * (.88 if not VERT else .90)
HB = H * (.055 if not VERT else .045)            # straight top band of the valance
DEPTH = H * (.11 if not VERT else .075)          # how far the swags hang

def velvet(u, col, light=1.0):
    """velvet folds: u is the fold coordinate (one fold per unit)"""
    c = .5 + .5 * np.cos(TAU * u)
    s = c ** 1.35
    col = np.asarray(col, np.float32); hi = np.clip(col * 1.6 + .05, 0, 1)
    img = col * (.14 + .92 * s)[..., None] + hi * (.20 * c ** 14)[..., None]
    return img * (light if np.isscalar(light) else light[..., None])

NAP = None
def nap():
    """fine velvet texture, static"""
    global NAP
    if NAP is None:
        r = np.random.default_rng(7).normal(0, 1, (H, W)).astype(np.float32)
        NAP = 1 + .045 * gaussian_filter(r, (2.2, .6))
    return NAP

def closed_curtain(col, t, P, sway=1.0, irregular=.22):
    """two closed panels meeting at the centre, with a gentle sway that grows toward the floor"""
    ny = np.clip(yy / FLOOR_Y, 0, 1)
    sw = sway * .10 * ny ** 1.6 * np.sin(TAU * t + xx / W * 3.0 + ny * 1.3)
    d = xx - W / 2
    ad = np.abs(d); u = ad / P + irregular * np.sin(ad / (P * 2.7) + 1.3) + .6 * irregular * np.sin(ad / (P * 1.45) + .4) + .5 * irregular * np.sin(ad / (P * 5.3) + 2.2) + sw
    img = velvet(u, col)
    seam = np.exp(-(d / (6 * S)) ** 2)                       # dark line where the panels meet
    img *= (1 - .65 * seam)[..., None]
    return img * nap()[..., None]

def side_curtains(col, t, trim=True):
    """curtains pulled to both sides and tied back; returns (rgb, mask)"""
    yt = H * (.60 if not VERT else .63); top_w = W * (.30 if not VERT else .34)
    tie_w = W * (.105 if not VERT else .14); bot_w = W * (.20 if not VERT else .26)
    a = np.clip((yt - yy) / (yt - HB), 0, 1); b = np.clip((yy - yt) / (FLOOR_Y - yt), 0, 1)
    w = np.where(yy < yt, tie_w + (top_w - tie_w) * a ** 1.5, tie_w + (bot_w - tie_w) * b ** 1.25)
    sway = 1 + .012 * np.sin(TAU * t + yy / H * 2) * b
    w = w * sway
    xl = xx; xr = W - 1 - xx
    rgb = np.zeros((H, W, 3), np.float32); mask = np.zeros((H, W), np.float32)
    for xs in (xl, xr):
        u = xs / w * 8.5 + .22 * np.sin(xs / w * 5 + 1) + .14 * np.sin(xs / w * 11 + 2)
        inner = np.clip((w - xs) / (40 * S), 0, 1)           # rounding toward the inner edge
        light = .55 + .45 * (xs / w) ** .6
        c = velvet(u, col, light) * (.75 + .25 * inner)[..., None]
        m = np.clip((w - xs) / (2.0 * S), 0, 1) * (yy < FLOOR_Y + 4)
        if trim:                                             # gold braid along the inner edge
            tb = np.exp(-((xs - (w - 7 * S)) / (4.5 * S)) ** 2) * (xs < w)
            ripple = .75 + .25 * np.cos(yy / (5 * S))
            c = c * (1 - tb[..., None]) + GOLD * ((.55 + .5 * ripple) * tb * (.6 + .4 * (yy / H)))[..., None]
        rgb += c * m[..., None]; mask = np.maximum(mask, m)
    # tiebacks: a gold rope band and a tassel at the inner edge
    for side in (0, 1):
        cx = tie_w * .5 if side == 0 else W - 1 - tie_w * .5
        band = np.exp(-((yy - yt) / (9 * S)) ** 2) * (np.abs(xx - cx) < tie_w * .55)
        rope = .7 + .3 * np.cos((xx + yy) / (3.2 * S))
        rgb = rgb * (1 - band[..., None]) + (GOLD * rope[..., None]) * band[..., None]
        tx = tie_w * 1.0 if side == 0 else W - 1 - tie_w * 1.0
        rgb, mask = tassel(rgb, mask, tx, yt + 6 * S, 1.25)
    return rgb * nap()[..., None], mask

def tassel(rgb, mask, cx, cy, k=1.0, t=0.0):
    """a gold tassel hanging from (cx, cy)"""
    L = 70 * S * k; R = 15 * S * k
    sx = cx + 3 * S * np.sin(TAU * t)
    knob = np.hypot((xx - sx) / R, (yy - (cy + R)) / R)
    m1 = np.clip((1 - knob) / .15, 0, 1)
    v = (yy - (cy + R * 1.6)) / L
    halfw = R * (.7 + .9 * np.clip(v, 0, 1))
    m2 = np.clip((halfw - np.abs(xx - sx - 4 * S * np.sin(TAU * t) * v)) / (2 * S), 0, 1) * (v > 0) * (v < 1)
    strands = .6 + .4 * np.cos((xx - sx) / (2.2 * S))
    m = np.maximum(m1, m2)
    shade = np.where(m1 > 0, .75 + .45 * np.clip(1 - knob, 0, 1), strands * (1 - .35 * np.clip(v, 0, 1)))
    rgb = rgb * (1 - m[..., None]) + (GOLD * shade[..., None]) * m[..., None]
    return rgb, np.maximum(mask, m)

def valance(col, t, nsw):
    """top band and scalloped swags with gold fringe; returns (rgb, mask, fringe_points)"""
    sw = W / nsw
    u = (xx % sw) / sw
    edge = HB + DEPTH * np.sin(np.pi * u) + 6 * S
    v = np.clip((yy - HB) / np.maximum(edge - HB, 1), 0, 1)
    rgb = velvet(v * 4.5 + .3, col, .65 + .35 * np.sin(np.pi * u) ** .5)
    # straight top band
    band = yy < HB
    rgb = np.where(band[..., None], velvet(xx / (90 * S), col, .55), rgb)
    m = (yy < edge).astype(np.float32)
    # gold braid at the bottom of the top band and along the swag edge
    braid = np.exp(-((yy - HB) / (4 * S)) ** 2) + np.exp(-((yy - edge + 3 * S) / (3.5 * S)) ** 2) * (yy < edge + 4 * S)
    braid = np.clip(braid, 0, 1) * (.7 + .3 * np.cos((xx - yy) / (3 * S)))
    rgb = rgb * (1 - braid[..., None]) + GOLD * braid[..., None]
    # fringe: thin gold strands below the swag edge, swaying a little
    fl = 34 * S
    f = (yy - edge) / fl
    off = 2.5 * S * np.sin(TAU * t + xx / W * 6) * np.clip(f, 0, 1)
    strands = (.5 + .5 * np.cos(TAU * (xx + off) / (5.5 * S))) ** 2
    fm = (f > 0) * (f < 1) * (1 - np.clip(f - .8, 0, 1) * 5) * strands
    rgb = rgb * (1 - fm[..., None]) + (GOLD * (.55 + .5 * (1 - f))[..., None]) * fm[..., None]
    m = np.maximum(m, fm)
    rgb = rgb * nap()[..., None]
    # tassels where the swags meet
    for i in range(nsw + 1):
        rgb, m = tassel(rgb, m, i * sw, HB + 4 * S, .95, t + i * .17)
    return rgb, m

def floor(t, spot_x, warm=(1, .8, .55), wood=(.16, .08, .04)):
    f = np.clip((yy - FLOOR_Y) / (H - FLOOR_Y), 0, 1)
    img = np.array(wood, np.float32) * (1.0 - .45 * f)[..., None]
    planks = .9 + .1 * np.cos(TAU * ((xx - W / 2) / (1 + f * 2.5)) / (60 * S))
    img = img * planks[..., None]
    pool = np.exp(-(((xx - spot_x) / (W * .22)) ** 2 + ((yy - (FLOOR_Y + (H - FLOOR_Y) * .45)) / ((H - FLOOR_Y) * .55)) ** 2))
    img = img + np.array(warm, np.float32) * (pool * .22)[..., None]
    return img

def spotlight(cx, cy, rx, ry, base=.42, gain=1.0):
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    return base + gain * np.exp(-d * 1.4) + .25 * np.exp(-d * .35)

def gold_specks(rng, n, area):
    x0 = rng.uniform(area[0], area[2], n); y0 = rng.uniform(area[1], area[3], n)
    k = rng.integers(1, 3, n); p = rng.uniform(0, TAU, n); a = rng.uniform(.3, 1, n)
    return x0, y0, k, p, a

# ---------------------------------------------------------------- 1. maroon velvet curtain, closed
def maroon():
    rng = np.random.default_rng(101)
    col = [.30, .018, .05]
    nsw = 5 if not VERT else 3
    P = 78 * S
    # glints on the fringe and braid
    gx, gy, gk, gp, ga = gold_specks(rng, 60, (0, HB, W, HB + DEPTH + 40 * S))
    for f in range(N):
        t = f / N
        cur = closed_curtain(col, t, P)
        sx = W / 2 + W * .035 * np.sin(TAU * t)
        light = spotlight(sx, H * .50, W * (.20 if not VERT else .36), H * (.34 if not VERT else .24), .28, 1.6)
        img = cur * light[..., None]
        img = img * (1 + .35 * np.exp(-(FLOOR_Y - yy) / (60 * S)) * (yy < FLOOR_Y))[..., None]   # footlights
        img = np.where((yy >= FLOOR_Y)[..., None], floor(t, sx), img)
        vr, vm = valance(col, t, nsw)
        vr = vr * (.75 + .25 * np.exp(-((xx - sx) / (W * .5)) ** 2))[..., None]
        img = img * (1 - vm[..., None]) + vr * vm[..., None]
        img *= (1 - .35 * np.exp(-np.clip(yy - HB, 0, None) / (170 * S)))[..., None]   # soft shade under the valance
        g = np.zeros_like(img)
        tw = np.clip(np.sin(TAU * gk * t + gp), 0, 1) ** 6 * ga
        splat(g, gx, gy, np.tile(GOLD_HI, (len(gx), 1)), tw * 1.6)
        img += glowify(g, 1.0, 3.5, 10) * .35
        yield np.clip(tone(img, 1.55), 0, 1)

# ---------------------------------------------------------------- 2. black velvet stage, gold trim, spotlights
def black_gold():
    rng = np.random.default_rng(102)
    col = [.035, .033, .04]
    nsw = 5 if not VERT else 3
    n = 140 if not VERT else 160
    px, py, pk, pp, pa = gold_specks(rng, n, (W * .12, H * .12, W * .88, FLOOR_Y))
    pA = rng.uniform(20, 70, n) * S
    for f in range(N):
        t = f / N
        back = closed_curtain([.07, .06, .07], t, 64 * S, sway=.5) * .9
        img = back * spotlight(W / 2, H * .5, W * .35, H * .45, .18, .55)[..., None]
        # two spotlight beams sweeping slowly from the top
        beams = np.zeros((H, W), np.float32)
        for i, (x0, ph) in enumerate(((W * .32, 0), (W * .68, .5))):
            tx = W / 2 + W * .16 * np.sin(TAU * (t + ph))
            dx, dy = tx - x0, FLOOR_Y + 30 * S
            L = np.hypot(dx, dy); ax, ay = dx / L, dy / L
            along = (xx - x0) * ax + yy * ay; perp = (xx - x0) * ay - yy * ax
            wdt = 18 * S + along * .17
            beams += np.exp(-(perp / wdt) ** 2) * np.clip(along / L, 0, 1) ** .7 * (along > 0)
            pool = np.exp(-(((xx - tx) / (W * .10)) ** 2 + ((yy - (FLOOR_Y + 40 * S)) / (40 * S)) ** 2))
            beams += pool * .8
        img = img + (np.array([1, .9, .7], np.float32) * (beams * .24)[..., None])
        img = np.where((yy >= FLOOR_Y)[..., None], floor(t, W / 2, (1, .85, .6), (.05, .04, .04)) + np.array([1, .9, .7], np.float32) * (beams * .12)[..., None], img)
        sr, sm = side_curtains(col, t)
        sr = sr * (.85 + .4 * np.exp(-((yy - H * .4) / (H * .5)) ** 2))[..., None]
        img = img * (1 - sm[..., None]) + sr * sm[..., None]
        vr, vm = valance(col, t, nsw)
        img = img * (1 - vm[..., None]) + vr * vm[..., None]
        # floating gold dust
        g = np.zeros_like(img)
        x = px + pA * np.sin(TAU * pk * t + pp); y = py + pA * .7 * np.cos(TAU * pk * t + pp)
        tw = (.45 + .55 * np.sin(TAU * 2 * t + pp * 3) ** 2) * pa
        splat(g, x, y, np.tile(GOLD_HI, (n, 1)), tw)
        img += glowify(g, 1.4, 4.5, 13) * .75
        yield np.clip(tone(img, 1.6), 0, 1)

# ---------------------------------------------------------------- 3. emerald and gold stage, falling glitter
def emerald_gold():
    rng = np.random.default_rng(103)
    col = [.012, .16, .085]
    nsw = 5 if not VERT else 3
    n = 260 if not VERT else 300
    x0 = rng.uniform(0, W, n); y0 = rng.uniform(0, 1, n); s = rng.uniform(1.0, 2.6, n)
    sw = rng.uniform(8, 30, n) * S; sp = rng.uniform(0, TAU, n); tk = rng.integers(2, 5, n)
    pal = np.array([[1, .80, .38], [1, .92, .62], [1, .70, .28]], np.float32); pc = pal[rng.integers(0, 3, n)]
    for f in range(N):
        t = f / N
        back = closed_curtain([.01, .085, .05], t, 64 * S, sway=.5)
        img = back * spotlight(W / 2, H * .50, W * (.22 if not VERT else .38), H * (.36 if not VERT else .26), .25, 1.7)[..., None]
        img = np.where((yy >= FLOOR_Y)[..., None], floor(t, W / 2, (1, .85, .55), (.10, .07, .04)), img)
        sr, sm = side_curtains(col, t)
        img = img * (1 - sm[..., None]) + sr * sm[..., None]
        vr, vm = valance(col, t, nsw)
        img = img * (1 - vm[..., None]) + vr * vm[..., None]
        # falling gold glitter: each piece falls one screen height per loop, twinkling as it turns
        g = np.zeros_like(img)
        y = ((y0 + t) % 1) * (H + 40) - 20; x = x0 + sw * np.sin(TAU * t * 2 + sp)
        tw = (.25 + .75 * np.abs(np.sin(TAU * tk * t + sp))) * s
        splat(g, x, y, pc, tw)
        img += glowify(g, 1.3, 4, 12) * .55
        yield np.clip(tone(img, 1.55), 0, 1)

# ---------------------------------------------------------------- curtain only: full frame, big pleats
def full_curtain(col, seed):
    """velvet filling the whole frame with wide, deep pleats; sways from the top, soft light drifts across"""
    rng = np.random.default_rng(seed)
    P = 240 * S
    ny = yy / H
    ph = rng.uniform(0, TAU, 3)
    for f in range(N):
        t = f / N
        sw = .13 * ny ** 1.5 * np.sin(TAU * t + xx / W * 2.4 + ny * 1.1 + ph[0])
        u = (xx / P + .30 * np.sin(xx / (P * 2.3) + ph[1]) + .18 * np.sin(xx / (P * 1.3) + ph[2])
             + .12 * np.sin(xx / (P * 4.7) + 1.0) + sw)
        c = .5 + .5 * np.cos(TAU * u)                             # round pleats: broad lit fronts, narrow deep creases
        front = c ** .55; crease = 1 - np.exp(-(c / .13) ** 2) * .72
        side = .5 + .5 * np.sin(TAU * u)                          # light comes a little from one side
        colv = np.asarray(col, np.float32); hi = np.clip(colv * 1.7 + .05, 0, 1)
        sh = (.08 + .92 * front * (.75 + .25 * side)) * crease
        img = colv * sh[..., None] + hi * (.28 * c ** 6 * side)[..., None]
        img = img * nap()[..., None]
        lx = W * (.5 + .22 * np.sin(TAU * t))
        light = .80 + .65 * np.exp(-(((xx - lx) / (W * .55)) ** 2 + ((yy - H * .38) / (H * .75)) ** 2))
        light *= .82 + .18 * (1 - ny)                              # a little darker toward the floor
        img = img * light[..., None]
        yield np.clip(tone(img, 1.5), 0, 1)

def soft_curtain(col, seed):
    """bright curtain with wide, shallow pleats (low contrast), good behind text and logos"""
    rng = np.random.default_rng(seed)
    P = 175 * S
    ny = yy / H
    ph = rng.uniform(0, TAU, 3)
    colv = np.asarray(col, np.float32); hi = np.clip(colv * 1.25 + .06, 0, 1)
    for f in range(N):
        t = f / N
        sw = .07 * ny ** 1.5 * np.sin(TAU * t + xx / W * 2.4 + ny * 1.1 + ph[0])
        u = xx / P + .22 * np.sin(xx / (P * 2.3) + ph[1]) + .14 * np.sin(xx / (P * 1.3) + ph[2]) + .10 * np.sin(xx / (P * 5.1) + 2.0) + sw
        c = .5 + .5 * np.cos(TAU * u)
        side = .5 + .5 * np.sin(TAU * u)
        sh = .78 + .16 * c + .06 * side                             # shallow: the folds only shade a little
        img = colv * sh[..., None] + hi * (.05 * c ** 2)[..., None]
        img = img * (1 + .02 * (nap() - 1) / .045)[..., None]
        lx = W * (.5 + .2 * np.sin(TAU * t))
        light = .90 + .14 * np.exp(-(((xx - lx) / (W * .6)) ** 2 + ((yy - H * .4) / (H * .8)) ** 2))
        img = img * (light * (.94 + .06 * (1 - ny)))[..., None]
        yield np.clip(img, 0, 1)

def maroon_soft(): return soft_curtain([.38, .065, .12], 211)
def green_soft(): return soft_curtain([.06, .25, .16], 212)
def blue_soft(): return soft_curtain([.09, .15, .36], 213)

def maroon_curtain(): return full_curtain([.30, .018, .05], 201)
def green_curtain(): return full_curtain([.012, .16, .085], 202)
def blue_curtain(): return full_curtain([.02, .05, .26], 203)

C = {'maroon-soft-curtain-loop': maroon_soft, 'green-soft-curtain-loop': green_soft, 'blue-soft-curtain-loop': blue_soft,
     'maroon-velvet-curtain-loop': maroon_curtain,
     'emerald-green-velvet-curtain-loop': green_curtain,
     'royal-blue-velvet-curtain-loop': blue_curtain,
     'maroon-velvet-stage-curtain-loop': maroon,
     'black-gold-stage-spotlights-loop': black_gold,
     'emerald-gold-stage-glitter-loop': emerald_gold}

if __name__ == '__main__':
    if sys.argv[1] == '--still':
        name, fr = sys.argv[2], int(sys.argv[3])
        for i, img in enumerate(C[name]()):
            if i == fr:
                Image.fromarray((np.clip(img, 0, 1) ** (1 / 1.1) * 255).astype(np.uint8)).save(f'{name}{"-9x16" if VERT else ""}-f{fr}.png'); break
        sys.exit()
    for name in sys.argv[1:]:
        key = name[:-5] if name.endswith('-9x16') else name
        if name.endswith('-9x16') != VERT: sys.exit(f'{name}: 9x16 names need CLIP_VERT=1 (and only they do)')
        encode(name, C[key]())
        print('done', name, flush=True)
