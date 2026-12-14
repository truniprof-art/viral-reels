"""CARS vs RIVER (exp_river, reel 1+, started 2026-12-13 15:47 slot).
Top view. Five faceless 2D cars (different mass, height, side area) are already driving into a fast river at frame 0.
The river flows left -> right into a waterfall at the right edge. Each car: drive force + tyre grip that fades with
water depth relative to the car's height, current drag on the car's side area. One run, plain pymunk physics:
a car that reaches the far bank MADE IT, a car that crosses the falls line is SWEPT AWAY.
Car params, river params and the lane order (seed) are fixed before the render; the result is whatever the sim does.
Reference: BeamNG KING 'Cars vs Fast Flowing River Challenge #9' youtube.com/shorts/T6Vb-bupNIo 1.69M (vidIQ).
Own 2D drawing, own synth sound; nothing borrowed.
usage: EP=N U=420 SEED=1 python3 -B river.py OUT.mp4   (DRY=1 prints the outcome only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
U = float(os.environ.get("U", "420"))          # peak current speed, px/s (mid-river)
SEED = int(os.environ.get("SEED", "1"))
YT, YB = 680.0, 1320.0                          # river band (top bank = goal)
XF = 1000.0                                     # falls line
G = 900.0
ROCKS = []
# name, colour, mass, width, length, height (clearance+body, sets grip loss), side area factor, drive power
CARS = [("MINI", (.95, .3, .3), 0.9, 74, 118, 0.55, 0.8, 1.0),
        ("SEDAN", (.3, .6, .95), 1.5, 84, 150, 0.75, 1.0, 1.25),
        ("VAN", (.95, .85, .3), 2.4, 92, 168, 1.10, 1.7, 1.3),
        ("SUV", (.35, .8, .45), 2.1, 90, 150, 1.05, 1.2, 1.45),
        ("4x4", (.85, .5, .95), 2.8, 98, 156, 1.55, 1.25, 1.7)]
if os.environ.get("VEH") == "2":   # reel 3 (12-13 21:47): 5 new vehicles, params fixed before the run
    CARS = [("SPORTS", (.95, .3, .3), 1.0, 80, 140, 0.45, 0.8, 1.6),
            ("PICKUP", (.3, .6, .95), 2.2, 92, 170, 1.15, 1.3, 1.5),
            ("BUS", (.95, .85, .3), 4.0, 104, 230, 1.40, 2.6, 1.4),
            ("TRACTOR", (.35, .8, .45), 3.2, 96, 140, 1.70, 1.1, 1.3),
            ("MONSTER", (.85, .5, .95), 3.0, 110, 160, 2.20, 1.6, 1.8)]
if os.environ.get("VEH") == "3":   # reel 4 (12-13 23:47): the survivors of reels 1-3 (same params as before) vs 2x faster river
    A = dict((c[0], c) for c in CARS)
    B = {"4x4": ("4x4", (.85, .5, .95), 2.8, 98, 156, 1.55, 1.25, 1.7), "SEDAN": ("SEDAN", (.3, .6, .95), 1.5, 84, 150, 0.75, 1.0, 1.25),
         "MONSTER": ("MONSTER", (.95, .5, .2), 3.0, 110, 160, 2.20, 1.6, 1.8), "PICKUP": ("PICKUP", (.35, .8, .45), 2.2, 92, 170, 1.15, 1.3, 1.5)}
    CARS = [B["4x4"], B["SEDAN"], B["MONSTER"], B["PICKUP"]]
if os.environ.get("VEH") == "4":   # reel 5 (12-14 01:47): 5 heavy machines vs the 2x river (U=600), params fixed before the run
    CARS = [("DUMP TRUCK", (.95, .75, .2), 6.0, 112, 220, 2.00, 2.2, 1.6),
            ("BULLDOZER", (.95, .55, .15), 7.0, 120, 170, 1.60, 1.5, 1.3),
            ("EXCAVATOR", (.9, .9, .3), 6.5, 116, 190, 1.80, 2.0, 1.1),
            ("CRANE", (.85, .3, .3), 8.0, 110, 250, 1.90, 2.8, 1.4),
            ("ROLLER", (.4, .7, .95), 5.0, 110, 160, 1.20, 1.2, 1.0)]
if os.environ.get("VEH") == "5":   # reel 6 (12-14 03:47): TRUCK BUILD — the reel-4 PICKUP (lost at U=600) + one upgrade per lane, params fixed before the run
    CARS = [("STOCK", (.6, .6, .65), 2.2, 92, 170, 1.15, 1.3, 1.5),
            ("HEAVY", (.95, .55, .15), 5.5, 92, 170, 1.15, 1.3, 1.5),
            ("LIFTED", (.35, .8, .45), 2.2, 92, 170, 2.20, 1.3, 1.5),
            ("TURBO", (.95, .3, .3), 2.2, 92, 170, 1.15, 1.3, 2.6),
            ("ALL 3", (.85, .5, .95), 5.5, 92, 170, 2.20, 1.3, 2.6)]
if os.environ.get("VEH") == "6":   # reel 7 FINAL (12-14 09:47): the two survivors of reel 6, same params, vs a 1.5x faster river (U=900)
    CARS = [("HEAVY", (.95, .55, .15), 5.5, 92, 170, 1.15, 1.3, 1.5),
            ("ALL 3", (.85, .5, .95), 5.5, 92, 170, 2.20, 1.3, 2.6)]
ORDER = list(range(len(CARS))) if os.environ.get("FIXORDER") else list(np.random.default_rng(SEED).permutation(len(CARS)))
if os.environ.get("ROT"): _r = int(os.environ["ROT"]) % len(ORDER); ORDER = ORDER[-_r:] + ORDER[:-_r] if _r else ORDER   # viewer request: shift every machine one lane per run
LANES = [110, 290, 470, 650, 830] if len(CARS) == 5 else [150, 375, 600, 825]
NC = len(CARS)
GHOST = float(os.environ.get("GHOST", "0"))     # >0: all vehicles start at this x, simulated independently (drawn as overlapping ghosts)
HEAD = os.environ.get("HEAD", "WHICH CAR MAKES IT ACROSS?")
NEXT = os.environ.get("NEXTLINE", "NEXT: SAME 5 CARS vs A FASTER RIVER")


def depth(y):
    if y <= YT or y >= YB: return 0.0
    return math.sin(math.pi * (y - YT) / (YB - YT)) ** 0.6


def simulate():
    sp = pymunk.Space(); sp.gravity = (0, 0); sp.iterations = 25
    SPS = [sp]
    for (x, y, r) in ROCKS:
        s = pymunk.Circle(sp.static_body, r, (x, y)); s.elasticity = .3; s.friction = .6; sp.add(s)
    cars = []
    for lane, ci in enumerate(ORDER):
        name, col, m, w, l, h, side, pw = CARS[ci]
        b = pymunk.Body(m, pymunk.moment_for_box(m, (w, l)) * 1.0)
        if GHOST:                                                       # fair test: every truck alone in its own space, same start point
            if lane: sp = pymunk.Space(); sp.gravity = (0, 0); sp.iterations = 25; SPS.append(sp)
        b.position = (GHOST or LANES[lane], YB + float(os.environ.get("START", "30"))); b.angle = 0.0      # body y-axis = length; forward = -y
        s = pymunk.Poly.create_box(b, (w, l), 6); s.elasticity = .25; s.friction = .5; sp.add(b, s)
        b.velocity = (0, -260)
        cars.append(dict(b=b, name=name, col=col, m=m, w=w, l=l, h=h, side=side, pw=pw, state=None, t=None))
    FR = []; DT = 1 / 240; t = 0.0; hits = []
    def on_hit(arb, space, data):
        if arb.total_ke > 4e3: hits.append(t)
        return True
    try:
        sp.on_collision(None, None, post_solve=lambda a, s, d: on_hit(a, s, d))
    except Exception:
        h = sp.add_default_collision_handler(); h.post_solve = on_hit
    while t < 9.0:
        for _ in range(8):
            for c in cars:
                b = c["b"]
                if c["state"]: continue
                x, y = b.position; d = depth(y)
                fwd = pymunk.Vec2d(0, -1).rotated(b.angle); lat = pymunk.Vec2d(1, 0).rotated(b.angle)
                v = b.velocity; vf = v.dot(fwd); vl = v.dot(lat)
                grip = max(0.04, 1.0 - (d * 0.7 / c["h"]) ** 2) if d > 0 else 1.0
                cap = 0.9 * c["m"] * G * grip
                flat = max(-cap, min(cap, -c["m"] * vl * 30))           # tyres resist sideways slip (capped)
                drive = min(c["pw"] * 520 * c["m"] ** .3 * (1 - max(0, vf) / 320), cap) if vf < 320 else 0
                b.apply_force_at_world_point(lat * flat + fwd * drive, b.position)
                if d > 0:                                               # current drag on the side area
                    u = U * d; wx = u - v.x
                    b.apply_force_at_world_point((c["side"] * 9.0 * d * wx, -c["side"] * 3.0 * d * v.y), b.position)
                    b.apply_force_at_world_point((c["side"] * 3.0 * d * wx * .25, 0), b.local_to_world((0, -c["l"] * .3)))
                # driver steers back to 'up' with whatever grip is left
                ang = (b.angle + math.pi) % (2 * math.pi) - math.pi
                b.torque += (-ang * 9e4 * c["m"] - b.angular_velocity * 2.4e4 * c["m"]) * grip
                if y < YT - 10: c["state"] = "MADE IT"; c["t"] = t; b.velocity = (0, 0); b.angular_velocity = 0; b.body_type = pymunk.Body.KINEMATIC
                elif x > XF: c["state"] = "SWEPT AWAY"; c["t"] = t; c["fx"] = (x, y, b.angle)
            for sp_ in SPS: sp_.step(DT)
            t += DT
        FR.append((t, [(tuple(c["b"].position), c["b"].angle, c["state"]) for c in cars]))
        if all(c["state"] for c in cars) and t > 0.5: break
    return cars, FR, hits


cars, FR, HITS = simulate()
for c in cars: print(c["name"], c["state"], c["t"] and round(c["t"], 2))
print("dur", round(FR[-1][0], 2), "order", [CARS[i][0] for i in ORDER])
if os.environ.get("DRY"):
    if os.environ.get("TRACE"):
        for k in range(0, len(FR), 15): print(round(FR[k][0],1), [(int(p[0]), int(p[1]), round(a,1)) for p,a,s in FR[k][1]])
    sys.exit()

SIM = FR[-1][0] + 0.6; END = SIM + 2.6
if os.environ.get("NOCARD"): SIM = FR[-1][0] + 0.5; END = SIM + 0.1   # montage piece: no end card
RP = 2 * FR[-1][0] + 0.4 if os.environ.get("REPLAY") else 0.0   # same run again at 0.5x (not a new run)
made = [c for c in cars if c["state"] == "MADE IT"]

# ---------- sound ----------
syn = Synth(END + RP + 1); syn.pad(0, [38, 45, 50, 57], END, .05)
nrng = np.random.default_rng(5)
n = int(SIM * SR); tt = np.arange(n) / SR
river = np.convolve(nrng.uniform(-1, 1, n), np.ones(18) / 18, "same") * (.35 + .1 * np.sin(tt * 3.1))
syn._add(0, .5 * river, 0)
eng = .12 * np.sin(2 * math.pi * 55 * tt + 3 * np.sin(2 * math.pi * 7 * tt)) * np.clip(1 - tt / SIM, .3, 1)
syn._add(0, eng, 0)
last = -1
for h in HITS:
    if h - last > .25: syn.kick(h, .7); syn.mallet(h + .02, 43, .35); last = h
for c in cars:
    if c["state"] == "MADE IT": syn.bell(c["t"], 76, .45); syn.bell(c["t"] + .12, 83, .4)
    elif c["state"] == "SWEPT AWAY": syn.mallet(c["t"], 40, .5); syn.pluck(c["t"] + .05, 52, .4); syn.pluck(c["t"] + .2, 47, .4)
if RP:
    for h in HITS: syn.kick(SIM + .1 + 2 * h, .4)
    for c in cars:
        if c["state"] == "SWEPT AWAY": syn.mallet(SIM + .1 + 2 * c["t"], 40, .4)
        elif c["state"] == "MADE IT": syn.bell(SIM + .1 + 2 * c["t"], 76, .35)
syn.bell(SIM + RP + .3, 69, .5); syn.bell(SIM + RP + .6, 76, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)

# ---------- picture ----------
# Portrait view = the sim world rotated 90°: the river flows DOWN the screen into the waterfall at the bottom,
# cars drive left -> right toward the far bank on the right. Text is drawn in screen space (never rotated).
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
S = 1080 / (YB - YT + 200); Y0 = YB + 100; TOP = 360
def scr(x, y): return (S * (Y0 - y), S * x + TOP)
MAT = cairo.Matrix(0, S, -S, 0, S * Y0, TOP)          # xx, yx, xy, yy, x0, y0
srng = np.random.default_rng(9)
STREAK = [(srng.uniform(-200, 1080), srng.uniform(YT + 20, YB - 20), srng.uniform(40, 120)) for _ in range(160)]
FOAM = [(srng.uniform(0, 1), srng.uniform(YT, YB), srng.uniform(8, 22)) for _ in range(90)]


def draw_car(ctx, c, pos, ang, alpha=1.0, scale=1.0, k=0):
    w, l = c["w"], c["l"]
    if GHOST: alpha *= .8
    ctx.save(); ctx.transform(MAT); ctx.translate(*pos); ctx.rotate(ang); ctx.scale(scale, scale)
    ctx.set_source_rgba(0, 0, 0, .35 * alpha); ctx.rectangle(-w / 2 + 6, -l / 2 + 8, w, l); ctx.fill()
    for sx in (-1, 1):
        for sy in (-1, 1):
            ctx.set_source_rgba(.08, .08, .1, alpha); ctx.rectangle(sx * w / 2 - 9, sy * l * .3 - 16, 18, 32); ctx.fill()
    ctx.set_source_rgba(*c["col"], alpha); ctx.rectangle(-w / 2, -l / 2, w, l); ctx.fill()
    ctx.set_source_rgba(0, 0, 0, alpha * .9); ctx.set_line_width(4); ctx.rectangle(-w / 2, -l / 2, w, l); ctx.stroke()
    ctx.set_source_rgba(.75, .9, 1, .85 * alpha); ctx.rectangle(-w / 2 + 10, -l / 2 + 14, w - 20, l * .18); ctx.fill()
    ctx.restore()
    sx, sy = scr(*pos)
    if GHOST: GL.append((c["name"], sx, sy + 14 + ((k - .5) * 110 if NC == 2 else (k - 2) * 52), 44 * scale, tuple(min(1, v * 1.25) for v in c["col"]) + (alpha,)))
    else: text(ctx, c["name"], sx, sy + 14, 44 * scale, (1, 1, 1, alpha), True, 1)


def bg(ctx, t):
    ctx.set_source_rgb(.36, .5, .28); ctx.paint()                       # grass banks
    ctx.save(); ctx.transform(MAT)
    ctx.set_source_rgb(.62, .55, .4); ctx.rectangle(-400, YT - 40, 1600, 40); ctx.fill(); ctx.rectangle(-400, YB, 1600, 40); ctx.fill()
    g = cairo.LinearGradient(0, YT, 0, YB)
    g.add_color_stop_rgb(0, .2, .45, .7); g.add_color_stop_rgb(.5, .08, .25, .5); g.add_color_stop_rgb(1, .2, .45, .7)
    ctx.set_source(g); ctx.rectangle(-400, YT, 1600, YB - YT); ctx.fill()
    for (x0, y0, ln) in STREAK:                                          # flow streaks move with the current
        sp_ = U * depth(y0); x = (x0 + sp_ * t) % 1400 - 300
        ctx.set_source_rgba(1, 1, 1, .1 + .25 * depth(y0)); ctx.set_line_width(4); ctx.move_to(x, y0); ctx.line_to(x + ln, y0); ctx.stroke()
    ctx.set_source_rgba(.9, .95, 1, .92); ctx.rectangle(XF + 10, YT, 400, YB - YT); ctx.fill()   # falls
    for (k, y0, r) in FOAM:
        x = XF + 10 + ((k * 70 + t * 120) % 70)
        ctx.set_source_rgba(1, 1, 1, .95); ctx.arc(x, y0, r, 0, 6.3); ctx.fill()
    ctx.set_source_rgba(.03, .07, .15, .75); ctx.rectangle(XF + 90, YT, 400, YB - YT); ctx.fill()
    ctx.restore()
    _, fy = scr(XF, 0)
    text(ctx, "↓ WATERFALL ↓", *scr(XF + 140, (YT + YB) / 2), 50, (1, 1, 1, .9), True, 4)
    bx, _ = scr(0, YT - 20)
    ctx.save(); ctx.translate(bx + (1080 - bx) / 2, 1000); ctx.rotate(math.pi / 2)
    text(ctx, "FAR BANK = SAFE", 0, 14, 40, (1, 1, 1, .9), True, 3); ctx.restore()


TL = [(f / FPS, False) for f in range(int((SIM + .1) * FPS))]
if RP: TL += [(f / FPS / 2, True) for f in range(int(RP * FPS))]
TL += [(f / FPS, False) for f in range(int((SIM + .1) * FPS), int(END * FPS))]
for (to, rep) in TL:
    ts = min(to, FR[-1][0])
    fi = min(len(FR) - 1, int(ts * FPS)); _, st = FR[fi]
    shake = 0
    for h in HITS:
        if 0 <= to - h < .15: shake = max(shake, 10 * (1 - (to - h) / .15))
    ctx = vid.ctx()
    ctx.save(); ctx.translate(shake * math.sin(to * 90), shake * math.cos(to * 70))
    bg(ctx, to)
    labels = []; GL = []
    for k, (c, (pos, ang, state)) in enumerate(zip(cars, st)):
        if state == "SWEPT AWAY" and c["t"] is not None and to >= c["t"]:
            d = min(1, (to - c["t"]) / .6)
            x, y, a = c["fx"]; draw_car(ctx, c, (x + 60 * d + 40 * d * d, y), a + 2 * d, 1 - d, 1 - .5 * d, k)
        else:
            draw_car(ctx, c, pos, ang, k=k)
        if state and c["t"] is not None and to >= c["t"]:
            a = min(1, (to - c["t"]) / .12)
            if state == "MADE IT": sx, sy = scr(*pos); labels.append(("SAFE", sx, sy - 90 - (k * 60 if GHOST else 0), (.4, 1, .5, a)))
    for (nm, x, y, sz, col) in GL: text(ctx, nm, max(80, min(1000, x)), y, sz, col, True, 3)
    for (s, x, y, col) in labels: text(ctx, s, max(90, min(990, x)), y, 54, col, True, 3)
    lost = [c["name"] for c in sorted(cars, key=lambda c: c["t"] or 99) if c["state"] == "SWEPT AWAY" and to >= c["t"]]
    if lost:
        lt = max(c["t"] for c in cars if c["name"] in lost); a = min(1, (to - lt) / .12)
        ctx.set_source_rgba(.6, .1, .1, .85); ctx.rectangle(40, 1775, 1000, 110); ctx.fill()
        text(ctx, "OVER THE FALLS: " + ", ".join(lost), 540, 1847, 46, (1, 1, 1, 1), True, 2)
    ctx.restore()
    if not os.environ.get("FINAL") and not os.environ.get("NOCARD") and FR[-1][0] - 2.0 <= to < SIM + .1:                                 # D69(2): the NEXT promise is on screen during the last ~2 s of the action
        a = min(1, (to - FR[-1][0] + 2.0) / .2)
        ctx.set_source_rgba(.1, .08, 0, .8 * a); ctx.rectangle(40, 1650, 1000, 100); ctx.fill()
        text(ctx, NEXT, 540, 1717, 44, (1, .8, .2, a), True, 2)
    ctx.set_source_rgba(0, 0, 0, .45); ctx.rectangle(0, 0, 1080, TOP - 20); ctx.fill()
    if rep: text(ctx, "REPLAY · 0.5× · SAME RUN", 540, 1600, 48, (1, 1, 1, .95), True, 3)
    alive = sum(1 for (_, _, s) in st if s != "SWEPT AWAY"); ok = sum(1 for (_, _, s) in st if s == "MADE IT")
    text(ctx, HEAD, 540, 190, 70, (1, .85, .2, 1), True, 2)
    if GHOST and to < 1.2: text(ctx, os.environ.get("SUB", "SAME TRUCK · ONE UPGRADE EACH · SAME START"), 540, 280, 40, (1, 1, 1, .9), True, 2)
    else: text(ctx, f"SAFE {ok} · LOST {NC - alive} · IN THE RIVER {alive - ok}", 540, 280, 42, (1, 1, 1, .9), True, 2)
    if os.environ.get("LANENUM"):
        for i, lx in enumerate(LANES[:NC]):
            sx, sy = scr(lx, YB + 70); text(ctx, f"{i + 1}", 22, sy + 14, 40, (1, 1, .6, 1), True, 0)
            for k, rr in enumerate([r for r in os.environ.get("PREV", "").split(",") if r]):   # viewer-reply tally: earlier runs' result for this lane (1 = safe)
                ctx.set_source_rgba(*(((.3, .9, .45) if rr[i] == "1" else (.9, .3, .3)) + (.95,))); ctx.rectangle(50 + k * 30, sy - 12, 24, 24); ctx.fill()
    if to >= SIM + .1 and not os.environ.get("NOCARD"):
        a = min(1, (to - SIM - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .96 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        text(ctx, f"{len(made)} OF {NC} MADE IT", 540, 720, 92, ((.4, 1, .5) if made else (1, .35, .3)) + (a,), True, 3)
        text(ctx, ("SAFE: " + ", ".join(c["name"] for c in made)) if made else "THE RIVER WON", 540, 810, 44, (1, 1, 1, .85 * a), True)
        text(ctx, "one run · plain physics", 540, 870, 32, (1, 1, 1, .6 * a))
        if os.environ.get("FINAL"): text(ctx, "LAST RIVER EPISODE — SERIES CLOSED", 540, 990, 46, (1, .76, .2, a), True, 2)
        else: text(ctx, NEXT, 540, 990, 50, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1090, 54, (1, .76, .2, a), True, 3)
        text(ctx, "a new physics experiment every few hours", 540, 1150, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END + RP)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END + RP, 2), "made", [c["name"] for c in made])
