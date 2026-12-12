"""THE ENDLESS RUN (exp_run, reel 1+, started 2026-12-12 12:47 slot; D66, D53 pitch 12-12 night, silence = yes).
One marble run that NEVER resets: every reel adds +1 new section at the bottom; the old sections stay as they are.
The marble is already rolling, big in frame, at frame 0. One text line on screen (D66): 'SECTION n / N'.
The newest section is the test: the marble lands in the FINISH cup or drops into the pit — as simulated (plain pymunk,
track fixed before the render, nothing steered).
Reference (genre, not look): Marble Run ONE youtube.com/shorts/lvJ6CM8Ly1w 4.97M (vidIQ, via format-inventor).
usage: EP=N SECTIONS=4 python3 -B run.py OUT.mp4   (DRY=1 = simulate only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
NS = int(os.environ.get("SECTIONS", "4")); TMAX = float(os.environ.get("TMAX", "16"))
R = 24.0; HALF = 300.0
sp = pymunk.Space(); sp.gravity = (0, 2400); sp.iterations = 30
sb = sp.static_body
SEGS = []; BOUNCY = []

def seg(a, b, el=.35, fr=.6, kind="track"):
    s = pymunk.Segment(sb, a, b, 5); s.elasticity = el; s.friction = fr; s.collision_type = 2; s.kind = kind
    sp.add(s); SEGS.append((a, b, kind)); return s

# side walls for the whole run
seg((-HALF, -400), (-HALF, 4000), kind="wall"); seg((HALF, -400), (HALF, 4000), kind="wall")
TOPS = []           # (y where section starts, name)
# S1 ZIG-ZAG ------------------------------------------------------------
TOPS.append((-100, "ZIG-ZAG"))
seg((-300, 0), (200, 160)); seg((300, 220), (-200, 380))
# S2 PEG FIELD ----------------------------------------------------------
TOPS.append((600, "PEG FIELD"))
PEGS = []
for r_ in range(4):
    for c in range(5):
        x = -240 + c * 120 + (60 if r_ % 2 else 0)
        if abs(x) > 200: continue
        y = 700 + r_ * 85
        p = pymunk.Circle(sb, 14, (x, y)); p.elasticity = .55; p.friction = .4; p.collision_type = 3; sp.add(p); PEGS.append((x, y))
seg((-300, 1000), (-46, 1080)); seg((300, 1000), (46, 1080))
# S3 SPIN WHEEL ---------------------------------------------------------
TOPS.append((1090, "SPIN WHEEL"))
WC = (0, 1230); wheel = pymunk.Body(body_type=pymunk.Body.KINEMATIC); wheel.position = WC; wheel.angular_velocity = 2.6
sp.add(wheel)
ARMS = []
for k in range(4):
    a = k * math.pi / 2; e = (125 * math.cos(a), 125 * math.sin(a))
    s = pymunk.Segment(wheel, (0, 0), e, 9); s.elasticity = .5; s.friction = .8; s.collision_type = 4; sp.add(s); ARMS.append(e)
seg((300, 1400), (-210, 1520))          # catch floor, exit gap on the left (x -300..-210)
# S4 SKI JUMP (newest section in reel 1) --------------------------------
TOPS.append((1560, "SKI JUMP"))
JC, JR = (-150, 1700), 150
# arc: angle 180 (left wall) down through the bottom (90) up to the launch lip at 30 deg (y-down coords)
arc = [(JC[0] + JR * math.cos(math.radians(a)), JC[1] - JR * math.sin(math.radians(-a))) for a in np.linspace(180, 30, 20)]
for a, b in zip(arc, arc[1:]): seg(a, b, el=.05, fr=.2)
CUP_X0, CUP_X1, CUP_Y = 140, 295, 1840
seg((CUP_X0, CUP_Y - 40), (CUP_X0, CUP_Y), el=.1); seg((CUP_X0, CUP_Y), (CUP_X1, CUP_Y), el=.05, fr=1, kind="cup")
PIT_Y = 2150; seg((-300, PIT_Y), (300, PIT_Y), el=.2, kind="pit")

m = pymunk.Body(1, pymunk.moment_for_circle(1, 0, R)); m.position = (-250, -40); m.velocity = (600, 0)
ms = pymunk.Circle(m, R); ms.elasticity = .4; ms.friction = .6; ms.collision_type = 1; sp.add(m, ms)

HITS = []; T = [0.0]
def post(arb, space, data):
    imp = arb.total_impulse.length
    if imp > 120: HITS.append((T[0], imp, arb.shapes[1].collision_type))
for ct in (2, 3, 4): sp.on_collision(1, ct, post_solve=post)

T4 = [None]
FR = []; DT = 1 / 240; t = 0.0; rest = 0; RESULT = None; TRES = None
while t < TMAX:
    for _ in range(8):
        sp.step(DT); t += DT; T[0] = t
    FR.append((t, tuple(m.position), m.angle, wheel.angle))
    x, y = m.position
    if y >= TOPS[-1][0] and T4[0] is None: T4[0] = t
    if RESULT is None:
        if T4[0] is not None and t - T4[0] > 3.0 and x < CUP_X0: RESULT, TRES = "STUCK", t     # rule fixed before render: 3 s in the new section without reaching the cup
        elif y > PIT_Y - 60: RESULT, TRES = "MISS", t
        elif CUP_X0 < x < CUP_X1 and CUP_Y - 70 < y < CUP_Y and m.velocity.length < 60: RESULT, TRES = "MADE IT", t
    if RESULT and t - TRES > .6: break
TEND = FR[-1][0]
def sec_of(y):
    n = 0
    for i, (ty, _) in enumerate(TOPS):
        if y >= ty: n = i + 1
    return max(1, n)
TSEC = {}
for (tt, p, _, _) in FR:
    s_ = sec_of(p[1]); TSEC.setdefault(s_, tt)
print("result", RESULT, "t", TRES and round(TRES, 2), "end", round(TEND, 2), "sections", {k: round(v, 2) for k, v in TSEC.items()},
      "pos", tuple(round(v) for v in FR[-1][1]), flush=True)
if os.environ.get("DRY"): sys.exit()

OFF = float(os.environ.get("OFF", "0"))   # start the clip OFF s into the unchanged simulation (cold open on the action)
if OFF:
    FR = FR[int(OFF * FPS):]; HITS = [(th - OFF, i_, c_) for (th, i_, c_) in HITS if th >= OFF]
    TSEC = {k: max(0, v - OFF) for k, v in TSEC.items()}; TRES -= OFF; TEND -= OFF
YS, YE = FR[0][1][1], CUP_Y
END = TEND + 3.2
syn = Synth(END + 1); syn.pad(0, [45, 52, 57, 64], END, .05)
scale = [60, 62, 64, 67, 69, 72, 74, 76, 79, 81]
last = -1
for (th, imp, ct) in HITS:
    if th - last < .06: continue
    last = th; v = min(.7, .15 + imp / 900)
    if ct == 3: syn.mallet(th, scale[int(th * 7) % len(scale)] + 12, v)
    elif ct == 4: syn.kick(th, min(.9, v + .2)); syn.mallet(th, 55, v)
    else: syn.mallet(th, scale[int(th * 5) % len(scale)], v * .8, dec=.4)
for s_, tt in TSEC.items():
    if s_ > 1: syn.bell(tt, 76 + 2 * s_, .35)
if RESULT == "MADE IT": syn.bell(TRES, 72, .6); syn.bell(TRES + .12, 79, .6); syn.bell(TRES + .24, 84, .6)
else: syn.kick(TRES, 1.0); syn.bell(TRES + .1, 48, .5, dec=2)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
Z0 = 1080 / (2 * HALF + 40); ZC = [1.75 * Z0]; CAMY = [None]; CAMX = [None]
MAR, TRK, GOLD = (.95, .35, .25), (.62, .68, .85), (1, .76, .2)
NEWC = (.35, .95, .6)

for f in range(int(END * FPS)):
    to = f / FPS; t = min(to, TEND); ctx = vid.ctx()
    fi = min(len(FR) - 1, int(t * FPS)); _, mp, ma, wa = FR[fi]
    fq = FR[min(len(FR) - 1, fi + 6)][1]
    tgt = mp[1] + (fq[1] - mp[1]) * .8 + 20
    CAMY[0] = tgt if CAMY[0] is None else CAMY[0] + (tgt - CAMY[0]) * .15
    ZT = Z0 * (1.05 if mp[1] > TOPS[-1][0] - 120 else 1.75); ZC[0] += (ZT - ZC[0]) * .08; Z = ZC[0]
    lim = max(0, HALF + 20 - 540 / Z); tx = max(-lim, min(lim, mp[0] + (fq[0] - mp[0]) * .5))
    CAMX[0] = tx if CAMX[0] is None else CAMX[0] + (tx - CAMX[0]) * .15
    ctx.save(); ctx.translate(540, 1000); ctx.scale(Z, Z); ctx.translate(-CAMX[0], -CAMY[0])
    # newest section highlighted
    ny = TOPS[-1][0]
    ctx.set_source_rgba(*NEWC, .07); ctx.rectangle(-HALF, ny, 2 * HALF, PIT_Y - ny); ctx.fill()
    for i, (ty, nm) in enumerate(TOPS):
        ctx.set_source_rgba(1, 1, 1, .12); ctx.set_line_width(2); ctx.set_dash([12, 10]); ctx.move_to(-HALF, ty); ctx.line_to(HALF, ty); ctx.stroke(); ctx.set_dash([])
        if (ty + 34 - CAMY[0]) * Z + 1000 < 330: continue
        lab = f"{i + 1} · {nm}" + ("  (NEW)" if i == len(TOPS) - 1 else "")
        text(ctx, lab, -HALF + 20 + 150, ty + 34, 24, (*(NEWC if i == len(TOPS) - 1 else (1, 1, 1)), .45), True, 2)
    ctx.set_line_cap(1)
    for a, b, kind in SEGS:
        col = {"wall": (.3, .33, .45), "cup": GOLD, "pit": (.9, .25, .25)}.get(kind, TRK)
        ctx.set_source_rgb(*col); ctx.set_line_width(12 if kind != "wall" else 8); ctx.move_to(*a); ctx.line_to(*b); ctx.stroke()
    text(ctx, "FINISH", (CUP_X0 + CUP_X1) / 2, CUP_Y + 40, 26, (*GOLD, .9), True, 2)
    text(ctx, "PIT", 0, PIT_Y + 40, 26, (.9, .25, .25, .8), True, 2)
    for (x, y) in PEGS:
        ctx.set_source_rgb(*TRK); ctx.arc(x, y, 14, 0, 6.3); ctx.fill()
    ctx.save(); ctx.translate(*WC); ctx.rotate(wa); ctx.set_source_rgb(.85, .55, .95); ctx.set_line_width(18)
    for e in ARMS: ctx.move_to(0, 0); ctx.line_to(*e)
    ctx.stroke(); ctx.arc(0, 0, 20, 0, 6.3); ctx.fill(); ctx.restore()
    # trail
    for k in range(1, 10):
        j = max(0, fi - k); p = FR[j][1]
        ctx.set_source_rgba(*MAR, .25 * (1 - k / 10)); ctx.arc(p[0], p[1], R * (1 - k / 14), 0, 6.3); ctx.fill()
    ctx.save(); ctx.translate(*mp); ctx.rotate(ma)
    ctx.set_source_rgb(*MAR); ctx.arc(0, 0, R, 0, 6.3); ctx.fill()
    ctx.set_source_rgb(1, .85, .8); ctx.set_line_width(5); ctx.move_to(-R * .6, 0); ctx.line_to(R * .6, 0); ctx.stroke()
    ctx.restore(); ctx.restore()
    # ONE text line (D66)
    s_ = sec_of(mp[1]); new = s_ == NS
    if to < TEND + .1:
        text(ctx, "CAN IT REACH THE FINISH?", 540, 190, 64, (*GOLD, 1), True, 2)
        bx, by, bw = 120, 240, 840; prog = max(0, min(1, (mp[1] - YS) / (YE - YS)))
        ctx.set_source_rgba(1, 1, 1, .15); ctx.rectangle(bx, by, bw, 24); ctx.fill()
        ctx.set_source_rgba(*(NEWC if new else MAR), 1); ctx.rectangle(bx, by, bw * prog, 24); ctx.fill()
        for i, (ty, nm) in enumerate(TOPS[1:]):
            q = (ty - YS) / (YE - YS)
            if 0 < q < 1: ctx.set_source_rgba(1, 1, 1, .7); ctx.rectangle(bx + bw * q - 2, by - 6, 4, 36); ctx.fill()
        ctx.set_source_rgba(*GOLD, 1); ctx.rectangle(bx + bw - 6, by - 14, 12, 52); ctx.fill()
        text(ctx, "FINISH", bx + bw - 40, by + 66, 26, (*GOLD, 1), True, 2)
        text(ctx, f"section {s_}/{NS}" + (" · NEW" if new else ""), bx + 90, by + 66, 26, (*(NEWC if new else (1, 1, 1)), .85), True, 2)
    if RESULT and TRES <= t and to < TEND + .1:
        text(ctx, RESULT + "!", 540, 1420, 110, (*(GOLD if RESULT == "MADE IT" else (1, .35, .3)), 1), True, 3)
    if to >= TEND + .1:
        a = min(1, (to - TEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        text(ctx, f"THE ENDLESS RUN: {NS} SECTIONS", 540, 740, 66, (*GOLD, a), True, 2)
        text(ctx, f"new section {NS} ({TOPS[-1][1]}): " + ("MADE IT" if RESULT == "MADE IT" else "FAILED (" + RESULT.lower() + ")"), 540, 830, 44,
             (*(NEWC if RESULT == "MADE IT" else (1, .35, .3)), a), True, 2)
        text(ctx, "plain physics · the run never resets", 540, 890, 36, (1, 1, 1, .75 * a))
        text(ctx, f"NEXT: +1 NEW SECTION ({NS + 1})" if RESULT == "MADE IT" else f"NEXT: FIX {NS} + ADD SECTION {NS + 1}", 540, 1000, 56, (*GOLD, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1090, 52, (*GOLD, a), True, 3)
        text(ctx, "to see the run grow", 540, 1150, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "result", RESULT)
