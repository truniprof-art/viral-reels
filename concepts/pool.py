"""LAND IT IN THE POOL (exp_pool, reel 1+, started 2026-12-12 19:47 slot).
A faceless crash-test dummy stands on a seesaw; an anvil is already falling onto the other end at frame 0.
The dummy is catapulted toward a pool D metres away. Miss = THUD on the ground, next try = heavier anvil.
Ladder of anvils fixed BEFORE the render; whether a try lands in the water is plain pymunk physics.
Next reel: the pool moves further. No blood, no gore: a test dummy, a splash and a distance.
Reference (structure 'hit a target from further each time'): How Ridiculous record shots (Guinness coverage),
genre: Ragdoll Super channel ~595.8M total views (vidIQ, channel-level).
usage: EP=N D=10 NEXT=12 ANVILS=60,120,200,320 python3 -B pool.py OUT.mp4
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
M = 100.0                                   # px per metre
D = float(os.environ.get("D", "10")); NEXT = os.environ.get("NEXT", "12")
ANV = [float(a) for a in os.environ.get("ANVILS", "60,120,200,320").split(",")]
DROP = float(os.environ.get("DROP", "520"))
PW = 2.6 * M; PX0 = D * M - PW / 2; PX1 = PX0 + PW; PDEP = 1.4 * M   # pool centre at D metres from the fulcrum
GY = 0.0                                    # ground level (y down)


def run_try(mass):
    sp = pymunk.Space(); sp.gravity = (0, 1500); sp.iterations = 30
    sb = sp.static_body
    for a, b in [((-900, GY), (PX0, GY)), ((PX0, GY), (PX0, GY + PDEP)), ((PX0, GY + PDEP), (PX1, GY + PDEP)),
                 ((PX1, GY + PDEP), (PX1, GY)), ((PX1, GY), (PX1 + 4000, GY))]:
        s = pymunk.Segment(sb, a, b, 4); s.friction = .8; s.elasticity = .25; s.collision_type = 2; sp.add(s)
    # fulcrum + plank
    FH = 70; L = 460
    plank = pymunk.Body(8, pymunk.moment_for_box(8, (L, 16))); plank.position = (0, GY - FH); plank.angle = 0.28
    ps = pymunk.Poly.create_box(plank, (L, 16)); ps.friction = 1.0; ps.elasticity = .0; sp.add(plank, ps)
    sp.add(pymunk.PivotJoint(sb, plank, (0, GY - FH)))
    sp.add(pymunk.RotaryLimitJoint(sb, plank, -0.30, 0.30))
    parts = {}
    def box(name, x, y, w, h, m):
        b = pymunk.Body(m, pymunk.moment_for_box(m, (w, h))); b.position = (x, y)
        s = pymunk.Poly.create_box(b, (w, h), 5); s.friction = .9; s.elasticity = .2; s.filter = pymunk.ShapeFilter(group=1)
        s.collision_type = 1; sp.add(b, s); parts[name] = (b, w, h); return b
    # dummy standing on the LOW (left) end; plank left end is at y ~ GY-FH + sin(.28)*230
    lx = L / 2 - 40; ly = GY - FH + math.sin(0.28) * (L / 2 - 40) - 10
    X, Y = lx, ly - 150
    torso = box("torso", X, Y, 40, 88, 6)
    head = pymunk.Body(2, pymunk.moment_for_circle(2, 0, 26)); head.position = (X, Y - 72)
    hs = pymunk.Circle(head, 26); hs.friction = .9; hs.elasticity = .2; hs.filter = pymunk.ShapeFilter(group=1); hs.collision_type = 1
    sp.add(head, hs); parts["head"] = (head, 52, 52)
    a1 = box("arm", X - 8, Y - 6, 16, 72, 1); a2 = box("arm2", X + 8, Y - 6, 16, 72, 1)
    l1 = box("leg", X - 10, Y + 84, 20, 88, 2); l2 = box("leg2", X + 10, Y + 84, 20, 88, 2)
    def pin(a, b, p):
        sp.add(pymunk.PivotJoint(a, b, p)); sp.add(pymunk.RotaryLimitJoint(a, b, -1.4, 1.4))
    pin(torso, head, (X, Y - 48)); pin(torso, a1, (X - 8, Y - 40)); pin(torso, a2, (X + 8, Y - 40))
    pin(torso, l1, (X - 10, Y + 42)); pin(torso, l2, (X + 10, Y + 42))
    BODIES = [torso, head, a1, a2, l1, l2]
    # anvil already falling onto the HIGH (right) end
    ax = -L / 2 + 50; ay = GY - FH - math.sin(0.28) * (L / 2 - 50) - 130
    anvil = pymunk.Body(mass, pymunk.moment_for_box(mass, (110, 70))); anvil.position = (ax, ay)
    an = pymunk.Poly.create_box(anvil, (110, 70)); an.friction = .8; an.elasticity = 0; sp.add(anvil, an)
    anvil.velocity = (0, DROP)
    FR = []; DT = 1 / 120; t = 0.0; wet = None; landed = None; maxx = 0
    while t < 7.0:
        for _ in range(4):
            sp.step(DT); t += DT
            for b in BODIES:                        # water: drag + buoyancy inside the pool
                x, y = b.position
                if PX0 < x < PX1 and y > GY - 10:
                    b.velocity = b.velocity * .965; b.apply_force_at_world_point((0, -b.mass * 1300), b.position)
        tp = torso.position; maxx = max(maxx, tp.x)
        FR.append((t, {k: (tuple(v[0].position), v[0].angle) for k, v in parts.items()},
                   (tuple(plank.position), plank.angle), (tuple(anvil.position), anvil.angle)))
        if wet is None and PX0 < tp.x < PX1 and tp.y > GY - 20 and t > .3: wet = (t, tp.x)
        if wet is None and landed is None and t > .5 and tp.y > GY - 60 and not (PX0 - 40 < tp.x < PX1 + 40) and tp.x > 100:
            landed = (t, tp.x)
        if wet and t > wet[0] + 1.1: break
        if landed and t > landed[0] + 0.7: break
        if t > 1.2 and torso.velocity.length < 25 and tp.y > GY - 120 and (landed is None or t > landed[0] + .7) and wet is None: break
    end_x = torso.position.x
    if wet is None and landed is None:          # fell back onto the seesaw/short: mark the miss at ~0.7 s before the end
        tl = max(.8, FR[-1][0] - .7); fx = FR[min(len(FR) - 1, int(tl * 30))][1]["torso"][0][0]
        landed = (tl, fx)
    return dict(FR=FR, wet=wet, landed=landed, end=end_x, maxx=maxx, mass=mass)


TRIES = []
for m in ANV:
    r = run_try(m); TRIES.append(r)
    print("anvil", m, "wet", r["wet"], "landed", r["landed"], "end_m", round(r["end"] / M, 2), "dur", round(r["FR"][-1][0], 2), flush=True)
    if r["wet"]: break
if os.environ.get("DRY"):
    for r in TRIES: print("apex", min(fr[1]["torso"][0][1] for fr in r["FR"]), "anvil0", r["FR"][0][3][0])
    sys.exit()

# timeline: each try plays its frames; a 0.35 s 'TRY n' title is drawn over the first frames (no gap)
SEG = []; o = 0.0
for i, r in enumerate(TRIES):
    SEG.append((o, i)); o += r["FR"][-1][0]
OEND = o; WIN = TRIES[-1]["wet"] is not None; END = OEND + 3.0
syn = Synth(END + 1); syn.pad(0, [45, 52, 57, 64], END, .05)
nrng = np.random.default_rng(3)
def noise(t0, dur, vel, smooth=10, dec=20):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = np.convolve(nrng.uniform(-1, 1, n), np.ones(smooth) / smooth, "same") * np.exp(-tt * dec); syn._add(t0, vel * x, 0)
for (o0, i) in SEG:
    r = TRIES[i]
    syn.kick(o0 + .1, .9); syn.mallet(o0 + .1, 50, .5)            # anvil hits the seesaw
    for k in range(6): syn.pluck(o0 + .15 + k * .05, 67 + k * 2, .15)  # whoosh-up pluck run
    if r["wet"]:
        noise(o0 + r["wet"][0], .9, .8, 6, 5); syn.bell(o0 + r["wet"][0] + .1, 72, .5); syn.bell(o0 + r["wet"][0] + .3, 79, .5)
    elif r["landed"]:
        syn.kick(o0 + r["landed"][0], 1.0); noise(o0 + r["landed"][0], .12, .6, 14, 40); syn.mallet(o0 + r["landed"][0] + .05, 40, .4)
syn.bell(OEND + .2, 69, .5); syn.bell(OEND + .5, 76, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
YEL, BLK, WAT = (1, .82, .15), (.08, .08, .1), (.2, .55, .95)
ZW = float(os.environ.get("ZW", "1.0")); ZT = float(os.environ.get("ZT", "2.0")); CAM = [None]
drops = []                                   # splash particles (render only)


def draw_part(ctx, name, pos, ang, parts_wh):
    w, h = parts_wh[name]
    ctx.save(); ctx.translate(*pos); ctx.rotate(ang)
    if name == "head":
        ctx.set_source_rgb(*YEL); ctx.arc(0, 0, 26, 0, 6.3); ctx.fill()
        ctx.set_source_rgb(*BLK); ctx.move_to(0, 0); ctx.arc(0, 0, 26, 0, math.pi / 2); ctx.close_path(); ctx.fill()
        ctx.move_to(0, 0); ctx.arc(0, 0, 26, math.pi, 1.5 * math.pi); ctx.close_path(); ctx.fill()
    else:
        ctx.set_source_rgb(*YEL); ctx.rectangle(-w / 2, -h / 2, w, h); ctx.fill()
        ctx.set_source_rgb(*BLK); ctx.set_line_width(4); ctx.rectangle(-w / 2, -h / 2, w, h); ctx.stroke()
        if name == "torso": ctx.arc(0, -8, 10, 0, 6.3); ctx.fill()
    ctx.restore()
WH = {"torso": (40, 88), "head": (52, 52), "arm": (16, 72), "arm2": (16, 72), "leg": (20, 88), "leg2": (20, 88)}

cur = -1
for f in range(int(END * FPS)):
    to = f / FPS
    if to < OEND:
        i = max(k for k, (o0, _) in enumerate(SEG) if o0 <= to + 1e-9); o0 = SEG[i][0]; r = TRIES[i]; t = to - o0
    else:
        i = len(TRIES) - 1; r = TRIES[i]; t = r["FR"][-1][0]; o0 = SEG[i][0]
    if i != cur: cur = i; CAM[0] = None; drops = []
    fi = min(len(r["FR"]) - 1, int(t * FPS)); _, fr, (pp, pa), (ap, aa) = r["FR"][fi]
    tp = fr["torso"][0]
    # v2 camera (gate fix): tight on the anvil impact for the first ~0.45 s of each try, then a static wide shot
    # that keeps the dummy, the seesaw AND the pool in frame the whole time (no tracking, no empty sky)
    WIDE = ((PX1 - 260) / 2 + 0, GY - 200, ZW); TIGHT = (10, GY - 200, ZT)
    hold = .45 if i == 0 else .25; k = 0 if t < hold else min(1, (t - hold) / .45); k = k * k * (3 - 2 * k)
    CAM[0] = tuple(TIGHT[j] + (WIDE[j] - TIGHT[j]) * k for j in range(3))
    if r["wet"] and abs(t - r["wet"][0]) < 1 / FPS / 1.9 + 1e-6 and not drops:
        rr = np.random.default_rng(i + 11)
        drops = [(r["wet"][0], r["wet"][1] + rr.uniform(-60, 60), rr.uniform(-500, 500), rr.uniform(-1300, -500), rr.uniform(6, 16)) for _ in range(60)]
    shake = 0
    for ev in ([r["landed"][0]] if r["landed"] else []) + ([r["wet"][0]] if r["wet"] else []) + [.1]:
        if 0 <= t - ev < .2: shake = max(shake, 16 * (1 - (t - ev) / .2))
    ctx = vid.ctx()
    sky = ctx  # background
    g = cairo.LinearGradient(0, 0, 0, 1920); g.add_color_stop_rgb(0, .16, .22, .38); g.add_color_stop_rgb(.6, .32, .42, .6); ctx.set_source(g); ctx.paint()
    ctx.save(); ctx.translate(540 + shake * math.sin(t * 90), 1100 + shake * math.cos(t * 70)); ctx.scale(CAM[0][2], CAM[0][2]); ctx.translate(-CAM[0][0], -CAM[0][1])
    # ground
    ctx.set_source_rgb(.22, .26, .2); ctx.rectangle(-2000, GY, PX0 + 2000, 3000); ctx.fill()
    ctx.rectangle(PX1, GY, 6000, 3000); ctx.fill()
    ctx.rectangle(PX0, GY + PDEP, PW, 3000); ctx.fill()
    ctx.set_source_rgb(*WAT); ctx.rectangle(PX0, GY + 12, PW, PDEP - 12); ctx.fill()
    ctx.set_source_rgb(.85, .9, 1); ctx.set_line_width(10); ctx.move_to(PX0, GY); ctx.line_to(PX0, GY + PDEP); ctx.line_to(PX1, GY + PDEP); ctx.line_to(PX1, GY); ctx.stroke()
    # metre marks
    for mtr in range(1, int(D) + 6):
        x = mtr * M
        if PX0 - 5 < x < PX1 + 5: continue
        ctx.set_source_rgba(1, 1, 1, .35); ctx.rectangle(x - 2, GY, 4, 26); ctx.fill()
        text(ctx, f"{mtr} m", x, GY + 66, 30, (1, 1, 1, .35), True)
    text(ctx, f"POOL · {D:g} m", (PX0 + PX1) / 2, GY + PDEP + 170, 40, (1, 1, 1, .7), True, 2)
    # fulcrum + plank
    ctx.set_source_rgb(.5, .5, .58); ctx.move_to(-45, GY); ctx.line_to(45, GY); ctx.line_to(0, GY - 70); ctx.close_path(); ctx.fill()
    ctx.save(); ctx.translate(*pp); ctx.rotate(pa); ctx.set_source_rgb(.65, .42, .22); ctx.rectangle(-230, -8, 460, 16); ctx.fill(); ctx.restore()
    # anvil
    ctx.save(); ctx.translate(*ap); ctx.rotate(aa); ctx.set_source_rgb(.3, .32, .36)
    ctx.move_to(-55, 35); ctx.line_to(55, 35); ctx.line_to(30, 5); ctx.line_to(55, -15); ctx.line_to(55, -35); ctx.line_to(-55, -35)
    ctx.line_to(-75, -20); ctx.line_to(-30, 5); ctx.close_path(); ctx.fill()
    text(ctx, f"{int(r['mass'])} KG", 0, -2, 26, (1, 1, 1, .9), True)
    ctx.restore()
    for name in ["arm", "leg", "torso", "head", "leg2", "arm2"]: draw_part(ctx, name, *fr[name], WH)
    for (t0, x0, vx, vy, rad) in drops:
        d = t - t0
        if 0 <= d < 1.2:
            x = x0 + vx * d; y = GY - 5 + vy * d + 750 * d * d
            if y < GY + 20: ctx.set_source_rgba(.6, .8, 1, 1 - d / 1.2); ctx.arc(x, y, rad, 0, 6.3); ctx.fill()
    ctx.restore()
    # ONE text line (D66): try + live distance vs pool
    dist = max(0.0, tp[0] / M)
    text(ctx, os.environ.get("HUDPRE", "") + f"TRY {i + 1} · {dist:4.1f} m / POOL AT {D:g} m", 540, 230, 64, (*YEL, 1), True, 2)
    if r["wet"] and t >= r["wet"][0]:
        a = min(1, (t - r["wet"][0]) / .1); text(ctx, "SPLASH!", 540, 700, 150, (.5, .8, 1, a), True, 4)
    elif r["landed"] and t >= r["landed"][0]:
        a = min(1, (t - r["landed"][0]) / .08); miss = r["landed"][1] / M - D
        text(ctx, "MISS!", 540, 680, 140, (1, .35, .3, a), True, 4)
        text(ctx, f"{abs(miss):.1f} m {'short' if miss < 0 else 'too far'}", 540, 780, 56, (1, 1, 1, a), True, 2)
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        if os.environ.get("FINAL"): text(ctx, "LAST POOL — SERIES CLOSED", 540, 680, 44, (1, 1, 1, .8 * a), True, 2)
        if WIN: text(ctx, f"{D:g} m POOL: LANDED ON TRY {len(TRIES)}", 540, 760, 70, (.5, .8, 1, a), True, 2)
        else: text(ctx, f"{D:g} m POOL: MISSED {len(TRIES)}×", 540, 760, 76, (1, .35, .3, a), True, 2)
        text(ctx, " → ".join(f"{int(x['mass'])} kg" for x in TRIES) + " · plain physics", 540, 840, 36, (1, 1, 1, .8 * a))
        text(ctx, os.environ.get("NEXTLINE", f"NEXT: THE POOL MOVES TO {NEXT} m"), 540, 960, 56, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1060, 52, (1, .76, .2, a), True, 3)
        text(ctx, os.environ.get("SUBLINE", "to see if the dummy makes it"), 540, 1120, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "tries", len(TRIES), "win", WIN)
