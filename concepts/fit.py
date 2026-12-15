"""WILL ALL 8 FIT? (exp_fit, reel 1+, started 2026-12-15 12:47 slot; D72).
Side view of a wooden board with one rectangular hole. Eight IDENTICAL planks drop into it one by one (the first is
already falling at frame 0). The hole is deep enough for all 8 lying flat (+40 px) and each plank is 70 px shorter than
the hole is wide -- so they CAN all fit, but a plank that lands tilted can wedge and leave the stack sticking out.
Plain pymunk sim, one run; every parameter and the seed are fixed before the run (env vars below, defaults = reel 1).
RESULT RULE (fixed before the run): checked 2.2 s after the last plank is released: every corner of every plank at or
below the board surface (+8 px tolerance) = 'ALL 8 FIT'; otherwise 'JAMMED' with the number of planks below the line.
Reference genre: SatisfyingShortly 'Eight rose-wood tables flip into the hole and fit perfectly'
youtube.com/shorts/31My9d2kwWw (5.47M views). Own 2D drawing, own synth sound; nothing borrowed.
usage: EP=N python3 -B fit.py OUT.mp4   (DRY=1 prints the outcome only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
SEED = int(os.environ.get("SEED", "1"))
N = int(os.environ.get("NP", "8"))
HOLE = os.environ.get("HOLE", "1")
NEXT = os.environ.get("NEXT", "NEXT: HOLE #2")
PH = 70.0                                   # plank thickness
HW = float(os.environ.get("HW", "720"))     # hole inner width
PL = float(os.environ.get("PL", "650"))     # plank length
DEPTH = N * PH + float(os.environ.get("SLACK", "40"))
RIM = 1080.0                                # board surface (screen y, y grows down)
X0 = (W - HW) / 2; X1 = X0 + HW; BOT = RIM + DEPTH
GAP = float(os.environ.get("GAP", "0.9"))   # release interval
T0 = float(os.environ.get("T0", "0.35"))    # video starts here (plank 1 already falling)
DT = 1 / 240
TOL = 8.0
ZOOM = float(os.environ.get("ZOOM", "1")); CY = float(os.environ.get("CY", "1150"))   # camera (drawing only)
SKY0, SKY1, BOARD = ((.16, .18, .24), (.26, .28, .34), (.36, .22, .12)) if os.environ.get("LOOK", "1") == "1" else \
    ((.45, .72, .95), (.78, .9, 1.0), (.62, .4, .22))
SUBH = os.environ.get("SUBH", "")

rng = np.random.default_rng(SEED)
space = pymunk.Space(); space.gravity = (0, 2500); space.iterations = 40
st = space.static_body
for a, b in [((0, RIM), (X0, RIM)), ((X0, RIM), (X0, BOT)), ((X0, BOT), (X1, BOT)), ((X1, BOT), (X1, RIM)), ((X1, RIM), (W, RIM))]:
    s = pymunk.Segment(st, a, b, 3); s.friction = .7; s.elasticity = .05; space.add(s)

REL = [i * GAP for i in range(N)]
DROP = [(float(rng.uniform(-50, 50)), float(rng.uniform(-.4, .4)), float(rng.uniform(-2.5, 2.5))) for _ in range(N)]
bodies = [None] * N; landed = [None] * N
TEND = REL[-1] + 2.2
frames = []; t = 0.0; step = 0
while t < TEND + 1e-9:
    for i in range(N):
        if bodies[i] is None and t >= REL[i]:
            dx, ang, w = DROP[i]
            b = pymunk.Body(1.0, pymunk.moment_for_box(1.0, (PL, PH)))
            b.position = (W / 2 + dx, 430); b.angle = ang; b.angular_velocity = w
            sh = pymunk.Poly.create_box(b, (PL, PH)); sh.friction = .7; sh.elasticity = .05
            space.add(b, sh); bodies[i] = b
    space.step(DT); t += DT; step += 1
    for i, b in enumerate(bodies):
        if b is not None and landed[i] is None and b.position.y > RIM - 200 and abs(b.velocity.y) < 120 and t > REL[i] + .25:
            landed[i] = t
    if step % 8 == 0:
        frames.append((t, [(b.position.x, b.position.y, b.angle) if b is not None else None for b in bodies]))


def corners(x, y, a):
    c, s = math.cos(a), math.sin(a)
    return [(x + c * u - s * v, y + s * u + c * v) for u, v in [(-PL / 2, -PH / 2), (PL / 2, -PH / 2), (PL / 2, PH / 2), (-PL / 2, PH / 2)]]


fin = frames[-1][1]
below = [min(p[1] for p in corners(*f)) >= RIM - TOL for f in fin]
NIN = sum(below); OK = NIN == N
top = min(min(p[1] for p in corners(*f)) for f in fin)
RES = f"ALL {N} FIT" if OK else "JAMMED"
SUB = "FLUSH WITH THE BOARD" if OK else f"{NIN} OF {N} BELOW THE LINE · {int(RIM - top)} PX TOO HIGH"
print(RES, "|", SUB, "| landed", [round(x, 2) if x else None for x in landed], "| sim", round(TEND, 2))
if os.environ.get("DRY"): sys.exit()

SIM = TEND - T0; END = 2.5; DUR = SIM + END + .6
# ---------------------------------------------------------------- audio (own synth)
syn = Synth(DUR + 1); syn.pad(0, [40, 47, 52, 59], SIM + .6, .05)
for i in range(N):
    if REL[i] - T0 >= 0: syn.pluck(REL[i] - T0, 64 + 2 * (i % 4), .12, 0, .3)
    if landed[i] and landed[i] - T0 >= 0:
        syn.kick(landed[i] - T0, .5); syn.mallet(landed[i] - T0 + .005, 45 + 2 * i, .55, (i - N / 2) / N)
if OK:
    syn.bell(SIM, 72, .5); syn.bell(SIM + .12, 76, .5); syn.bell(SIM + .24, 79, .55)
else:
    syn.mallet(SIM, 38, .7); syn.mallet(SIM + .18, 37, .7)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)


# ---------------------------------------------------------------- drawing
def plank(ctx, i, x, y, a):
    ctx.save(); ctx.translate(x, y); ctx.rotate(a)
    ctx.set_source_rgb(.0, .0, .0); ctx.rectangle(-PL / 2 + 4, -PH / 2 + 6, PL, PH); ctx.set_source_rgba(0, 0, 0, .35); ctx.fill()
    g = cairo.LinearGradient(0, -PH / 2, 0, PH / 2)
    hue = .07 + .012 * (i % 3)
    g.add_color_stop_rgb(0, *hsv(hue, .55, .92)[:3]); g.add_color_stop_rgb(1, *hsv(hue, .62, .72)[:3])
    ctx.set_source(g); ctx.rectangle(-PL / 2, -PH / 2, PL, PH); ctx.fill()
    ctx.set_source_rgba(.45, .25, .1, .35); ctx.set_line_width(2)
    r = np.random.default_rng(100 + i)
    for k in range(5):
        yy = -PH / 2 + 10 + k * 12 + r.uniform(-3, 3)
        ctx.move_to(-PL / 2 + 6, yy)
        for xx in range(-int(PL / 2) + 6, int(PL / 2) - 6, 40):
            ctx.line_to(xx, yy + 3 * math.sin(xx / 70 + k + i))
        ctx.stroke()
    ctx.set_source_rgba(.35, .18, .06, .9); ctx.set_line_width(3); ctx.rectangle(-PL / 2, -PH / 2, PL, PH); ctx.stroke()
    text(ctx, str(i + 1), 0, 16, 46, (.25, .12, .04, .9), True)
    ctx.restore()


def frame_at(ts):
    k = min(len(frames) - 1, max(0, int(ts / (8 * DT)) - 1)); return frames[k]


VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
NF = int(DUR * FPS)
for f in range(NF):
    tv = f / FPS; ts = min(tv + T0, TEND)
    ctx = vid.ctx()
    ctx.save(); ctx.translate(540, CY); ctx.scale(ZOOM, ZOOM); ctx.translate(-540, -CY)   # camera only, physics untouched
    # sky / workshop wall
    g = cairo.LinearGradient(0, 0, 0, RIM); g.add_color_stop_rgb(0, *SKY0); g.add_color_stop_rgb(1, *SKY1)
    ctx.set_source(g); ctx.rectangle(-400, -400, W + 800, RIM + 400); ctx.fill()
    # board
    ctx.set_source_rgb(*BOARD); ctx.rectangle(-400, RIM, W + 800, H); ctx.fill()
    ctx.set_source_rgb(.08, .06, .05); ctx.rectangle(X0, RIM, HW, DEPTH); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, .06)
    for k in range(N):
        ctx.rectangle(X0 + 4, BOT - (k + 1) * PH + 2, HW - 8, PH - 4); ctx.fill()
    ctx.set_source_rgb(.48, .3, .16); ctx.rectangle(-400, RIM - 6, X0 + 400, 14); ctx.fill(); ctx.rectangle(X1, RIM - 6, W - X1 + 400, 14); ctx.fill()
    ft, ps = frame_at(ts)
    for i, p in enumerate(ps):
        if p: plank(ctx, i, *p)
    # flush line
    ctx.set_source_rgba(1, .8, .2, .9); ctx.set_line_width(5); ctx.set_dash([26, 16])
    ctx.move_to(X0 - 60, RIM); ctx.line_to(X1 + 60, RIM); ctx.stroke(); ctx.set_dash([])
    text(ctx, "FLUSH LINE", X1 - 150, RIM + 60, 30, (1, .8, .2, .9), True, 3)
    ctx.restore()
    # header
    ctx.set_source_rgb(*BG); ctx.rectangle(0, 0, W, 360); ctx.fill()
    text(ctx, f"WILL ALL {N} FIT?", 540, 170, 104, (1, 1, 1, 1), True, 2)
    nrel = sum(1 for r in REL if ts >= r)
    text(ctx, SUBH or f"HOLE #{HOLE} · PLANK {nrel}/{N}", 540, 270, 46, (1, .76, .2, 1), True, 3)
    if SUBH: text(ctx, f"PLANK {nrel}/{N}", 540, 330, 34, (1, 1, 1, .8), True, 3)
    # counter strip
    nin = sum(1 for p in ps if p and min(q[1] for q in corners(*p)) >= RIM - TOL and p[1] > RIM)
    ctx.set_source_rgba(0, 0, 0, .45); ctx.rectangle(0, 1800, W, 120); ctx.fill()
    text(ctx, f"BELOW THE LINE: {nin}/{N}", 540, 1876, 52, (1, 1, 1, 1), True, 2)
    # result
    if tv >= SIM:
        a = min(1, (tv - SIM) / .25)
        ctx.set_source_rgba(*((.12, .6, .3) if OK else (.8, .15, .15)), .93 * a); ctx.rectangle(0, 560, W, 220); ctx.fill()
        text(ctx, RES, 540, 680, 104, (1, 1, 1, a), True, 3)
        text(ctx, SUB, 540, 745, 34, (1, 1, 1, a), True, 1)
    if SIM - 2.0 <= tv < SIM + .6:
        a = min(1, (tv - SIM + 2.0) / .3)
        ctx.set_source_rgba(.93, .68, .2, .95 * a); ctx.rectangle(60, 390, 960, 120); ctx.fill()
        text(ctx, NEXT, 540, 442, 40, (.08, .08, .1, a), True, 1)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 488, 32, (.08, .08, .1, a), True, 3)
    if tv >= SIM + .6:
        end_card(ctx, min(1, (tv - SIM - .6) / .25), EP, RES, NEXT.lower())
    vid.push()
vid.close()
mux(VID, WAV, OUT, DUR)
print("done", OUT, round(DUR, 2))
