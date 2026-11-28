import sys, os, json, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lock
from lock import timg, tw, text, ctext, box, OUT, CRM, GRY, GRN, RED, YEL
from t3d import *
lock.G['+'] = "00000 00100 00100 11111 00100 00100 00000".split()
W, H, FPS, S = 270, 480, 30, 4
ORG = (236, 116, 48)
BG = lock.make_bg()
LAB = {}
for fn in os.listdir('.'):
    if fn.startswith('labels_'): LAB.update({int(k): v for k, v in json.load(open(fn)).items()})

BGB = np.asarray(BG.resize((W * S, H * S), Image.NEAREST))
def stylize(rgba):
    a = np.asarray(rgba).astype(np.int16)
    rgb, al = a[..., :3].copy(), a[..., 3] > 110
    lum = rgb.mean(axis=2)
    edge = np.zeros(al.shape, bool)
    for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        sl = np.roll(lum, (dy, dx), (0, 1)); sa = np.roll(al, (dy, dx), (0, 1))
        edge |= al & ~sa
        edge |= (lum - sl > 70) & al
    e2 = edge.copy()
    for dy, dx in ((1, 0), (0, 1), (1, 1)): e2 |= np.roll(edge, (dy, dx), (0, 1))
    e2 &= al
    rgb[e2] = (rgb[e2] * 0.18).astype(np.int16)
    out = BGB.copy(); out[al] = np.clip(rgb[al], 0, 255)
    return Image.fromarray(out.astype(np.uint8))

def overlay(big, t, f):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); sc = scene_of(t); s0 = SCENES[sc][0]; p = theta(t) % 720
    # labels
    if f in LAB:
        for lt, s, anc, (ox, oy) in LABELS:
            if t >= lt and s in LAB[f]:
                ax, ay = LAB[f][s]; b = int(-4 * math.sin(min(1, (t - lt) / 0.25) * math.pi))
                w = tw(s); lx = int(min(max(ax + ox - w // 2, 4), W - w - 4)); ly = int(min(max(ay + oy, 126), 372)) + b
                d.line([lx + w // 2, ly + (9 if ay > ly else -1), ax, ay], fill=CRM); d.rectangle([ax - 1, ay - 1, ax + 1, ay + 1], fill=CRM)
                box(d, lx - 3, ly - 3, lx + w + 2, ly + 9, (26, 30, 60), (60, 66, 110), None, CRM)
                text(im, lx, ly, s, CRM, 1, None)
    # HUD
    if sc == 0: sp = "PAUSED"
    elif sc < 5: sp = "SLOW-MO 120x"
    else:
        fct = int(round(120 * (1 - ease((t - 24.8) / 4.7)))); sp = "REAL SPEED" if fct <= 1 else "SLOW-MO %dx" % fct
    box(d, 6, 8, 96, 24, (240, 200, 80), (255, 236, 150), (170, 130, 40)); ctext(im, 51, 13, sp, OUT, 1, None)
    st = int(p // 180) + 1
    if 1 <= sc <= 4: st = sc
    box(d, 6, 28, 96, 44, (28, 44, 30), None, None, (120, 140, 120)); ctext(im, 51, 33, "READY" if sc == 0 else "STROKE %d/4" % st, GRN, 1, None)
    text(im, 6, 49, "@HOWTHINGSWORK.PX", GRY, 1, None)
    for i in range(4):
        on = sc > 0 and st == i + 1; x = 104 + i * 20
        box(d, x, 16, x + 14, 32, ORG if on else (50, 54, 80), (255, 190, 120) if on else None, None)
        ctext(im, x + 8, 21, str(i + 1), OUT if on else GRY, 1, None)
    r_ = rpm(t); gx, gy, gr = 226, 44, 30; red = r_ > 6000 and int(t * 10) % 2 == 0
    d.pieslice([gx - gr, gy - gr, gx + gr, gy + gr], 180, 360, fill=(60, 20, 24) if red else (24, 26, 44), outline=OUT)
    d.arc([gx - gr + 2, gy - gr + 2, gx + gr - 2, gy + gr - 2], 180 + 180 * 6500 / 8000, 360, fill=RED, width=3)
    for k in range(9):
        an = math.radians(180 + 180 * k / 8)
        d.line([gx + (gr - 7) * math.cos(an), gy + (gr - 7) * math.sin(an), gx + (gr - 3) * math.cos(an), gy + (gr - 3) * math.sin(an)], fill=CRM)
    jit = 60 * math.sin(t * 50) if sc == 5 else 20 * math.sin(t * 9)
    an = math.radians(180 + 180 * min(8000, r_ + jit) / 8000)
    d.line([gx, gy, gx + (gr - 5) * math.cos(an), gy + (gr - 5) * math.sin(an)], fill=ORG, width=2)
    d.ellipse([gx - 3, gy - 3, gx + 3, gy + 3], fill=CRM, outline=OUT)
    ctext(im, gx, 48, "RPM %04d" % int(r_), CRM, 1)
    # banner
    title, sub, cap = TITLES[sc]
    k = (t - s0) * FPS; off = int(-50 * (1 - ease(k / 8)))
    box(d, 36, 64 + off, 264, 86 + off, CRM, (255, 250, 230), (190, 170, 120)); ctext(im, 150, 68 + off, title, OUT, 2, None)
    d.ellipse([10, 63 + off, 34, 87 + off], fill=OUT); d.ellipse([11, 64 + off, 33, 86 + off], fill=ORG)
    ctext(im, 23, 68 + off, "?" if sc == 0 else ("!" if sc == 5 else str(sc)), CRM, 2)
    sw = tw(sub); box(d, 135 - sw // 2 - 5, 90 + off, 135 + sw // 2 + 5, 103 + off, (200, 62, 52), None, None)
    ctext(im, 135, 93 + off, sub, CRM, 1, None)
    if t - s0 > 0.4:
        cw = tw(cap); d.rectangle([135 - cw // 2 - 4, 106, 135 + cw // 2 + 4, 117], fill=(14, 16, 36))
        ctext(im, 135, 108, cap, (210, 214, 240), 1)
    # pops
    for pt0, word, col in POPS:
        if pt0 <= t < pt0 + 0.9:
            u = (t - pt0) / 0.9; sc_ = 4 if u < 0.12 else 3
            img = timg(word, col, sc_); sh = timg(word, OUT, sc_)
            c = Image.new('RGBA', (img.width + 6, img.height + 6), (0, 0, 0, 0)); c.paste(sh, (3, 3), sh); c.paste(img, (0, 0), img)
            c = c.rotate(8 * math.sin(pt0 * 3), resample=Image.NEAREST, expand=True)
            y = 330 - int(10 * math.sin(min(1, u * 4) * math.pi / 2))
            im.paste(c, (135 - c.width // 2, y - c.height // 2), c)
    up = im.resize((W * S, H * S), Image.NEAREST); big.paste(up, (0, 0), up)
    if 15.72 <= t < 16.1:
        big = Image.blend(big, Image.new('RGB', big.size, (255, 230, 170)), 0.6 * (1 - (t - 15.72) / 0.38))
    return big

def render():
    n = int(DUR * FPS)
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W*S}x{H*S}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', 'v3d.tmp.mp4'], stdin=subprocess.PIPE)
    for f in range(n):
        im = stylize(Image.open(f'frames2/f{f:04d}.png').convert('RGBA'))
        pr.stdin.write(overlay(im, f / FPS, f).tobytes())
    pr.stdin.close()
    if pr.wait() == 0: os.replace('v3d.tmp.mp4', 'v3d.mp4')

SR = 44100
def sq(f, n, duty=0.5): return np.where((np.arange(n) * f / SR) % 1 < duty, 1.0, -1.0)
def tri(f, n): ph = (np.arange(n) * f / SR) % 1; return 4 * np.abs(ph - 0.5) - 1
def envd(n, d): return np.exp(-np.arange(n) / (d * SR))
def lp(x, a):
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)

def audio():
    N = int(DUR * SR); mix = np.zeros(N); rng = np.random.default_rng(2)
    def add(t, sig, v):
        i = int(t * SR); sig = sig[:max(0, N - i)]; mix[i:i + len(sig)] += v * sig
    beat = 60 / 140; notes = [110, 87.31, 130.81, 98.0]; t = 0.0; k = 0
    while t < DUR:
        r = notes[int(t / (beat * 4)) % 4]; n8 = int(beat / 2 * SR)
        add(t, sq(r, n8) * envd(n8, 0.1), 0.05); add(t, tri(r * 4 * 2 ** ([0, 7, 12, 7][k % 4] / 12), n8) * envd(n8, 0.05), 0.03)
        if k % 2 == 0:
            n = int(0.12 * SR); fr = 120 * np.exp(-np.arange(n) / (0.03 * SR)) + 45
            add(t, np.sin(2 * np.pi * np.cumsum(fr) / SR) * envd(n, 0.05), 0.12)
        t += beat / 2; k += 1
    def whoosh(t0, dur, v=0.4):
        n = int(dur * SR); add(t0, lp(rng.uniform(-1, 1, n), 0.15) * np.sin(np.linspace(0, np.pi, n)) ** 2, v)
    for a, _ in SCENES:
        for j, fr in enumerate([523, 659, 784]):
            n = int(0.06 * SR); add(a + j * 0.05, sq(fr, n, 0.25) * envd(n, 0.04), 0.08)
    for lt, *_ in LABELS:
        n = int(0.07 * SR); add(lt, sq(988, n, 0.25) * envd(n, 0.03), 0.07)
    for pt0, *_ in POPS:
        n = int(0.15 * SR); fr = np.linspace(400, 1200, n); add(pt0, np.sign(np.sin(2 * np.pi * np.cumsum(fr) / SR)) * envd(n, 0.08), 0.06)
    whoosh(0.0, 3.6, 0.3); whoosh(3.2, 1.0, 0.35); whoosh(6.0, 0.9); whoosh(6.9, 1.4, 0.5); whoosh(8.3, 1.3)
    whoosh(11.0, 0.7); whoosh(14.2, 0.8); whoosh(15.75, 0.85, 0.5); whoosh(20.0, 1.0); whoosh(21.4, 1.8, 0.5); whoosh(23.2, 1.3)
    n = int(3.2 * SR); fr = np.linspace(80, 260, n); add(11.4, np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.linspace(0.2, 1, n) * 0.5, 0.25)
    n = int(0.32 * SR); add(15.4, rng.uniform(-1, 1, n) * (rng.random(n) < 0.08) * envd(n, 0.1), 0.5)
    n = int(1.4 * SR); fr = 90 * np.exp(-np.arange(n) / (0.15 * SR)) + 35
    add(15.72, np.sin(2 * np.pi * np.cumsum(fr) / SR) * envd(n, 0.35) + lp(rng.uniform(-1, 1, n), 0.25) * envd(n, 0.25) * 1.2, 0.9)
    tt = 24.5; prev = theta(tt)
    while tt < DUR:
        th = theta(tt)
        if math.floor((prev - 360) / 720) != math.floor((th - 360) / 720):
            n = int(0.09 * SR); fr = 70 * np.exp(-np.arange(n) / (0.02 * SR)) + 40
            add(tt, (np.sin(2 * np.pi * np.cumsum(fr) / SR) + rng.uniform(-1, 1, n) * 0.6) * envd(n, 0.03), 0.5)
        prev = th; tt += 1 / 600
    i0 = int(24.8 * SR); n = N - i0; tv = 24.8 + np.arange(n) / SR
    ramp = np.clip((tv - 24.8) / 4.7, 0, 1); ramp = ramp * ramp * (3 - 2 * ramp)
    ph = np.cumsum(35 + 140 * ramp) / SR
    roar = (2 * (ph % 1) - 1 + 0.5 * np.sign(np.sin(2 * np.pi * ph * 2))) * ramp
    mix[i0:] += 0.35 * lp(roar + lp(rng.uniform(-1, 1, n), 0.2) * 0.4 * ramp, 0.25)
    mix /= np.max(np.abs(mix)) / 0.89
    with wave.open('a3d.wav', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())

if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'audio': audio()
    elif c == 'render': render()
    elif c == 'preview':
        fs = [int(x) for x in sys.argv[2:]]; m = Image.new('RGB', (W * S * len(fs), H * S))
        for i, f in enumerate(fs): m.paste(overlay(stylize(Image.open(f'frames2/f{f:04d}.png').convert('RGBA')), f / FPS, f), (i * W * S, 0))
        m.save('cprev_full.png'); m.resize((m.width // 4, m.height // 4)).save('cprev.png')
