"""CARS vs THIN ICE (exp_ice, reel 1+, started 2026-12-14 21:47 slot).
Top view of a frozen lake. Five faceless 2D vehicles (different mass and speed) are already driving across at frame 0,
one per lane. EVERY LANE HAS THE SAME ICE (identical thickness profile, thinnest in the middle) -- the fairness rule a
viewer asked for under Ep154. Each ice tile takes a load share from the vehicle on it; load above its strength adds
damage over time (cracks drawn = damage). 100% = the tile breaks and the vehicle falls through. One plain run:
vehicle params, ice profile, K and R are fixed before the render; the result is whatever the sim does.
Reference genre: BeamNG KING 'Cars vs ...' challenge shorts, e.g. youtube.com/shorts/T6Vb-bupNIo 1.69M (vidIQ).
Own 2D drawing, own synth sound; nothing borrowed.
usage: EP=N python3 -B ice.py OUT.mp4   (DRY=1 prints the outcome only)
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
K = float(os.environ.get("K", "2.0")); R = float(os.environ.get("R", "0.9"))
VSET = os.environ.get("VSET", "1")
NEXT = os.environ.get("NEXT", "NEXT: THE SURVIVORS vs THINNER ICE")
YTOP, YBOT = 600.0, 1840.0                 # ice between the shores (top shore = SAFE)
TILE = 114.0
NR = int(math.ceil((YBOT - YTOP) / TILE))
LW = 216.0
DT = 1 / 120
# name, colour, mass t, speed px/s, length, width
VEH = [("QUAD", (.95, .32, .3), 0.5, 150, 120, 84),
       ("CAR", (.3, .6, .95), 1.4, 170, 160, 92),
       ("VAN", (.97, .82, .25), 2.6, 140, 182, 102),
       ("TRACTOR", (.35, .8, .45), 4.5, 120, 160, 112),
       ("TRUCK", (.8, .5, .95), 9.0, 185, 224, 114)]


def thick(r):                                   # same profile in every lane: 1 at the shores, 0.45 in the middle
    yc = YTOP + (r + .5) * TILE; mid = (YTOP + YBOT) / 2
    return 1 - .55 * math.exp(-((yc - mid) / 380) ** 2)


T = [thick(r) for r in range(NR)]

# ---------------------------------------------------------------- simulation (plain, deterministic)
dmg = np.zeros((5, NR)); cars = []
for i, v in enumerate(VEH):
    cars.append(dict(i=i, name=v[0], col=v[1], m=v[2], v=v[3] * 1.3 * float(os.environ.get("VS", "1")), L=v[4] * 1.3, Wd=v[5] * 1.3, y=YBOT - float(os.environ.get("S0", "150")), state="", t=None, row=None))
frames = []; t = 0.0
while t < 14:
    for c in cars:
        if c["state"]: continue
        c["y"] -= c["v"] * DT
        y0, y1 = c["y"], c["y"] + c["L"]
        best = None
        for r in range(NR):
            a, b = YTOP + r * TILE, YTOP + (r + 1) * TILE
            ov = max(0.0, min(b, y1) - max(a, y0))
            if ov <= 0: continue
            load = c["m"] * ov / c["L"]
            ex = load / (K * T[r]) - 1
            if ex > 0: dmg[c["i"], r] = min(1.0, dmg[c["i"], r] + R * ex * DT)
            if dmg[c["i"], r] >= 1 and ov > .4 * min(TILE, c["L"]) and c["state"] == "":
                c["state"] = "FELL THROUGH"; c["t"] = t; c["row"] = r
        if not c["state"] and c["y"] + c["L"] * .5 < YTOP: c["state"] = "MADE IT"; c["t"] = t
    if int(round(t / DT)) % 4 == 0:
        frames.append((t, [(c["y"], c["state"], c["t"]) for c in cars], dmg.copy()))
    t += DT
    if all(c["state"] for c in cars) and t > max(c["t"] for c in cars) + 1.6: break
SIM = t
made = sum(c["state"] == "MADE IT" for c in cars)
for c in sorted(cars, key=lambda c: c["t"]):
    print(f'{c["name"]:8s} {c["state"]:13s} {c["t"]:.2f}s row {c["row"]}')
print("MADE IT", made, "of 5; sim", round(SIM, 2))
if os.environ.get("DRY"): sys.exit()

# ---------------------------------------------------------------- crack geometry (own, seeded)
rng = np.random.default_rng(7)
CR = []
for r in range(NR):
    segs = []
    for k in range(26):
        x, y = rng.uniform(.15, .85), rng.uniform(.15, .85); a = rng.uniform(0, 2 * math.pi); ln = rng.uniform(.15, .45)
        segs.append((x, y, x + ln * math.cos(a), y + ln * math.sin(a)))
    CR.append(segs)

END = 2.5
DUR = SIM + END
# ---------------------------------------------------------------- audio
syn = Synth(DUR + 1); syn.pad(0, [38, 45, 50, 57], SIM, .05)
n = int(SIM * SR); tt = np.arange(n) / SR
eng = .04 * np.sin(2 * np.pi * 55 * tt + 2 * np.sin(2 * np.pi * 3 * tt)) * np.minimum(1, (SIM - tt).clip(0))
syn._add(0, eng, 0)
# creaks when damage crosses 25/50/75%
prev = np.zeros_like(dmg)
for (ft, st, d) in frames:
    for i in range(5):
        for r in range(NR):
            for q in (.25, .5, .75):
                if prev[i, r] < q <= d[i, r]: syn.pluck(ft, 40 + int(q * 12), .18, (i - 2) / 3, .5)
    prev = d
for c in cars:
    if c["state"] == "FELL THROUGH": syn.kick(c["t"], .8); syn.mallet(c["t"] + .02, 36, .5); syn.pluck(c["t"] + .1, 47, .35)
    else: syn.bell(c["t"], 76, .45); syn.bell(c["t"] + .12, 83, .4)
syn.bell(SIM + .3, 69, .5); syn.bell(SIM + .6, 76, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)


# ---------------------------------------------------------------- drawing
def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path(); ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()


def draw_car(ctx, c, y, sink):
    cx = LW * (c["i"] + .5); L, Wd = c["L"], c["Wd"]
    s = 1 - .45 * sink
    ctx.save(); ctx.translate(cx, y + L / 2); ctx.rotate(.35 * sink * (1 if c["i"] % 2 else -1)); ctx.scale(s, s)
    a = 1 - .85 * sink
    for wx in (-Wd / 2 - 6, Wd / 2 - 10):
        for wy in (-L / 2 + 18, L / 2 - 48):
            ctx.set_source_rgba(.08, .08, .1, a); rrect(ctx, wx, wy, 16, 32, 4); ctx.fill()
    r_, g_, b_ = c["col"]; dk = 1 - .5 * sink
    ctx.set_source_rgba(r_ * dk, g_ * dk, b_ * dk, a); rrect(ctx, -Wd / 2, -L / 2, Wd, L, 16); ctx.fill()
    ctx.set_source_rgba(.1, .12, .16, .75 * a); rrect(ctx, -Wd / 2 + 12, -L / 2 + 22, Wd - 24, min(56, L * .3), 9); ctx.fill()
    ctx.restore()


def frame_at(T0):
    k = min(len(frames) - 1, int(T0 / (4 * DT))); return frames[k]


VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
NF = int(DUR * FPS)
for f in range(NF):
    tv = f / FPS
    ctx = vid.ctx()
    ft, st, d = frame_at(min(tv, SIM - 1e-3))
    # shores
    ctx.set_source_rgb(.93, .95, .97); ctx.rectangle(0, 470, W, YTOP - 470); ctx.fill()
    ctx.rectangle(0, YBOT, W, 1920 - YBOT); ctx.fill()
    text(ctx, "SAFE SHORE", 540, YTOP - 34, 34, (.2, .55, .3, 1), True, 6)
    # ice tiles
    for i in range(5):
        for r in range(NR):
            x0, y0 = LW * i, YTOP + r * TILE; th = T[r]; dd = d[i, r]
            base = (.62 + .3 * th, .78 + .17 * th, .9 + .08 * th)
            if dd >= 1:
                ctx.set_source_rgb(.04, .12, .22); ctx.rectangle(x0 + 2, y0 + 1, LW - 4, TILE - 2); ctx.fill(); continue
            ctx.set_source_rgb(base[0] - .25 * dd, base[1] - .2 * dd, base[2] - .1 * dd)
            ctx.rectangle(x0 + 2, y0 + 1, LW - 4, TILE - 2); ctx.fill()
            nseg = int(dd * 26)
            if nseg:
                ctx.set_source_rgba(1, 1, 1, .85); ctx.set_line_width(2.5)
                for (ax, ay, bx, by) in CR[r][:nseg]:
                    ctx.move_to(x0 + ax * LW, y0 + ay * TILE); ctx.line_to(x0 + bx * LW, y0 + by * TILE)
                ctx.stroke()
    # thinnest-ice marker
    mid = (YTOP + YBOT) / 2
    ctx.set_source_rgba(.05, .2, .4, .25); ctx.rectangle(0, mid - 190, W, 380); ctx.fill()
    for i in range(1, 5):
        ctx.set_source_rgba(.95, .97, 1, .9); ctx.rectangle(LW * i - 3, YTOP, 6, YBOT - YTOP); ctx.fill()
    # vehicles
    for c, (y, s, tc) in zip(cars, st):
        sink = 0.0
        if s == "FELL THROUGH": sink = min(1.0, (tv - tc) / 1.2) if tv >= tc else 0
        if sink >= 1: continue
        if s == "FELL THROUGH" and tv >= tc:
            cx = LW * (c["i"] + .5); ry = y + c["L"] / 2
            for k in range(3):
                rr = 40 + 160 * ((tv - tc) * .9 + k * .25) % 160
                ctx.set_source_rgba(.85, .95, 1, max(0, .6 - rr / 260)); ctx.set_line_width(4)
                ctx.arc(cx, ry, rr, 0, 2 * math.pi); ctx.stroke()
        draw_car(ctx, c, y, sink)
        # stress label: worst tile under the vehicle
        if not s:
            y0, y1 = y, y + c["L"]; worst = 0
            for r in range(NR):
                a, b = YTOP + r * TILE, YTOP + (r + 1) * TILE
                if min(b, y1) > max(a, y0): worst = max(worst, d[c["i"], r])
            col = (1, .2, .2, 1) if worst > .6 else ((1, .7, .1, 1) if worst > .25 else (.1, .3, .5, 1))
            text(ctx, f"{int(worst * 100)}%", LW * (c["i"] + .5), y - 16, 40, col, True)
    # header
    ctx.set_source_rgb(*BG); ctx.rectangle(0, 0, W, 470); ctx.fill()
    text(ctx, "WHICH ONE SINKS?", 540, 175, 96, (1, 1, 1, 1), True, 2)
    text(ctx, "SAME ICE IN EVERY LANE · PICK ONE", 540, 260, 38, (1, .76, .2, 1), True, 2)
    for c, (y, s, tc) in zip(cars, st):
        cx = LW * (c["i"] + .5)
        ctx.set_source_rgba(*c["col"], 1); rrect(ctx, cx - 98, 340, 196, 112, 14); ctx.fill()
        text(ctx, c["name"], cx, 410, 38 if len(c["name"]) < 6 else 31, (.06, .06, .08, 1), True)
        if s and tv >= tc:
            ok = s == "MADE IT"
            ctx.set_source_rgba(*((.15, .7, .35) if ok else (.85, .15, .15)), .95); rrect(ctx, cx - 98, 340, 196, 112, 14); ctx.fill()
            text(ctx, "SAFE" if ok else "SANK", cx, 412, 44, (1, 1, 1, 1), True)
    # result + next strip
    if tv >= max(c["t"] for c in cars) + .1:
        a = min(1, (tv - max(c["t"] for c in cars) - .1) / .3)
        ctx.set_source_rgba(.05, .06, .09, .85 * a); ctx.rectangle(0, 1030, W, 150); ctx.fill()
        text(ctx, f"{made} OF 5 MADE IT", 540, 1130, 84, (1, 1, 1, a), True, 2)
    if SIM - 2.0 <= tv < SIM:
        a = min(1, (tv - SIM + 2.0) / .3)
        ctx.set_source_rgba(.93, .68, .2, .95 * a); ctx.rectangle(60, 1720, 960, 120); ctx.fill()
        text(ctx, NEXT, 540, 1772, 40, (.08, .08, .1, a), True, 1)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1818, 32, (.08, .08, .1, a), True, 3)
    if tv >= SIM:
        end_card(ctx, min(1, (tv - SIM) / .25), EP, f"{made} OF 5 MADE IT", NEXT.lower().replace("next:", "next:"))
    vid.push()
vid.close()
mux(VID, WAV, OUT, DUR)
print("done", OUT, round(DUR, 2))
