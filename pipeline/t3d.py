import math
import numpy as np

DUR = 31.0
SCENES = [(0, 6), (6, 11), (11, 15), (15, 20), (20, 24.5), (24.5, 31)]

def ease(a): a = min(max(a, 0.0), 1.0); return a * a * (3 - 2 * a)
def lerp(a, b, s): return a + (b - a) * s
def lerp3(a, b, s): return tuple(lerp(x, y, s) for x, y in zip(a, b))

_T6 = np.arange(24.5, 31.01, 1 / 1200)
_W6 = 60 + 2340 * np.array([ease((t - 24.8) / 4.7) for t in _T6])
_P6 = 720 + np.concatenate([[0], np.cumsum(_W6[:-1]) / 1200])

def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b: return i
    return 5

def theta(t):
    if t < 6: return -180 + 30 * t
    if t < 11: return 180 * ease((t - 7.0) / 3.6)
    if t < 15: return 180 + 180 * ease((t - 11.4) / 3.2)
    if t < 20:
        a = min(max((t - 15.7) / 0.7, 0), 1); return 360 + 180 * (1 - (1 - a) ** 3)
    if t < 24.5: return 540 + 180 * ease((t - 20.4) / 3.2)
    return float(np.interp(t, _T6, _P6))

def rpm(t): return 800 if t < 24.5 else 800 + 5700 * ease((t - 24.8) / 4.7)

def lifts(p):
    li = math.sin(math.pi * p / 180) if 0 < p < 180 else 0
    le = math.sin(math.pi * (p - 540) / 180) if 540 < p < 720 else 0
    return li, le

def power(t):
    sc = scene_of(t); p = theta(t) % 720
    return 360 <= p < 540 and not (sc == 3 and t < 15.7)

def spark(t):
    sc = scene_of(t); p = theta(t) % 720
    return (sc == 3 and 15.4 <= t < 15.72) or (sc == 5 and 345 <= p < 368)

# geometry
RC, LROD, POFF, PH = 0.28, 0.76, 0.16, 0.34
SEAT = 1.34
IN_PATH = [(-2.9, 0, 1.75), (-1.0, 0, 1.75), (-0.17, 0, 1.40)]
EX_PATH = [(0.17, 0, 1.40), (1.0, 0, 1.75), (2.9, 0, 1.75)]

def geom(th):
    a = math.radians(th)
    cp = (RC * math.sin(a), RC * math.cos(a))
    pin = RC * math.cos(a) + math.sqrt(LROD ** 2 - (RC * math.sin(a)) ** 2)
    return cp, pin, pin + POFF

def along(path, s):
    seg = [math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)]; d = min(max(s, 0), 1) * sum(seg)
    for i, l in enumerate(seg):
        if d <= l:
            return lerp3(path[i], path[i + 1], d / l)
        d -= l
    return path[-1]

TITLES = [("WHAT'S INSIDE?", "1 CYLINDER. 4 STROKES.", "THIS IS ONE CYLINDER OF YOUR CAR ENGINE"),
          ("SUCK", "STROKE 1: INTAKE", "PISTON DROPS AND PULLS IN AIR + FUEL"),
          ("SQUEEZE", "STROKE 2: COMPRESSION", "VALVES SHUT. THE MIX GETS CRUSHED 10x"),
          ("BANG!", "STROKE 3: POWER", "A SPARK IGNITES IT. PISTON GETS SLAMMED"),
          ("BLOW", "STROKE 4: EXHAUST", "PISTON PUSHES THE BURNT GAS OUT"),
          ("FULL SPEED", "50 BANGS PER SECOND", "WHAT SHOULD I EXPLAIN NEXT?")]
POPS = [(8.4, "SUCK!", (110, 200, 255)), (12.6, "SQUEEZE!", (200, 140, 255)), (15.72, "BANG!", (255, 200, 60)),
        (22.2, "BLOW!", (210, 210, 220)), (27.8, "VROOOOM!", (255, 120, 60))]
LABELS = [(4.2, "INTAKE", (-1.9, 0, 1.75), (-18, -34)), (4.5, "EXHAUST", (1.9, 0, 1.75), (-26, -34)),
          (4.8, "SPARK PLUG", (0, 0, 2.28), (12, -24)), (5.1, "PISTON", None, (24, 18)),
          (5.4, "CRANKSHAFT", (0.15, -0.2, -0.05), (10, 34))]
