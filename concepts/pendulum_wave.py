"""PENDULUM WAVE (D46 mesmerising format, 2026-12-05). usage: EP=N python3 -B pendulum_wave.py OUT.mp4
12 pendulums tuned so the longest swings 15 times and the shortest 26 times in exactly 30 s: they start in a line,
drift into snakes, waves and two groups at 0:15, and line up again exactly at 0:00 (the math guarantees it).
Music = the pendulums themselves: each bob rings its own note (D major pentatonic, long = low) when it touches the
right wall, and the same note an octave lower, softer, on the left wall. Own graphics, own synth."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
N, CYC, END = 12, 30.0, 33.4
OSC = [15 + k for k in range(N)]                       # oscillations in 30 s
NOTES = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88]
CX, A, BR = 540, 370, 32
Y0, DY = 520, 98
WALL_R, WALL_L = CX + A + BR, CX - A - BR


def xpos(k, t):
    t = min(t, CYC); return CX + A * math.cos(2 * math.pi * OSC[k] * t / CYC)


# ---- audio: exact wall-touch times
syn = Synth(END)
syn.pad(0.0, [50, 57, 62, 66], CYC + 2.5, .05)
for k in range(N):
    per = CYC / OSC[k]
    for j in range(OSC[k] + 1):
        tr = j * per                                    # right wall (cos = 1)
        if tr <= CYC + 1e-6: syn.bell(tr, NOTES[k], .32 if j else .22, pan=.45, dec=1.4)
        tl = tr + per / 2                               # left wall (cos = -1)
        if tl < CYC: syn.bell(tl, NOTES[k] - 12, .16, pan=-.45, dec=1.0)
for m, v in [(50, .5), (62, .4), (66, .35), (69, .35), (74, .3)]:   # the 0:00 line-up chord
    syn.bell(CYC + .02, m, v, 0.0, 2.6)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .3)

# ---- video
VID = OUT[:-4] + "_v.mp4"; v = Video(VID)
last_touch = [[-9.0, -9.0] for _ in range(N)]
for f in range(int(END * FPS)):
    t = f / FPS; ctx = v.ctx()
    sec = max(0, math.ceil(CYC - t)) if t < CYC else 0
    # timer
    if t < CYC + .8:
        col = (1, .35, .35, 1) if sec <= 5 else (1, 1, 1, 1)
        text(ctx, f"0:{sec:02d}", 540, 470 if t > 4.2 else 160, 72 if t > 4.2 else 60, col)
    banner(ctx, "12 PENDULUMS. 12 LENGTHS.", "THEY LINE UP AGAIN AT 0:00", min(1, (4.2 - t) / .4) if t < 4.2 else 0)
    if t < 4.2:
        text(ctx, "sound on — every bob plays its own note", 540, 400, 30, (1, 1, 1, .6))
    # walls
    for k in range(N):
        y = Y0 + k * DY
        for side, wx in ((0, WALL_R), (1, WALL_L)):
            g = max(0.0, 1 - (t - last_touch[k][side]) / .35)
            ctx.set_source_rgba(*hsv(k / N * .8, .55, 1, .18 + .7 * g)); ctx.set_line_width(4 + 6 * g)
            ctx.move_to(wx + (6 if side == 0 else -6), y - 34); ctx.line_to(wx + (6 if side == 0 else -6), y + 34); ctx.stroke()
        ctx.set_source_rgba(1, 1, 1, .06); ctx.set_line_width(2); ctx.move_to(WALL_L, y); ctx.line_to(WALL_R, y); ctx.stroke()
    # snake line through the bobs
    pts = [(xpos(k, t), Y0 + k * DY) for k in range(N)]
    ctx.set_source_rgba(1, 1, 1, .18); ctx.set_line_width(3); ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.stroke()
    # trails + bobs
    for k in range(N):
        y = Y0 + k * DY
        for j in range(8, 0, -1):
            tx = xpos(k, t - j / FPS / 1.5)
            ctx.arc(tx, y, BR * (1 - j / 12), 0, 2 * math.pi); ctx.set_source_rgba(*hsv(k / N * .8, .7, 1, .05 * (9 - j) / 8)); ctx.fill()
        x = pts[k][0]
        tc = min(t, CYC); q = OSC[k] * tc / CYC
        last_touch[k][0] = math.floor(q + 1e-9) * CYC / OSC[k]
        ql = math.floor(q - .5 + 1e-9) + .5; last_touch[k][1] = ql * CYC / OSC[k] if ql > 0 else -9.0
        g = max(max(0.0, 1 - (t - last_touch[k][0]) / .3), max(0.0, 1 - (t - last_touch[k][1]) / .3))
        if g > 0:
            ctx.arc(x, y, BR + 22 * g, 0, 2 * math.pi); ctx.set_source_rgba(*hsv(k / N * .8, .6, 1, .35 * g)); ctx.fill()
        ctx.arc(x, y, BR, 0, 2 * math.pi); ctx.set_source_rgba(*hsv(k / N * .8, .72, 1)); ctx.fill()
        ctx.arc(x - 9, y - 9, 8, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .35); ctx.fill()
    # honest captions of what is happening
    if 6 < t < 10: text(ctx, "longest: 15 swings · shortest: 26 swings in 30 s", 540, 1720, 30, (1, 1, 1, .55 * min(1, (t - 6) / .5, (10 - t) / .5)))
    if 14.3 < t < 16.8: text(ctx, "0:15 — TWO GROUPS", 540, 1730, 44, (1, .76, .2, min(1, (t - 14.3) / .3, (16.8 - t) / .4)), True, 2)
    if 12 < t < 14.2 or 17 < t < 19: follow_cue(ctx, 1)
    if CYC <= t < CYC + 1.0:
        a = 1 - (t - CYC); ctx.set_source_rgba(1, 1, 1, .25 * a); ctx.paint()
        text(ctx, "LINED UP.", 540, 1730, 64, (1, 1, 1, 1), True, 3)
    if t >= CYC + .9:
        end_card(ctx, min(1, (t - CYC - .9) / .4), EP, "LINED UP.", "12 pendulums, back in line after 30 s")
    v.push()
v.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT)
