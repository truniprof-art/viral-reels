"""truck10 = FINAL reel of exp_truck (D76(1)): PURPLE (won Ep171+Ep173) at the FRONT + 4 new dummies LIME/CORAL/BROWN/MAGENTA; D76 fix: clip opens with a dummy already airborne, max 2 text layers (head + N STILL ON); card says SERIES CLOSED, no new promise (2026-12-18 09:47 slot).
truck9 = truck8 with PURPLE (won Ep171, defended once) defending again from the FRONT + 4 new dummies BLUE/GREEN/PINK/TEAL (exp_truck reel 9, 2026-12-17 21:47 slot; underdog #1 never passed the gate, so per D75 plan truck continues).
truck8 = truck7 with PURPLE (lasted longest in Ep169) defending again from the FRONT + 4 new colours RED/ORANGE/YELLOW/WHITE (exp_truck reel 8, 2026-12-17 15:47 slot, fallback after exp_underdog #1 failed the D52 gate x2).
truck7 = truck6 with PURPLE (Ep167 winner) as champion + 4 new colours; D75 fix: the champion ALWAYS starts at the FRONT spot
(by the cab, said on screen), the 4 new dummies' spots by seed (exp_truck reel 7, 2026-12-17 09:47 slot).
truck6 = truck5 with YELLOW (lasted longest in Ep164) as champion + 4 new colours (exp_truck reel 6, 2026-12-16 21:47 slot).
truck5 = truck4 with GREEN (lasted longest in Ep163) as champion + 4 new colours (exp_truck reel 5, 2026-12-16 12:47 slot).
truck4 = truck3 with RED (Ep162 winner) as champion + 4 new colours (exp_truck reel 4, 2026-12-16 09:47).
D73 fixes: 16 bumps (H0 37 DH 7 = Ep162 bump +1 px), ONE OUT banner at a time (queued), NEXT strip only after the last OUT.
LAST DUMMY ON THE TRUCK (exp_truck, reel 1+, started 2026-12-15 19:47 slot; idea bank D72 #3).
Side view: a flatbed truck already driving over a row of speed bumps at frame 0; 5 IDENTICAL faceless crash-test
dummies (same mass, same shape, only colour differs) bounce on the open bed. A dummy whose torso leaves the bed area
(falls off) is OUT. Last one aboard wins; if more than one is still aboard after the last bump, they all survive.
Truck path is kinematic (follows the road profile); dummies are plain pymunk ragdolls. Bump heights, speed, start
spots (seed) are fixed before the one run. No blood, no gore.
Reference (genre): BeamNG KING 'Cars vs 100 Consecutive Speed Bumps #15' youtube.com/shorts/TDU9d8KSZz4 282,606 (vidIQ).
usage: EP=N SEED=1 NEXT='...' python3 -B truck.py OUT.mp4    (DRY=1 prints the result only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
SEED = int(os.environ.get("SEED", "1")); NB = int(os.environ.get("NB", "10"))
SPEED = float(os.environ.get("SPEED", "620")); H0 = float(os.environ.get("H0", "26")); DH = float(os.environ.get("DH", "7"))
GAP = float(os.environ.get("GAP", "560")); BW = float(os.environ.get("BW", "170"))
NEXT = os.environ.get("NEXT", "WINNER + 4 NEW DUMMIES vs BIGGER BUMPS")
rng = np.random.default_rng(SEED)
X0 = 300.0
BUMPS = [(X0 + 500 + i * GAP, H0 + DH * i) for i in range(NB)]
def road(x):
    y = 0.0
    for (bx, bh) in BUMPS:
        if abs(x - bx) < BW / 2: y -= bh * math.cos(math.pi * (x - bx) / BW) ** 2
    return y
WR = 46; L = 420                     # wheel radius, axle distance; bed spans rear-60 .. front-150 (cab)
def axle_y(x):                       # wheel centre height over the profile (sample under the wheel)
    return min(road(x + d) - math.sqrt(max(0, WR * WR - d * d)) for d in np.linspace(-WR, WR, 15))
def pose(xr):
    yr, yf = axle_y(xr), axle_y(xr + L)
    return (xr, yr), math.atan2(yf - yr, L)
COLS = [("PURPLE", (.65, .4, .95)), ("LIME", (.6, .95, .2)), ("CORAL", (1, .5, .4)), ("BROWN", (.6, .4, .25)), ("MAGENTA", (.85, .15, .6))]
CHAMP = 0                            # PURPLE = Ep167 winner, gets a crown; D75: starts at the FRONT spot (by the cab)
HEAD = os.environ.get("HEAD", "FINAL: PURPLE 3 IN A ROW?")

sp = pymunk.Space(); sp.gravity = (0, 1500); sp.iterations = 30
truck = pymunk.Body(body_type=pymunk.Body.KINEMATIC); sp.add(truck)
BED = [(-80, -70), (L - 120, -70), (L - 120, -50), (-80, -50)]          # deck surface at y=-70 in truck frame
CAB = [(L - 120, -260), (L + 90, -260), (L + 90, -50), (L - 120, -50)]
for poly in (BED, CAB):
    s = pymunk.Poly(truck, poly); s.friction = .8; s.elasticity = .25; s.collision_type = 2; sp.add(s)
xr = X0; p0, a0 = pose(xr); truck.position = p0; truck.angle = a0
gnd = pymunk.Segment(sp.static_body, (-5000, 0), (X0 + 500 + NB * GAP + 4000, 0), 5); gnd.friction = .9; sp.add(gnd)

DUM = []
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
order = list(1 + rng.permutation(4)) + [CHAMP]   # D75: champion at the front spot (last slot = by the cab); others by seed
spots = np.linspace(-40, L - 170, 5)
for slot, k in enumerate(order):
    lx = float(spots[slot]); wx = p0[0] + lx * math.cos(a0) + 70 * math.sin(a0); wy = p0[1] - 70 - 64 - 35
    d = dummy(int(k), wx, wy)
    for (b, _, _) in d.values(): b.velocity = (SPEED, float(rng.uniform(-80, 0))); b.angular_velocity = float(rng.uniform(-.6, .6))
    DUM.append((int(k), d))
DUM.sort()

def local(pt):                                    # world -> truck frame
    dx, dy = pt[0] - truck.position.x, pt[1] - truck.position.y
    c, s = math.cos(-truck.angle), math.sin(-truck.angle)
    return dx * c - dy * s, dx * s + dy * c
FR = []; OUTS = {}; BUMPHIT = []; DT = 1 / 120; t = 0.0; TMAX = float(os.environ.get("TMAX", "30"))
XEND = BUMPS[-1][0] + 700; done_t = None; passed = set()
while t < TMAX:
    for _ in range(4):
        xr += SPEED * DT; (px, py), an = pose(xr)
        truck.velocity = ((px - truck.position.x) / DT, (py - truck.position.y) / DT)
        truck.angular_velocity = (an - truck.angle) / DT
        sp.step(DT); t += DT
        for i, (bx, bh) in enumerate(BUMPS):
            for ax in (xr, xr + L):
                if (i, ax == xr) not in passed and ax >= bx: passed.add((i, ax == xr)); BUMPHIT.append((t, i, ax == xr))
    for k, d in DUM:
        if k in OUTS: continue
        lx, ly = local(d["torso"][0].position)
        if lx < -140 or lx > L + 140 or ly > 10: OUTS[k] = (t, sum(1 for b in BUMPS if xr + L >= b[0]))
    FR.append((t, (tuple(truck.position), truck.angle), {k: {n: (tuple(v[0].position), v[0].angle) for n, v in d.items()} for k, d in DUM}))
    left = [k for k, _ in DUM if k not in OUTS]
    if done_t is None and (len(left) <= 1 or xr > XEND): done_t = t
    if done_t is not None and t > done_t + .8: break
TEND = FR[-1][0]; LEFT = [k for k, _ in DUM if k not in OUTS]
print("outs", [(COLS[k][0], round(v[0], 2), "bump", v[1]) for k, v in sorted(OUTS.items(), key=lambda z: z[1][0])],
      "left", [COLS[k][0] for k in LEFT], "end", round(TEND, 2), "spots", [COLS[k][0] for k in order], flush=True)
if os.environ.get("DRY"): sys.exit()

OFF = float(os.environ.get("OFF", "0"))           # clip starts OFF s into the unchanged run
FR = FR[int(OFF * 30):]; TEND -= OFF
OUTS = {k: (v[0] - OFF, v[1]) for k, v in OUTS.items()}; BUMPHIT = [(a - OFF, b, c) for (a, b, c) in BUMPHIT if a >= OFF]
OEND = TEND; END = OEND + float(os.environ.get("CARD", "2.6"))
BAN = {}; _prev = -9.0                                 # one OUT banner at a time: queue (display only; sim times unchanged)
for k, (tk, _) in sorted(OUTS.items(), key=lambda z: z[1][0]):
    if tk >= -1.2: BAN[k] = max(tk, _prev + 1.2); _prev = BAN[k]
BANEND = _prev + 1.2
if BANEND > OEND - .3: OEND = BANEND + .3; END = OEND + float(os.environ.get("CARD", "2.6"))
syn = Synth(END + 1); syn.pad(0, [45, 52, 57, 64], END, .05)
for (tb, i, rear) in BUMPHIT:
    syn.kick(tb, .5 + .04 * i)
for k, (to, _) in OUTS.items():
    if to >= 0: syn.bell(to, 74 - 2 * len([1 for v in OUTS.values() if v[0] < to]), .45); syn.mallet(to + .08, 62, .3)
syn.bell(OEND + .2, 69, .5); syn.bell(OEND + .5, 76, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .15)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
Z = float(os.environ.get("Z", "1.7")); BLK = (.08, .08, .1)

def draw_dummy(ctx, col, fr):
    for n in ["arm", "leg", "torso", "head", "leg2", "arm2"]:
        pos, ang = fr[n]; ctx.save(); ctx.translate(*pos); ctx.rotate(ang)
        if n == "head":
            ctx.set_source_rgb(*col); ctx.arc(0, 0, 19, 0, 6.3); ctx.fill()
            ctx.set_source_rgb(*BLK); ctx.set_line_width(3); ctx.arc(0, 0, 19, 0, 6.3); ctx.stroke()
            ctx.move_to(0, 0); ctx.arc(0, 0, 19, 0, math.pi / 2); ctx.close_path(); ctx.fill()
        else:
            w, h = {"torso": (30, 64), "arm": (12, 52), "arm2": (12, 52), "leg": (14, 62), "leg2": (14, 62)}[n]
            ctx.set_source_rgb(*col); ctx.rectangle(-w / 2, -h / 2, w, h); ctx.fill()
            ctx.set_source_rgb(*BLK); ctx.set_line_width(3); ctx.rectangle(-w / 2, -h / 2, w, h); ctx.stroke()
        ctx.restore()

CAMX = [None]
for f in range(int(END * FPS)):
    to = f / FPS; t = min(to, OEND); fi = min(len(FR) - 1, int(t * FPS)); _, (tp, ta), dfr = FR[fi]
    ctx = vid.ctx()
    ctx.set_source_rgb(.55, .8, 1); ctx.paint()                       # bright sky
    cx = tp[0] + L / 2 - 10; CAMX[0] = cx if CAMX[0] is None else CAMX[0] + (cx - CAMX[0]) * .25
    ctx.save(); ctx.translate(540, 1230); ctx.scale(Z, Z); ctx.translate(-CAMX[0], 0)
    ctx.set_source_rgb(.35, .7, .3); ctx.rectangle(CAMX[0] - 2000, 60, 4000, 2000); ctx.fill()   # grass
    ctx.set_source_rgb(.38, .38, .42)
    xs = np.arange(CAMX[0] - 700, CAMX[0] + 700, 6)
    ctx.move_to(xs[0], 60)
    for x in xs: ctx.line_to(x, road(x))
    ctx.line_to(xs[-1], 60); ctx.close_path(); ctx.fill()
    for i, (bx, bh) in enumerate(BUMPS):
        if abs(bx - CAMX[0]) < 800:
            ctx.set_source_rgb(1, .82, .15); ctx.move_to(bx - BW / 2, 0)
            for x in np.linspace(bx - BW / 2, bx + BW / 2, 30): ctx.line_to(x, road(x))
            ctx.close_path(); ctx.fill()
            text(ctx, str(i + 1), bx, 45, 30, (1, 1, 1, .9), True)
    ctx.save(); ctx.translate(*tp); ctx.rotate(ta)                    # truck
    ctx.set_source_rgb(.85, .85, .9); ctx.rectangle(-80, -70, L - 40, 20); ctx.fill()
    ctx.set_source_rgb(.2, .3, .55); ctx.rectangle(-90, -50, L + 180, 40); ctx.fill()
    ctx.set_source_rgb(.15, .45, .85); ctx.rectangle(L - 120, -260, 210, 210); ctx.fill()
    ctx.set_source_rgb(.75, .9, 1); ctx.rectangle(L - 20, -235, 90, 80); ctx.fill()
    ctx.restore()
    for ax in (0, L):
        wx = tp[0] + ax * math.cos(ta); wy = tp[1] + ax * math.sin(ta)
        ctx.set_source_rgb(.1, .1, .12); ctx.arc(wx, wy, WR, 0, 6.3); ctx.fill()
        ctx.set_source_rgb(.7, .7, .75); ctx.arc(wx, wy, 18, 0, 6.3); ctx.fill()
    for k, _ in DUM: draw_dummy(ctx, COLS[k][1], dfr[k])
    hp, ha = dfr[CHAMP]["head"]; ctx.save(); ctx.translate(*hp); ctx.rotate(ha)
    ctx.set_source_rgb(1, .82, .1); ctx.move_to(-20, -16); ctx.line_to(-22, -44); ctx.line_to(-10, -28); ctx.line_to(0, -48)
    ctx.line_to(10, -28); ctx.line_to(22, -44); ctx.line_to(20, -16); ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(*BLK); ctx.set_line_width(2.5); ctx.move_to(-20, -16); ctx.line_to(-22, -44); ctx.line_to(-10, -28); ctx.line_to(0, -48)
    ctx.line_to(10, -28); ctx.line_to(22, -44); ctx.line_to(20, -16); ctx.close_path(); ctx.stroke(); ctx.restore()
    ctx.restore()
    # HUD: one line + 5 colour chips
    nb = sum(1 for (tb, i, r) in BUMPHIT if tb <= t and not r)
    text(ctx, HEAD, 540, 190, 66, (1, 1, 1, 1), True, 2)
    for j, (nm, col) in enumerate(COLS):
        x = 130 + j * 205; out = j in OUTS and OUTS[j][0] <= t
        ctx.set_source_rgba(*col, .35 if out else 1); ctx.rectangle(x - 90, 240, 180, 70); ctx.fill()
        text(ctx, "OUT" if out else nm, x, 288, 34, (1, 1, 1, .6) if out else (1, 1, 1, 1), True)
    non = 5 - sum(1 for k in OUTS if OUTS[k][0] <= t)
    text(ctx, f"{non} STILL ON", 540, 1800, 130, (1, 1, 1, .95), True, 3)
    for k, tk in BAN.items():
        d = t - tk
        if 0 <= d < 1.2:
            a = min(1, d / .08) * (1 - d / 1.2)
            ctx.set_source_rgba(.08, .08, .1, .75 * a); ctx.rectangle(0, 1430 - 40 * d, 1080, 140); ctx.fill()
            text(ctx, "THE CHAMPION IS OUT!" if k == CHAMP else f"{COLS[k][0]} IS OUT!", 540, 1530 - 40 * d, 84, (*COLS[k][1], a), True, 3)
    if max(OEND - 2.0, BANEND) <= to < OEND + .1:
        a2 = min(1, (to - max(OEND - 2.0, BANEND)) / .25)
        ctx.set_source_rgba(.08, .08, .1, .8 * a2); ctx.rectangle(0, 1590, 1080, 100); ctx.fill()
        text(ctx, os.environ.get("STRIP", "NEXT: WINNER vs BIGGER BUMPS · FOLLOW"), 540, 1655, 40, (1, .76, .2, a2), True, 2)
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        if len(LEFT) == 0:
            lastk = max(OUTS, key=lambda z: OUTS[z][0])
            text(ctx, "NOBODY MADE IT", 540, 700, 80, (1, 1, 1, a), True, 2)
            text(ctx, f"{COLS[lastk][0]} LASTED LONGEST", 540, 790, 70, (*COLS[lastk][1], a), True, 2)
        elif len(LEFT) == 1:
            text(ctx, f"{COLS[LEFT[0]][0]} WINS", 540, 760, 110, (*COLS[LEFT[0]][1], a), True, 2)
        else:
            text(ctx, f"{len(LEFT)} STILL ON THE TRUCK", 540, 760, 80, (1, .82, .15, a), True, 2)
        text(ctx, "champion at the front + 4 new dummies · one plain run", 540, 870, 38, (1, 1, 1, .8 * a))
        text(ctx, "TRUCK SERIES CLOSED", 540, 980, 44, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1080, 56, (1, .76, .2, a), True, 3)
        text(ctx, "for a new physics experiment every day", 540, 1145, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "left", [COLS[k][0] for k in LEFT])
