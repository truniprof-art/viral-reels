"""PIP vs THE BEAST (exp_underdog, reel 1+, started 2026-12-17 15:47 slot; D75(4)).
Side view race on one bumpy road: PIP = our own tiny faceless kart (light, high top speed, small wheels) vs THE BEAST =
a monster truck (huge wheels, heavy, lower top speed). They do not collide (drawn on two depth layers). Both are plain
pymunk vehicles (chassis + 2 motor-driven wheels); motors, masses and the course are fixed before the run; bump heights
come from SEED. Rule (fixed before): first chassis to cross the finish line wins; a vehicle upside down for 1.5 s is OUT.
No blood, no gore, no borrowed names/looks.
Reference (genre): @beamngdog youtube.com/shorts/_Ig7GI0EkWE 17.93M (vidIQ 12-16).
usage: EP=N SEED=1 python3 -B underdog.py OUT.mp4    (DRY=1 prints the result only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
SEED = int(os.environ.get("SEED", "1")); NB = int(os.environ.get("NB", "12"))
HMIN = float(os.environ.get("HMIN", "25")); HMAX = float(os.environ.get("HMAX", "70"))
GAP = float(os.environ.get("GAP", "520")); BW = float(os.environ.get("BW", "200"))
PIPV = float(os.environ.get("PIPV", "900")); BEASTV = float(os.environ.get("BEASTV", "650"))
rng = np.random.default_rng(SEED)
X0 = 0.0; XS = 500.0
BUMPS = [(XS + 300 + i * GAP, float(rng.uniform(HMIN, HMAX))) for i in range(NB)]
FIN = BUMPS[-1][0] + 500
def road(x):
    y = 0.0
    for (bx, bh) in BUMPS:
        if abs(x - bx) < BW / 2: y -= bh * math.cos(math.pi * (x - bx) / BW) ** 2
    return y

sp = pymunk.Space(); sp.gravity = (0, 1500); sp.iterations = 30
xs = np.arange(-800, FIN + 3000, 10.0)
for a, b in zip(xs[:-1], xs[1:]):
    s = pymunk.Segment(sp.static_body, (a, road(a)), (b, road(b)), 4); s.friction = 1.0; s.elasticity = .1
    s.filter = pymunk.ShapeFilter(categories=0b11); sp.add(s)

def vehicle(cat, x, w, h, m, wr, wm, wx, v, force):
    flt = pymunk.ShapeFilter(group=cat, categories=1 << (cat + 1), mask=0b1)   # only the road
    ch = pymunk.Body(m, pymunk.moment_for_box(m, (w, h))); ch.position = (x, -wr - h / 2 - 10)
    cs = pymunk.Poly.create_box(ch, (w, h), 3); cs.friction = .6; cs.filter = flt; sp.add(ch, cs)
    wheels = []
    for dx in (-wx, wx):
        wb = pymunk.Body(wm, pymunk.moment_for_circle(wm, 0, wr)); wb.position = (x + dx, -wr - 2)
        ws = pymunk.Circle(wb, wr); ws.friction = 1.4; ws.elasticity = .15; ws.filter = flt; sp.add(wb, ws)
        sp.add(pymunk.PivotJoint(ch, wb, wb.position))
        mo = pymunk.SimpleMotor(ch, wb, -v / wr); mo.max_force = force; sp.add(mo)
        wheels.append(wb)
    return ch, wheels

PIPF = float(os.environ.get("PIPF", "2e5"))
PIP = vehicle(1, X0, 110, 26, 4, float(os.environ.get("PWR","24")), .8, 42, PIPV, PIPF)
BEAST = vehicle(2, X0 + 60, 380, 90, 80, 78, 6, 150, BEASTV, 6e7)
VEH = {"PIP": PIP, "BEAST": BEAST}
for ch, ws in VEH.values():
    for b in [ch] + ws: b.velocity = (300, 0)

FR = []; DT = 1 / 120; t = 0.0; TMAX = float(os.environ.get("TMAX", "25"))
RES = {}; flip = {"PIP": 0.0, "BEAST": 0.0}; done_t = None
while t < TMAX:
    for _ in range(4):
        sp.step(DT); t += DT
        for n, (ch, ws) in VEH.items():
            if n in RES: continue
            if ch.position.x >= FIN: RES[n] = ("FINISH", t)
            up = math.cos(ch.angle) < -0.2
            flip[n] = flip[n] + DT if up else 0.0
            if flip[n] > 1.5: RES[n] = ("OUT", t)
    FR.append((t, {n: ((tuple(ch.position), ch.angle), [(tuple(w.position), w.angle) for w in ws]) for n, (ch, ws) in VEH.items()}))
    if done_t is None and (any(r[0] == "FINISH" for r in RES.values()) or len(RES) == 2): done_t = t
    if done_t is not None and t > done_t + .8: break
fins = sorted([(r[1], n) for n, r in RES.items() if r[0] == "FINISH"])
WIN = fins[0][1] if fins else None
print("res", {n: (r[0], round(r[1], 2)) for n, r in RES.items()}, "win", WIN, "end", round(FR[-1][0], 2),
      "bumps", [round(b[1]) for b in BUMPS], flush=True)
if os.environ.get("DRY"):
    for i in range(0, len(FR), 30): print(round(FR[i][0], 1), {n: (round(v[0][0][0]), round(math.degrees(v[0][1]))) for n, v in FR[i][1].items()})
    sys.exit()

# ---------------- render ----------------
OFF = float(os.environ.get("OFF", "0.3"))
FPSIM = 30                                            # FR sampled every 4*DT = 1/30 s
def fr_at(ts): return FR[max(0, min(len(FR) - 1, int(round(ts * FPSIM)) - 1))]
TFIN = FR[-1][0] - .8
outs = {n: r[1] for n, r in RES.items() if r[0] == "OUT"}
flipst = {}
for n, to in outs.items():                            # moment it went upside down (OUT is 1.5 s later)
    flipst[n] = to - 1.5
FAST = float(os.environ.get("FAST", "2.0"))
TSLOW = min([v + .6 for v in outs.values()] + [TFIN])  # real time until the OUT is shown, then FAST (labelled)
STIMES = []; ts = OFF
while ts < TFIN + .5:
    STIMES.append(ts); ts += (1 / FPS) * (1 if ts < TSLOW else FAST)
OEND = len(STIMES) / FPS; END = OEND + float(os.environ.get("CARD", "2.8"))
def bump_no(x): return sum(1 for b in BUMPS if x >= b[0] - BW / 2)
syn = Synth(END + 1); syn.pad(0, [43, 50, 55, 62], END, .05)
hit = {"PIP": set(), "BEAST": set()}
for fi, ts in enumerate(STIMES):
    _, st = fr_at(ts)
    for n in ("PIP", "BEAST"):
        b = bump_no(st[n][0][0][0])
        if b and b not in hit[n]:
            hit[n].add(b); syn.kick(fi / FPS, .35 if n == "PIP" else .7)
for n, tf in flipst.items():
    pf = next((i for i, s in enumerate(STIMES) if s >= tf), None)
    if pf is not None: syn.bell(pf / FPS, 74, .5); syn.mallet(pf / FPS + .1, 62, .4)
syn.bell(OEND + .2, 69, .5); syn.bell(OEND + .5, 76, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .15)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
Z = ZN = float(os.environ.get("Z", "1.45")); ZB = float(os.environ.get("ZB", "2.6")); BLK = (.08, .08, .1)
PIPC = (1, .55, .1); BEASTC = (.25, .3, .4)
def draw_vehicle(ctx, n, st):
    (cp, ca), ws = st
    big = n == "BEAST"
    for (wp, wa) in ws:
        r = 78 if big else float(os.environ.get("PWR", "24"))
        ctx.new_path(); ctx.set_source_rgb(.08, .08, .09); ctx.arc(*wp, r, 0, 6.3); ctx.fill()
        ctx.save(); ctx.translate(*wp); ctx.rotate(wa)
        ctx.set_source_rgb(.15, .15, .17)
        for k in range(8 if big else 0):
            ctx.save(); ctx.rotate(k * math.pi / 4); ctx.rectangle(r - 12, -9, 14, 18); ctx.fill(); ctx.restore()
        ctx.set_source_rgb(.75, .75, .8) if big else ctx.set_source_rgb(.9, .9, .95)
        ctx.new_path(); ctx.arc(0, 0, r * .42, 0, 6.3); ctx.fill()
        ctx.set_source_rgb(*BLK); ctx.rectangle(-3, -r * .42, 6, r * .42); ctx.fill(); ctx.restore()
    ctx.save(); ctx.translate(*cp); ctx.rotate(ca)
    if big:
        ctx.set_source_rgb(*BEASTC); ctx.rectangle(-190, -45, 380, 90); ctx.fill()
        ctx.set_source_rgb(.15, .18, .25); ctx.rectangle(-60, -150, 200, 110); ctx.fill()
        ctx.set_source_rgb(.6, .75, .85); ctx.rectangle(20, -135, 100, 70); ctx.fill()
        ctx.set_source_rgb(.85, .15, .1); ctx.rectangle(-190, -10, 380, 16); ctx.fill()
        text(ctx, "THE BEAST", -60, 32, 34, (1, 1, 1, .95), True, 2)
    else:
        ctx.set_source_rgb(*PIPC); ctx.rectangle(-55, -13, 110, 26); ctx.fill()
        ctx.set_source_rgb(*BLK); ctx.set_line_width(3); ctx.rectangle(-55, -13, 110, 26); ctx.stroke()
        ctx.new_path(); ctx.set_source_rgb(1, .85, .2); ctx.arc(-5, -26, 15, math.pi, 0); ctx.fill()           # faceless round helmet bump
        ctx.set_source_rgb(*BLK); ctx.move_to(-48, -13); ctx.line_to(-48, -70); ctx.stroke()  # flag pole
        ctx.set_source_rgb(1, .2, .5); ctx.move_to(-48, -70); ctx.line_to(-12, -60); ctx.line_to(-48, -50); ctx.fill()
    ctx.restore()
CAM = [None]
NAMEP = "PIP"
for f in range(int(END * FPS)):
    to = f / FPS; fi = min(len(STIMES) - 1, f); ts = STIMES[fi]; _, st = fr_at(ts)
    ctx = vid.ctx(); ctx.set_source_rgb(.55, .8, 1); ctx.paint()
    px = st["PIP"][0][0][0]; bx = st["BEAST"][0][0][0]
    tgt = (bx if "PIP" in outs and ts > flipst["PIP"] + 1.0 else (px + bx) / 2)
    zk = 0 if to < 1.6 else min(1, (to - 1.6) / .8); zk = zk * zk * (3 - 2 * zk)   # display-only zoom-in open on PIP
    tgt = px + (tgt - px) * zk; Z = ZB * (1 - zk) + ZN * zk
    CAM[0] = tgt if (CAM[0] is None or zk < 1) else CAM[0] + (tgt - CAM[0]) * .2
    ctx.set_source_rgb(.35, .7, .3); ctx.rectangle(0, 1000, 1080, 920); ctx.fill()
    LB = {"BEAST": 1060 * zk + 820 * (1 - zk), "PIP": 1560 * zk + 1520 * (1 - zk)}
    for (n, base) in (("BEAST", LB["BEAST"]), ("PIP", LB["PIP"])):               # two lanes, identical bump profile
        ctx.save(); ctx.translate(540, base); ctx.scale(Z, Z); ctx.translate(-CAM[0], 0)
        ctx.new_path(); ctx.set_source_rgb(.45, .32, .22)
        xx = np.arange(CAM[0] - 700, CAM[0] + 700, 6); ctx.move_to(xx[0], 60)
        for x in xx: ctx.line_to(x, road(x))
        ctx.line_to(xx[-1], 60); ctx.close_path(); ctx.fill()
        for i, (bbx, bh) in enumerate(BUMPS):
            if abs(bbx - CAM[0]) < 800: text(ctx, str(i + 1), bbx, 45, 28, (1, 1, 1, .9), True)
        if abs(FIN - CAM[0]) < 800:
            for k in range(8):
                ctx.set_source_rgb(*((1, 1, 1) if k % 2 else (0, 0, 0))); ctx.rectangle(FIN - 8, -320 + k * 40, 16, 40); ctx.fill()
            text(ctx, "FINISH", FIN, -335, 40, (1, 1, 1, 1), True, 2)
        ctx.new_path(); draw_vehicle(ctx, n, st[n]); ctx.restore()
    # PIP marker arrow (he is tiny)
    sx = 540 + (px - CAM[0]) * Z; sy = LB["PIP"] + st["PIP"][0][0][1] * Z
    if "PIP" not in outs or ts < flipst["PIP"] + 1.0:
        text(ctx, "PIP", sx, sy - 120, 52, (*PIPC, 1), True, 2); ctx.set_source_rgb(*PIPC)
        ctx.move_to(sx - 18, sy - 100); ctx.line_to(sx + 18, sy - 100); ctx.line_to(sx, sy - 75); ctx.fill()
    ctx.set_source_rgba(.08, .1, .16, .82 * (1 - zk)); ctx.rectangle(0, 110, 1080, 330); ctx.fill()
    text(ctx, "TINY PIP vs THE BEAST", 540, 190, 70, (1, 1, 1, 1), True, 2)
    text(ctx, "WHO WINS THE RACE?" if zk >= 1 else "THE BEAST IS 16x HEAVIER", 540, 270, 50, (1, .9, .3, 1), True, 2)
    for j, (n, col) in enumerate((("PIP", PIPC), ("BEAST", BEASTC))):        # progress bars
        y = 340 + j * 60; x0, x1 = 160, 1000
        ctx.set_source_rgba(0, 0, 0, .25); ctx.rectangle(x0, y, x1 - x0, 36); ctx.fill()
        pr = max(0, min(1, st[n][0][0][0] / FIN)); ctx.set_source_rgb(*col); ctx.rectangle(x0, y, (x1 - x0) * pr, 36); ctx.fill()
        text(ctx, n, 85, y + 30, 30, (.08, .08, .1, .9), True)
        if n in outs and ts >= outs[n]: text(ctx, "OUT", (x0 + x1) / 2, y + 30, 30, (1, 1, 1, 1), True, 2)
    if ts >= TSLOW: text(ctx, f"{FAST:g}x SPEED", 540, 500, 44, (.08, .08, .1, .85), True, 2)
    if not any(0 <= ts - tf < 1.6 for tf in flipst.values()): text(ctx, "SAME BUMPS · ONE PLAIN PHYSICS RUN", 540, 1840, 40, (1, 1, 1, .9), True, 2)
    for n, tf in flipst.items():
        d = ts - tf
        if 0 <= d < 1.6:
            a = min(1, d / .1) * (1 if d < 1.2 else (1.6 - d) / .4)
            ctx.set_source_rgba(.08, .08, .1, .78 * a); ctx.rectangle(0, 1690, 1080, 130); ctx.fill()
            text(ctx, f"{n} FLIPPED!", 540, 1785, 90, (*(PIPC if n == "PIP" else (1, 1, 1)), a), True, 3)
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        if WIN:
            text(ctx, f"{'THE BEAST' if WIN == 'BEAST' else 'PIP'} WINS", 540, 740, 110, (*((1, 1, 1) if WIN == 'BEAST' else PIPC), a), True, 2)
        lose = [n for n in VEH if n != WIN][0]
        if lose in flipst: text(ctx, f"{lose} FLIPPED AT BUMP {bump_no(fr_at(flipst[lose])[1][lose][0][0][0])}", 540, 840, 48, (1, 1, 1, .85 * a), True)
        text(ctx, "bump heights by seed · one plain run", 540, 905, 36, (1, 1, 1, .7 * a))
        text(ctx, "NEXT: " + os.environ.get("NEXT", "PIP'S REMATCH vs THE BEAST"), 540, 1010, 44, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1110, 56, (1, .76, .2, a), True, 3)
        text(ctx, os.environ.get("WHY", "to see if tiny PIP ever beats a beast"), 540, 1175, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "win", WIN, "pip flip bump", {n: bump_no(fr_at(v)[1][n][0][0][0]) for n, v in flipst.items()})
