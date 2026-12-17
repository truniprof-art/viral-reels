"""LAST ONE IN THE RING (exp_rumble v3, 2026-12-17 12:47 slot: judge fix — bigger zoom, settle before lunges, roster at the bottom; engine from rumble.py; D74 — viewer request from a Facebook comment).
Side view of a plain generic ring (mat + two corner posts with ropes). 8 IDENTICAL faceless crash-test dummies (same mass,
same shape, only colour differs). Every SHOVE_DT seconds the seed picks one dummy still in the ring; it lunges at the
nearest other dummy (velocity toward it + a lift). Lunges get harder every second. A dummy whose torso ends up outside the
ropes and below the mat level is OUT. Last one in the ring wins. Plain pymunk ragdolls, one run, seed fixed before.
ONLY the generic battle-royal mechanic: no show names, logos, belts, wrestlers, music or show look. No blood, no gore.
usage: EP=N SEED=1 python3 -B rumble.py OUT.mp4    (DRY=1 prints the result only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
SEED = int(os.environ.get("SEED", "1"))
RW = float(os.environ.get("RW", "280"))          # half width of the ring (rope posts at +-RW)
ROPE = float(os.environ.get("ROPE", "120"))      # top rope height above the mat
V0 = float(os.environ.get("V0", "650")); DV = float(os.environ.get("DV", "45")); LIFT = float(os.environ.get("LIFT", "420"))
SHOVE_DT = float(os.environ.get("SDT", "0.35"))
HEAD = os.environ.get("HEAD", "LAST ONE IN THE RING WINS")
rng = np.random.default_rng(SEED)
COLS = [("RED", (.95, .25, .25)), ("BLUE", (.25, .5, 1)), ("YELLOW", (1, .85, .15)), ("GREEN", (.3, .8, .35)),
        ("PINK", (1, .45, .75)), ("ORANGE", (1, .55, .1)), ("CYAN", (.3, .9, 1)), ("PURPLE", (.6, .35, .95))]
N = len(COLS)

sp = pymunk.Space(); sp.gravity = (0, 1500); sp.iterations = 30
mat = pymunk.Segment(sp.static_body, (-RW, 0), (RW, 0), 8); mat.friction = .9; mat.elasticity = .2; sp.add(mat)
for sx in (-1, 1):                                  # posts (ropes are drawn between them; top rope = post top)
    p = pymunk.Segment(sp.static_body, (sx * RW, 0), (sx * RW, -ROPE), 6); p.friction = .5; p.elasticity = .6; sp.add(p)
FLOOR = 260
fl = pymunk.Segment(sp.static_body, (-3000, FLOOR), (3000, FLOOR), 8); fl.friction = .9; sp.add(fl)
apron = pymunk.Poly(sp.static_body, [(-RW, 8), (RW, 8), (RW, FLOOR), (-RW, FLOOR)]); sp.add(apron)

def dummy(k, x, y):
    parts = {}; g = pymunk.ShapeFilter(group=k + 1)
    def box(n, px, py, w, h, m):
        b = pymunk.Body(m, pymunk.moment_for_box(m, (w, h))); b.position = (px, py)
        s = pymunk.Poly.create_box(b, (w, h), 4); s.friction = .7; s.elasticity = .2; s.filter = g; sp.add(b, s); parts[n] = (b, w, h); return b
    torso = box("torso", x, y, 30, 64, 6)
    hb = pymunk.Body(2, pymunk.moment_for_circle(2, 0, 19)); hb.position = (x, y - 52)
    hs = pymunk.Circle(hb, 19); hs.friction = .7; hs.elasticity = .2; hs.filter = g; sp.add(hb, hs); parts["head"] = (hb, 38, 38)
    a1 = box("arm", x - 6, y - 4, 12, 52, 1); a2 = box("arm2", x + 6, y - 4, 12, 52, 1)
    l1 = box("leg", x - 7, y + 60, 14, 62, 2); l2 = box("leg2", x + 7, y + 60, 14, 62, 2)
    for (o, pp) in [(hb, (x, y - 34)), (a1, (x - 6, y - 28)), (a2, (x + 6, y - 28)), (l1, (x - 7, y + 30)), (l2, (x + 7, y + 30))]:
        sp.add(pymunk.PivotJoint(torso, o, pp)); sp.add(pymunk.RotaryLimitJoint(torso, o, -1.5, 1.5))
    return parts
order = rng.permutation(N)                           # spots in the ring by seed
spots = np.linspace(-RW + 45, RW - 45, N)
DUM = {}
for slot, k in enumerate(order):
    DUM[int(k)] = dummy(int(k), float(spots[slot]), -100 - 60 * (slot % 2))

def inring(k):
    x, y = DUM[k]["torso"][0].position
    return abs(x) < RW + 10 and y < 20
FR = []; OUTS = {}; SHOVES = []; DT = 1 / 120; t = 0.0; TMAX = float(os.environ.get("TMAX", "40")); nxt = float(os.environ.get("SETTLE", "0")); done_t = None
while t < TMAX:
    for _ in range(4):
        if t >= nxt:
            nxt += SHOVE_DT
            alive = [k for k in DUM if k not in OUTS and inring(k)]
            if len(alive) >= 2:
                a = int(rng.choice(alive)); ax = DUM[a]["torso"][0].position
                tg = min((k for k in alive if k != a), key=lambda k: abs(DUM[k]["torso"][0].position.x - ax.x))
                dx = DUM[tg]["torso"][0].position.x - ax.x; v = V0 + DV * t; s = 1 if dx >= 0 else -1
                for (b, _, _) in DUM[a].values(): b.velocity = (s * v, -LIFT)
                SHOVES.append((t, a, tg))
        sp.step(DT); t += DT
    for k in DUM:
        if k in OUTS: continue
        x, y = DUM[k]["torso"][0].position
        if abs(x) > RW + 10 and y > 30: OUTS[k] = t
        elif y > FLOOR + 400: OUTS[k] = t
    FR.append((t, {k: {n: (tuple(v[0].position), v[0].angle) for n, v in d.items()} for k, d in DUM.items()}))
    left = [k for k in DUM if k not in OUTS]
    if done_t is None and len(left) <= 1: done_t = t
    if done_t is not None and t > done_t + 1.0: break
TEND = FR[-1][0]; LEFT = [k for k in DUM if k not in OUTS]
print("outs", [(COLS[k][0], round(v, 2)) for k, v in sorted(OUTS.items(), key=lambda z: z[1])],
      "left", [COLS[k][0] for k in LEFT], "end", round(TEND, 2), "shoves", len(SHOVES), flush=True)
if os.environ.get("DRY"): sys.exit()

OFF = float(os.environ.get("OFF", "0"))
FR = FR[int(OFF * 30):]; TEND -= OFF
OUTS = {k: v - OFF for k, v in OUTS.items()}; SHOVES = [(a - OFF, b, c) for (a, b, c) in SHOVES if a >= OFF]
OEND = TEND; CARD = float(os.environ.get("CARD", "2.8"))
BAN = {}; _prev = -9.0
for k, tk in sorted(OUTS.items(), key=lambda z: z[1]):
    if tk >= -1.0: BAN[k] = max(tk, _prev + 1.0); _prev = BAN[k]
BANEND = _prev + 1.0
if BANEND > OEND - .3: OEND = BANEND + .3
END = OEND + CARD
syn = Synth(END + 1); syn.pad(0, [43, 50, 55, 62], END, .05)
for (ts, a, tg) in SHOVES:
    if ts >= 0: syn.kick(ts + .05, .45)
for i, (k, to) in enumerate(sorted(OUTS.items(), key=lambda z: z[1])):
    if to >= 0: syn.bell(to, 76 - i, .45); syn.mallet(to + .08, 62, .3)
syn.bell(OEND + .2, 69, .5); syn.bell(OEND + .5, 76, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .15)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
Z = float(os.environ.get("Z", "1.75")); CY = int(os.environ.get("CY", "980")); BLK = (.08, .08, .1)

def draw_dummy(ctx, col, fr, dim=False):
    for n in ["arm", "leg", "torso", "head", "leg2", "arm2"]:
        pos, ang = fr[n]; ctx.save(); ctx.translate(*pos); ctx.rotate(ang)
        c = col if not dim else tuple(.55 * x + .3 for x in col)
        if n == "head":
            ctx.set_source_rgb(*c); ctx.arc(0, 0, 19, 0, 6.3); ctx.fill()
            ctx.set_source_rgb(*BLK); ctx.set_line_width(3); ctx.arc(0, 0, 19, 0, 6.3); ctx.stroke()
            ctx.move_to(0, 0); ctx.arc(0, 0, 19, 0, math.pi / 2); ctx.close_path(); ctx.fill()
        else:
            w, h = {"torso": (30, 64), "arm": (12, 52), "arm2": (12, 52), "leg": (14, 62), "leg2": (14, 62)}[n]
            ctx.set_source_rgb(*c); ctx.rectangle(-w / 2, -h / 2, w, h); ctx.fill()
            ctx.set_source_rgb(*BLK); ctx.set_line_width(3); ctx.rectangle(-w / 2, -h / 2, w, h); ctx.stroke()
        ctx.restore()

for f in range(int(END * FPS)):
    to = f / FPS; t = min(to, OEND); fi = min(len(FR) - 1, int(t * FPS)); _, dfr = FR[fi]
    ctx = vid.ctx()
    gr = cairo.LinearGradient(0, 0, 0, 1920); gr.add_color_stop_rgb(0, .45, .72, 1); gr.add_color_stop_rgb(1, .85, .93, 1)
    ctx.set_source(gr); ctx.paint()
    ctx.save(); ctx.translate(540, CY); ctx.scale(Z, Z)
    ctx.set_source_rgb(.55, .6, .68); ctx.rectangle(-1000, FLOOR, 2000, 1000); ctx.fill()        # arena floor
    ctx.set_source_rgb(.2, .3, .5); ctx.rectangle(-700, 8, 1400, 2000); ctx.fill()          # apron
    ctx.set_source_rgb(.95, .95, .97); ctx.rectangle(-RW - 6, -6, 2 * RW + 12, 16); ctx.fill()  # mat
    for sx in (-1, 1):
        ctx.set_source_rgb(.25, .25, .3); ctx.rectangle(sx * RW - 8, -ROPE - 10, 16, ROPE + 14); ctx.fill()
    for k in DUM: draw_dummy(ctx, COLS[k][1], dfr[k], k in OUTS and OUTS[k] <= t)
    for (hy, c) in [(ROPE, (1, .82, .1)), (ROPE * .62, (1, .82, .1)), (ROPE * .26, (1, .82, .1))]:   # ropes in front
        ctx.set_source_rgba(*c, .9); ctx.set_line_width(7); ctx.move_to(-RW, -hy); ctx.line_to(RW, -hy); ctx.stroke()
    ctx.restore()
    for (ts, a, tg) in SHOVES:                       # flash when a lunge starts
        d = t - ts
        if 0 <= d < .25:
            px, py = dfr[a]["torso"][0]; ctx.set_source_rgba(1, 1, 1, .5 * (1 - d / .25))
            ctx.arc(540 + px * Z, CY + py * Z, 70 * (1 + 2 * d), 0, 6.3); ctx.set_line_width(6); ctx.stroke()
    text(ctx, HEAD, 540, 175, 64, (1, 1, 1, 1), True, 2)
    text(ctx, "A FACEBOOK COMMENT ASKED FOR A RUMBLE", 540, 235, 34, (.08, .08, .1, .85), True, 1)
    for j, (nm, col) in enumerate(COLS):
        x = 135 + (j % 4) * 270; y = 1560 + (j // 4) * 82; out = j in OUTS and OUTS[j] <= t
        ctx.set_source_rgba(*col, .3 if out else 1); ctx.rectangle(x - 120, y, 240, 68); ctx.fill()
        text(ctx, "OUT" if out else nm, x, y + 48, 36, (1, 1, 1, .6) if out else (1, 1, 1, 1), True)
    nin = N - sum(1 for k in OUTS if OUTS[k] <= t)
    text(ctx, f"{nin} LEFT", 540, CY + 210 * Z, 130, (1, 1, 1, .97), True, 4)
    text(ctx, "8 identical dummies · lunges get harder every second", 540, CY + 250 * Z, 34, (1, 1, 1, .75))
    for k, tk in BAN.items():
        d = t - tk
        if 0 <= d < 1.0:
            a = min(1, d / .08) * min(1, (1 - d) / .2)
            ctx.set_source_rgba(*COLS[k][1], a); ctx.rectangle(0, 330, 1080, 150); ctx.fill()
            text(ctx, f"{COLS[k][0]} IS OUT!", 540, 435, 96, (1, 1, 1, a), True, 4)
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        if len(LEFT) == 1:
            text(ctx, f"{COLS[LEFT[0]][0]} WINS", 540, 760, 120, (*COLS[LEFT[0]][1], a), True, 2)
        else:
            text(ctx, "NOBODY LEFT", 540, 760, 100, (1, 1, 1, a), True, 2)
        text(ctx, "8 identical dummies · one plain run · no edits", 540, 870, 38, (1, 1, 1, .8 * a))
        text(ctx, os.environ.get("NEXT", "NEXT: THE WINNER vs 7 NEW DUMMIES"), 540, 980, 44, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1080, 56, (1, .76, .2, a), True, 3)
        text(ctx, "to see if the winner can do it again", 540, 1145, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "left", [COLS[k][0] for k in LEFT])
