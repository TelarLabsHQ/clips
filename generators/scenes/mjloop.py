"""Turn short Midjourney video clips (832x464, 24 fps, ~5 s) into longer, smoother Telar Clips loops at 1920x1080, 30 fps.
  blend: still camera. Slowed to 0.8x; the last second is cross-faded into the start, so motion keeps going forward. Two loops per file.
  pingpong: moving camera. Eases forward to the end and glides back (cosine time curve), so the turnarounds are gentle.
Usage: python3 mjloop.py <src.mp4> <out.mp4> blend|pingpong [seconds]"""
import sys, subprocess, numpy as np

import os
CROP = os.environ.get('MJCROP', '824:464')          # w:h[:x:y], e.g. 746:420:43:22 to cut letterbox bars
SW, SH = map(int, CROP.split(':')[:2]); FPS_IN, OUT_FPS = 48, 30

def frames(src):
    vf = f'crop={CROP},minterpolate=fps={FPS_IN}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1'
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, SH, SW, 3)

def sampler(F):
    n = len(F)
    def at(s):                                  # s = source time in seconds, linear blend between neighbors
        x = min(max(s * FPS_IN, 0), n - 1); i = int(x); f = x - i
        if f < 1e-3 or i >= n - 1: return F[i].astype(np.float32)
        return F[i] * (1 - f) + F[i + 1] * f
    return at, (n - 1) / FPS_IN

def blend(F, speed=.8, fade=1.0, loops=2):
    at, D = sampler(F); T = (D - fade) / speed; N = int(round(T * OUT_FPS))
    for _ in range(loops):                      # frames are produced one at a time to keep memory low
        for k in range(N):
            s = k / N * (D - fade)
            if s < fade:
                w = s / fade; w = w * w * (3 - 2 * w)  # smoothstep
                yield at(s + D - fade) * (1 - w) + at(s) * w
            else: yield at(s)

def pingpong(F, T=14.0):
    at, D = sampler(F); N = int(round(T * OUT_FPS))
    for k in range(N): yield at((1 - np.cos(2 * np.pi * k / N)) / 2 * D)

def write(out, seq):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{SW}x{SH}', '-r', str(OUT_FPS), '-i', '-',
                          '-vf', 'scale=1920:1080:flags=lanczos,unsharp=5:5:0.55:5:5:0', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                          '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out + '.part.mp4'], stdin=subprocess.PIPE)
    for fr in seq: p.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: sys.exit('encode failed')
    import os; os.replace(out + '.part.mp4', out)

if __name__ == '__main__':
    src, out, mode = sys.argv[1:4]
    F = frames(src)
    seq = blend(F) if mode == 'blend' else pingpong(F, float(sys.argv[4]) if len(sys.argv) > 4 else 14.0)
    write(out, seq)
    print('done', out, flush=True)
