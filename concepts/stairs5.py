"""DUMMY DISMOUNT v5 (exp_stairs reel 8+, 2026-12-14 19:47; D69 fixes: shorter end card (2.5 s), in-action NEXT strip during the last 2 s of the fall (D69-2)).
DUMMY DISMOUNT v4 (exp_stairs reel 6+, 2026-12-13 09:47; D67 fix: STAIRS LEFT counter inside the record bar so the viewer sees whether the record can still fall; popups clamped inside the frame).
DUMMY DISMOUNT v3 (exp_stairs reel 4+, 2026-12-12 09:47; D66 fixes: max ONE text line at frame 0 (compact HUD),
end card right after the dummy stops, steeper stairs so the run ends <=10 s).
v2 header follows.
DUMMY DISMOUNT v2 (exp_stairs reel 2+, 2026-12-11 19:47; D65 upgrades: smaller dummy/wider camera that leads the fall,
0.3x slow-mo + freeze on the biggest hit, live RECORD bar vs the previous record, chunkier impact sound).
Based on stairs.py (exp_stairs, reel 1+, started 2026-12-11 15:47 slot; D64 pitch in the 09:47 push, silence = yes).
A faceless crash-test dummy ragdoll (pymunk: head, torso, 4 limbs on pivot joints) is already tumbling down a staircase
at frame 0. Every collision impulse adds DAMAGE points (head hits x3). No blood, no gore: a test dummy and a score.
Plain sim: start push and stairs fixed before the render, the score is whatever the physics gives.
Reference (genre, not look): Ragdoll Super channel ~595.8M total views (vidIQ, channel-level).
usage: EP=N STEPS=12 SEED=1 NEXT=20 python3 -B stairs.py OUT.mp4
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
STEPS = int(os.environ.get("STEPS", "12")); NEXT = os.environ.get("NEXT", "20")
FINAL = bool(os.environ.get("FINAL")); SEED = int(os.environ.get("SEED", "1")); TMAX = float(os.environ.get("TMAX", "14"))
SW, SH = float(os.environ.get("SW", "120")), float(os.environ.get("SH", "120"))
rng = np.random.default_rng(SEED)

sp = pymunk.Space(); sp.gravity = (0, 1500); sp.iterations = 30
sb = sp.static_body
pts = [(-400, 0), (0, 0)]
for i in range(STEPS):
    pts += [(i * SW, (i + 1) * SH), ((i + 1) * SW, (i + 1) * SH)]
pts += [(STEPS * SW + 1400, (STEPS) * SH)]
segs = []
for a, b in zip(pts, pts[1:]):
    s = pymunk.Segment(sb, a, b, 3); s.friction = .3; s.elasticity = .4; s.collision_type = 2; sp.add(s); segs.append((a, b))
FLOOR = STEPS * SH

parts = {}
def box(name, x, y, w, h, m):
    b = pymunk.Body(m, pymunk.moment_for_box(m, (w, h))); b.position = (x, y)
    s = pymunk.Poly.create_box(b, (w, h), 6); s.friction = .7; s.elasticity = .3; s.filter = pymunk.ShapeFilter(group=1)
    s.collision_type = 1; s.part = name; sp.add(b, s); parts[name] = (b, w, h); return b
X, Y = float(os.environ.get("SX", "-120")), -150.0
torso = box("torso", X, Y, 46, 100, 6)
head_b = pymunk.Body(2, pymunk.moment_for_circle(2, 0, 30)); head_b.position = (X, Y - 82)
hs = pymunk.Circle(head_b, 30); hs.friction = .7; hs.elasticity = .3; hs.filter = pymunk.ShapeFilter(group=1); hs.collision_type = 1; hs.part = "head"
sp.add(head_b, hs); parts["head"] = (head_b, 60, 60)
ua_l = box("arm", X - 10, Y - 10, 18, 80, 1); ua_r = box("arm2", X + 10, Y - 10, 18, 80, 1)
lg_l = box("leg", X - 12, Y + 95, 22, 100, 2); lg_r = box("leg2", X + 12, Y + 95, 22, 100, 2)
def pin(a, b, p):
    j = pymunk.PivotJoint(a, b, p); sp.add(j)
    r = pymunk.RotaryLimitJoint(a, b, -1.6, 1.6); sp.add(r)
pin(torso, head_b, (X, Y - 55)); pin(torso, ua_l, (X - 10, Y - 45)); pin(torso, ua_r, (X + 10, Y - 45))
pin(torso, lg_l, (X - 12, Y + 48)); pin(torso, lg_r, (X + 12, Y + 48))
push = (float(rng.uniform(float(os.environ.get("PX0", "420")), float(os.environ.get("PX0", "420")) + 200)), float(rng.uniform(-350, -150)))
for b in [torso, head_b, ua_l, ua_r, lg_l, lg_r]:
    b.velocity = push; b.angular_velocity = float(rng.uniform(-3, 3))

HITS = []; T = [0.0]
def post(arb, space, data):
    imp = arb.total_impulse.length
    if imp < 900: return
    sh = arb.shapes[0] if hasattr(arb.shapes[0], "part") else arb.shapes[1]
    mul = 3 if sh.part == "head" else 1
    pts_ = int(imp / 60) * mul
    if pts_ >= 10: HITS.append((T[0], pts_, sh.part == "head", tuple(sh.body.position)))
sp.on_collision(1, 2, post_solve=post)

FR = []; DT = 1 / 120; t = 0.0; rest = 0.0
while t < TMAX:
    for _ in range(4):
        sp.step(DT); t += DT; T[0] = t
    FR.append((t, {k: (tuple(v[0].position), v[0].angle) for k, v in parts.items()}))
    if t < 1.0: rest = 0
    if torso.velocity.length < 30: rest += 1 / 30
    else: rest = 0
    if torso.position.y > FLOOR - 150: onfloor = locals().get('onfloor', 0) + 1 / 30
    if rest > .4 or locals().get('onfloor', 0) > .7: break
TEND = FR[-1][0]
# merge hits that are within 0.12 s into one popup
POP = []
for h in HITS:
    if POP and h[0] - POP[-1][0] < .12: POP[-1] = (POP[-1][0], POP[-1][1] + h[1], POP[-1][2] or h[2], POP[-1][3])
    else: POP.append(h)
TOTAL = sum(p[1] for p in POP); HEADS = sum(1 for p in POP if p[2])
BOTTOM = FR[-1][1]["torso"][0][1] > FLOOR - 200
print("hits", len(POP), "total", TOTAL, "head", HEADS, "end", round(TEND, 2), "first", POP[0][0] if POP else None, "bottom", BOTTOM, flush=True)
if os.environ.get("DRY"): sys.exit()
OFF = float(os.environ.get("OFF", "0"))   # start the clip OFF s into the (unchanged) simulation: open on the first impact
if OFF:
    FR = FR[int(OFF * 30):]; POP = [(th - OFF, p, hd, ps) for (th, p, hd, ps) in POP if th >= OFF - .05]; TEND -= OFF
    TOTAL = sum(p[1] for p in POP); HEADS = sum(1 for p in POP if p[2])

REC = int(os.environ.get("REC", "2811"))
BIG = max(POP, key=lambda p: p[1]) if POP else (0, 0, False, (0, 0))
TB = BIG[0]; SLO0, SLO1, FREEZE = TB - .12, TB + .18, .45   # sim window played at 0.3x, freeze at the hit
def o2s(o):            # output time -> sim time
    if o < SLO0: return o
    o -= SLO0; a = (TB - SLO0) / .3
    if o < a: return SLO0 + o * .3
    o -= a
    if o < FREEZE: return TB
    o -= FREEZE; b = (SLO1 - TB) / .3
    if o < b: return TB + o * .3
    return SLO1 + (o - b)
def s2o(s_):
    if s_ < SLO0: return s_
    if s_ <= TB: return SLO0 + (s_ - SLO0) / .3
    if s_ <= SLO1: return SLO0 + (TB - SLO0) / .3 + FREEZE + (s_ - TB) / .3
    return s_ + (SLO1 - SLO0) * (1 / .3 - 1) + FREEZE
OEND = s2o(TEND); print("bighit", BIG[1], BIG[2], "out_t", round(s2o(TB), 2), flush=True)
END = OEND + float(os.environ.get('CARD', '2.5'))
syn = Synth(END + 1); syn.pad(0, [43, 50, 55, 62], END, .06)
nrng = np.random.default_rng(7)
def thud(t0, v):     # chunkier impact: low kick + short filtered noise crunch (own synth)
    syn.kick(t0, min(1, .45 + v / 300)); n = int(.09 * SR); tt = np.arange(n) / SR
    x = np.convolve(nrng.uniform(-1, 1, n), np.ones(12) / 12, "same") * np.exp(-tt * 45)
    syn._add(t0, min(.9, .35 + v / 500) * x, float(nrng.uniform(-.3, .3)))
for (th, p, hd, _) in POP:
    o = s2o(th); thud(o, p); syn.mallet(o + .02, 72 + min(12, p // 40), .2)
    if hd: syn.bell(o, 84, .3)
ob = s2o(TB); syn.kick(ob + .01, 1.0); syn.bell(ob + .05, 60, .5, dec=2.5)
syn.bell(OEND + .2, 69, .5); syn.bell(OEND + .5, 76, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .18)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
Z = float(os.environ.get('Z', '1.5')); CAM = [None]
YEL, BLK = (1, .82, .15), (.08, .08, .1)


def draw_part(ctx, name, pos, ang):
    b, w, h = parts[name]
    ctx.save(); ctx.translate(*pos); ctx.rotate(ang)
    if name == "head":
        ctx.set_source_rgb(*YEL); ctx.arc(0, 0, 30, 0, 6.3); ctx.fill()
        ctx.set_source_rgb(*BLK); ctx.move_to(0, 0); ctx.arc(0, 0, 30, 0, math.pi / 2); ctx.close_path(); ctx.fill()
        ctx.move_to(0, 0); ctx.arc(0, 0, 30, math.pi, 1.5 * math.pi); ctx.close_path(); ctx.fill()
    else:
        ctx.set_source_rgb(*YEL); ctx.rectangle(-w / 2, -h / 2, w, h); ctx.fill()
        ctx.set_source_rgb(*BLK); ctx.set_line_width(4); ctx.rectangle(-w / 2, -h / 2, w, h); ctx.stroke()
        if name == "torso":
            ctx.arc(0, -10, 12, 0, 6.3); ctx.fill()
    ctx.restore()


for f in range(int(END * FPS)):
    to = f / FPS; t = o2s(min(to, OEND)) if to < OEND else TEND + (to - OEND); ctx = vid.ctx()
    fi = min(len(FR) - 1, int(t * FPS)); fr = FR[fi][1]
    tp = fr["torso"][0]; tq = FR[min(len(FR) - 1, fi + 8)][1]["torso"][0]
    tgt = (tp[0] + (tq[0] - tp[0]) * .6, tp[1] + (tq[1] - tp[1]) * .6 - 40)   # camera leads the fall, dummy kept below the HUD
    CAM[0] = tgt if CAM[0] is None else (CAM[0][0] + (tgt[0] - CAM[0][0]) * .2, CAM[0][1] + (tgt[1] - CAM[0][1]) * .2)
    shake = 0
    for (th, p, hd, _) in POP:
        if 0 <= t - th < .15 and not (SLO0 <= t <= SLO1): shake = max(shake, min(18, p / 25) * (1 - (t - th) / .15))
    ctx.save(); ctx.translate(540 + shake * math.sin(t * 90), 960 + shake * math.cos(t * 77)); ctx.scale(Z, Z); ctx.translate(-CAM[0][0], -CAM[0][1])
    ctx.set_source_rgb(.2, .22, .3)
    ctx.move_to(pts[0][0], pts[0][1])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.line_to(pts[-1][0], FLOOR + 3000); ctx.line_to(pts[0][0], FLOOR + 3000); ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(.55, .6, .75); ctx.set_line_width(6)
    for a, b in segs: ctx.move_to(*a); ctx.line_to(*b)
    ctx.stroke()
    for i in range(STEPS):
        text(ctx, str(i + 1), i * SW + SW / 2, (i + 1) * SH + 50, 34, (1, 1, 1, .25), True)
    for name in ["arm", "leg", "torso", "head", "leg2", "arm2"]:
        draw_part(ctx, name, *fr[name])
    for (th, p, hd, pos) in POP:
        d = t - th
        if 0 <= d < .9:
            a = min(1, d / .05) * (1 - d / .9)
            text(ctx, f"+{p}" + (" HEAD!" if hd else ""), max(CAM[0][0] - 540 / Z + 140, min(pos[0] + 70, CAM[0][0] + 540 / Z - 160)), pos[1] - 100 - 40 * d, 28 if not hd else 34,
                 (1, .35, .3, a) if hd else (1, 1, 1, a), True, 2)
    ctx.restore()
    score = sum(p for (th, p, _, _) in POP if th <= t)
    if SLO0 <= t <= SLO1 and to < OEND:
        text(ctx, f"+{BIG[1]}" + (" HEAD!" if BIG[2] else ""), 540, 1650, 90, (1, .35, .3, 1 if t >= TB else .0), True, 2)
    # ONE text line at frame 0 (D66): live damage vs record + thin bar (no title block)
    bx, by, bw = 140, 250, 800; fr_ = min(1, score / REC)
    ctx.set_source_rgba(1, 1, 1, .15); ctx.rectangle(bx, by, bw, 22); ctx.fill()
    ctx.set_source_rgba(*((1, .35, .3) if score > REC else YEL), 1); ctx.rectangle(bx, by, bw * fr_, 22); ctx.fill()
    reached = max(0, min(STEPS, int(max(FR[k][1]["torso"][0][0] for k in range(fi + 1)) // SW) + 1)) if tp[0] > 0 else 0
    left = STEPS - reached
    ctx.set_source_rgba(.08, .08, .1, .85); ctx.rectangle(bx, by + 28, bw, 46); ctx.fill()
    text(ctx, f"STAIRS LEFT: {left}" if left > 0 else "BOTTOM", 540, by + 64, 38, (1, 1, 1, .95), True, 2)
    if score > REC: text(ctx, f"{score:,}  NEW RECORD!", 540, 210, 72, (1, .35, .3, 1), True, 2)
    else: text(ctx, f"{score:,} / {REC:,} RECORD", 540, 210, 72, (*YEL, 1), True, 2)
    if OEND - 2.0 <= to < OEND + .1:   # D69-2: the next promise is on screen while the action is still running
        a2 = min(1, (to - OEND + 2.0) / .25)
        ctx.set_source_rgba(.08, .08, .1, .8 * a2); ctx.rectangle(0, 1700, 1080, 110); ctx.fill()
        text(ctx, "LAST STAIRS EPISODE · FOLLOW @CRUSH.MULTIPLY" if FINAL else f"NEXT: {NEXT} STAIRS · FOLLOW @CRUSH.MULTIPLY", 540, 1770, 40, (1, .76, .2, a2), True, 2)
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        text(ctx, f"{STEPS} STAIRS: {TOTAL:,}", 540, 760, 92, (*YEL, a), True, 2)
        text(ctx, f"{len(POP)} hits · {HEADS} to the head · plain physics", 540, 840, 38, (1, 1, 1, .8 * a))
        text(ctx, ("NEW RECORD! old: " if TOTAL > REC else "record stays: ") + f"{REC:,}", 540, 900, 40, (1, .35, .3, a) if TOTAL > REC else (1, 1, 1, .8 * a), True, 2)
        if FINAL:
            text(ctx, "LAST STAIRS EPISODE — SERIES CLOSED", 540, 1000, 50, (1, .76, .2, a), True, 2)
            text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1090, 52, (1, .76, .2, a), True, 3)
            text(ctx, "a new physics experiment every day", 540, 1150, 34, (1, 1, 1, .75 * a))
        else:
            text(ctx, f"NEXT: {NEXT} STAIRS — NEW RECORD?", 540, 1000, 54, (1, .76, .2, a), True, 2)
            text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1090, 52, (1, .76, .2, a), True, 3)
            text(ctx, "to see the record fall", 540, 1150, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "total", TOTAL)
