"""Bring a still illustration to life as a seamless loop (no camera cut, no reverse):
twinkling stars, flickering warm lights with soft bloom, drifting particles, and a slow zoom in and back out.
Usage: python3 stillmotion.py <preset> <image> <out.mp4> [--still FRAME]"""
import sys, math, subprocess
import numpy as np, cv2
from PIL import Image

W, H, FPS, SECS = 1920, 1080, 30, 10
N = FPS * SECS
TAU = 2 * math.pi

def load(path):
    a = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(a, (0, 0), 1.2)
    return np.clip(a + .35 * (a - blur), 0, 1)                      # light sharpening after the upscale

def phase_field(seed, sigma):
    """smooth random phase in 0..2pi: nearby pixels flicker together, distant ones on their own"""
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (H, W)).astype(np.float32)
    n = cv2.GaussianBlur(n, (0, 0), sigma); n = (n - n.min()) / (n.max() - n.min() + 1e-6)
    return (n * TAU * 3) % TAU

def luma(a): return a @ np.array([.299, .587, .114], np.float32)

def warm_light_mask(a, lo=.62, hi=.92):
    """bright, warm (yellow-orange) pixels: candle flames, lanterns, glowing straw"""
    L = luma(a); warm = np.clip((a[..., 0] - a[..., 2]) * 3, 0, 1)
    return np.clip((L - lo) / (hi - lo), 0, 1) * warm

def star_points(a, box, thresh=.55, maxn=220, seed=0):
    """small bright dots in the sky area -> list of (x, y)"""
    x0, y0, x1, y1 = [int(v) for v in box]
    L = luma(a[y0:y1, x0:x1])
    loc = (L == cv2.dilate(L, np.ones((7, 7), np.uint8))) & (L > thresh) & (L - cv2.GaussianBlur(L, (0, 0), 6) > .12)
    ys, xs = np.nonzero(loc)
    pts = list(zip(xs + x0, ys + y0))
    rng = np.random.default_rng(seed); rng.shuffle(pts)
    return pts[:maxn]

def add_glow(img, x, y, r, col, a):
    x0, x1, y0, y1 = int(max(0, x - 4 * r)), int(min(W, x + 4 * r + 1)), int(max(0, y - 4 * r)), int(min(H, y + 4 * r + 1))
    if x0 >= x1 or y0 >= y1: return
    gx, gy = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
    d2 = ((gx - x) ** 2 + (gy - y) ** 2) / (r * r)
    img[y0:y1, x0:x1] += (np.exp(-d2) * a)[..., None] * np.asarray(col, np.float32)

def star_rays(img, x, y, t, size, col=(1, .92, .7), k=1):
    """a soft 4-point star with a slow pulse (k pulses per loop)"""
    p = .85 + .15 * math.sin(TAU * k * t)
    x0, x1, y0, y1 = int(max(0, x - size)), int(min(W, x + size)), int(max(0, y - size)), int(min(H, y + size))
    gx, gy = np.meshgrid(np.arange(x0, x1, dtype=np.float32) - x, np.arange(y0, y1, dtype=np.float32) - y)
    r = np.sqrt(gx * gx + gy * gy) + 1
    rays = (np.exp(-(gx / 2.2) ** 2) * np.exp(-np.abs(gy) / (size * .45)) + np.exp(-(gy / 2.2) ** 2) * np.exp(-np.abs(gx) / (size * .32))) * .9
    core = np.exp(-(r / 6) ** 2) * 1.2 + np.exp(-r / 26) * .5
    img[y0:y1, x0:x1] += ((rays + core) * p)[..., None] * np.asarray(col, np.float32)

def zoom(img, t, amt=.03, cx=.5, cy=.5):
    """zoom in and back out once per loop (no cut, no reverse in the picture's own motion)"""
    s = 1 + amt * (1 - math.cos(TAU * t)) / 2
    M = np.float32([[s, 0, (1 - s) * W * cx], [0, s, (1 - s) * H * cy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

class Particles:
    """loop-safe particles: each moves a whole number of wraps per loop"""
    def __init__(self, n, seed, box, vx, vy, size, col, bright, sway=6):
        rng = np.random.default_rng(seed)
        self.x0 = rng.uniform(box[0], box[2], n); self.y0 = rng.uniform(box[1], box[3], n)
        self.box = box; self.vx = vx; self.vy = vy                      # wraps per loop (integers)
        self.r = rng.uniform(*size, n); self.ph = rng.uniform(0, TAU, n); self.tw = rng.integers(1, 4, n)
        self.col = col; self.b = bright; self.sw = sway
    def draw(self, img, t):
        bw, bh = self.box[2] - self.box[0], self.box[3] - self.box[1]
        xs = self.box[0] + (self.x0 - self.box[0] + self.vx * bw * t + self.sw * np.sin(TAU * t + self.ph)) % bw
        ys = self.box[1] + (self.y0 - self.box[1] + self.vy * bh * t + self.sw * np.cos(TAU * t + self.ph)) % bh
        a = self.b * (.55 + .45 * np.sin(TAU * self.tw * t + self.ph))
        for x, y, r, aa in zip(xs, ys, self.r, a): add_glow(img, x, y, r, self.col, aa)

# ---------------------------------------------------------------- presets (coordinates in 1456 x 816 source pixels)
S = W / 1456

def nativity(a):
    stars = star_points(a, (0, 0, W, H * .55), .45, 260, 1)
    sph = np.random.default_rng(2).uniform(0, TAU, len(stars)); sk = np.random.default_rng(3).integers(1, 4, len(stars))
    light = warm_light_mask(a, .55, .9)
    lightb = cv2.GaussianBlur(light, (0, 0), 18)
    ph = phase_field(4, 30 * S)
    dust = Particles(40, 5, (440 * S, 430 * S, 900 * S, 700 * S), 0, -1, (1.2, 2.6), (1, .85, .55), .35, 10)
    for f in range(N):
        t = f / N; img = a.copy()
        flick = 1 + .07 * np.sin(TAU * 3 * t + ph) + .04 * np.sin(TAU * 5 * t + ph * 1.7)
        img = img * (1 + light[..., None] * (flick[..., None] - 1) * 1.6)
        img = img + lightb[..., None] * np.array([1, .7, .3], np.float32) * (.10 + .05 * np.sin(TAU * 2 * t + ph))[..., None]
        for (x, y), p, k in zip(stars, sph, sk):
            s = max(0., math.sin(TAU * k * t + p)) ** 2
            if s > .05: add_glow(img, x, y, 2.4 * S, (1, .95, .75), .55 * s)
        star_rays(img, 748 * S, 75 * S, t, 70 * S, k=2)
        dust.draw(img, t)
        yield zoom(np.clip(img, 0, 1), t, .03, .5, .62)

def wisemen(a):
    stars = star_points(a, (0, 0, W, H * .52), .5, 300, 11)
    sph = np.random.default_rng(12).uniform(0, TAU, len(stars)); sk = np.random.default_rng(13).integers(1, 4, len(stars))
    town = warm_light_mask(a, .35, .7) * (np.mgrid[0:H, 0:W][1] < 800 * S) * (np.mgrid[0:H, 0:W][0] > 420 * S)
    ph = phase_field(14, 4 * S)
    sand = Particles(160, 15, (0, 560 * S, W, H), 2, 0, (.8, 1.8), (1, .82, .6), .22, 5)
    for f in range(N):
        t = f / N; img = a.copy()
        img = img + town[..., None] * np.array([1, .8, .4], np.float32) * (.25 * np.maximum(0, np.sin(TAU * 2 * t + ph)))[..., None]
        for (x, y), p, k in zip(stars, sph, sk):
            s = max(0., math.sin(TAU * k * t + p)) ** 2
            if s > .05: add_glow(img, x, y, 2.2 * S, (.85, .92, 1), .55 * s)
        star_rays(img, 670 * S, 205 * S, t, 85 * S, col=(.85, .95, 1), k=2)
        sand.draw(img, t)
        yield zoom(np.clip(img, 0, 1), t, .03, .62, .55)

def candlelight(a):
    flames = warm_light_mask(a, .78, .97)
    ph = phase_field(21, 3 * S)                                       # each little flame on its own rhythm
    glowb = cv2.GaussianBlur(flames, (0, 0), 14)
    tree = np.zeros((H, W), np.float32); x0, y0, x1, y1 = [int(v * S) for v in (440, 200, 630, 500)]
    tree[y0:y1, x0:x1] = warm_light_mask(a, .5, .85)[y0:y1, x0:x1]
    tph = phase_field(22, 1.5 * S)
    motes = Particles(90, 23, (0, 0, W, H * .8), 0, -1, (1, 2.4), (1, .88, .6), .25, 14)
    for f in range(N):
        t = f / N; img = a.copy()
        fl = 1 + .16 * np.sin(TAU * 4 * t + ph) + .08 * np.sin(TAU * 7 * t + ph * 2.3)
        img = img * (1 + flames[..., None] * (fl[..., None] - 1))
        img = img + glowb[..., None] * np.array([1, .72, .32], np.float32) * (.22 + .10 * np.sin(TAU * 4 * t + ph))[..., None]
        img = img + tree[..., None] * np.array([1, .85, .5], np.float32) * (.35 * np.maximum(0, np.sin(TAU * 3 * t + tph)) ** 2)[..., None]
        motes.draw(img, t)
        yield zoom(np.clip(img, 0, 1), t, .03, .5, .45)

P = {'nativity': nativity, 'wisemen': wisemen, 'candlelight': candlelight}

if __name__ == '__main__':
    preset, src, out = sys.argv[1:4]
    a = load(src); gen = P[preset](a)
    if '--still' in sys.argv:
        k = int(sys.argv[sys.argv.index('--still') + 1])
        for i, fr in enumerate(gen):
            if i == k: Image.fromarray((fr * 255).astype(np.uint8)).save(out); break
        sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i, fr in enumerate(gen):
        b = (fr * 255).astype(np.uint8); p.stdin.write(b.tobytes())
        if i == N // 3: Image.fromarray(b).save(out.replace('.mp4', '-poster.jpg'), quality=90)
    p.stdin.close(); p.wait(); print('done', out)
