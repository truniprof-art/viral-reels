"""BOUNCE MELODY v2 (D46/D51 day slot, 2026-12-07). usage: EP=N python3 -B bounce_melody2.py OUT.mp4
v1 + Kolya's 'make it more intense': one ball in a ring, real gravity, elastic. Every WALL bounce plays the NEXT note of
'In the Hall of the Mountain King' (Grieg, 1875 -- public-domain composition, our own synth) and grows the ball.
At the halfway point the ball SPLITS into two (area conserved) -> twice the bounces, the tune doubles its speed.
Balls collide with each other (equal-mass elastic). Every impact leaves a string to the ball that made it -> dense web.
When both balls are too big to move (each ~half the ring) the ring jams = the drop. Growth per bounce is calibrated by
simulation so the jam lands at ~0:00; nothing is staged."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
C = np.array([540.0, 1090.0]); RC = 450.0; R0 = 20.0; RMAX = RC / 2 - 10
G = 6000.0; T_SPLIT = float(os.environ.get("BM_SPLIT", "13.0")); T_END = 29.4; END = 33.4; DT = 1 / 1000
P0 = np.array([540.0, 840.0])
THEME = [57, 59, 60, 62, 64, 60, 64, 63, 59, 63, 62, 58, 62, 57, 59, 60, 62, 64, 60, 64, 69, 67, 64, 60, 64, 67]
TRANS = [0, 0, 7, 7, 12, 12, 19, 19, 24, 24, 24, 24, 24, 24]
MEL = [m + 12 + tr for tr in TRANS for m in THEME]
HUES = [.58, .02]


def sim(g1, g2, vx, record=False):
    """g1 = growth per bounce before the split, g2 = after. Returns (t_jam, hits[, traj, bumps, t_split_pos])."""
    P = [P0.copy()]; V = [np.array([vx, 0.0])]; R = [R0]
    hits, traj, bumps = [], [], []; t = 0.0; split = False; tnext = 0.0
    while t < END:
        if record and t >= tnext - 1e-9:
            traj.append((t, [p.copy() for p in P], list(R))); tnext += 1 / FPS
        if not split and t >= T_SPLIT:            # split: area conserved, two halves fly apart sideways
            r = R[0] / math.sqrt(2); p = P[0]; v = V[0]
            P = [p + [-r, 0], p + [r, 0]]; V = [v + [-380, -150], v + [380, -150]]; R = [r, r]; split = True
            if record: bumps.append((t, p.copy(), "split"))
        moving = False
        for i in range(len(P)):
            if R[i] >= RMAX: continue
            moving = True
            V[i][1] += G * DT; P[i] += V[i] * DT
            d = P[i] - C; dist = math.hypot(*d)
            if dist + R[i] > RC:
                n = d / dist; vn = V[i] @ n
                if vn > 0:
                    V[i] -= 2 * vn * n
                    hits.append((t, C + n * RC, R[i], i))
                    R[i] = min(RMAX, R[i] + (g2 if split else g1))
                P[i] = C + n * (RC - R[i] - .01)
        if split:                                   # ball-ball elastic collision, equal mass
            d = P[1] - P[0]; dist = max(1e-6, math.hypot(*d)); ov = R[0] + R[1] - dist
            if ov > 0:
                n = d / dist; rv = (V[1] - V[0]) @ n
                if rv < 0:
                    V[0] += rv * n; V[1] -= rv * n
                    if record: bumps.append((t, P[0] + n * R[0], "bump"))
                P[0] -= n * ov / 2; P[1] += n * ov / 2
                for i in range(2):                  # keep inside the ring after separation
                    dd = P[i] - C; di = math.hypot(*dd)
                    if di + R[i] > RC: P[i] = C + dd / di * (RC - R[i] - .01)
        if split and not moving:
            if record:                              # frozen jam until the end card is over
                while tnext < END + 1: traj.append((tnext, [q.copy() for q in P], list(R))); tnext += 1 / FPS
            return (t, hits, traj, bumps) if record else (t, hits)
        t += DT
    return (t, hits, traj, bumps) if record else (t, hits)


best = None
for vx in [880, 940, 820, 1000, 760, 1060]:
    lo, hi = 0.8, 6.0                               # one knob: g2 = 1.6 * g1 (after the split the balls must grow faster)
    for _ in range(18):
        mid = (lo + hi) / 2; tf, _h = sim(mid, 1.6 * mid, vx)
        lo, hi = (mid, hi) if tf > T_END else (lo, mid)
    g = (lo + hi) / 2; tf, _h = sim(g, 1.6 * g, vx)
    print("try vx", vx, "g", round(g, 3), "jam", round(tf, 2), flush=True)
    if best is None or abs(tf - T_END) < abs(best[0] - T_END): best = (tf, vx, g)
    if abs(tf - T_END) < .35: break
TJ, VX, GG = best
TJ, HITS, TRAJ, BUMPS = sim(GG, 1.6 * GG, VX, record=True)
print("vx", VX, "grow", round(GG, 3), "bounces", len(HITS), "jam at", round(TJ, 2))
assert 26.5 < TJ < 31.5, TJ

# ---- audio
syn = Synth(END)
for i, (th, pt, r, b) in enumerate(HITS):
    m = MEL[i % len(MEL)]; pan = float((pt[0] - 540) / RC) * .7; u = min(1, th / TJ)
    syn.mallet(th, m, .55, pan, .55)
    syn.bell(th, m + 12, .08 + .14 * u, pan, .8)
    if i % 2 == 0: syn.kick(th, .12 + .5 * u)
for tb, pt, kind in BUMPS:
    if kind == "split":
        syn.kick(tb, 1.0); syn.bell(tb, 45, .6, 0, 2.0); syn.bell(tb, 57, .4, 0, 2.0)
    else:
        syn.pluck(tb, 81, .18, 0, .3)
syn.pad(T_SPLIT, [45, 52, 57], TJ - T_SPLIT, .05)
tf = TJ + .05                                       # the drop
for m, vv in [(33, .9), (45, .8), (57, .55), (60, .5), (64, .5), (69, .45), (76, .3)]:
    syn.bell(tf, m, vv, 0, 3.0)
syn.kick(tf, 1.0); syn.kick(tf + .12, .7)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .25)

# ---- video
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
for f, (t, P, R) in enumerate(TRAJ[: int(END * FPS)]):
    ctx = vid.ctx()
    done = [h for h in HITS if h[0] <= t]; n = len(done)
    shake = 0.0
    if TJ <= t < TJ + .5: shake = 14 * (1 - (t - TJ) / .5) * math.sin(t * 90)
    ctx.translate(shake, 0)
    ctx.arc(*C, RC + 8, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .85); ctx.set_line_width(6); ctx.stroke()
    ctx.set_line_width(2.6)
    for j, (th, pt, rr, b) in enumerate(done):      # web: every impact keeps a string to the ball that made it
        bx, by = P[b] if b < len(P) else P[0]
        ctx.set_source_rgba(*hsv(HUES[b] + (j * .021) % .25, .55, 1, .46)); ctx.move_to(*pt); ctx.line_to(bx, by); ctx.stroke()
    for th, pt, rr, b in done[-8:]:
        g = max(0.0, 1 - (t - th) / .35)
        if g > 0:
            ctx.arc(*pt, 10 + 40 * (1 - g), 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .7 * g); ctx.set_line_width(4); ctx.stroke()
    for tb, pt, kind in BUMPS:                      # split shockwave
        if kind == "split" and 0 <= t - tb < .8:
            g = 1 - (t - tb) / .8
            ctx.arc(*pt, 30 + 380 * (1 - g), 0, 2 * math.pi); ctx.set_source_rgba(1, .8, .3, .8 * g); ctx.set_line_width(8); ctx.stroke()
    for i, (p, r) in enumerate(zip(P, R)):
        last = [h[0] for h in done if h[3] == i]
        g = max(0.0, 1 - (t - last[-1]) / .2) if last else 0
        ctx.arc(p[0], p[1], r * (1 + .06 * g), 0, 2 * math.pi); ctx.set_source_rgba(*hsv(HUES[i] + n * .011, .75, 1)); ctx.fill()
        ctx.arc(p[0], p[1], r * (1 + .06 * g), 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .9); ctx.set_line_width(3); ctx.stroke()
    ctx.identity_matrix()
    sec = max(0, math.ceil(TJ - t))
    if t > 3.6:
        text(ctx, f"{n}", 540, 400, 110, (1, 1, 1, 1), True)
        text(ctx, "BOUNCES = NOTES", 540, 455, 26, (1, 1, 1, .5), False, 8)
        text(ctx, f"0:{sec:02d}", 540, 245, 52, (1, .35, .35, 1) if sec <= 5 else (1, 1, 1, .8))
    banner(ctx, "EVERY BOUNCE = ONE NOTE.", "HALFWAY IT SPLITS IN TWO", min(1, (3.6 - t) / .4) if t < 3.6 else 0)
    if t < 3.6: text(ctx, "sound on — name the tune before 0:00", 540, 400, 32, (1, 1, 1, .65))
    if T_SPLIT - .1 <= t < T_SPLIT + 1.6:
        text(ctx, "×2", 540, 640, 130, (1, .8, .3, min(1, (T_SPLIT + 1.6 - t) / .5)), True)
    if 17 < t < 19.5 or 22.5 < t < 24.5: follow_cue(ctx, 1)
    if TJ <= t < TJ + 1.0:
        ctx.set_source_rgba(1, 1, 1, .4 * (1 - (t - TJ))); ctx.paint()
    if t >= TJ + .9:
        a = min(1, (t - TJ - .9) / .4)
        end_card(ctx, a, EP, f"{len(HITS)} NOTES", "In the Hall of the Mountain King — Grieg, 1875")
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT)
