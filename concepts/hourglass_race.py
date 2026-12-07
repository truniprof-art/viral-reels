"""HOURGLASS RACE (D46/D51 day slot, 2026-12-07 21:47). usage: EP=N python3 -B hourglass_race.py OUT.mp4
Six hourglasses, SAME sand (same grain count, same grain sizes) and the SAME hole width. Only the shape above the hole
differs: classic funnel, steep funnel, flat floor, a disk right above the hole, a long neck, an off-centre hole.
Gates open at 0:03 -> real 2D granular physics (pymunk, friction) decides the order. The seed is fixed before the render
and nothing is staged: whatever finishes first is the winner; a glass that never empties is honestly shown as STUCK.
SEND: 'two friends each pick a glass in the first 3 seconds -- the loser buys the coffee'.
Own graphics, own synthesized sound."""
import math, os, sys, random
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else None
EP = os.environ.get("EP", "")
SEED = int(os.environ.get("HG_SEED", "7"))
NG = int(os.environ.get("HG_N", "170"))          # grains per glass
GR = 5.5                                          # mean grain radius
HOLE = float(os.environ.get("HG_HOLE", "24"))                                       # half-width of the hole (same for every glass)
GRAV = float(os.environ.get("HG_G", "250")); T_OPEN = 3.0; T_RACE_END = float(os.environ.get("HG_TEND", "30.2")); END = T_RACE_END + 3.2; SUB = 8; DT = 1 / (FPS * SUB)
GW, GH = 300, 560; NECK_Y = 280
COLS = [(55 + c * 335) for c in range(3)]; ROWS = [430, 1070]
SAND = [.09, .13, .02, .55, .78, .33]
NAMES = ["CLASSIC", "STEEP", "FLAT FLOOR", "DISK ABOVE", "LONG NECK", "OFF-CENTRE"]


def shape(i):
    """Return (wall polylines in local coords, neck x-centre, neck bottom y, extra circles)."""
    cx = 150.0; nb = NECK_Y + 14; circ = []
    L, R = 20.0, 280.0
    if i == 0:   top = [[(L, 0), (L, 150), (cx - HOLE, NECK_Y), (cx - HOLE, nb)], [(R, 0), (R, 150), (cx + HOLE, NECK_Y), (cx + HOLE, nb)]]
    elif i == 1: top = [[(L, 0), (L, 20), (cx - HOLE, NECK_Y), (cx - HOLE, nb)], [(R, 0), (R, 20), (cx + HOLE, NECK_Y), (cx + HOLE, nb)]]
    elif i == 2: top = [[(L, 0), (L, NECK_Y), (cx - HOLE, NECK_Y), (cx - HOLE, nb)], [(R, 0), (R, NECK_Y), (cx + HOLE, NECK_Y), (cx + HOLE, nb)]]
    elif i == 3:
        top = [[(L, 0), (L, 150), (cx - HOLE, NECK_Y), (cx - HOLE, nb)], [(R, 0), (R, 150), (cx + HOLE, NECK_Y), (cx + HOLE, nb)]]
        circ = [(cx, NECK_Y - 62, 20.0)]
    elif i == 4:
        nb = NECK_Y + 70
        top = [[(L, 0), (L, 150), (cx - HOLE, NECK_Y - 40), (cx - HOLE, nb)], [(R, 0), (R, 150), (cx + HOLE, NECK_Y - 40), (cx + HOLE, nb)]]
    else:
        cx = 222.0
        top = [[(L, 0), (L, 120), (cx - HOLE, NECK_Y), (cx - HOLE, nb)], [(R, 0), (R, 200), (cx + HOLE, NECK_Y), (cx + HOLE, nb)]]
    # bottom bulb, identical shape for all six (opens out from the neck)
    bot_l = [(cx - HOLE, nb), (L, nb + 60), (L, GH - 10), (R, GH - 10)]
    bot_r = [(cx + HOLE, nb), (R, nb + 60), (R, GH - 10)]
    return top, bot_l, bot_r, cx, nb, circ


class Glass:
    def __init__(self, i, rng):
        self.i = i; self.ox = COLS[i % 3]; self.oy = ROWS[i // 3]
        self.top, bl, br, self.cx, self.nb, self.circ = shape(i)
        s = pymunk.Space(); s.gravity = (0, 1500); s.iterations = 15; self.s = s
        sb = s.static_body
        for poly in self.top + [bl, br]:
            for a, b in zip(poly, poly[1:]):
                seg = pymunk.Segment(sb, a, b, 2.5); seg.friction = .6; seg.elasticity = .05; s.add(seg)
        for (x, y, r) in self.circ:
            c = pymunk.Circle(sb, r, (x, y)); c.friction = .6; s.add(c)
        self.gate = pymunk.Segment(sb, (self.cx - HOLE - 2, NECK_Y + 2), (self.cx + HOLE + 2, NECK_Y + 2), 3); s.add(self.gate)
        self.g = []
        for k in range(NG):                       # rain the grains into the top bulb, same radii list for every glass
            r = GR * (0.85 + 0.3 * ((k * 0.618) % 1))
            b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r)); b.position = (rng.uniform(40, 260), -40 - k * 2.2)
            c = pymunk.Circle(b, r); c.friction = .5; c.elasticity = .05; s.add(b, c); self.g.append((b, r))
        self.done = None; self.left_hist = []

    def above(self):
        return sum(1 for b, r in self.g if b.position.y < NECK_Y - 1)

    def step(self):
        self.s.step(DT)


def simulate(record):
    rng = random.Random(SEED); G = [Glass(i, rng) for i in range(6)]
    for _ in range(int(2.8 * FPS * SUB)):          # settle before 0:00 (pre-roll, not shown)
        for g in G: g.step()
    frames = []; t = 0.0; opened = False; ticks = [[] for _ in range(6)]
    prev = [g.above() for g in G]
    nf = int(END * FPS)
    for f in range(nf):
        t = f / FPS
        if not opened and t >= T_OPEN:
            for g in G: g.s.remove(g.gate); g.s.gravity = (0, GRAV)
            opened = True
        if t < T_RACE_END + 1.5:
            for _ in range(SUB):
                for g in G: g.step()
        cur = []
        for i, g in enumerate(G):
            a = g.above(); cur.append(a)
            if a < prev[i]: ticks[i].append((t, prev[i] - a))
            if g.done is None and opened and a == 0 and t <= T_RACE_END: g.done = t
            prev[i] = a
        if record:
            frames.append([[(b.position.x, b.position.y, r) for b, r in g.g] for g in G] + [cur])
        if not record and f % 30 == 0 and t > T_OPEN + 1 and all(g.done for g in G): break
    return G, frames, ticks


if __name__ == "__main__" and OUT is None:          # calibration print
    G, _, _ = simulate(False)
    print("seed", SEED, "N", NG, [(NAMES[g.i], round(g.done, 2) if g.done else ("left", g.above())) for g in G])
    sys.exit()

G, FR, TICKS = simulate(True)
res = sorted(range(6), key=lambda i: (G[i].done is None, G[i].done or 0, FR[-1][6][i]))
print("result", [(NAMES[i], round(G[i].done, 2) if G[i].done else ("left", FR[int(T_RACE_END * FPS)][6][i])) for i in res])
RANK = {i: k for k, i in enumerate(res)}
LASTFLOW = [[tt for tt, n in TICKS[i] if tt >= T_OPEN] for i in range(6)]
def jammed(i, t):                                   # no grain through the hole for 2.5 s while sand is left = jammed (live, honest)
    if t < T_OPEN + 2.5 or (G[i].done is not None and t >= G[i].done): return False
    prev = [x for x in LASTFLOW[i] if x <= t]
    return t - (prev[-1] if prev else T_OPEN) > 2.5
ORD = ["1ST", "2ND", "3RD", "4TH", "5TH", "6TH"]

# ---- audio: sand hiss per glass ~ flow, countdown beeps, gate clack, finish chimes
syn = Synth(END)
rngn = np.random.default_rng(1)
for i in range(6):
    pan = [-.6, 0, .6][i % 3]
    for (t, n) in TICKS[i]:
        if t < T_OPEN: continue
        L = int(.045 * SR); x = rngn.uniform(-1, 1, L) * np.exp(-np.arange(L) / SR * 60)
        x = np.convolve(x, np.ones(6) / 6, "same")          # soft, sandy
        syn._add(t, .05 * min(4, n) * x, pan)
        if rngn.random() < .25: syn.pluck(t, 76 + [0, 2, 4, 7, 9, 12][i], .05, pan, .25)
for k, tb in enumerate([0.15, 1.15, 2.15]):
    syn.bell(tb, 72, .3, 0, .4)
syn.kick(T_OPEN, .9); syn.bell(T_OPEN, 84, .5, 0, 1.2)
syn.pad(T_OPEN, [50, 57, 62], T_RACE_END - T_OPEN, .05)
CHORD = [74, 76, 79, 81, 83, 86]
for i in range(6):
    if G[i].done:
        k = RANK[i]; syn.bell(G[i].done, CHORD[k], .7 if k == 0 else .45, [-.6, 0, .6][i % 3], 2.0)
        if k == 0: syn.kick(G[i].done, 1.0); syn.bell(G[i].done, 62, .6, 0, 2.5)
syn.bell(T_RACE_END + .3, 62, .6, 0, 3); syn.bell(T_RACE_END + .3, 69, .5, 0, 3); syn.bell(T_RACE_END + .3, 74, .5, 0, 3)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .3)


def glass_path(ctx, g):
    ctx.save(); ctx.translate(g.ox, g.oy)
    for poly in g.top + [shape(g.i)[1], shape(g.i)[2]]:
        ctx.move_to(*poly[0])
        for p in poly[1:]: ctx.line_to(*p)
    ctx.restore()


VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
for f, fr in enumerate(FR):
    t = f / FPS; ctx = vid.ctx(); cur = fr[6]
    for i, g in enumerate(G):
        fin = g.done is not None and t >= g.done
        lead = fin and RANK[i] == 0
        if lead:                                    # winner glow
            a = min(1, (t - g.done) / .4)
            ctx.rectangle(g.ox - 8, g.oy - 8, GW + 16, GH + 16); ctx.set_source_rgba(1, .8, .3, .16 * a); ctx.fill()
        for (x, y, r) in fr[i]:
            if y > GH + 40: continue
            ctx.new_sub_path(); ctx.arc(g.ox + x, g.oy + y, r, 0, 2 * math.pi)
        ctx.set_source_rgba(*hsv(SAND[i], .62, .98)); ctx.fill()
        for (x, y, r) in g.circ:
            ctx.arc(g.ox + x, g.oy + y, r, 0, 2 * math.pi); ctx.set_source_rgba(.85, .88, .95, 1); ctx.fill()
        glass_path(ctx, g); ctx.set_source_rgba(1, 1, 1, .85); ctx.set_line_width(5); ctx.set_line_join(1); ctx.stroke()
        if t < T_OPEN:                              # closed gate (rattles before opening)
            jx = 5 * math.sin(t * 60 + i) * (t / T_OPEN)
            ctx.move_to(g.ox + g.cx - HOLE - 4 + jx, g.oy + NECK_Y + 2); ctx.line_to(g.ox + g.cx + HOLE + 4 + jx, g.oy + NECK_Y + 2)
            ctx.set_source_rgba(1, .35, .35, 1); ctx.set_line_width(7); ctx.stroke()
        # label row above the glass
        text(ctx, f"#{i + 1}", g.ox + 34, g.oy - 18, 40, (1, 1, 1, 1), True)
        text(ctx, NAMES[i], g.ox + 175, g.oy - 22, 27, (1, 1, 1, .7), True, 2)
        if fin:
            k = RANK[i]; a = min(1, (t - g.done) / .25); sc = 1 + .4 * max(0, 1 - (t - g.done) / .3)
            col = (1, .8, .3, a) if k == 0 else (1, 1, 1, .9 * a)
            text(ctx, ORD[k], g.ox + 150, g.oy + 200, int(84 * sc), col, True)
            ctx.set_source_rgba(0, 0, 0, .65 * a); ctx.rectangle(g.ox + 90, g.oy + 222, 120, 42); ctx.fill()
            text(ctx, f"{g.done - T_OPEN:.1f} s", g.ox + 150, g.oy + 254, 32, (1, 1, 1, a), True)
        elif t > T_OPEN and not jammed(i, t):
            ctx.set_source_rgba(0, 0, 0, .6); ctx.rectangle(g.ox + 95, g.oy + GH - 62, 110, 44); ctx.fill()
            text(ctx, f"{cur[i]}", g.ox + 150, g.oy + GH - 28, 34, (1, 1, 1, 1), True)
        if jammed(i, t) or (t > T_RACE_END and g.done is None):
            text(ctx, "JAMMED", g.ox + 150, g.oy + 430, 58, (1, .4, .4, 1), True)
            text(ctx, f"{cur[i]} grains left", g.ox + 150, g.oy + 475, 30, (1, 1, 1, .8))
    if t < T_OPEN:
        text(ctx, "SAME SAND. SAME HOLE.", 540, 200, 66, (1, 1, 1, 1), True, 2)
        text(ctx, "WHICH EMPTIES FIRST?", 540, 278, 60, (1, .76, .2, 1), True, 2)
        n = 3 - int(t); text(ctx, "pick one before the gates open", 540, 340, 34, (1, 1, 1, .8))
        ph = t - int(t); sc = 1.2 - .2 * min(1, ph / .25)
        ctx.arc(540, 1020, 120 * sc, 0, 2 * math.pi); ctx.set_source_rgba(.03, .03, .05, .92); ctx.fill()
        ctx.arc(540, 1020, 120 * sc, 0, 2 * math.pi); ctx.set_source_rgba(1, .76, .2, 1); ctx.set_line_width(6); ctx.stroke()
        text(ctx, f"{n}", 540, 1020 + 60 * sc, int(170 * sc), (1, .76, .2, 1), True)
    else:
        el = min(t, T_RACE_END) - T_OPEN
        text(ctx, f"{el:4.1f} s", 540, 270, 96, (1, 1, 1, .95), True)
        text(ctx, "real physics · nothing staged", 540, 330, 28, (1, 1, 1, .45), False, 4)
        if T_OPEN <= t < T_OPEN + .5:
            ctx.set_source_rgba(1, 1, 1, .25 * (1 - (t - T_OPEN) / .5)); ctx.paint()
    if 15 < t < 17.5: follow_cue(ctx, 1)
    if t >= T_RACE_END + 1.0:
        a = min(1, (t - T_RACE_END - 1.0) / .4)
        w = res[0]
        end_card(ctx, a, "", f"#{w + 1} {NAMES[w]} WINS", "Did your pick win? Same hole — the shape decides.")
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT)
