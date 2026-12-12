"""ONE-RULE EROSION (exp_erode, reel 1+, started 2026-12-12 15:47 slot; D66, pitched in the 12-11 night push, silence = yes).
A stone block tumbles inside a slowly rotating drum (real gravity, pymunk). ONE RULE: every hard hit knocks off the
corner that touched the drum (real geometry: the vertex is cut along its two edges, the chip flies off as debris).
Question on screen: IS IT A WHEEL YET? (roundness = 4*pi*Area/Perimeter^2; a square is 0.785, the 'wheel' line is
fixed before the run at WHEEL=0.975). Outcome is plain sim: WHEEL if roundness reaches the line, CRUMBS if the block
shrinks below the size limit first, STILL A ROCK if time runs out. Seed / params fixed before the render.
Own graphics, own synth. Reference (genre): Sim Curious channel 5.9M views/30 d (outlierkit.com/channel/simcurious4k).
usage: EP=N SHAPE=square SEED=1 NEXT=TRIANGLE python3 -B erode.py OUT.mp4   (DRY=1 = sim only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
SEED = int(os.environ.get("SEED", "1")); SHAPE = os.environ.get("SHAPE", "square"); NEXT = os.environ.get("NEXT", "TRIANGLE")
WHEEL = float(os.environ.get("WHEEL", "0.965")); RMIN = float(os.environ.get("RMIN", "0"))
TMAX = float(os.environ.get("TMAX", "12")); F = float(os.environ.get("F", "0.36")); IMP = float(os.environ.get("IMP", "1800"))
WD = float(os.environ.get("WD", "2.0")); SIZE = float(os.environ.get("SIZE", "340"))
rng = np.random.default_rng(SEED)
CX, CY, R = 540, 1080, 470          # drum centre on screen, radius

sp = pymunk.Space(); sp.gravity = (0, 1600); sp.iterations = 25
drum = pymunk.Body(body_type=pymunk.Body.KINEMATIC); drum.position = (0, 0); drum.angular_velocity = WD
sp.add(drum)
NS = 6
for i in range(NS):
    a0, a1 = 2 * math.pi * i / NS, 2 * math.pi * (i + 1) / NS
    s = pymunk.Segment(drum, (R * math.cos(a0), R * math.sin(a0)), (R * math.cos(a1), R * math.sin(a1)), 10)
    s.friction = .6; s.elasticity = .55; s.collision_type = 2; sp.add(s)

def start_poly():
    h = SIZE / 2
    if SHAPE == "triangle":
        r = SIZE * .62; return [(r * math.cos(a), r * math.sin(a)) for a in (-math.pi / 2, math.pi / 6, 5 * math.pi / 6)]
    if SHAPE == "star":   # convex hull only (pymunk Poly is convex): pentagon
        r = SIZE * .6; return [(r * math.cos(-math.pi / 2 + k * 2 * math.pi / 5), r * math.sin(-math.pi / 2 + k * 2 * math.pi / 5)) for k in range(5)]
    return [(-h, -h), (h, -h), (h, h), (-h, h)]

def area_c(vs):
    A = cx = cy = 0
    for (x0, y0), (x1, y1) in zip(vs, vs[1:] + vs[:1]):
        c = x0 * y1 - x1 * y0; A += c; cx += (x0 + x1) * c; cy += (y0 + y1) * c
    A /= 2; return abs(A), (cx / (6 * A), cy / (6 * A))
def perim(vs): return sum(math.dist(a, b) for a, b in zip(vs, vs[1:] + vs[:1]))
def roundness(vs): A, _ = area_c(vs); return 4 * math.pi * A / perim(vs) ** 2

BLK = {"body": None, "shape": None, "verts": None}
def make_block(verts_local, pos, ang, vel, w):
    A, _ = area_c(verts_local); m = A * .0008
    b = pymunk.Body(m, pymunk.moment_for_poly(m, verts_local)); b.position = pos; b.angle = ang; b.velocity = vel; b.angular_velocity = w
    s = pymunk.Poly(b, verts_local, radius=1); s.friction = .6; s.elasticity = .5; s.collision_type = 1
    if BLK["body"]: sp.remove(BLK["body"], BLK["shape"])
    sp.add(b, s); BLK.update(body=b, shape=s, verts=list(verts_local))

make_block(start_poly(), (float(rng.uniform(-60, 60)), -170.0), float(rng.uniform(0, 6.28)), (float(rng.uniform(-250, 250)), 300.0), float(rng.uniform(-4, 4)))

PENDING = []; T = [0.0]; LAST = [-1.0]
def post(arb, space, data):
    if T[0] - LAST[0] < .14: return
    if arb.total_impulse.length < IMP: return
    cps = arb.contact_point_set.points
    if not cps: return
    PENDING.append(tuple(cps[0].point_a)); LAST[0] = T[0]
sp.on_collision(1, 2, post_solve=post)

DEB = []   # [body, shape, verts_local, t_born]
CUTS = []  # (t, world point, roundness after)
def cut(pt_world):
    b = BLK["body"]; vs = BLK["verts"]
    pl = b.world_to_local(pt_world)
    i = min(range(len(vs)), key=lambda k: math.dist(vs[k], pl))
    v, p, n = vs[i], vs[i - 1], vs[(i + 1) % len(vs)]
    ff = F
    a = (v[0] + (p[0] - v[0]) * ff, v[1] + (p[1] - v[1]) * ff); c = (v[0] + (n[0] - v[0]) * ff, v[1] + (n[1] - v[1]) * ff)
    if math.dist(a, c) < 6: return
    new = vs[:i] + [a, c] + vs[i + 1:]
    A, cen = area_c(new); newl = [(x - cen[0], y - cen[1]) for x, y in new]
    wc = b.local_to_world(cen); vel = b.velocity_at_world_point(wc)
    # chip = triangle (a, v, c) -> debris body
    tri = [a, v, c]; _, tc = area_c(tri); tl = [(x - tc[0], y - tc[1]) for x, y in tri]
    tw = b.local_to_world(tc); tv = b.velocity_at_world_point(tw)
    out = (tw - wc); out = out / max(1, out.length)
    make_block(newl, wc, b.angle, vel, b.angular_velocity)
    db = pymunk.Body(.5, pymunk.moment_for_poly(.5, tl)); db.position = tw; db.angle = BLK["body"].angle
    db.velocity = tv + out * float(rng.uniform(350, 650)) + (0, -250); db.angular_velocity = float(rng.uniform(-14, 14))
    ds = pymunk.Poly(db, tl); ds.friction = .5; ds.elasticity = .4; ds.collision_type = 3; ds.filter = pymunk.ShapeFilter(group=2)
    sp.add(db, ds); DEB.append([db, ds, tl, T[0]])
    CUTS.append((T[0], tuple(tw), roundness(newl)))

FR = []; DT = 1 / 240; t = 0.0; RESULT = None; TRES = None
while t < TMAX:
    for _ in range(8):
        sp.step(DT); t += DT; T[0] = t
        while PENDING: cut(PENDING.pop(0))
    for d in DEB[:]:
        if t - d[3] > 2.6: sp.remove(d[0], d[1]); DEB.remove(d)
    b = BLK["body"]
    FR.append((t, drum.angle, tuple(b.position), b.angle, list(BLK["verts"]), [(tuple(d[0].position), d[0].angle, d[2], t - d[3]) for d in DEB]))
    q = roundness(BLK["verts"]); A, _ = area_c(BLK["verts"])
    if RESULT is None and q >= WHEEL: RESULT, TRES = "WHEEL", t
    if RESULT is None and math.sqrt(A / math.pi) < RMIN: RESULT, TRES = "CRUMBS", t
    if RESULT and t - TRES > 1.0: break
if RESULT is None: RESULT, TRES = "ROCK", t
NC = sum(1 for c in CUTS if c[0] <= TRES + 1e-6)
print("cuts_t", [round(c[0],2) for c in CUTS][:16], [round((c[2]-.785)/(WHEEL-.785)*100) for c in CUTS][:16])
print("result", RESULT, "t", round(TRES, 2), "cuts", NC, "first_cut", round(CUTS[0][0], 2) if CUTS else None,
      "final_q", round(roundness(FR[-1][4]), 3), "r", round(math.sqrt(area_c(FR[-1][4])[0] / math.pi)), flush=True)
if os.environ.get("DRY"): sys.exit()

OFF = float(os.environ.get("OFF", "0"))
if OFF:
    FR = FR[int(OFF * 30):]; CUTS = [(tc - OFF, p, q) for tc, p, q in CUTS]; TRES -= OFF
SIMEND = FR[-1][0] - OFF
END = SIMEND + 2.8
syn = Synth(END + 1); syn.pad(0, [41, 48, 53, 60], END, .05)
nrng = np.random.default_rng(11)
SCALE = [60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86, 88, 91]
k = 0
for (tc, p, q) in CUTS:
    if tc < 0 or tc > TRES + .01: continue
    n = int(.12 * SR); tt = np.arange(n) / SR
    x = np.convolve(nrng.uniform(-1, 1, n), np.ones(6) / 6, "same") * np.exp(-tt * 38)
    syn._add(tc, .55 * x, float(nrng.uniform(-.4, .4))); syn.kick(tc, .35)
    syn.mallet(tc + .01, SCALE[min(k, len(SCALE) - 1)], .45); k += 1
if RESULT == "WHEEL":
    for i, m in enumerate([72, 76, 79, 84]): syn.bell(TRES + i * .09, m, .45)
else:
    syn.bell(TRES, 55, .5, dec=2.5); syn.bell(TRES + .2, 50, .4, dec=2.5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
STONE, EDGE, RIM = (.86, .62, .38), (.42, .26, .14), (.35, .8, 1.0)

def poly_path(ctx, vs):
    ctx.move_to(*vs[0])
    for v in vs[1:]: ctx.line_to(*v)
    ctx.close_path()

for f in range(int(END * FPS)):
    to = f / FPS; fi = min(len(FR) - 1, f); t, da, bp, ba, vs, deb = FR[fi]; ts = t - OFF
    ctx = vid.ctx()
    shake = 0
    for (tc, p, q) in CUTS:
        if 0 <= ts - tc < .12: shake = max(shake, 9 * (1 - (ts - tc) / .12))
    ctx.save(); ctx.translate(CX + shake * math.sin(ts * 80), CY + shake * math.cos(ts * 70))
    # drum
    ctx.save(); ctx.rotate(da)
    ctx.set_source_rgb(.1, .11, .16)
    for i in range(NS):
        a = 2 * math.pi * i / NS
        (ctx.move_to if i == 0 else ctx.line_to)(R * math.cos(a), R * math.sin(a))
    ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(*RIM); ctx.set_line_width(20); ctx.set_line_join(1)
    for i in range(NS + 1):
        a = 2 * math.pi * i / NS
        (ctx.move_to if i == 0 else ctx.line_to)((R + 4) * math.cos(a), (R + 4) * math.sin(a))
    ctx.stroke(); ctx.restore()
    # debris
    for (dp, dang, dl, age) in deb:
        al = 1 if age < 2.0 else max(0, 1 - (age - 2.0) / .6)
        ctx.save(); ctx.translate(*dp); ctx.rotate(dang); poly_path(ctx, dl)
        ctx.set_source_rgba(*STONE, al); ctx.fill_preserve(); ctx.set_source_rgba(*EDGE, al); ctx.set_line_width(3); ctx.stroke(); ctx.restore()
    # block
    q = roundness(vs); won = RESULT == "WHEEL" and ts >= TRES
    ctx.save(); ctx.translate(*bp); ctx.rotate(ba); poly_path(ctx, vs)
    fl = max([0] + [1 - (ts - tc) / .15 for (tc, _, _) in CUTS if 0 <= ts - tc < .15])
    base = (1, .82, .3) if won else STONE
    ctx.set_source_rgb(*[c + (1 - c) * .7 * fl for c in base]); ctx.fill_preserve()
    ctx.set_source_rgb(*EDGE); ctx.set_line_width(7); ctx.set_line_join(1); ctx.stroke()
    ctx.set_source_rgba(*EDGE, .5); ctx.set_line_width(5)
    rr = math.sqrt(area_c(vs)[0] / math.pi) * .45
    ctx.arc(0, 0, rr, 0, 6.3); ctx.stroke(); ctx.arc(0, 0, 10, 0, 6.3); ctx.fill()   # hub mark: shows the spin
    ctx.restore()
    prevm = 0
    for (tc, p, qq) in CUTS:
        mm = max(0, min(1, (qq - .785) / (WHEEL - .785))); dm = int(round((mm - prevm) * 100)); prevm = max(prevm, mm)
        d = ts - tc
        if 0 <= d < .8 and dm > 0 and tc <= TRES + .01:
            text(ctx, f"+{dm}%", p[0], p[1] - 60 - 90 * d, 64, (1, .82, .3, min(1, d / .05) * (1 - d / .8)), True, 2)
        if 0 <= d < .25:
            ctx.set_source_rgba(1, 1, 1, .8 * (1 - d / .25)); ctx.arc(p[0], p[1], 20 + 120 * d, 0, 6.3); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()
    # ONE text line + bar (D66)
    m = max(0, min(1, (q - .785) / (WHEEL - .785)))
    if won: text(ctx, "IT'S A WHEEL!", 540, 300, 92, (1, .82, .3, 1), True, 2)
    elif RESULT == "CRUMBS" and ts >= TRES: text(ctx, "TOO SMALL — CRUMBS!", 540, 300, 80, (1, .35, .3, 1), True, 2)
    else: text(ctx, f"IS IT A WHEEL YET?  {int(m * 100)}%", 540, 300, 70, (1, 1, 1, 1), True, 2)
    ctx.set_source_rgba(1, 1, 1, .15); ctx.rectangle(140, 340, 800, 22); ctx.fill()
    ctx.set_source_rgba(1, .82, .3, 1); ctx.rectangle(140, 340, 800 * m, 22); ctx.fill()
    if to >= SIMEND + .1:
        a = min(1, (to - SIMEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        head = {"WHEEL": f"WHEEL IN {NC} HITS", "CRUMBS": f"CRUMBS AFTER {NC} HITS", "ROCK": f"STILL A ROCK ({NC} HITS)"}[RESULT]
        text(ctx, head, 540, 760, 86, (1, .82, .3, a), True, 2)
        text(ctx, f"{SHAPE} start · one rule: every hard hit cuts a corner", 540, 840, 36, (1, 1, 1, .8 * a))
        text(ctx, "plain physics, nothing chosen after the run", 540, 890, 32, (1, 1, 1, .6 * a))
        text(ctx, f"NEXT: A {NEXT} — HOW MANY HITS?", 540, 1000, 52, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1090, 52, (1, .76, .2, a), True, 3)
        text(ctx, "a harder shape every episode", 540, 1150, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "result", RESULT, "cuts", NC)
