"""WILL IT JAM? (exp_jam, reel 1+, started 2026-12-13 12:47 slot).
Two toothed rollers on a motor with a FIXED max torque are already chewing an object at frame 0.
Each object = small blocks glued by joints with a breaking force (material toughness); a joint snaps when
the force on it exceeds that limit. The motor stalls (JAM) if the object is stronger than its torque.
The ladder of objects is fixed BEFORE the render; whether each one gets through or jams is plain pymunk physics.
Reference (format): Brick Experiment Channel 'Shredding paper with Lego (ver 2)' youtube.com/shorts/5VtysAnxZmM
(125.2M views per vidIQ). Own code, own graphics, own synthesized sound.
usage: EP=N LADDER=card,wood,brick,steel python3 -B jam.py OUT.mp4   (DRY=1 = physics only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else "/tmp/jam.mp4"
EP = os.environ.get("EP", "")
#            name        label         colour              break force  density  cols rows
MAT = {"card":  ("CARDBOARD BOX", (.80, .62, .38), 2e5, .6, 6, 5),
       "wood":  ("WOODEN CRATE", (.62, .40, .20), 6e5, 1.0, 6, 9),
       "brick": ("BRICK", (.72, .25, .18), 1.2e6, 1.8, 6, 7),
       "ice":   ("ICE BLOCK", (.70, .88, 1.0), 9e5, 1.1, 6, 5),
       "steel": ("STEEL SAFE", (.62, .66, .72), 5e6, 3.0, 5, 5)}
LADDER = os.environ.get("LADDER", "card,wood,brick,steel").split(",")
TORQUE = float(os.environ.get("TORQUE", "9e7")); WRATE = float(os.environ.get("WRATE", "3.2"))
R = 120; TOOTH = 30; NT = 10; CX = R + TOOTH + 17         # roller core radius, tooth length, teeth, half centre distance
B = 26                                              # block size (px); core gap 32 px
DT = 1 / 240
BINY = R + 230
FMAX = []


def run_obj(key):
    label, col, BREAK, dens, cols, rows = MAT[key]
    sp = pymunk.Space(); sp.gravity = (0, 1800); sp.iterations = 25
    sb = sp.static_body
    rollers = []
    for side in (-1, 1):
        body = pymunk.Body(400, pymunk.moment_for_circle(400, 0, R)); body.position = (side * CX, 0)
        shapes = [pymunk.Circle(body, R)]
        for k in range(NT):
            a = 2 * math.pi * k / NT; a1 = a - .16; a2 = a + .16
            pts = [(R * .95 * math.cos(a1), R * .95 * math.sin(a1)), ((R + TOOTH) * math.cos(a), (R + TOOTH) * math.sin(a)),
                   (R * .95 * math.cos(a2), R * .95 * math.sin(a2))]
            shapes.append(pymunk.Poly(body, pts))
        for s in shapes: s.friction = 1.2; s.elasticity = 0; s.filter = pymunk.ShapeFilter(group=5)
        sp.add(body, *shapes)
        sp.add(pymunk.PivotJoint(sb, body, (side * CX, 0)))
        mot = pymunk.SimpleMotor(sb, body, side * WRATE); mot.max_force = TORQUE; sp.add(mot)
        body.angular_velocity = -side * WRATE
        rollers.append(body)
    # side guides (hopper) so the object stays on the rollers
    for a, b in [((-CX - R + 10, -170), (-CX - R + 10, -900)), ((CX + R - 10, -170), (CX + R - 10, -900))]:
        s = pymunk.Segment(sb, a, b, 5); s.friction = .2; s.filter = pymunk.ShapeFilter(group=5); sp.add(s)
    for a, b in [((-420, BINY), (420, BINY)), ((-420, BINY), (-420, BINY - 160)), ((420, BINY), (420, BINY - 160))]:   # debris bin
        s = pymunk.Segment(sb, a, b, 6); s.friction = .9; s.filter = pymunk.ShapeFilter(group=5); sp.add(s)
    # the object: grid of blocks, bottom row already resting in the teeth at t=0
    W0 = cols * B; y_bot = -(R + TOOTH) - 2
    blocks = {}
    for c in range(cols):
        for r in range(rows):
            m = dens * 1.0
            bd = pymunk.Body(m, pymunk.moment_for_box(m, (B - 1, B - 1)))
            bd.position = (-W0 / 2 + B / 2 + c * B, y_bot - B / 2 - r * B)
            bd.velocity = (0, 60)
            s = pymunk.Poly.create_box(bd, (B - 4, B - 4), 1); s.friction = .9; s.elasticity = 0
            sp.add(bd, s); blocks[(c, r)] = bd
    links = []
    for (c, r), bd in blocks.items():
        for dc, dr in ((1, 0), (0, 1)):
            nb = blocks.get((c + dc, r + dr))
            if nb is None: continue
            mx = (bd.position.x + nb.position.x) / 2; my = (bd.position.y + nb.position.y) / 2
            js = []
            for o in (-.35, .35):
                p = (mx + o * B * dr, my + o * B * dc)
                j = pymunk.PivotJoint(bd, nb, p); j.collide_bodies = False; sp.add(j); js.append(j)
            links.append([js, (c, r), (c + dc, r + dr), True])
    BL = list(blocks.items())
    FR = []; breaks = []; t = 0.0; slow = 0.0; result = None; strain_hist = []
    while t < 7.0:
        for _ in range(8):
            sp.step(DT); t += DT
            for L in links:
                if not L[3]: continue
                f = max(j.impulse for j in L[0]) / DT
                if f > BREAK and t > .06:
                    for j in L[0]: sp.remove(j)
                    L[3] = False; p = blocks[L[1]].position; breaks.append((t, p.x, p.y))
        sp_ratio = min(abs(rb.angular_velocity) for rb in rollers) / WRATE
        strain = max(0.0, min(1.0, 1 - sp_ratio))
        slow = slow + 8 * DT if sp_ratio < .12 else 0.0
        FR.append((t, [(k, tuple(b.position), b.angle) for k, b in BL], [rb.angle for rb in rollers],
                   [L[3] for L in links], strain))
        if result is None:
            if all(b.position.y > R * .6 for _, b in BL): result = ("THROUGH", t)
            elif slow > 1.0: result = ("JAMMED", t)
        if result and t > result[1] + (.7 if result[0] == "THROUGH" else 1.4): break
    if result is None: result = ("JAMMED", t)
    links_meta = [(L[1], L[2]) for L in links]
    return dict(key=key, label=label, col=col, FR=FR, breaks=breaks, result=result, links=links_meta, cols=cols, rows=rows)


TRIES = []
def trim(r):
    t0 = min([f[0] for f in r["FR"] if f[4] >= .25] + [b[0] for b in r["breaks"]] + [r["result"][1]])
    t0 = max(0.0, t0 - .1); r["FR"] = [(f[0] - t0, *f[1:]) for f in r["FR"] if f[0] >= t0]
    r["breaks"] = [(b[0] - t0, b[1], b[2]) for b in r["breaks"] if b[0] >= t0]; r["result"] = (r["result"][0], r["result"][1] - t0)
    r["trim"] = t0; return r
for k in LADDER:
    r = trim(run_obj(k)); TRIES.append(r)
    print(k, r["result"], "trim", round(r["trim"], 2), "breaks", len(r["breaks"]), "dur", round(r["FR"][-1][0], 2),
          "maxstrain", round(max(f[4] for f in r["FR"]), 2), flush=True)
    if r["result"][0] == "JAMMED": break
if os.environ.get("DRY"): sys.exit()

# ------------------------------------------------------------------ render
SEG = []; o = 0.0
for i, r in enumerate(TRIES):
    SEG.append((o, i)); o += r["FR"][-1][0]
OEND = o; LAST = TRIES[-1]; JAM = LAST["result"][0] == "JAMMED"; END = OEND + 3.2
FR_DT = TRIES[0]["FR"][1][0] - TRIES[0]["FR"][0][0]
def frame_at(r, t): return r["FR"][min(len(r["FR"]) - 1, max(0, int(round((t - r["FR"][0][0]) / FR_DT))))]
# sound: motor hum follows roller speed, crunch per snapped joint, stall/whine on a jam
syn = Synth(END + 1)
nrng = np.random.default_rng(7)
tt = np.arange(int(OEND * SR) + 1) / SR
spd = np.ones_like(tt)
for (o0, i) in SEG:
    r = TRIES[i]; ts = np.array([f[0] for f in r["FR"]]) + o0; ss = np.array([1 - f[4] for f in r["FR"]])
    m = (tt >= o0) & (tt < o0 + r["FR"][-1][0]); spd[m] = np.interp(tt[m], ts, ss)
f = 55 + 70 * spd; ph = 2 * np.pi * np.cumsum(f) / SR
hum = (np.sin(ph) + .5 * np.sin(2 * ph) + .25 * np.sign(np.sin(3 * ph))) * (.10 + .10 * spd)
syn._add(0, hum, 0)
def noise(t0, dur, vel, smooth=8, dec=30, pan=0):
    n = int(dur * SR); x = np.convolve(nrng.uniform(-1, 1, n), np.ones(smooth) / smooth, "same") * np.exp(-np.arange(n) / SR * dec)
    syn._add(t0, vel * x, pan)
for (o0, i) in SEG:
    r = TRIES[i]; last = -1
    for (tb, x, y) in r["breaks"]:
        if tb - last < .03: continue
        last = tb; noise(o0 + tb, .09, .55, 5, 45, max(-1, min(1, x / 200)))
    res, tr = r["result"]
    if res == "THROUGH": syn.bell(o0 + tr, 76, .45); syn.bell(o0 + tr + .12, 83, .4)
    else:
        syn.kick(o0 + tr, 1.0); noise(o0 + tr, .5, .5, 20, 6)
syn.bell(OEND + .25, 69, .45); syn.bell(OEND + .55, 76, .45)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .15)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
S = float(os.environ.get('S', '1.95')); OX, OY = 540, 1060
YEL, RED, GRN = (1, .82, .15), (1, .3, .25), (.35, .95, .5)
sparks = []; smoke = []
def roller(ctx, x, ang, strain, hot):
    ctx.save(); ctx.translate(x, 0); ctx.rotate(ang)
    ctx.set_source_rgb(.36 + .4 * hot, .38, .42 - .1 * hot)
    for k in range(NT):
        a = 2 * math.pi * k / NT; a1 = a - .16; a2 = a + .16
        ctx.move_to(R * .95 * math.cos(a1), R * .95 * math.sin(a1)); ctx.line_to((R + TOOTH) * math.cos(a), (R + TOOTH) * math.sin(a))
        ctx.line_to(R * .95 * math.cos(a2), R * .95 * math.sin(a2)); ctx.close_path(); ctx.fill()
    ctx.arc(0, 0, R, 0, 6.3); ctx.fill()
    ctx.set_source_rgb(.22, .23, .26); ctx.arc(0, 0, R * .55, 0, 6.3); ctx.fill()
    ctx.set_source_rgb(.55, .56, .6); ctx.set_line_width(10)
    for k in range(3):
        a = k * 2.094; ctx.move_to(0, 0); ctx.line_to(R * .5 * math.cos(a), R * .5 * math.sin(a)); ctx.stroke()
    ctx.set_source_rgb(.12, .12, .14); ctx.arc(0, 0, 16, 0, 6.3); ctx.fill()
    ctx.restore()
cur = -1
for fno in range(int(END * FPS)):
    to = fno / FPS
    if to < OEND:
        i = max(k for k, (o0, _) in enumerate(SEG) if o0 <= to + 1e-9); o0 = SEG[i][0]; r = TRIES[i]; t = to - o0
    else:
        i = len(TRIES) - 1; r = TRIES[i]; o0 = SEG[i][0]; t = r["FR"][-1][0]
    if i != cur: cur = i; sparks = []; smoke = []; seen = 0
    tf, blocks, rang, alive, strain = frame_at(r, t)
    strain = max([f[4] for f in r["FR"] if t - .45 <= f[0] <= t] + [strain])     # meter with 0.45 s peak hold
    res, tr = r["result"]
    while seen < len(r["breaks"]) and r["breaks"][seen][0] <= t:
        tb, bx, by = r["breaks"][seen]; seen += 1
        rr = np.random.default_rng(seen * 31 + i)
        for _ in range(4): sparks.append((tb, bx, by, rr.uniform(-500, 500), rr.uniform(-700, -100)))
    jam_on = res == "JAMMED" and t >= tr
    if jam_on and len(smoke) < 90 and fno % 1 == 0:
        rr = np.random.default_rng(fno)
        for side in (-1, 1): smoke.append((t, side * CX + rr.uniform(-40, 40), -30, rr.uniform(-60, 60), rr.uniform(-260, -140)))
    shake = 0
    if res == "JAMMED" and 0 <= t - tr < .35: shake = 18 * (1 - (t - tr) / .35)
    ctx = vid.ctx()
    g = cairo.LinearGradient(0, 0, 0, 1920); g.add_color_stop_rgb(0, .10, .11, .16); g.add_color_stop_rgb(1, .05, .05, .07); ctx.set_source(g); ctx.paint()
    ctx.save(); ctx.translate(OX + shake * math.sin(to * 95), OY + shake * math.cos(to * 77)); ctx.scale(S, S)
    # machine housing + hopper walls + bin
    ctx.set_source_rgb(.85, .62, .1); ctx.rectangle(-CX - R - 60, R + 34, 2 * (CX + R + 60), 26); ctx.fill()
    ctx.set_source_rgba(0, 0, 0, .4)
    for k in range(-16, 17): ctx.move_to(k * 26, R + 34); ctx.line_to(k * 26 + 14, R + 60); ctx.line_to(k * 26 + 26, R + 60); ctx.line_to(k * 26 + 12, R + 34); ctx.fill()
    ctx.set_source_rgb(.30, .32, .36); ctx.set_line_width(12)
    for sx in (-1, 1): ctx.move_to(sx * (CX + R - 10), -170); ctx.line_to(sx * (CX + R - 10), -520); ctx.stroke()
    ctx.move_to(-420, BINY - 160); ctx.line_to(-420, BINY); ctx.line_to(420, BINY); ctx.line_to(420, BINY - 160); ctx.stroke()
    hot = min(1, max(0, (t - tr) / 1.0)) if jam_on else 0
    roller(ctx, -CX, rang[0], strain, hot); roller(ctx, CX, rang[1], strain, hot)
    col = r["col"]
    for (k, (x, y), a) in blocks:
        ctx.save(); ctx.translate(x, y); ctx.rotate(a)
        ctx.set_source_rgb(*col); ctx.rectangle(-B / 2 + 1, -B / 2 + 1, B - 2, B - 2); ctx.fill()
        ctx.set_source_rgba(0, 0, 0, .35); ctx.set_line_width(2); ctx.rectangle(-B / 2 + 1, -B / 2 + 1, B - 2, B - 2); ctx.stroke()
        if r["key"] == "steel": ctx.set_source_rgba(1, 1, 1, .25); ctx.arc(-6, -6, 3, 0, 6.3); ctx.fill()
        if r["key"] == "wood": ctx.set_source_rgba(0, 0, 0, .2); ctx.move_to(-10, -4); ctx.line_to(10, -4); ctx.move_to(-10, 5); ctx.line_to(10, 5); ctx.stroke()
        ctx.restore()
    for (t0, x0, y0, vx, vy) in sparks:
        d = t - t0
        if 0 <= d < .35:
            ctx.set_source_rgba(1, .85, .4, 1 - d / .35); ctx.arc(x0 + vx * d, y0 + vy * d + 1500 * d * d, 4, 0, 6.3); ctx.fill()
    for (t0, x0, y0, vx, vy) in smoke:
        d = t - t0
        if 0 <= d < 1.6:
            ctx.set_source_rgba(.6, .6, .62, .5 * (1 - d / 1.6)); ctx.arc(x0 + vx * d, y0 + vy * d, 18 + 40 * d, 0, 6.3); ctx.fill()
    ctx.restore()
    # ONE text line + thin strain bar + ladder dots (D66)
    text(ctx, f"WILL IT JAM? · {r['label']}", 540, 250, 66, (*YEL, 1), True, 2)
    for k, key in enumerate(LADDER):
        x = 540 + (k - (len(LADDER) - 1) / 2) * 70
        c = MAT[key][1]; done = k < len(TRIES) and (k < i or (k == i and t >= tr))
        ctx.set_source_rgba(*c, 1 if k <= i else .3); ctx.rectangle(x - 22, 300, 44, 44); ctx.fill()
        if k < len(TRIES) and done:
            ok = TRIES[k]["result"][0] == "THROUGH"
            ctx.set_line_width(7); ctx.set_source_rgb(*(GRN if ok else RED))
            if ok: ctx.move_to(x - 14, 322); ctx.line_to(x - 3, 334); ctx.line_to(x + 16, 308)
            else: ctx.move_to(x - 13, 309); ctx.line_to(x + 13, 335); ctx.move_to(x + 13, 309); ctx.line_to(x - 13, 335)
            ctx.stroke()
    bx0, bw = 190, 700
    ctx.set_source_rgba(1, 1, 1, .15); ctx.rectangle(bx0, 392, bw, 18); ctx.fill()
    sc = RED if strain > .7 else YEL
    ctx.set_source_rgb(*sc); ctx.rectangle(bx0, 392, bw * strain, 18); ctx.fill()
    text(ctx, f"MOTOR STRAIN {int(round(strain * 100))}%", 540, 452, 34, (1, 1, 1, .85), True, 2)
    if t >= tr and to < OEND + .1:
        a = min(1, (t - tr) / .08)
        if res == "THROUGH": text(ctx, "THROUGH!", 540, 640, 130, (*GRN, a), True, 4)
        else: text(ctx, "JAMMED!", 540, 640, 150, (*RED, a), True, 4)
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        if JAM: text(ctx, f"JAMMED ON TRY {len(TRIES)}: {LAST['label']}", 540, 760, 66, (*RED, a), True, 2)
        else: text(ctx, f"ALL {len(TRIES)} GOT THROUGH", 540, 760, 72, (*GRN, a), True, 2)
        text(ctx, " → ".join(MAT[x['key']][0].split()[0].lower() + (" OK" if x["result"][0] == "THROUGH" else " JAM") for x in TRIES)
             + " · same motor, plain physics", 540, 840, 34, (1, 1, 1, .8 * a))
        text(ctx, os.environ.get("NEXTLINE", "NEXT: 2× MOTOR vs THE SAME BRICK"), 540, 960, 54, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1060, 52, (1, .76, .2, a), True, 3)
        text(ctx, os.environ.get("SUBLINE", "to see if it chews through"), 540, 1120, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "tries", len(TRIES), "jam", JAM)
