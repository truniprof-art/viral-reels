"""SQUEEZE THROUGH (exp_wall, reel 1+, started 2026-12-11 12:47 slot per D64).
A soft jelly blob (ring of particles + springs + internal gas pressure, real 2D physics in pymunk) falls down a
shaft. Every WALL has a hole; each next hole is narrower. The blob either FITS, SQUEEZES (deforms and gets
through), gets STUCK (can't pass in 2 s) or POPS (skin stretched past the declared limit). One run, plain
simulation: the wall ladder is fixed before the run and the outcome is shown exactly as simulated.
The camera follows the blob, so the walls rush up at it. Own graphics, own synthesized sound.
Reference (mechanism, not look): PR1MEEBOY 'Pass through and you survive' Shorts (9.78M, Playboard), Brain Wall.
usage: EP=N HOLES=300,240,190,150,120,95,75 NEXT="..." python3 -B wall.py OUT.mp4   (DRY=1: sim only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else "/tmp/w.mp4"; EP = os.environ.get("EP", "")
HOLES = [int(v) for v in os.environ.get("HOLES", "300,240,190,150,120,95,75,60").split(",")]
NEXT = os.environ.get("NEXT", "A SOFTER BLOB VS THE SAME WALLS")
BLOBD = 200.0; N = 44; PR = 11.0
STIFF = float(os.environ.get("STIFF", "900")); PRESS = float(os.environ.get("PRESS", "1.0"))
POPLIM = float(os.environ.get("POPLIM", "1.55"))
G = float(os.environ.get("GRAV", "2600")); SPACING = 760.0; Y0 = 700.0; THK = 46.0
OFFS = [0]

sp = pymunk.Space(); sp.gravity = (0, G); sp.iterations = 40; sp.damping = float(os.environ.get("DAMP", ".9"))
WALLS = []
for k, h in enumerate(HOLES):
    y = Y0 + SPACING * (k + 1); cx = 540 + OFFS[k % len(OFFS)]
    for x0, x1 in ((-200, cx - h / 2), (cx + h / 2, 1280)):
        b = sp.static_body
        s = pymunk.Poly(b, [(x0, y), (x1, y), (x1, y + THK), (x0, y + THK)], radius=3)
        s.friction = .25; s.elasticity = .1; sp.add(s)
    WALLS.append((y, cx, h))
for x in (40, 1040):
    s = pymunk.Segment(sp.static_body, (x, -1000), (x, Y0 + SPACING * (len(HOLES) + 2)), 6); s.friction = .2; sp.add(s)
FLOOR = Y0 + SPACING * (len(HOLES) + 1) + 300
s = pymunk.Segment(sp.static_body, (-200, FLOOR), (1280, FLOOR), 6); sp.add(s)

R0 = BLOBD / 2 - PR
pts = []
filt = pymunk.ShapeFilter(group=7)
for i in range(N):
    a = 2 * math.pi * i / N
    b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, PR)); b.position = (540 + R0 * math.cos(a), float(os.environ.get("YS", "1150")) + R0 * math.sin(a))
    b.velocity = (0, float(os.environ.get("V0", "500")))
    c = pymunk.Circle(b, PR); c.friction = .25; c.elasticity = .05; c.filter = filt
    sp.add(b, c); pts.append(b)
REST = 2 * R0 * math.sin(math.pi / N)
for i in range(N):
    a, b = pts[i], pts[(i + 1) % N]
    sp.add(pymunk.DampedSpring(a, b, (0, 0), (0, 0), REST, STIFF, 6))
    c2 = pts[(i + 2) % N]
    sp.add(pymunk.DampedSpring(a, c2, (0, 0), (0, 0), 2 * R0 * math.sin(2 * math.pi / N), STIFF * .5, 4))
A0 = math.pi * R0 * R0


def area(P):
    x, y = P[:, 0], P[:, 1]; return .5 * (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


DT = 1 / 1200; SUB = 40; FR = []; EVENTS = []
cur = 0; stuck_t = 0.0; t = 0.0; result = None; maxstr = []
lasty = 0
SM = []
while t < 40:
    for _ in range(SUB):
        P = np.array([tuple(b.position) for b in pts]); A = area(P)
        p = PRESS * 900 * (A0 / max(A, 1) - 1)          # gas pressure (ideal-gas like)
        for i in range(N):
            a, c = P[i - 1], P[(i + 1) % N]; e = c - a
            nrm = np.array([e[1], -e[0]])                 # outward for this winding
            pts[i].apply_force_at_local_point(tuple(nrm * p * .5 * (1 if A > 0 else -1)), (0, 0))
        sp.step(DT); t += DT
    P = np.array([tuple(b.position) for b in pts]); cy = P[:, 1].mean(); top = P[:, 1].min()
    edges = np.linalg.norm(P - np.roll(P, -1, 0), axis=1); strn = edges.max() / REST
    SM.append(strn); strn = float(np.mean(SM[-6:]))
    FR.append((t, P.copy(), strn))
    if cur < len(WALLS):
        wy, wx, wh = WALLS[cur]
        if strn > POPLIM:
            result = ("pop", cur); EVENTS.append((t, "pop", cur)); break
        if top > wy + THK:                                  # whole blob below the wall
            kind = "fit" if wh >= BLOBD * .98 else "squeeze"
            EVENTS.append((t, kind, cur)); cur += 1; stuck_t = 0.0
        elif P[:, 1].max() > wy - 4:                        # touching / in the hole
            if cy - lasty < .4: stuck_t += 1 / 30
            else: stuck_t = max(0, stuck_t - 1 / 30)
            if stuck_t > 2.0:
                result = ("stuck", cur); EVENTS.append((t, "stuck", cur)); break
    else:
        if cy > FLOOR - 160 or t > EVENTS[-1][0] + 1.0:
            result = ("all", cur); break
    lasty = cy
    maxstr.append(strn)
print("events", [(round(a, 2), b, c) for a, b, c in EVENTS], "result", result, "dur", round(t, 2), "maxstrain", round(max(maxstr), 2), flush=True)
if os.environ.get("DRY"): sys.exit(0)

SLOW = float(os.environ.get("SLOW", ".38"))   # slow motion playback (labelled on screen)
T1 = float(os.environ.get("RAMP", "0"))       # real speed until T1 (sim s), slow motion after
def tv(a): return a if a < T1 else T1 + (a - T1) / SLOW
def ts(a): return a if a < T1 else T1 + (a - T1) * SLOW
FR = [(tv(a), b, c) for a, b, c in FR]; EVENTS = [(tv(a), b, c) for a, b, c in EVENTS]
TRES = FR[-1][0]; END = TRES + (1.6 if result[0] == "pop" else 1.0) + 3.4
PASSED = sum(1 for e in EVENTS if e[1] in ("fit", "squeeze"))
# cold open (D52 judge fix 12-11): the first TEASE s show the real squeeze at the last wall in deep slow motion,
# stopped BEFORE the outcome, then the run starts from wall 1. Same simulation footage, nothing staged.
TEASE = float(os.environ.get("TEASE", "0")); TSIM1 = [f[0] for f in FR][-1]
TS0 = ts(EVENTS[-1][0]) - float(os.environ.get('TSPAN', '.3')); TS1 = ts(EVENTS[-1][0]) - .04
FR = [(a + TEASE, b, c) for a, b, c in FR]; EVENTS = [(a + TEASE, b, c) for a, b, c in EVENTS]
TRES += TEASE; END += TEASE

# ---- sound
syn = Synth(END + 1)
scale = [60, 62, 64, 67, 69, 72, 74, 76, 79, 81]
for te, ev, k in EVENTS:
    if ev in ("fit", "squeeze"):
        syn.kick(te, .5); syn.bell(te, scale[min(k, 9)] + 12, .5, 0, 1.4)
    if ev == "stuck":
        for j, m in enumerate([55, 51, 48]): syn.mallet(te + .14 * j, m, .55, 0, .6)
    if ev == "pop":
        n = int(.5 * SR); tt = np.arange(n) / SR; rng = np.random.default_rng(5)
        syn._add(te, rng.normal(0, 1, n) * np.exp(-tt * 18) * .8, 0); syn.kick(te, 1.0)
        for j, m in enumerate([60, 55, 51]): syn.mallet(te + .25 + .14 * j, m, .5, 0, .6)
# squish sound: soft low wobble while strain is high
tt_all = np.arange(int(TRES * SR)) / SR
st = np.interp(tt_all, [f[0] for f in FR], [f[2] for f in FR])
sq = np.clip((st - 1.05) * 4, 0, 1)
ph = np.cumsum(2 * np.pi * (90 + 160 * sq) / SR)
syn._add(0, np.sin(ph) * sq * .25, 0)
if TEASE:
    n = int(TEASE * SR); tt = np.arange(n) / SR; ph = np.cumsum(2 * np.pi * (180 + 120 * tt / TEASE) / SR)
    syn._add(0, np.sin(ph) * .3 * np.minimum(1, tt / .05) * np.minimum(1, (TEASE - tt) / .1).clip(0), 0)
    syn.kick(0, .6); syn.kick(TEASE, .5)
syn.pad(0, [43, 50, 55], END, .035)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .22)

# ---- draw
COL = (.35, .9, .55)


def blob_path(ctx, P):
    n = len(P); m = (P + np.roll(P, -1, 0)) / 2
    ctx.move_to(*m[-1])
    for i in range(n): ctx.curve_to(*(m[i - 1] + (P[i] - m[i - 1]) * .66), *(m[i] + (P[i] - m[i]) * .66), *m[i])
    ctx.close_path()


def draw_blob(ctx, P, strn, popped=0.0, tt=0.0):
    c = P.mean(0)
    if popped > 0:
        rng = np.random.default_rng(11)
        for i in range(40):
            a = rng.uniform(0, 2 * math.pi); v = rng.uniform(200, 900)
            x = c[0] + math.cos(a) * v * popped; y = c[1] + math.sin(a) * v * popped + 900 * popped ** 2
            ctx.arc(x, y, rng.uniform(6, 18) * (1 - popped * .6), 0, 2 * math.pi)
            ctx.set_source_rgba(*COL, max(0, 1 - popped)); ctx.fill()
        return
    hot = min(1, max(0, (strn - 1.05) / (POPLIM - 1.05)))
    col = (COL[0] + (1 - COL[0]) * hot, COL[1] * (1 - hot * .6), COL[2] * (1 - hot * .7))
    blob_path(ctx, P); ctx.set_source_rgb(*[v * .55 for v in col]); ctx.fill()
    Q = c + (P - c) * .86; blob_path(ctx, Q)
    g = cairo.RadialGradient(c[0] - 30, c[1] - 40, 10, c[0], c[1], 130)
    g.add_color_stop_rgb(0, *[min(1, v * 1.3 + .2) for v in col]); g.add_color_stop_rgb(1, *col)
    ctx.set_source(g); ctx.fill()
    ctx.arc(c[0] - 34, c[1] - 40, 16, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .55); ctx.fill()


def draw_walls(ctx, upto_y0, upto_y1, cur):
    for k, (wy, wx, wh) in enumerate(WALLS):
        if wy < upto_y0 - 100 or wy > upto_y1 + 100: continue
        passed = k < cur
        base = (.3, .32, .4) if not passed else (.22, .38, .3)
        for x0, x1 in ((-200, wx - wh / 2), (wx + wh / 2, 1280)):
            ctx.rectangle(x0, wy, x1 - x0, THK); ctx.set_source_rgb(*base); ctx.fill()
            ctx.rectangle(x0, wy, x1 - x0, 7); ctx.set_source_rgba(1, 1, 1, .25); ctx.fill()
        for x in (wx - wh / 2, wx + wh / 2):
            ctx.rectangle(x - 4, wy - 6, 8, THK + 12); ctx.set_source_rgb(1, .76, .2); ctx.fill()
        text(ctx, f"WALL {k + 1}", wx - wh / 2 - 95, wy + 32, 24, (1, 1, 1, .8), True, 2)
        text(ctx, f"HOLE {wh}", wx + wh / 2 + 95, wy + 32, 24, (1, .76, .2, .95), True, 2)


VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
NF = int(END * FPS); CAM = [FR[0][1][:, 1].mean() - 300]
evt = {}
for te, ev, k in EVENTS: evt.setdefault(ev, []).append((te, k))
for f in range(NF):
    t = f / FPS
    simt = TS0 + (TS1 - TS0) * t / TEASE if t < TEASE else ts(t - TEASE)
    i = min(len(FR) - 1, int(simt * 30)); ft, P, strn = FR[i]
    cy = P[:, 1].mean(); tgt = cy
    CAM[0] = CAM[0] + (tgt - CAM[0]) * .25 if (f and t >= TEASE and f != int(TEASE * FPS)) else tgt
    ctx = vid.ctx()
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .06, .07, .11); g.add_color_stop_rgb(1, .1, .08, .14)
    ctx.set_source(g); ctx.paint()
    ZM = float(os.environ.get('ZOOM', '1.7')); ctx.save(); ctx.translate(540, 980); ctx.scale(ZM, ZM); ctx.translate(-540, -CAM[0])
    for yy in range(int((CAM[0] - 700) // 120) * 120, int(CAM[0] + 700) + 120, 120):  # shaft lines (speed cue)
        ctx.rectangle(40, yy, 6, 50); ctx.rectangle(1034, yy, 6, 50); ctx.set_source_rgba(1, 1, 1, .08); ctx.fill()
    passed_now = sum(1 for te, ev, k in EVENTS if ev in ("fit", "squeeze") and te <= t)
    draw_walls(ctx, CAM[0] - 700, CAM[0] + 700, passed_now)
    popped = 0.0
    if result[0] == "pop" and t >= TRES: popped = min(1, (t - TRES) / 1.0)
    draw_blob(ctx, P, strn, popped)
    ctx.restore()
    # HUD bands
    g2 = cairo.LinearGradient(0, 0, 0, 380); g2.add_color_stop_rgba(0, .04, .045, .07, .95); g2.add_color_stop_rgba(.75, .04, .045, .07, .85); g2.add_color_stop_rgba(1, .04, .045, .07, 0)
    ctx.rectangle(0, 0, W, 380); ctx.set_source(g2); ctx.fill()
    g3 = cairo.LinearGradient(0, 1500, 0, H); g3.add_color_stop_rgba(0, .04, .045, .07, 0); g3.add_color_stop_rgba(.3, .04, .045, .07, .85); g3.add_color_stop_rgba(1, .04, .045, .07, .95)
    ctx.rectangle(0, 1500, W, H - 1500); ctx.set_source(g3); ctx.fill()
    if t < TEASE:
        w5 = WALLS[EVENTS[-1][2]]
        text(ctx, f"BLOB {int(BLOBD)} vs HOLE {w5[2]}", 540, 230, 92, (1, 1, 1, 1), True, 2)
        text(ctx, f"WALL {EVENTS[-1][2] + 1}: DOES IT SURVIVE?", 540, 310, 52, (1, .76, .2, 1), True, 2)
    else:
        text(ctx, "HOW MANY WALLS CAN IT SQUEEZE?", 540, 230, 62, (1, 1, 1, 1), True, 1)
        text(ctx, f"blob {int(BLOBD)} · every hole is smaller", 540, 295, 36, (1, .76, .2, .9))
        if t < TEASE + 1.0: text(ctx, "NOW FROM WALL 1:", 540, 380, 44, (1, 1, 1, min(1, (TEASE + 1.0 - t) / .2)), True, 3)
    if t < TEASE: text(ctx, f"SLOW MOTION {(TS1 - TS0) / TEASE:.2g}x", 540, 420, 30, (1, 1, 1, .6), True, 4)
    elif t - TEASE > T1: text(ctx, f"SLOW MOTION {SLOW:.2g}x", 540, 420, 30, (1, 1, 1, .55), True, 4)
    # passed counter
    if t >= TEASE:
        text(ctx, f"{passed_now}", 540, 1640, 150, (1, 1, 1, .95), True)
        text(ctx, "WALLS PASSED", 540, 1700, 34, (1, 1, 1, .65), True, 6)
    # strain meter
    hot = min(1, max(0, (strn - 1.0) / (POPLIM - 1.0)))
    ctx.rectangle(240, 1760, 600, 22); ctx.set_source_rgba(1, 1, 1, .15); ctx.fill()
    ctx.rectangle(240, 1760, 600 * hot, 22); ctx.set_source_rgba(1, .35 + .4 * (1 - hot), .25, .95); ctx.fill()
    text(ctx, "SKIN STRETCH — POPS AT THE END", 540, 1822, 26, (1, 1, 1, .6), False, 3)
    # event flashes
    for te, ev, k in EVENTS:
        dd = t - te
        if 0 <= dd < .9:
            lab = {"fit": "FITS!", "squeeze": "SQUEEZED THROUGH!", "stuck": "STUCK!", "pop": "POP!"}[ev]
            c = (.4, 1, .5) if ev in ("fit", "squeeze") else (1, .35, .3)
            s = 1 + .3 * max(0, 1 - dd / .15); a = min(1, dd / .06) * min(1, (.9 - dd) / .2)
            text(ctx, lab, 540, 470, int(96 * s if ev != "squeeze" else 78 * s), (*c, a), True, 3)
    if t >= TRES + (1.6 if result[0] == "pop" else 1.0):
        al = min(1, (t - TRES - (1.6 if result[0] == "pop" else 1.0)) / .4)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * al); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * al), False, 8)
        if result[0] == "all":
            text(ctx, f"ALL {len(WALLS)} WALLS", 540, 780, 96, (.4, 1, .5, al), True, 2)
        else:
            text(ctx, f"{PASSED} WALLS PASSED", 540, 780, 96, (1, 1, 1, al), True, 2)
            w = WALLS[result[1]]
            text(ctx, f"{'POPPED' if result[0] == 'pop' else 'STUCK'} AT WALL {result[1] + 1} · HOLE {w[2]}", 540, 860, 42, (1, .45, .4, al), True, 2)
        text(ctx, "NEXT: " + NEXT, 540, 1040, 46, (1, .76, .2, al), True, 1)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1130, 52, (1, .76, .2, al), True, 3)
        text(ctx, "to see how far it gets", 540, 1190, 34, (1, 1, 1, .75 * al))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "result", result, "passed", PASSED)
