"""SNOWFLAKE OF THE DAY (D46/D51 day-slot format, 2026-12-08 12:47). usage: EP=N SF_NO=1 python3 -B snowflake.py OUT.mp4
A real published snow-crystal model grows on screen: Reiter's hexagonal cellular automaton (C. Reiter, 'A local cellular
model for snow crystal growth', Chaos, Solitons & Fractals 23, 2005). Every cell holds water; cells touching ice are
'receptive' and keep what they get (+gamma), everything else diffuses (alpha); background vapour = beta. Nothing is drawn
by hand: the shape is whatever the rule produces from one frozen seed. Different (alpha, beta, gamma) = a different flake.
SEND: 'send to the friend who can't wait for snow'. FOLLOW: a different snowflake every day until New Year (promise).
Own graphics, own synthesized sound."""
import math, os, sys
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1])
EP = os.environ.get("EP", "")
NO = os.environ.get("SF_NO", "1")
ALPHA = float(os.environ.get("SF_A", "1.0")); BETA = float(os.environ.get("SF_B", "0.4")); GAMMA = float(os.environ.get("SF_G", "0.001"))
HUE = float(os.environ.get("SF_HUE", "0.56"))
N = 321; C = N // 2; RMAX = 145; D = 3.0; CY = 1010
T0, T1, END = 0.2, 28.6, 33.0          # growth window, end
NF = int(END * FPS)

# ------------------------------------------------------------------ simulation (Reiter 2005)
s = np.full((N, N), BETA); s[C, C] = 1.0
ft = np.full((N, N), -1, np.int32); ft[C, C] = 0
ii, jj = np.mgrid[0:N, 0:N]; di, dj = ii - C, jj - C
hexr = np.maximum.reduce([abs(di), abs(dj), abs(di + dj)])


def nb(a):
    return [np.roll(a, 1, 0), np.roll(a, -1, 0), np.roll(a, 1, 1), np.roll(a, -1, 1),
            np.roll(np.roll(a, -1, 0), 1, 1), np.roll(np.roll(a, 1, 0), -1, 1)]


it = 0; rad = [0]; cnt = [1]
while True:
    fr = s >= 1; rec = fr.copy()
    for n in nb(fr): rec |= n
    u = np.where(rec, 0, s); v = np.where(rec, s + GAMMA, 0)
    u = u + ALPHA / 2 * (sum(nb(u)) / 6 - u)
    s = u + v; s[hexr >= C - 2] = BETA
    it += 1
    new = (s >= 1) & (ft < 0); ft[new] = it
    rad.append(max(rad[-1], int(hexr[new].max()) if new.any() else 0)); cnt.append(cnt[-1] + int(new.sum()))
    if rad[-1] >= RMAX or it > 40000: break
IT = it; rad = np.array(rad); cnt = np.array(cnt)
print("sim", ALPHA, BETA, GAMMA, "iterations", IT, "cells", cnt[-1])


def it_at(t):                     # growth paced so the radius grows smoothly on screen, full at T1
    if t <= T0: return 0
    f = min(1.0, (t - T0) / (T1 - T0)); r = RMAX * f ** 0.75
    return int(min(IT, np.searchsorted(rad, r)))


# ------------------------------------------------------------------ pixel -> hex cell map
SZ = 1000; X0 = 540 - SZ // 2; Y0 = CY - SZ // 2
ys, xs = np.mgrid[0:SZ, 0:SZ].astype(float); X = (xs - SZ / 2) / D; Y = (ys - SZ / 2) / D
zi = Y / (math.sqrt(3) / 2); xj = X - zi / 2; yv = -xj - zi
rx, ry, rz = np.round(xj), np.round(yv), np.round(zi)
dx, dy, dz = abs(rx - xj), abs(ry - yv), abs(rz - zi)
m1 = (dx > dy) & (dx > dz); m2 = (~m1) & (dy > dz)
rx = np.where(m1, -ry - rz, rx); rz = np.where(~m1 & ~m2, -rx - ry, rz)
PI = (rz + C).astype(int).clip(0, N - 1); PJ = (rx + C).astype(int).clip(0, N - 1)
PFT = ft[PI, PJ]
DIST = np.hypot(X, Y) / RMAX

# palette: deep sky background, ice from white (old, centre) to cyan (young tips)
yy = np.arange(H)[:, None] / H
BGIMG = np.zeros((H, W, 3)); top = np.array([.03, .05, .12]); bot = np.array([.07, .10, .22])
BGIMG[:] = (top * (1 - yy) + bot * yy)[:, None, :][:, 0, :][:, None, :]
rng = np.random.default_rng(5)
FLAKES = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1.2, 3.5), rng.uniform(20, 60), rng.uniform(0, 6.28)) for _ in range(90)]


def blur(a, k):
    for ax in (0, 1):
        c = np.cumsum(np.pad(a, [(k + 1, k) if i == ax else (0, 0) for i in range(a.ndim)], mode="edge"), axis=ax)
        a = (np.take(c, range(2 * k + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * k - 1), axis=ax)) / (2 * k + 1)
    return a


def ice(itn, t):
    on = (PFT >= 0) & (PFT <= itn)
    age = np.where(on, (itn - PFT) / max(1, itn), 0)
    young = np.where(on, np.clip(1 - (itn - PFT) / 60.0, 0, 1), 0)          # freshly frozen = bright tip
    a = on.astype(float)
    r, g, b = [np.empty_like(a) for _ in range(3)]
    c1 = np.array(hsv(HUE, .55, 1.0)[:3]); c2 = np.array([1.0, 1.0, 1.0])
    mix = np.clip(age * 1.4, 0, 1)
    for k, ch in enumerate((r, g, b)):
        ch[:] = c1[k] * (1 - mix) + c2[k] * mix
    shimmer = .93 + .07 * np.sin(DIST * 25 - t * 3.0)
    col = np.stack([r, g, b], -1) * (a * shimmer)[..., None] + young[..., None] * .5
    glow = blur(a[::4, ::4], 3); glow = np.kron(glow, np.ones((4, 4)))[:SZ, :SZ]
    return np.clip(col, 0, 1), a, glow


# ------------------------------------------------------------------ sound
syn = Synth(END + 2)
SCALE = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88]      # D major pentatonic
syn.pad(0.0, [50, 57, 62, 66], T1 + 1, .05)
syn.pad(T1, [50, 57, 64, 69, 73], END - T1 + 1, .06)
prev_r = 0; prev_c = 1; k = 0
for f in range(int(T0 * FPS), int(T1 * FPS) + 1):
    t = f / FPS; itn = it_at(t); r = rad[itn]; c = cnt[itn]
    if r >= prev_r + 6:                                # a ring of growth = next note of a slow wandering line
        step = [0, 2, 1, 3, 2, 4, 3, 5][k % 8] + (k // 8)
        syn.bell(t, SCALE[min(len(SCALE) - 1, step)], .32, math.sin(k) * .5, 1.8); k += 1; prev_r = r
    if c - prev_c > 140 and f % 3 == 0:              # side branches bursting = soft glassy ticks
        syn.mallet(t, SCALE[(f // 3) % 6] + 24, .06, math.cos(f) * .7, .25); prev_c = c
for i, m in enumerate([62, 69, 74, 78, 81, 86]):
    syn.bell(T1 + .05 + i * .06, m, .35, (i - 2.5) / 3, 3.0)
syn.kick(T1, .5)
for i, m in enumerate([74, 78, 81]):
    syn.bell(30.2 + i * .12, m, .25, 0, 2.0)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .45)

# ------------------------------------------------------------------ frames
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
buf = np.ndarray((H, W, 4), np.uint8, vid.surf.get_data())
for f in range(NF):
    t = f / FPS; itn = it_at(t)
    img = BGIMG.copy()
    for (x0, y0, r, sp, ph) in FLAKES:                       # background snow drifting
        x = (x0 + 25 * math.sin(t * .7 + ph)) % W; y = (y0 + sp * t) % H
        xa, ya = int(x), int(y); rr = int(r)
        img[max(0, ya - rr):ya + rr, max(0, xa - rr):xa + rr] += .10
    col, a, glow = ice(itn, t)
    sub = img[Y0:Y0 + SZ, X0:X0 + SZ]
    gc = np.array(hsv(HUE, .6, 1.0)[:3])
    sub += glow[..., None] * gc * .55
    sub[:] = sub * (1 - a[..., None]) + col
    if T1 <= t < T1 + .6: img += .35 * (1 - (t - T1) / .6)       # reveal flash
    img = np.clip(img, 0, 1)
    buf[..., 0] = (img[..., 2] * 255).astype(np.uint8); buf[..., 1] = (img[..., 1] * 255).astype(np.uint8)
    buf[..., 2] = (img[..., 0] * 255).astype(np.uint8); buf[..., 3] = 255
    vid.surf.mark_dirty()
    ctx = cairo.Context(vid.surf)
    text(ctx, f"SNOWFLAKE #{NO}", 540, 150, 34, (1, 1, 1, .7), True, 8)
    if t < 3.2:
        a1 = 1 if t < 2.8 else max(0, (3.2 - t) / .4)
        text(ctx, "ONE RULE. ONE SEED.", 540, 260, 70, (1, 1, 1, a1), True, 2)
        text(ctx, "GUESS THE FINAL SHAPE", 540, 340, 56, (.55, .9, 1, a1), True, 2)
    elif t < T1:
        c = cnt[itn]
        text(ctx, f"{c:,}".replace(",", " "), 540, 290, 96, (1, 1, 1, .95), True)
        text(ctx, "ice cells frozen", 540, 340, 30, (1, 1, 1, .55), False, 4)
    else:
        a2 = min(1, (t - T1) / .4)
        text(ctx, f"{cnt[IT]:,}".replace(",", " ") + " CELLS", 540, 290, 80, (1, 1, 1, a2), True, 2)
        text(ctx, "no two grow alike", 540, 345, 34, (.55, .9, 1, a2), False, 4)
    text(ctx, f"real snow-crystal model (Reiter 2005) · α {ALPHA:g}  β {BETA:g}  γ {GAMMA:g}", 540, 1610, 25, (1, 1, 1, .45))
    if 13 <= t < 15.5:
        ctx.set_source_rgba(.93, .68, .2, .95); ctx.rectangle(140, 1680, 800, 120); ctx.fill()
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1735, 42, (.08, .08, .1, 1), True, 2)
        text(ctx, "a new snowflake every day till New Year", 540, 1778, 28, (.08, .08, .1, .9))
    if t >= 30.2:
        a3 = min(1, (t - 30.2) / .4)
        ctx.set_source_rgba(.02, .03, .08, .6 * a3); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 760, 34, (1, 1, 1, .6 * a3), False, 8)
        text(ctx, f"SNOWFLAKE #{NO}", 540, 880, 92, (1, 1, 1, a3), True, 2)
        text(ctx, "Did you guess the shape?", 540, 960, 42, (1, 1, 1, .85 * a3))
        text(ctx, "A NEW SNOWFLAKE EVERY DAY TILL NEW YEAR", 540, 1120, 38, (1, .76, .2, a3), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1185, 46, (1, .76, .2, a3), True, 3)
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT)
