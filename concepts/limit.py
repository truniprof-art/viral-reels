"""exp_limit reel 1 (2026-12-19 12:47 slot, D77(2)): DOUBLE IT UNTIL PHYSICS SAYS STOP.
One ping-pong ball dropped from 1, 2, 4, 8, 16, 32, 64 m. Impact speed computed with real quadratic air drag
(m 2.7 g, d 40 mm, Cd 0.47, air 1.225 kg/m3): dv/dt = g - k v^2, k = rho Cd A / (2 m). Integrated numerically (dt 1 ms).
Each drop is shown in ~2.2 s of screen time (slow-mo or sped up, the factor is printed on screen). The bar chart
fills drop by drop; the reel ends when doubling the height no longer changes the impact speed (to 0.1 m/s).
No tuning: object constants are standard textbook values fixed before the run. usage: EP=N python3 -B limit.py OUT.mp4"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
NAME = os.environ.get("OBJ", "PING-PONG BALL")
M, D, CD, RHO, G = float(os.environ.get("MASS", ".0027")), float(os.environ.get("DIAM", ".040")), .47, 1.225, 9.81
A = math.pi * (D / 2) ** 2; K = RHO * CD * A / (2 * M); VT = math.sqrt(G / K)
HS = [1, 2, 4, 8, 16, 32, 64, 128, 256]
PLACE = {1: "table height", 2: "ceiling", 4: "1st-floor window", 8: "3rd floor", 16: "5-storey roof",
         32: "10-storey roof", 64: "21-storey roof", 128: "42 storeys", 256: "85 storeys"}

def fall(h, dt=.001):
    t = y = v = 0.0; tr = [(0.0, 0.0, 0.0)]
    while y < h:
        v += (G - K * v * v) * dt; y += v * dt; t += dt
        if int(t / dt) % 10 == 0: tr.append((t, min(y, h), v))
    tr.append((t, h, v)); return t, v, tr

drops = []
for h in HS:
    T, V, tr = fall(h); drops.append((h, T, V, tr))
    if len(drops) >= 2 and round(drops[-1][2], 1) == round(drops[-2][2], 1): break
print("VT", round(VT, 2), [(h, round(T, 2), round(V, 2)) for h, T, V, _ in drops], flush=True)
if os.environ.get("DRY"): sys.exit()

DS = 2.2; HOLD = .45; N = len(drops)
START = float(os.environ.get("START", "2.05"))  # clip opens 0.3 s before drop 1 hits the floor
OEND = N * (DS + HOLD) - START + .8; END = OEND + 3.4
PXM = 330.0; BALLR = 140; BALL_Y = 820; FLOOR_MAX = 1300   # camera: ball at y 760 until the floor reaches y 1300

def state(to):
    """screen time -> (drop index, sim time in drop, phase)"""
    tt = to + START; k = int(tt // (DS + HOLD)); k = min(k, N - 1); u = tt - k * (DS + HOLD)
    return k, u

def interp(tr, t):
    if t >= tr[-1][0]: return tr[-1][1], tr[-1][2]
    lo, hi = 0, len(tr) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if tr[mid][0] <= t: lo = mid
        else: hi = mid
    a, b = tr[lo], tr[hi]; f = (t - a[0]) / max(1e-9, b[0] - a[0])
    return a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2])

# ---------------------------------------------------------------- audio
syn = Synth(END + 1); syn.pad(0, [45, 52, 57, 64], END, .05)
for k, (h, T, V, tr) in enumerate(drops):
    t0 = k * (DS + HOLD) - START; f = T / DS
    for m in range(1, int(h) + 1):                              # tick every metre passed, pitch follows speed
        tm = None
        for (a, y, v) in tr:
            if y >= m: tm = a; vv = v; break
        if tm is None: continue
        ts = t0 + tm / f
        if ts < 0 or (h > 8 and m % max(1, int(h // 16)) != 0): continue
        syn.pluck(ts, 60 + int(14 * vv / VT), .12, .2)
    ti = t0 + DS
    if ti >= 0: syn.mallet(ti, 72 + k, .7); syn.kick(ti, .5)
syn.bell(OEND - .5, 76, .55); syn.bell(OEND - .2, 81, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .18)

# ---------------------------------------------------------------- video
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
ORANGE = (1, .55, .12)
CH0, CH1 = 1380, 1880                       # chart area
def ball(ctx, x, y, r, sq=0.0, streak=0.0):
    if streak > 0:
        g = cairo.LinearGradient(x, y - streak, x, y)
        g.add_color_stop_rgba(0, 1, .55, .12, 0); g.add_color_stop_rgba(1, 1, .55, .12, .45)
        ctx.set_source(g); ctx.rectangle(x - r * .8, y - streak, r * 1.6, streak); ctx.fill()
    ctx.save(); ctx.translate(x, y + r * sq); ctx.scale(1 + sq, 1 - sq)
    rg = cairo.RadialGradient(-r * .35, -r * .35, r * .1, 0, 0, r)
    rg.add_color_stop_rgb(0, 1, .85, .6); rg.add_color_stop_rgb(1, .92, .42, .05)
    ctx.set_source(rg); ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(.4, .15, 0, .6); ctx.set_line_width(3); ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.stroke()
    ctx.restore()

for fr in range(int(END * FPS)):
    to = fr / FPS; t = min(to, OEND)
    k, u = state(t); h, T, V, tr = drops[k]; f = T / DS
    ts = min(u, DS) * f; y, v = interp(tr, ts); landed = u >= DS
    ctx = vid.ctx()
    # sky gets darker-blue with height of the drop
    sky = cairo.LinearGradient(0, 0, 0, 1920)
    sky.add_color_stop_rgb(0, .35, .6, .95); sky.add_color_stop_rgb(1, .7, .86, 1); ctx.set_source(sky); ctx.paint()
    # camera: world y (m, down from the drop point) -> screen
    cam = min(y, max(0.0, h - (FLOOR_MAX - BALL_Y) / PXM))
    def sy(wy): return BALL_Y + (wy - cam) * PXM
    # building wall on the left (a floor every 3 m) = scale + motion
    ctx.set_source_rgb(.78, .74, .68); ctx.rectangle(0, 300, 300, CH0 - 300); ctx.fill()
    for fl_ in range(0, int(h // 3) + 2):
        yy = sy(h - 3 * fl_)
        if -200 < yy < CH0 + 200:
            ctx.set_source_rgb(.6, .56, .5); ctx.rectangle(0, yy - 6, 300, 6); ctx.fill()
            ctx.set_source_rgb(.45, .62, .8); ctx.rectangle(150, yy - 3 * PXM + 70, 120, 3 * PXM - 160); ctx.fill()
    # floor
    fy = sy(h)
    if fy < CH0:
        ctx.set_source_rgb(.55, .38, .22); ctx.rectangle(0, fy, 1080, CH0 - fy); ctx.fill()
        ctx.set_source_rgb(.42, .28, .15); ctx.rectangle(0, fy, 1080, 10); ctx.fill()
    # height ruler on the left: metres above the floor
    for m in range(0, int(h) + 1):
        yy = sy(h - m)
        if yy < 330 or yy > CH0 - 10: continue
        big = (m % 5 == 0) or h <= 16
        ctx.set_source_rgba(.1, .15, .25, .7 if big else .35); ctx.set_line_width(4 if big else 2)
        ctx.move_to(0, yy); ctx.line_to(60 if big else 35, yy); ctx.stroke()
        if big: text(ctx, f"{m} m", 100, yy - 10, 40, (.1, .15, .25, .9), True)
    # ball
    sq = 0.0
    if landed:
        d = u - DS; sq = max(0, .35 * (1 - d / .12)) if d < .12 else 0
        by = sy(h) - BALLR * (1 - sq) - (0 if d < .12 else 140 * math.sin(min(math.pi, (d - .12) / .33 * math.pi)) * min(1, V / VT))
        ball(ctx, 640, by, BALLR, sq)
        a = max(0, 1 - d / .4)
        ctx.set_source_rgba(1, 1, 1, .8 * a); ctx.set_line_width(14); ctx.arc(640, sy(h) - 4, 120 + 700 * d, math.pi, 2 * math.pi); ctx.stroke()
    else:
        ball(ctx, 640, sy(y) - BALLR, BALLR, 0, min(260, v * 26))
    # speed readout next to the ball
    vs = V if landed else v
    ctx.set_source_rgba(1, 1, 1, .88); ctx.rectangle(330, 300, 400, 200); ctx.fill()
    text(ctx, f"{vs:4.1f}", 530, 420, 110, (.85, .25, .05, 1) if landed else (.1, .12, .2, 1), True)
    text(ctx, "m/s" + (" IMPACT" if landed else " speed"), 530, 475, 34, (.1, .12, .2, .8), True)
    # forces on the ball: weight (constant) vs air drag (grows with v^2)
    if not landed:
        bx, byc = 640, sy(y) - BALLR if not landed else sy(h) - BALLR
        wl = 190; dl = wl * (vs / VT) ** 2
        def arrow(x, y0, L, col, up):
            if L < 6: return
            sgn = -1 if up else 1; ctx.set_source_rgba(*col); ctx.set_line_width(14)
            ctx.move_to(x, y0); ctx.line_to(x, y0 + sgn * (L - 24)); ctx.stroke()
            ctx.move_to(x - 26, y0 + sgn * (L - 30)); ctx.line_to(x + 26, y0 + sgn * (L - 30)); ctx.line_to(x, y0 + sgn * L); ctx.close_path(); ctx.fill()
        arrow(bx + 200, byc + 10, wl, (.85, .15, .15, .95), False); text(ctx, "WEIGHT", bx + 320, byc + 120, 34, (.85, .15, .15, 1), True)
        arrow(bx + 200, byc - 10, dl, (.1, .35, .85, .95), True); text(ctx, "AIR DRAG", bx + 320, byc - max(30, dl - 30), 34, (.1, .35, .85, 1), True)
    # headline: one big question; drop height big in the scene
    ctx.set_source_rgba(.06, .08, .14, .86); ctx.rectangle(0, 0, 1080, 260); ctx.fill()
    text(ctx, "WHEN DOES DROPPING HIGHER", 540, 110, 68, (1, 1, 1, 1), True, 1)
    text(ctx, "STOP MATTERING?", 540, 200, 80, (1, .76, .2, 1), True, 2)
    ctx.set_source_rgba(.06, .08, .14, .8); ctx.rectangle(760, 300, 300, 230); ctx.fill()
    text(ctx, f"{h} m", 910, 420, 110, (1, .76, .2, 1), True)
    text(ctx, PLACE.get(h, ''), 910, 490, 30, (1, 1, 1, .9), True)
    fac = T / DS
    text(ctx, "ping-pong ball · " + (f"slow-mo {fac:.2f}x" if fac < .97 else f"sped up {fac:.1f}x" if fac > 1.03 else "real time") + " · air drag included", 540, CH0 - 20, 28, (.1, .15, .25, .85), True)
    # bar chart
    ctx.set_source_rgba(.06, .08, .14, .9); ctx.rectangle(0, CH0, 1080, CH1 - CH0 + 40); ctx.fill()
    text(ctx, "IMPACT SPEED", 160, CH0 + 50, 32, (1, 1, 1, .8), True)
    n = len(HS[:max(N, 7)]); bw = 900 / n; base = CH1 - 50; top = CH0 + 90
    vmax = VT * 1.12
    for i in range(n):
        x0 = 120 + i * bw
        hh = HS[i]
        text(ctx, f"{hh} m", x0 + bw / 2, base + 40, 28, (1, 1, 1, .75), True)
        if i < N and (i < k or (i == k and landed)):
            vv = drops[i][2]; bh = (base - top) * vv / vmax
            grow = 1 if i < k else min(1, (u - DS) / .12)
            ctx.set_source_rgb(*ORANGE); ctx.rectangle(x0 + 12, base - bh * grow, bw - 24, bh * grow); ctx.fill()
            text(ctx, f"{vv:.1f}", x0 + bw / 2, base - bh * grow - 12, 34, (1, 1, 1, 1), True)
        else:
            ctx.set_source_rgba(1, 1, 1, .12); ctx.rectangle(x0 + 12, top + 40, bw - 24, base - top - 40); ctx.fill()
            text(ctx, "?", x0 + bw / 2, (top + base) / 2 + 30, 50, (1, 1, 1, .35), True)
    if k == N - 1 and landed:
        a = min(1, (u - DS) / .3); yv = base - (base - top) * VT / vmax
        ctx.set_source_rgba(1, .3, .3, a); ctx.set_line_width(4); ctx.set_dash([16, 10]); ctx.move_to(120, yv); ctx.line_to(1020, yv); ctx.stroke(); ctx.set_dash([])
        ctx.set_source_rgba(.85, .1, .1, .92 * a); ctx.rectangle(80, 840, 920, 210); ctx.fill()
        text(ctx, "HIGHER STOPPED MATTERING", 540, 925, 62, (1, 1, 1, a), True, 1)
        text(ctx, f"{drops[-1][0]} m hits as hard as {drops[-2][0]} m: {V:.1f} m/s", 540, 1000, 42, (1, 1, 1, a), True)
    # end card
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 560, 34, (1, 1, 1, .6 * a), False, 8)
        text(ctx, f"TOP SPEED: {VT:.1f} m/s", 540, 680, 80, (1, .55, .12, a), True, 2)
        text(ctx, "air drag grows until it equals the ball's weight", 540, 750, 40, (1, 1, 1, .85 * a))
        text(ctx, f"from ~{drops[-3][0]} m up, dropping higher changes almost nothing", 540, 805, 38, (1, 1, 1, .85 * a))
        text(ctx, "computed with real air drag (Cd 0.47) · not filmed", 540, 870, 32, (1, 1, 1, .6 * a))
        text(ctx, os.environ.get("NEXT", "NEXT: A HEAVIER BALL — WHERE DOES IT STOP?"), 540, 1010, 44, (1, .76, .2, a), True, 1)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1100, 60, (1, .76, .2, a), True, 3)
        text(ctx, "a new object pushed to its limit every episode", 540, 1160, 36, (1, 1, 1, .8 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2))
