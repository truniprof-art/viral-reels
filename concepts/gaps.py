"""THE ENDLESS RUN v3 — GAP JUMPS (exp_run reel 1, 2026-12-18 12:47 slot; D76(4) retry with a visible way to fail).
One marble, one try, a run of ramps with red pits between them. Every gap is wider than the one before;
every episode adds +1 wider gap at the end. Falls in a pit = run over. Plain pymunk, geometry fixed before
the run (gap widths by formula G0 + k*DG), marble never steered.
Frame 0: the marble is already mid-air over gap 1 (clip opens OFF s into the unchanged simulation).
Reference (genre, not look): Marble Run ONE youtube.com/shorts/lvJ6CM8Ly1w 4.97M (vidIQ, via format-inventor).
usage: EP=N NG=4 python3 -B gaps.py OUT.mp4   (DRY=1 = simulate only)
"""
import math, os, sys
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
NG = int(os.environ.get("NG", "4")); G0 = float(os.environ.get("G0", "110")); DG = float(os.environ.get("DG", "45"))
SL = float(os.environ.get("SL", "420")); ANG = math.radians(float(os.environ.get("ANG", "24")))
LIP = math.radians(float(os.environ.get("LIP", "14"))); DROP = float(os.environ.get("DROP", "70"))
R = 22.0
sp = pymunk.Space(); sp.gravity = (0, 2200); sp.iterations = 30
sb = sp.static_body
SEGS = []; GAPS = []   # (x0, x1, lip_y, land_y)

def seg(a, b, el=.15, fr=.5, kind="track"):
    s = pymunk.Segment(sb, a, b, 6); s.elasticity = el; s.friction = fr; sp.add(s); SEGS.append((a, b, kind)); return s

x, y = 0.0, 0.0
seg((x - 60, y - 200), (x - 60, y))         # back wall
for k in range(NG + 1):
    # downhill ramp
    x2, y2 = x + SL * math.cos(ANG), y + SL * math.sin(ANG)
    seg((x, y), (x2, y2)); x, y = x2, y2
    if k == NG:
        seg((x, y), (x + 260, y)); seg((x + 260, y), (x + 260, y - 160), kind="wall")
        FINISH = (x, x + 260, y); break
    # kicker lip
    x2, y2 = x + 50 * math.cos(LIP), y - 50 * math.sin(LIP)
    seg((x, y), (x2, y2)); x, y = x2, y2
    g = G0 + k * DG
    lip = (x, y)
    x += g; y += DROP
    GAPS.append((lip[0], x, lip[1], y))
    seg((x, y - 4), (x, y + 700), kind="pitwall")     # landing edge wall going down into the pit
PIT_Y = max(gp[3] for gp in GAPS) + 420
for (x0, x1, ly, ld) in GAPS:
    seg((x0, ly), (x0, ld + 700), kind="pitwall"); seg((x0, ld + 700), (x1, ld + 700), el=.05, fr=1, kind="pit")

m = pymunk.Body(1, pymunk.moment_for_circle(1, 0, R)); m.position = (0, -R - 4); m.velocity = (250, 0)
ms = pymunk.Circle(m, R); ms.elasticity = .15; ms.friction = .7; sp.add(m, ms)

FR = []; DT = 1 / 240; t = 0.0; RESULT = None; TRES = None; CLEARED = []; TAIR = []
inair = False; HITS = []; prev_v = m.velocity
TMAX = 20
while t < TMAX:
    for _ in range(8):
        sp.step(DT); t += DT
        dv = (m.velocity - prev_v).length; prev_v = m.velocity
        if dv > 260: HITS.append((t, dv))
    FR.append((t, tuple(m.position), m.angle))
    px, py = m.position
    gi = len(CLEARED)
    if RESULT is None and gi < NG:
        x0, x1, ly, ld = GAPS[gi]
        if px > x0 and not inair and py < ly + 10: inair = True; TAIR.append(t)
        if px > x1 + R and py < ld + 5: CLEARED.append(t); inair = False
        elif py > ld + 40: RESULT, TRES = f"FELL IN PIT {gi + 1}", t
    if RESULT is None and gi == NG and FINISH[0] + 60 < px: RESULT, TRES = "MADE IT", t
    if RESULT is None and gi < NG and m.velocity.length < 15 and t > 2: RESULT, TRES = "STUCK", t
    if RESULT and t - TRES > (1.2 if RESULT.startswith("FELL") else .6): break
TEND = FR[-1][0]
print("result", RESULT, "t", TRES and round(TRES, 2), "cleared", [round(c, 2) for c in CLEARED], "air", [round(a, 2) for a in TAIR],
      "gaps", [round(g[1] - g[0]) for g in GAPS], flush=True)
if os.environ.get("DRY"): sys.exit()

OFF = float(os.environ.get("OFF", str(max(0, TAIR[1] - .3)) if len(TAIR) > 1 else "0"))
FR = [(tt - OFF, p, a) for (tt, p, a) in FR if tt >= OFF]; HITS = [(th - OFF, v) for th, v in HITS if th >= OFF]
CLEARED = [c - OFF for c in CLEARED]; TAIR = [a - OFF for a in TAIR]; TRES -= OFF; TEND -= OFF
SLOW = 0.6     # slow-mo over the newest gap, labelled on screen
# build a time map: real playback time -> sim time (slow over the last gap)
ns0 = TAIR[NG - 1] - .25 if len(TAIR) >= NG else None
ns1 = (CLEARED[NG - 1] + .3) if len(CLEARED) >= NG else (TRES + .3 if ns0 is not None else None)
def sim_t(to):
    if ns0 is None or to <= ns0: return to
    span = (ns1 - ns0) / SLOW
    if to <= ns0 + span: return ns0 + (to - ns0) * SLOW
    return ns1 + (to - ns0 - span)
PLAY_END = TEND + ((ns1 - ns0) / SLOW - (ns1 - ns0) if ns0 is not None else 0)
def play_t(st):
    if ns0 is None or st <= ns0: return st
    if st <= ns1: return ns0 + (st - ns0) / SLOW
    return st + (ns1 - ns0) / SLOW - (ns1 - ns0)
END = PLAY_END + 3.0
syn = Synth(END + 1); syn.pad(0, [43, 50, 55, 62], END, .05)
for (th, v) in HITS:
    syn.kick(play_t(th), min(.8, .2 + v / 2000)); syn.mallet(play_t(th), 60 + int(th * 5) % 12, .3)
for i, c in enumerate(CLEARED):
    if c < 0: continue
    syn.bell(play_t(c), 72 + 3 * i, .5); syn.bell(play_t(c) + .1, 79 + 3 * i, .4)
if RESULT == "MADE IT": [syn.bell(play_t(TRES) + d, n, .6) for d, n in ((0, 72), (.12, 79), (.24, 84))]
else: syn.kick(play_t(TRES), 1.0); syn.bell(play_t(TRES) + .1, 45, .5, dec=2)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
MAR, TRK, GOLD, RED = (.98, .78, .25), (.97, .97, 1), (1, .76, .2), (.95, .22, .22)
Z = 2.3; CAM = [None]
def at(st):
    i = max(0, min(len(FR) - 1, int(round(st * FPS))))
    return FR[i]
for f in range(int(END * FPS)):
    to = f / FPS; st = min(sim_t(min(to, PLAY_END)), TEND); ctx = vid.ctx()
    _, mp, ma = at(st); _, fq, _ = at(st + .25)
    tgt = (mp[0] + (fq[0] - mp[0]) * .6 + 60, mp[1] + 120)
    CAM[0] = tgt if CAM[0] is None else (CAM[0][0] + (tgt[0] - CAM[0][0]) * .2, CAM[0][1] + (tgt[1] - CAM[0][1]) * .12)
    g_ = cairo.LinearGradient(0, 0, 0, 1920); g_.add_color_stop_rgb(0, .16, .36, .72); g_.add_color_stop_rgb(1, .06, .1, .22)
    ctx.set_source(g_); ctx.paint()
    ctx.save(); ctx.translate(540, 860); ctx.scale(Z, Z); ctx.translate(-CAM[0][0], -CAM[0][1])
    # pits: red glow
    for i, (x0, x1, ly, ld) in enumerate(GAPS):
        new = i == NG - 1
        for j in range(12):
            ctx.set_source_rgba(.75 + .02 * j, .12, .14, .55 + .035 * j); ctx.rectangle(x0, ld + 20 + j * 57, x1 - x0, 57); ctx.fill()
        text(ctx, "PIT", (x0 + x1) / 2, ld + 330, 54, (1, 1, 1, .95), True, 4)
        text(ctx, "FALL = RUN OVER", (x0 + x1) / 2, ld + 390, 24, (1, 1, 1, .9), True, 2)
    ctx.set_line_cap(1)
    for a, b, kind in SEGS:
        col = {"pit": RED, "pitwall": (.5, .2, .22), "wall": (.35, .38, .5)}.get(kind, TRK)
        ctx.new_path(); ctx.set_source_rgb(*col); ctx.set_line_width(14); ctx.move_to(*a); ctx.line_to(*b); ctx.stroke()
    fx0, fx1, fy = FINISH
    ctx.set_source_rgb(*GOLD); ctx.set_line_width(14); ctx.move_to(fx0 + 40, fy); ctx.line_to(fx1, fy); ctx.stroke()
    text(ctx, "FINISH", (fx0 + fx1) / 2 + 20, fy - 60, 34, (*GOLD, 1), True, 3)
    fi = int(round(st * FPS))
    for k in range(1, 12):
        p = FR[max(0, min(len(FR) - 1, fi - k))][1]
        ctx.new_path(); ctx.set_source_rgba(*MAR, .3 * (1 - k / 12)); ctx.arc(p[0], p[1], R * (1 - k / 16), 0, 6.3); ctx.fill()
    ctx.new_path(); ctx.save(); ctx.translate(*mp); ctx.rotate(ma); ctx.set_source_rgb(*MAR); ctx.arc(0, 0, R, 0, 6.3); ctx.fill()
    ctx.restore()
    ctx.save(); ctx.translate(*mp)
    for ex in (-.36, .36):
        ctx.new_path(); ctx.set_source_rgb(1, 1, 1); ctx.arc(ex * R, -.15 * R, .3 * R, 0, 6.3); ctx.fill()
        ctx.new_path(); ctx.set_source_rgb(.05, .05, .1); ctx.arc(ex * R + .06 * R, -.02 * R, .16 * R, 0, 6.3); ctx.fill()
    ctx.new_path(); ctx.set_source_rgb(.35, .15, .05); ctx.arc(0, .42 * R, .16 * R, 0, 6.3); ctx.fill()
    ctx.restore(); ctx.restore()
    if to < PLAY_END + .1:
        ncl = sum(1 for c in CLEARED if c <= st)
        text(ctx, f"WILL IT CLEAR ALL {NG}?", 540, 200, 80, (*GOLD, 1), True, 2)
        for i in range(NG):
            cx = 540 + (i - (NG - 1) / 2) * 120
            done = i < ncl; failed = RESULT and RESULT.startswith("FELL") and st >= TRES and i == ncl
            ctx.set_source_rgba(*((.35, .95, .55) if done else RED if failed else (1, 1, 1)), 1 if done or failed else .25)
            ctx.new_path(); ctx.arc(cx, 300, 34, 0, 6.3); ctx.fill()
            text(ctx, str(i + 1), cx, 312, 34, (0.05, .05, .08, 1), True)
        if ns0 is not None and ns0 <= st <= ns1: text(ctx, "slow-mo 0.6x", 540, 1800, 28, (1, 1, 1, .6))
    if RESULT and TRES <= st and to < PLAY_END + .1:
        text(ctx, "MADE IT!" if RESULT == "MADE IT" else RESULT + "!", 540, 1430, 92 if RESULT == "MADE IT" else 78,
             (*(GOLD if RESULT == "MADE IT" else (1, .35, .3)), 1), True, 3)
    if to >= PLAY_END + .1:
        a = min(1, (to - PLAY_END - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        text(ctx, f"THE ENDLESS RUN: {NG} GAPS", 540, 740, 66, (*GOLD, a), True, 2)
        text(ctx, ("made it to the finish" if RESULT == "MADE IT" else RESULT.lower()), 540, 830, 46,
             (*((.35, .95, .55) if RESULT == "MADE IT" else (1, .35, .3)), a), True, 2)
        text(ctx, "plain physics · one try · nothing steered", 540, 890, 36, (1, 1, 1, .75 * a))
        text(ctx, f"NEXT: {NG + 1} GAPS, THE NEW ONE WIDER", 540, 1000, 54, (*GOLD, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1090, 52, (*GOLD, a), True, 3)
        text(ctx, "to see if it survives one more gap", 540, 1150, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "result", RESULT)
