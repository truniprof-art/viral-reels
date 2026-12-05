"""BOUNCE MELODY (D46 mesmerising format, 2026-12-05). usage: EP=N python3 -B bounce_melody.py OUT.mp4
One ball in a ring, real gravity, perfectly elastic. Every bounce plays the NEXT note of 'In the Hall of the Mountain
King' (Grieg, 1875 -- public domain composition; played by our own synth) and makes the ball a little bigger.
Bigger ball -> shorter gaps -> faster bounces -> the tune speeds up by itself, exactly like the original's accelerando.
Every impact leaves a string from the wall to the ball, so a web builds up. The ball fills the ring at ~0:00.
Growth per bounce is calibrated by simulation so the ring fills at T_END; nothing is staged."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
C = np.array([540.0, 1090.0]); RC = 450.0; R0 = 18.0; RMAX = RC - 14
G = float(os.environ.get("BG_G", "6000")); T_END = 29.6; END = 33.4; DT = 1 / 1200
P0, V0 = np.array([540.0, 840.0]), np.array([310.0, 0.0])
THEME = [57, 59, 60, 62, 64, 60, 64, 63, 59, 63, 62, 58, 62, 57, 59, 60, 62, 64, 60, 64, 69, 67, 64, 60, 64, 67]
TRANS = [0, 0, 7, 7, 12, 12, 19, 19, 24, 24, 24, 24]
MEL = [m + 12 + tr for tr in TRANS for m in THEME]


def sim(grow, record=False):
    p, v, r, t = P0.copy(), V0.copy(), R0, 0.0
    hits, traj = [], []
    while t < END:
        if record and (not traj or t - traj[-1][0] >= 1 / FPS - 1e-9): traj.append((t, p[0], p[1], r))
        if r < RMAX:
            v[1] += G * DT; p += v * DT
            d = p - C; dist = math.hypot(*d)
            if dist + r > RC:
                n = d / dist; vn = v @ n
                if vn > 0:
                    v -= 2 * vn * n
                    hits.append((t, C + n * RC, r))
                    r = min(RMAX, r + grow)
                p = C + n * (RC - r - .01)
        else:
            if len(hits) and hits[-1][0] < t - 1e-9 and r >= RMAX and not record: return t, hits
        t += DT
        if not record and r >= RMAX: return t, hits
    return t, hits if not record else (hits, traj)


best = None
for vx in [900, 870, 930, 840, 960, 810, 990]:          # chaotic system: try a few launch speeds, keep the fill closest to T_END
    V0[0] = vx; lo, hi = 1.5, 4.0                       # bisection on growth per bounce
    for _ in range(24):
        mid = (lo + hi) / 2; tf, _h = sim(mid)
        lo, hi = (mid, hi) if tf > T_END else (lo, mid)
    tf, _h = sim((lo + hi) / 2)
    if best is None or abs(tf - T_END) < abs(best[0] - T_END): best = (tf, vx, (lo + hi) / 2)
    if abs(tf - T_END) < .4: break
V0[0], GROW = best[1], best[2]
HITS, TRAJ = sim(GROW, record=True)[1]
T_FULL = next((h[0] for h in HITS if h[2] + GROW >= RMAX), HITS[-1][0])
print("vx", V0[0], "grow", round(GROW, 3), "bounces", len(HITS), "full at", round(T_FULL, 2), "notes in tune", len(MEL))

# ---- audio
syn = Synth(END)
for i, (th, pt, r) in enumerate(HITS):
    m = MEL[i % len(MEL)]; pan = float((pt[0] - 540) / RC) * .7; u = min(1, th / T_END)
    syn.mallet(th, m, .55, pan, .55)
    syn.bell(th, m + 12, .10 + .12 * u, pan, .8)
    if i % 2 == 0: syn.kick(th, .15 + .45 * u)
tf = HITS[-1][0] + .25
for m, vv in [(45, .7), (57, .5), (60, .45), (64, .45), (69, .4)]:
    syn.bell(tf, m, vv, 0, 2.6)
syn.kick(tf, .9)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .22)

# ---- video
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
for f, (t, x, y, r) in enumerate(TRAJ[: int(END * FPS)]):
    ctx = vid.ctx()
    done = [h for h in HITS if h[0] <= t]; n = len(done)
    hue = (n * .037) % 1.0
    # ring
    ctx.arc(*C, RC + 8, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .85); ctx.set_line_width(6); ctx.stroke()
    # web: a string from every impact point to the ball
    ctx.set_line_width(2.5)
    for j, (th, pt, rr) in enumerate(done):
        ctx.set_source_rgba(*hsv((j * .037) % 1.0, .6, 1, .42)); ctx.move_to(*pt); ctx.line_to(x, y); ctx.stroke()
    # impact flash on the wall
    for th, pt, rr in done[-6:]:
        g = max(0.0, 1 - (t - th) / .35)
        if g > 0:
            ctx.arc(*pt, 10 + 40 * (1 - g), 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .7 * g); ctx.set_line_width(4); ctx.stroke()
    # ball
    g = max(0.0, 1 - (t - done[-1][0]) / .2) if done else 0
    ctx.arc(x, y, r * (1 + .06 * g), 0, 2 * math.pi); ctx.set_source_rgba(*hsv(hue, .75, 1)); ctx.fill()
    ctx.arc(x, y, r * (1 + .06 * g), 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .9); ctx.set_line_width(3); ctx.stroke()
    # top: bounce counter + timer
    sec = max(0, math.ceil(HITS[-1][0] - t))
    if t > 3.6:
        text(ctx, f"{n}", 540, 400, 110, (1, 1, 1, 1), True)
        text(ctx, "BOUNCES = NOTES", 540, 455, 26, (1, 1, 1, .5), False, 8)
        text(ctx, f"0:{sec:02d}", 540, 245, 52, (1, .35, .35, 1) if sec <= 5 else (1, 1, 1, .8))
    banner(ctx, "EVERY BOUNCE = ONE NOTE.", "IT GROWS ON EVERY BOUNCE", min(1, (3.6 - t) / .4) if t < 3.6 else 0)
    if t < 3.6: text(ctx, "sound on — name the tune before 0:00", 540, 400, 32, (1, 1, 1, .65))
    if 12 < t < 14.5 or 19 < t < 21: follow_cue(ctx, 1)
    tfill = HITS[-1][0]
    if tfill <= t < tfill + 1.0:
        ctx.set_source_rgba(1, 1, 1, .3 * (1 - (t - tfill))); ctx.paint()
    if t >= tfill + .9:
        end_card(ctx, min(1, (t - tfill - .9) / .4), EP, f"{len(HITS)} BOUNCES", "In the Hall of the Mountain King — Grieg, 1875")
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT)
