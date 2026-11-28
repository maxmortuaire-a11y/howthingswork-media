import numpy as np, math, subprocess, os, sys, wave
from PIL import Image, ImageDraw
from functools import lru_cache

W, H, FPS, S = 270, 480, 30, 4
DUR = 31.0
OUT = (8, 8, 16)

G = {
'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
'C':"01110 10001 10000 10000 10000 10001 01110",'D':"11110 10001 10001 10001 10001 10001 11110",
'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
'G':"01110 10001 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
'I':"01110 00100 00100 00100 00100 00100 01110",'J':"00111 00010 00010 00010 00010 10010 01100",
'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 10001 11001 10101 10011 10001 10001",
'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
'Q':"01110 10001 10001 10001 10101 10010 01101",'R':"11110 10001 10001 11110 10100 10010 10001",
'S':"01111 10000 10000 01110 00001 00001 11110",'T':"11111 00100 00100 00100 00100 00100 00100",
'U':"10001 10001 10001 10001 10001 10001 01110",'V':"10001 10001 10001 10001 10001 01010 00100",
'W':"10001 10001 10001 10101 10101 10101 01010",'X':"10001 10001 01010 00100 01010 10001 10001",
'Y':"10001 10001 01010 00100 00100 00100 00100",'Z':"11111 00001 00010 00100 01000 10000 11111",
'0':"01110 10001 10011 10101 11001 10001 01110",'1':"00100 01100 00100 00100 00100 00100 01110",
'2':"01110 10001 00001 00010 00100 01000 11111",'3':"11111 00010 00100 00010 00001 10001 01110",
'4':"00010 00110 01010 10010 11111 00010 00010",'5':"11111 10000 11110 00001 00001 10001 01110",
'6':"00110 01000 10000 11110 10001 10001 01110",'7':"11111 00001 00010 00100 01000 01000 01000",
'8':"01110 10001 10001 01110 10001 10001 01110",'9':"01110 10001 10001 01111 00001 00010 01100",
'?':"01110 10001 00001 00010 00100 00000 00100",'!':"00100 00100 00100 00100 00100 00000 00100",
'.':"00000 00000 00000 00000 00000 01100 01100",':':"00000 01100 01100 00000 01100 01100 00000",
'/':"00001 00001 00010 00100 01000 10000 10000",'-':"00000 00000 00000 11111 00000 00000 00000",
'@':"01110 10001 10111 10101 10111 10000 01111",'_':"00000 00000 00000 00000 00000 00000 11111",
'=':"00000 00000 11111 00000 11111 00000 00000","'":"00100 00100 01000 00000 00000 00000 00000",
' ':"00000 00000 00000 00000 00000 00000 00000",'x':"00000 00000 10001 01010 00100 01010 10001",
}
G = {k: v.split() for k, v in G.items()}

@lru_cache(None)
def timg(s, color, sc):
    w = max(len(s) * 6 * sc - sc, 1)
    im = Image.new('RGBA', (w, 7 * sc), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for ci, ch in enumerate(s):
        for r, row in enumerate(G.get(ch, G[' '])):
            for c, b in enumerate(row):
                if b == '1':
                    x = ci * 6 * sc + c * sc; y = r * sc
                    d.rectangle([x, y, x + sc - 1, y + sc - 1], fill=color + (255,))
    return im

def tw(s, sc=1): return len(s) * 6 * sc - sc

def text(im, x, y, s, color, sc=1, shadow=OUT):
    x, y = int(x), int(y)
    if shadow:
        t = timg(s, shadow, sc); im.paste(t, (x + max(1, sc // 2), y + max(1, sc // 2)), t)
    t = timg(s, color, sc); im.paste(t, (x, y), t)

def ctext(im, cx, y, s, color, sc=1, shadow=OUT): text(im, cx - tw(s, sc) // 2, y, s, color, sc, shadow)

def box(d, x0, y0, x1, y1, base, light=None, dark=None, ol=OUT):
    d.rectangle([x0, y0, x1, y1], fill=ol)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=base)
    if light:
        d.line([x0 + 1, y0 + 1, x1 - 1, y0 + 1], fill=light); d.line([x0 + 1, y0 + 1, x0 + 1, y1 - 1], fill=light)
    if dark:
        d.line([x0 + 1, y1 - 1, x1 - 1, y1 - 1], fill=dark); d.line([x1 - 1, y0 + 1, x1 - 1, y1 - 1], fill=dark)

# palette
HOU = ((92, 100, 132), (140, 150, 184), (52, 58, 84))
BRA = ((150, 112, 52), (190, 150, 80), (96, 68, 28))
KEY = ((222, 182, 70), (252, 224, 132), (140, 104, 38))
KPN = ((204, 104, 72), (244, 156, 112), (122, 56, 40))
DPN = ((172, 178, 194), (228, 232, 242), (100, 106, 122))
HOLE = (22, 26, 46); SPR = (212, 216, 228)
YEL = (255, 212, 60); GRN = (92, 224, 122); RED = (234, 72, 72); CRM = (246, 232, 192); GRY = (150, 152, 182)

# geometry
HT, SH, PB = 120, 210, 282
KWT, KWB, KB, REST, CHT = 226, 274, 272, 258, 130
PX = [70, 105, 140, 175, 210]; LK = [20, 34, 26, 40, 30]; DRV = 36
RIGHT = [SH + l for l in LK]; WRONG = [230, 236, 236, 250, 228]
RIDGE, TIPY, KLEN, TIPF = 228, 266, 205, 232

def profile(h):
    pts = [(0, TIPY), (9, RIDGE)]
    for u, hh in sorted(zip([TIPF - x for x in PX], h)):
        pts += [(u - 7, RIDGE), (u - 2, hh), (u + 2, hh), (u + 7, RIDGE)]
    pts.append((KLEN, RIDGE))
    return np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)

PROF = {'R': profile(RIGHT), 'W': profile(WRONG)}

def surf(k, u): pu, py = PROF[k]; return float(np.interp(u, pu, py))

def bottoms(k, tip):
    out = []
    for x in PX:
        u = tip - x
        out.append(min(REST, surf(k, u)) if (k and 0 <= u <= KLEN) else REST)
    return out

def ease(a): a = min(max(a, 0.0), 1.0); return a * a * (3 - 2 * a)
def lerp(a, b, s): return a + (b - a) * s

SCENES = [(0, 6), (6, 11), (11, 18), (18, 25), (25, 31)]
TITLES = [("WHY WON'T IT TURN?", "5 PINS BLOCK IT", "SPRINGS PUSH PINS ACROSS THE GAP"),
          ("THE SHEAR LINE", "THE ONLY GAP THAT MATTERS", "THE PLUG SPINS ONLY IF THIS LINE IS CLEAR"),
          ("WRONG KEY?", "2 PINS OFF = NO TURN", "EACH CUT MUST LIFT ITS PIN EXACTLY"),
          ("THE RIGHT KEY", "EVERY GAP ON THE LINE", "ALL 5 GAPS MEET THE SHEAR LINE"),
          ("TURN!", "THE PLUG SPINS FREE", "WHAT SHOULD I OPEN NEXT?")]
LABELS = [  # scene, time, text, (lx,ly), anchor
    (0, 1.0, "HOUSING", (6, 104), (36, 126)),
    (0, 1.6, "SPRING", (222, 104), (210, 142)),
    (0, 2.2, "DRIVER PIN", (100, 104), (140, 205)),
    (0, 2.8, "KEY PIN", (40, 290), (70, 250)),
    (0, 3.4, "PLUG", (204, 290), (210, 279)),
    (1, 7.0, "SHEAR LINE", (100, 290), (125, 210)),
]

def state(t):
    s = dict(sc=0, key=None, tip=0.0, ang=0.0, jig=0.0, t=t)
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b or (i == 4 and t >= a): s['sc'] = i
    sc = s['sc']
    if sc == 0 and 3.5 <= t < 5.5: s['jig'] = 4 * math.sin(2 * math.pi * 4 * (t - 3.5))
    if sc == 2:
        s['key'] = 'W'
        s['tip'] = lerp(20, TIPF, ease((t - 11.3) / 3.2)) if t < 17.2 else lerp(TIPF, -10, ease((t - 17.2) / 0.8))
        if 15.0 <= t < 17.0: s['jig'] = 4 * math.sin(2 * math.pi * 4 * (t - 15.0))
    if sc == 3:
        s['key'] = 'R'; s['tip'] = lerp(20, TIPF, ease((t - 18.4) / 3.6))
    if sc == 4:
        s['key'] = 'R'; s['tip'] = TIPF; s['ang'] = 90 * ease((t - 25.6) / 1.4)
    s['bot'] = bottoms(s['key'], s['tip']) if s['key'] else [REST] * 5
    al = [abs(b - r) < 0.5 for b, r in zip(s['bot'], RIGHT)]
    if sc == 3: al = [a and t >= 22.0 + 0.18 * i for i, a in enumerate(al)]
    if sc == 4: al = [True] * 5
    s['al'] = al
    return s

def make_bg():
    im = Image.new('RGB', (W, H)); px = im.load()
    rng = np.random.default_rng(3)
    for y in range(H):
        k = y / H
        c1 = (int(14 + 8 * k), int(18 + 8 * k), int(42 + 14 * k)); c2 = (c1[0] + 4, c1[1] + 5, c1[2] + 9)
        for x in range(W):
            px[x, y] = c2 if ((x + y) % 2 == 0 and rng.random() < 0.35 * (1 - k)) else c1
    for _ in range(40):
        x, y = rng.integers(0, W), rng.integers(0, H); px[int(x), int(y)] = (60, 66, 110)
    return im
BG = make_bg()

def draw_pin_stack(d, x, bot, flash=None):
    kt = bot - LK[PX.index(x)]; dt = kt - DRV
    # spring
    n = 7; y0, y1 = CHT + 2, dt - 1
    pts = [(x, y0)] + [(x - 5 if i % 2 == 0 else x + 4, y0 + (y1 - y0) * (i + 0.5) / n) for i in range(n)] + [(x, y1)]
    d.line(pts, fill=SPR)
    # driver
    box(d, x - 6, dt, x + 6, kt - 1, *DPN)
    # key pin (pointed bottom)
    box(d, x - 6, kt, x + 6, bot - 3, *KPN)
    d.rectangle([x - 5, bot - 3, x + 5, bot - 2], fill=KPN[2]); d.rectangle([x - 3, bot - 1, x + 3, bot], fill=KPN[2])
    d.line([x - 6, bot - 2, x - 4, bot], fill=OUT); d.line([x + 6, bot - 2, x + 4, bot], fill=OUT)

def draw_key(d, k, tip):
    x0 = int(max(-40, tip - KLEN)); xe = int(tip)
    for x in range(x0, xe + 1):
        if x < 0 or x >= W: continue
        y = int(round(surf(k, tip - x)))
        d.line([x, y, x, KB], fill=KEY[0]); d.point((x, y), fill=KEY[1]); d.point((x, y - 1), fill=OUT)
        d.point((x, KB), fill=KEY[2]); d.point((x, KB + 1), fill=OUT)
    if xe < W and xe >= 0: d.line([xe + 1, int(surf(k, 0)), xe + 1, KB], fill=OUT)
    bx1 = int(tip - KLEN)
    if bx1 > -2:
        box(d, bx1 - 34, 232, bx1, 292, *KEY)
        d.ellipse([bx1 - 26, 254, bx1 - 14, 268], fill=(18, 22, 44), outline=OUT)

def rot(pts, cx, cy, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]

def draw_front(d, st):
    cx, cy = 135, 345
    aligned = all(st['al']); a = st['ang'] + st['jig']
    ring = RED if st['jig'] else (GRN if st['sc'] == 4 else OUT)
    d.ellipse([cx - 39, cy - 39, cx + 39, cy + 39], fill=ring)
    d.ellipse([cx - 37, cy - 37, cx + 37, cy + 37], fill=HOU[0]); d.arc([cx - 35, cy - 35, cx + 35, cy + 35], 180, 270, fill=HOU[1])
    d.rectangle([cx - 5, cy - 37, cx + 5, cy - 24], fill=HOLE)
    d.ellipse([cx - 25, cy - 25, cx + 25, cy + 25], fill=OUT)
    d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=BRA[0]); d.arc([cx - 22, cy - 22, cx + 22, cy + 22], 190, 280, fill=BRA[1])
    d.polygon(rot([(-5, -24), (5, -24), (5, -8), (-5, -8)], cx, cy, a), fill=HOLE)
    d.polygon(rot([(-3, -8), (3, -8), (3, 18), (-3, 18)], cx, cy, a), fill=HOLE)
    if st['key']:
        d.polygon(rot([(-2, -8), (2, -8), (2, 16), (-2, 16)], cx, cy, a), fill=KEY[0])
    kp = [(-4, -24), (4, -24), (4, -14), (-4, -14)] if aligned else [(-4, -18), (4, -18), (4, -9), (-4, -9)]
    d.polygon(rot(kp, cx, cy, a), fill=KPN[0], outline=OUT)
    db = cy - 25 if aligned else cy - 19
    box(d, cx - 4, cy - 36, cx + 4, db, *DPN)
    text_tag = ("OPEN", GRN) if st['sc'] == 4 and st['ang'] > 5 else ("LOCKED", RED)
    return text_tag

def frame(t):
    st = state(t); sc = st['sc']; s0 = SCENES[sc][0]
    im = BG.copy(); d = ImageDraw.Draw(im)
    # --- side view ---
    box(d, 30, HT, 242, PB + 8, *HOU)
    for x in PX: d.rectangle([x - 7, CHT, x + 7, SH - 1], fill=HOLE)
    pl = BRA
    if sc == 4 and 25.6 <= t < 27.2 and int(t * 10) % 2 == 0: pl = ((150, 220, 120), (200, 250, 170), (70, 140, 60))
    box(d, 30, SH, 238, PB, *pl)
    for x in PX: d.rectangle([x - 7, SH, x + 7, KWT], fill=HOLE)
    d.rectangle([31, KWT, 236, KWB], fill=HOLE)
    for x, b in zip(PX, st['bot']): draw_pin_stack(d, x, b)
    if st['key']: draw_key(d, st['key'], st['tip'])
    # shear line
    show, col = False, YEL
    if sc == 1: show = (t % 0.6) < 0.4
    if sc == 2 and t >= 14.5: show = True
    if sc == 3 and t >= 22.9: show, col = True, GRN
    if sc == 4: show, col = True, GRN
    if show:
        for x in range(31, 240, 6): d.line([x, SH - 1, x + 3, SH - 1], fill=col); d.line([x, SH, x + 3, SH], fill=col)
        if sc == 2:
            for x, ok in zip(PX, st['al']):
                if not ok:
                    d.line([x - 4, SH - 5, x + 4, SH + 3], fill=RED, width=2); d.line([x + 4, SH - 5, x - 4, SH + 3], fill=RED, width=2)
    # labels
    for lsc, lt, s, (lx, ly), (ax, ay) in LABELS:
        if lsc == sc and t >= lt:
            w = tw(s)
            mx = lx + w // 2; my = ly + 9 if ay > ly else ly - 1
            d.line([mx, my, ax, ay], fill=CRM); d.rectangle([ax - 1, ay - 1, ax + 1, ay + 1], fill=CRM)
            box(d, lx - 3, ly - 3, lx + w + 2, ly + 9, (26, 30, 60), (60, 66, 110), None, CRM)
            text(im, lx, ly, s, CRM, 1, None)
    # front view
    text(im, 8, 312, "FRONT", GRY); text(im, 8, 322, "VIEW", GRY)
    tag, tcol = draw_front(d, st)
    box(d, 186, 337, 186 + tw(tag) + 6, 351, tcol, None, None)
    text(im, 189, 341, tag, OUT, 1, None)
    # HUD
    box(d, 6, 12, 76, 30, (240, 200, 80), (255, 236, 150), (170, 130, 40))
    ctext(im, 41, 18, "STEP %d/5" % (sc + 1), OUT, 1, None)
    for i, ok in enumerate(st['al']):
        x = 96 + i * 16; box(d, x, 16, x + 10, 26, GRN if ok else RED, (255, 255, 255) if ok else (255, 150, 150), None)
    box(d, 182, 12, 264, 30, (28, 44, 30), None, None, (120, 140, 120))
    ctext(im, 223, 18, "PINS %d/5" % sum(st['al']), GRN, 1, None)
    text(im, 264 - tw("@HOWTHINGSWORK"), 34, "@HOWTHINGSWORK", GRY, 1, None)
    # banner
    title, sub, cap = TITLES[sc]
    k = (t - s0) * FPS; off = int(-50 * (1 - ease(k / 8)))
    box(d, 36, 46 + off, 264, 68 + off, CRM, (255, 250, 230), (190, 170, 120))
    ctext(im, 150, 50 + off, title, OUT, 2, None)
    d.ellipse([10, 45 + off, 34, 69 + off], fill=OUT); d.ellipse([11, 46 + off, 33, 68 + off], fill=(232, 112, 50))
    ctext(im, 22 + 1, 50 + off, str(sc + 1), CRM, 2)
    sw = tw(sub)
    box(d, 135 - sw // 2 - 5, 72 + off, 135 + sw // 2 + 5, 85 + off, (200, 62, 52), None, None)
    ctext(im, 135, 75 + off, sub, CRM, 1, None)
    if t - s0 > 0.4: ctext(im, 135, 92, cap, (200, 204, 230), 1)
    # stamp
    if sc == 4 and t >= 27.0:
        j = 2 if t < 27.15 else 0
        sw = tw("UNLOCKED!", 3)
        box(d, 135 - sw // 2 - 8 + j, 178 - j, 135 + sw // 2 + 8 + j, 206 - j, GRN, (180, 255, 190), (40, 130, 70))
        ctext(im, 135 + j, 182 - j, "UNLOCKED!", OUT, 3, None)
    return im

def render_scene(i):
    a, b = SCENES[i]; n = int(round((b - a) * FPS))
    tmp = f"scene{i}.tmp.mp4"
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W*S}x{H*S}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast',
                          '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for f in range(n):
        p.stdin.write(frame(a + f / FPS).resize((W * S, H * S), Image.NEAREST).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, f"scene{i}.mp4")

# ---------------- audio ----------------
SR = 44100
def sq(f, n, duty=0.5): return np.where((np.arange(n) * f / SR) % 1 < duty, 1.0, -1.0)
def tri(f, n): ph = (np.arange(n) * f / SR) % 1; return 4 * np.abs(ph - 0.5) - 1
def envd(n, d): return np.exp(-np.arange(n) / (d * SR))

def audio():
    N = int(DUR * SR); mix = np.zeros(N)
    def add(t, sig, v):
        i = int(t * SR); sig = sig[:max(0, N - i)]; mix[i:i + len(sig)] += v * sig
    # music
    notes = {'A': 110, 'F': 87.31, 'C': 130.81, 'G': 98.0}
    chords = {'A': [0, 3, 7, 12], 'F': [0, 4, 7, 12], 'C': [0, 4, 7, 12], 'G': [0, 4, 7, 12]}
    prog = 'AFCG'; beat = 0.5
    t = 0.0; k = 0
    while t < DUR:
        ch = prog[int(t / 2) % 4]; r = notes[ch]
        n8 = int(beat / 2 * SR)
        add(t, sq(r, n8) * envd(n8, 0.12), 0.05)
        for j in range(2):
            f = r * 4 * 2 ** (chords[ch][(k * 2 + j) % 4] / 12); n16 = int(beat / 4 * SR)
            add(t + j * beat / 4, tri(f, n16) * envd(n16, 0.06), 0.035)
        t += beat / 2; k += 1
    # scene whoosh
    for a, _ in SCENES:
        for j, f in enumerate([523, 659, 784]):
            n = int(0.06 * SR); add(a + j * 0.05, sq(f, n, 0.25) * envd(n, 0.04), 0.09)
    for lsc, lt, *_ in LABELS:
        n = int(0.07 * SR); add(lt, sq(988, n, 0.25) * envd(n, 0.03), 0.08)
    # pin ticks
    rng = np.random.default_rng(1)
    for a, b in [(11.0, 18.0), (18.0, 25.0)]:
        prev = None; acc = [0] * 5; tt = a
        while tt < b:
            bt = state(tt)['bot']
            if prev:
                for i in range(5):
                    acc[i] += abs(bt[i] - prev[i])
                    if acc[i] >= 5:
                        acc[i] = 0; n = int(0.025 * SR)
                        add(tt, (sq(700 + 90 * i, n, 0.3) * 0.6 + rng.uniform(-1, 1, n) * 0.4) * envd(n, 0.008), 0.12)
            prev = bt; tt += 1 / 240
    def clack(t, v=0.25):
        n = int(0.09 * SR); add(t, (np.sin(2 * np.pi * 140 * np.arange(n) / SR) + rng.uniform(-1, 1, n) * 0.5) * envd(n, 0.025), v)
    for s0 in (3.5, 15.0):
        for kk in range(16): clack(s0 + 0.0625 + kk * 0.125, 0.18)
    for tb in (14.6, 17.0):
        n = int(0.3 * SR); add(tb, sq(110, n) * envd(n, 0.2), 0.12)
    for i in range(5):
        n = int(0.22 * SR); add(22.0 + 0.18 * i, tri(784 * 2 ** ([0, 2, 4, 7, 9][i] / 12), n) * envd(n, 0.1), 0.22)
    clack(25.6, 0.35)
    for j, f in enumerate([523, 659, 784, 1047, 1319]):
        n = int(0.25 * SR); add(26.8 + j * 0.06, sq(f, n, 0.25) * envd(n, 0.12), 0.1)
    n = int(0.25 * SR); add(27.0, (rng.uniform(-1, 1, n) * 0.6 + np.sin(2 * np.pi * 70 * np.arange(n) / SR)) * envd(n, 0.06), 0.4)
    mix /= np.max(np.abs(mix)) / 0.89
    with wave.open('audio.wav', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'preview':
        for t in map(float, sys.argv[2:]):
            frame(t).resize((W * 2, H * 2), Image.NEAREST).save(f'prev_{t}.png')
    elif cmd == 'scene': render_scene(int(sys.argv[2]))
    elif cmd == 'audio': audio()
