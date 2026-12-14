"""WHICH ONE BREAKS THE BRIDGE? (exp_bridge, reel 1+, started 2026-12-14 15:47 slot).
Side view. A plank bridge over a canyon: N planks on pin joints, both ends pinned to the cliffs. Five faceless vehicles
of rising mass cross it one after another in ONE continuous run (no resets). Every joint has a damage meter:
each step its force above F0 adds damage (fatigue), force above FMAX snaps it at once; damage 100% = the joint breaks.
The first vehicle is already on the bridge at frame 0. Bridge strength, vehicle masses and spacing are fixed before
the run; the result is whatever plain pymunk physics does (holds / which vehicle breaks it).
Reference: BeamNG-style 'trucks vs bridge' Shorts, e.g. youtube.com/shorts/iblG2Xbyg5g (views not readable from
the sandbox); genre 'Trucks vs Bridges' 67.7M per knowyourmeme. Own 2D drawing, own synth sound; nothing borrowed.
usage: EP=N F0=... HP=... python3 -B bridge.py OUT.mp4     (DRY=1 prints the outcome only)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
F0 = float(os.environ.get("F0", "6000"))        # joint force that starts to do damage
FMAX = float(os.environ.get("FMAX", "40000"))   # instant snap
HP = float(os.environ.get("HP", "10"))         # damage budget: sum((F-F0)/F0 * dt) to break
KB = float(os.environ.get("KB", "4e7"))         # bending stiffness of each plank joint
NPL = int(os.environ.get("NPL", "10"))
X1 = float(os.environ.get("X1", "0.22"))
GAP = float(os.environ.get("GAP", "1.2"))
FDECK = float(os.environ.get("FDECK", "70000"))   # deck pin snaps above this force
TAIL = float(os.environ.get("TAIL", "3.2"))       # seconds between vehicle spawns
HEAD = os.environ.get("HEAD", "WHICH ONE BREAKS THE BRIDGE?")
NEXT = os.environ.get("NEXTLINE", "NEXT: BRIDGE REBUILT STRONGER")
DRY = os.environ.get("DRY")
G = 900.0
XL, XR, YD = 150.0, 930.0, 520.0                 # bridge ends (world), deck height
# name, colour, mass, length, height, wheel r
VEH = [("CAR", (.3, .6, .95), 1.0, 120, 38, 17),
       ("VAN", (.95, .85, .3), 2.2, 140, 62, 19),
       ("BUS", (.35, .8, .45), 4.0, 200, 64, 21),
       ("CEMENT TRUCK", (.95, .55, .15), 6.5, 180, 74, 24),
       ("CRANE TRUCK", (.85, .35, .35), 9.0, 210, 78, 26)]
if os.environ.get("VEHSET"): VEH = eval(os.environ["VEHSET"])
NV = len(VEH)
SPEED = float(os.environ.get("SPEED", "12"))     # wheel rate rad/s


def cable_y(x):                                     # main cable height above the deck (towers at the cliff edges)
    u = (x - (XL + XR) / 2) / ((XR - XL) / 2); return 60 + 300 * u * u


def build():
    sp = pymunk.Space(); sp.gravity = (0, -G); sp.iterations = 40
    st = sp.static_body
    # road on both cliffs
    for a, b in [((-900, YD), (XL, YD)), ((XR, YD), (2000, YD))]:
        s = pymunk.Segment(st, a, b, 8); s.friction = 1.0; sp.add(s)
    pl = []; L = (XR - XL) / NPL
    for i in range(NPL):
        x0 = XL + i * L
        m = 0.35; b = pymunk.Body(m, pymunk.moment_for_segment(m, (-L / 2, 0), (L / 2, 0), 6))
        b.position = (x0 + L / 2, YD)
        s = pymunk.Segment(b, (-L / 2 + 2, 0), (L / 2 - 2, 0), 9); s.friction = 1.0; s.filter = pymunk.ShapeFilter(group=1)
        sp.add(b, s); pl.append(b)
    deck = []
    for i in range(NPL + 1):                       # deck pins between planks (and to the cliffs) — strong, not breakable
        x = XL + i * L
        a = st if i == 0 else pl[i - 1]; bb = pl[i] if i < NPL else st
        j = pymunk.PivotJoint(a, bb, (x, YD)); j.collide_bodies = False; sp.add(j); deck.append({"j": j, "broken": None, "x": x, "i": i})
    joints = []                                    # suspension hangers: one rod from the main cable to each plank node (breakable)
    for i in range(1, NPL):
        x = XL + i * L
        ya = YD + cable_y(x)
        j = pymunk.PinJoint(st, pl[i - 1], (x, ya), (L / 2, 0))
        sp.add(j); joints.append({"j": j, "rs": None, "x": x, "ya": ya, "dmg": 0.0, "f": 0.0, "broken": None, "i": i})
    return sp, pl, joints, L, deck


def add_vehicle(sp, k, x):
    name, col, m, l, h, r = VEH[k]
    ch = pymunk.Body(m, pymunk.moment_for_box(m, (l, h)))
    ch.position = (x, YD + 9 + r + h / 2 + 4)
    cs = pymunk.Poly.create_box(ch, (l, h)); cs.friction = .6; cs.filter = pymunk.ShapeFilter(group=2 + k)
    sp.add(ch, cs)
    wh = []
    for dx in (-l * .36, l * .36):
        wm = m * .08; w = pymunk.Body(wm, pymunk.moment_for_circle(wm, 0, r))
        w.position = (x + dx, YD + 9 + r + 1)
        ws = pymunk.Circle(w, r); ws.friction = 1.4; ws.filter = pymunk.ShapeFilter(group=2 + k)
        sp.add(w, ws)
        pj = pymunk.PivotJoint(ch, w, w.position); pj.collide_bodies = False
        mo = pymunk.SimpleMotor(ch, w, SPEED * 30 / r); mo.max_force = 4000 * m
        sp.add(pj, mo); wh.append(w)
    ch.velocity = (SPEED * 30, 0)
    for w in wh: w.velocity = (SPEED * 30, 0); w.angular_velocity = -SPEED * 30 / r
    return {"k": k, "name": name, "col": col, "m": m, "l": l, "h": h, "r": r, "ch": ch, "wh": wh, "state": "", "t": None}


def simulate():
    sp, pl, joints, L, deck = build(); DPK = [0.0]
    dt = 1 / 240.0; sub = 8
    vs = []; t = 0.0; nxt = 1; FR = []; EV = []
    vs.append(add_vehicle(sp, 0, XL + (XR - XL) * X1))
    tbreak = None; TMAX = GAP * NV + 4.0
    while t < TMAX:
        if nxt < NV and t >= nxt * GAP and tbreak is None:
            vs.append(add_vehicle(sp, nxt, XL - 40 - VEH[nxt][3] / 2)); nxt += 1
        for _ in range(sub):
            sp.step(dt); t += dt
            for jd in joints:
                if jd["broken"] is not None: continue
                f = abs(jd["j"].impulse) / dt; jd["f"] = f
                if f > F0: jd["dmg"] += (f - F0) / F0 * dt * 100.0 / HP * 100   # % per HP
                if f > FMAX or jd["dmg"] >= 100:
                    jd["dmg"] = 100; jd["broken"] = t; sp.remove(jd["j"]); EV.append(("break", t, jd["i"]))
                    if tbreak is None: tbreak = t
            for dj in deck:
                if dj["broken"] is not None: continue
                f = abs(dj["j"].impulse) / dt; DPK[0] = max(DPK[0], f)
                if f > FDECK: dj["broken"] = t; sp.remove(dj["j"]); EV.append(("deck", t, dj["i"]))
        for v in vs:
            x, y = v["ch"].position
            if not v["state"] and x > XR + v["l"] * .6 and y > YD - 40: v["state"] = "CROSSED"; v["t"] = t; EV.append(("cross", t, v["k"]))
            if not v["state"] and y < YD - 140: v["state"] = "FELL"; v["t"] = t; EV.append(("fell", t, v["k"]))
            if v["state"] == "CROSSED" and v["ch"] in sp.bodies and x > 1300:
                for b in [v["ch"]] + v["wh"]:
                    for s in list(b.shapes): sp.remove(s)
                for c in [c for c in sp.constraints if c.a in [v["ch"]] + v["wh"] or c.b in [v["ch"]] + v["wh"]]: sp.remove(c)
                sp.remove(v["ch"], *v["wh"])
        FR.append((t, [(tuple(b.position), b.angle) for b in pl],
                   [(tuple(v["ch"].position), v["ch"].angle, [(tuple(w.position), w.angle) for w in v["wh"]], v["state"]) for v in vs],
                   [(jd["dmg"], jd["broken"], jd["f"]) for jd in joints], [dj["broken"] for dj in deck]))
        if tbreak is not None and t > tbreak + TAIL: break
        if nxt >= NV and all(v["state"] for v in vs) and tbreak is None and t > (NV - 1) * GAP + 1.0: break
    print("deck peak force", int(DPK[0]))
    return FR, vs, joints, EV, tbreak, L, deck


FR, vs, joints, EV, TB, L, DECK = simulate()
SIM = FR[-1][0]
breaker = None; ONB = []
if TB is not None:
    fi = next(i for i, f in enumerate(FR) if f[0] >= TB)
    ONB = [vs[i]["name"] for i, (p, _, _, _) in enumerate(FR[fi][2]) if XL - 60 < p[0] < XR + 60]
    cand = [vs[i] for i, (p, _, _, _) in enumerate(FR[fi][2]) if XL - 60 < p[0] < XR + 60]
    if cand: breaker = max(cand, key=lambda v: v["m"])
crossed = [v["name"] for v in vs if v["state"] == "CROSSED"]
print("ON BRIDGE AT BREAK", ONB, "order", [(e[0], "%.2f" % e[1], e[2]) for e in EV][:14]); print("SIM %.2f s  break at %s by %s  crossed %s  fell %s  maxdmg %s" % (
    SIM, None if TB is None else "%.2f" % TB, breaker and breaker["name"], crossed,
    [v["name"] for v in vs if v["state"] == "FELL"], ["%d" % jd["dmg"] for jd in joints]))
if DRY: sys.exit(0)

# ---------- story ----------
nB = sum(1 for v in vs if v["state"] == "CROSSED" and v["t"] < (TB or 99))
if TB is None:
    TITLE, LINE = "THE BRIDGE HELD", "ALL %d CROSSED" % NV
else:
    TITLE = "IT BROKE AT #%d" % (max(vs.index(v) for v in vs if v["name"] in ONB) if len(ONB) > 1 else vs.index(breaker)) if False else "IT BROKE AT #%d" % (min(vs.index(v) for v in vs if v["name"] in ONB) + 1)
    LINE = (" + ".join(ONB) + " ON IT") if ONB else "EMPTY BRIDGE"
CARD = SIM + .1; END = CARD + 2.4
print("STORY:", TITLE, "|", LINE, "| crossed before break:", nB)

# ---------- sound ----------
syn = Synth(END + 1)
tt = np.arange(int(SIM * SR)) / SR
wind = np.random.default_rng(3).normal(0, 1, len(tt)); wind = np.convolve(wind, np.ones(400) / 400, "same") * .6
syn._add(0, wind, 0)
syn._add(0, .1 * np.sin(2 * math.pi * 50 * tt + 2.5 * np.sin(2 * math.pi * 9 * tt)), 0)
lastlvl = [0] * len(joints)
for (t, _, _, dm, _) in FR:
    for i, (d, b, _f) in enumerate(dm):
        lv = int(d // 25)
        if lv > lastlvl[i] and lv < 4: syn.pluck(t, 38 + 3 * lv, .35, (joints[i]["x"] - 540) / 600); lastlvl[i] = lv
for (kind, t, i) in EV:
    if kind == "break": syn.kick(t, .8); syn.mallet(t + .01, 52, .5); syn.pluck(t + .03, 64, .4)
    elif kind == "deck": syn.kick(t, .35)
    elif kind == "cross": syn.bell(t, 79, .3); syn.bell(t + .1, 84, .25)
    elif kind == "fell": syn.mallet(t, 36, .6); syn.kick(t + .05, .7)
if TB is not None:
    n = int(1.6 * SR); r = np.random.default_rng(5).normal(0, 1, n); r = np.convolve(r, np.ones(60) / 60, "same") * np.exp(-np.arange(n) / SR * 2) * 3
    syn._add(TB + .2, r, 0)
syn.bell(CARD + .2, 69, .5); syn.bell(CARD + .5, 76, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)

# ---------- picture ----------
S = 1.22; X0 = XL - 52; YS = 1180            # screen = S*(x-X0), YS - S*(y-YD)
def scr(x, y): return (S * (x - X0), YS - S * (y - YD))
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
CH = [(.2 + .1 * i, ) for i in range(1)]


def dmgcol(d, a=1.0):
    d = min(1, d / 100)
    return (1, 1 - .25 * d if d < .5 else .75 - 1.3 * (d - .5), 1 - 1.6 * min(d, .6), a) if d > 0 else (.92, .92, .95, a)


def bg(ctx):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .13, .17, .3); g.add_color_stop_rgb(.55, .45, .52, .66); g.add_color_stop_rgb(1, .3, .25, .22)
    ctx.set_source(g); ctx.paint()
    # cliffs
    ctx.set_source_rgb(.36, .28, .2)
    xl, y = scr(XL, YD - 9); xr, _ = scr(XR, YD - 9)
    ctx.move_to(-10, y); ctx.line_to(xl, y); ctx.line_to(xl - 20, y + 200); ctx.line_to(xl + 30, H); ctx.line_to(-10, H); ctx.fill()
    ctx.move_to(1090, y); ctx.line_to(xr, y); ctx.line_to(xr + 25, y + 220); ctx.line_to(xr - 30, H); ctx.line_to(1090, H); ctx.fill()
    ctx.set_source_rgb(.5, .5, .52); ctx.rectangle(-10, y - 6, xl + 10, 14); ctx.fill(); ctx.rectangle(xr, y - 6, 1100 - xr, 14); ctx.fill()
    # river far below
    ctx.set_source_rgb(.12, .35, .55); ctx.rectangle(xl - 40, 1840, xr - xl + 80, 100); ctx.fill()
    # towers + main cable
    for xt in (XL, XR):
        a = scr(xt, YD); b = scr(xt, YD + cable_y(xt) + 40)
        ctx.set_source_rgb(.25, .27, .3); ctx.rectangle(a[0] - 14, b[1], 28, a[1] - b[1] + 40); ctx.fill()
    ctx.set_source_rgb(.85, .86, .9); ctx.set_line_width(6)
    for k in range(61):
        x = XL + (XR - XL) * k / 60; p = scr(x, YD + cable_y(x))
        ctx.line_to(*p) if k else ctx.move_to(*p)
    ctx.stroke()


def draw_veh(ctx, v, pos, ang, whs, alpha=1.0):
    l, h, r = v["l"], v["h"], v["r"]
    for (wp, wa) in whs:
        x, y = scr(*wp)
        ctx.set_source_rgba(.07, .07, .08, alpha); ctx.arc(x, y, S * r, 0, 6.3); ctx.fill()
        ctx.set_source_rgba(.6, .6, .65, alpha); ctx.set_line_width(3)
        for k in range(3):
            a = -wa + k * 2.09; ctx.move_to(x, y); ctx.line_to(x + S * r * .7 * math.cos(a), y + S * r * .7 * math.sin(a))
        ctx.stroke()
    x, y = scr(*pos)
    ctx.save(); ctx.translate(x, y); ctx.rotate(-ang); ctx.scale(S, S)
    ctx.set_source_rgba(*v["col"], alpha); ctx.rectangle(-l / 2, -h / 2, l, h); ctx.fill()
    ctx.set_source_rgba(0, 0, 0, .9 * alpha); ctx.set_line_width(4); ctx.rectangle(-l / 2, -h / 2, l, h); ctx.stroke()
    ctx.set_source_rgba(.75, .9, 1, .9 * alpha); ctx.rectangle(l / 2 - 34, -h / 2 + 7, 24, h * .38); ctx.fill()
    if v["name"] == "CEMENT TRUCK":
        ctx.set_source_rgba(.8, .8, .82, alpha); ctx.save(); ctx.scale(1, .6); ctx.arc(-20, -h * .6 / .6 * .9, 52, 0, 6.3); ctx.fill(); ctx.restore()
    if v["name"] == "CRANE TRUCK":
        ctx.set_source_rgba(.95, .8, .2, alpha); ctx.set_line_width(12); ctx.move_to(-40, -h / 2); ctx.line_to(-l / 2 - 30, -h / 2 - 50); ctx.stroke()
    ctx.restore()
    text(ctx, "#%d" % (v["k"] + 1), x, y - S * (h / 2 + r) - 30, 46, (1, 1, 1, alpha), True, 1)


def chips(ctx, to):
    w = 196; x0 = 540 - w * NV / 2 - 4 * (NV - 1) / 2
    for k, v in enumerate(vs):
        x = x0 + k * (w + 4); st = v["state"] if (v["t"] is not None and to >= v["t"]) else ""
        on = False
        if k < len(FR[0][2]) or True:
            fi = min(len(FR) - 1, int(to * FPS))
            if k < len(FR[fi][2]): p = FR[fi][2][k][0]; on = XL - 60 < p[0] < XR + 60 and not st
        fill = (.18, .45, .25, .95) if st == "CROSSED" else (.6, .12, .12, .95) if st == "FELL" else ((.95, .75, .2, .95) if on else (.15, .16, .2, .9))
        ctx.set_source_rgba(*fill); ctx.rectangle(x, 450, w, 150); ctx.fill()
        ctx.set_source_rgba(*v["col"], 1); ctx.rectangle(x, 450, w, 12); ctx.fill()
        tc = (.08, .08, .1, 1) if on else (1, 1, 1, 1)
        text(ctx, "#%d" % (k + 1), x + w / 2, 515, 50, tc, True)
        nm = v["name"].split()[0]
        text(ctx, nm, x + w / 2, 555, 30, tc, True)
        text(ctx, "%g t" % v["m"] if not st else ("CROSSED" if st == "CROSSED" else "FELL"), x + w / 2, 588, 26, tc, True)


for f in range(int(END * FPS)):
    to = f / FPS; fi = min(len(FR) - 1, int(to * FPS)); t, pls, vst, dm, db = FR[fi]
    ctx = vid.ctx()
    shake = 0
    for (kind, te, _) in EV:
        if kind in ("break", "fell") and 0 <= to - te < .25: shake = max(shake, 14 * (1 - (to - te) / .25))
    ctx.save(); ctx.translate(shake * math.sin(to * 90), shake * math.cos(to * 70))
    bg(ctx)
    for i, jd in enumerate(joints):                         # hangers
        d, b, fj = dm[i]
        top = scr(jd["x"], jd["ya"])
        bi = jd["i"] - 1; (px, py), pa = pls[bi]
        ex = px + (L / 2) * math.cos(pa); ey = py + (L / 2) * math.sin(pa); bot = scr(ex, ey)
        if b is None:
            ctx.set_source_rgba(*dmgcol(max(d, min(70, 90 * fj / F0)))); ctx.set_line_width(6 + 8 * min(1, fj / F0)); ctx.move_to(*top); ctx.line_to(*bot); ctx.stroke()
        else:
            ctx.set_source_rgba(1, .3, .2, .9); ctx.set_line_width(5); ctx.move_to(*top); ctx.line_to(top[0], top[1] + 40); ctx.stroke()
            a = max(0, 1 - (to - b) / .5)
            if a > 0: ctx.set_source_rgba(1, .9, .4, a); ctx.arc(*top, 30 * (1 - a) + 10, 0, 6.3); ctx.fill()
    for (p, a) in pls:                                     # planks
        x, y = scr(*p)
        ctx.save(); ctx.translate(x, y); ctx.rotate(-a)
        ctx.set_source_rgb(.55, .38, .22); ctx.rectangle(-S * L / 2, -S * 9, S * L - 2, S * 18); ctx.fill()
        ctx.set_source_rgb(.3, .2, .12); ctx.set_line_width(2); ctx.rectangle(-S * L / 2, -S * 9, S * L - 2, S * 18); ctx.stroke()
        ctx.restore()
    for k, (pos, ang, whs, state) in enumerate(vst):
        if pos[0] < X0 - 300 or pos[0] > 1300 or pos[1] < YD - 900: continue
        draw_veh(ctx, vs[k], pos, ang, whs)
    ctx.restore()
    # HUD
    text(ctx, HEAD, 540, 300, 64, (1, 1, 1, 1), True, 1)
    text(ctx, "PICK A NUMBER", 540, 380, 44, (1, .76, .2, 1), True, 4)
    chips(ctx, to)
    mx = 100 if any(b is not None for (_, b, _f) in dm) else max([d for (d, b, _f) in dm] + [0])
    ctx.set_source_rgba(.88, .88, .9, .95); ctx.rectangle(140, 640, 800, 56); ctx.fill()
    ctx.set_source_rgba(*dmgcol(mx)); ctx.rectangle(146, 646, 788 * mx / 100, 44); ctx.fill()
    text(ctx, "WORST CABLE DAMAGE %d%%" % mx if mx < 100 else "CABLE SNAPPED!", 540, 681, 34, (.08, .08, .1, 1), True, 2)
    if TB is not None and to >= TB:
        a = min(1, (to - TB) / .15)
        ctx.set_source_rgba(.6, .1, .1, .9 * a); ctx.rectangle(40, 1640, 1000, 110); ctx.fill()
        text(ctx, "BROKE WITH #%s ON IT" % " + #".join(str(vs.index(v) + 1) for v in vs if v["name"] in ONB), 540, 1712, 52, (1, 1, 1, a), True, 2)
    if SIM - 2.0 <= to < CARD:
        a = min(1, (to - SIM + 2.0) / .2)
        ctx.set_source_rgba(.93, .68, .2, .95 * a); ctx.rectangle(90, 1790, 900, 90); ctx.fill()
        text(ctx, NEXT + " · FOLLOW", 540, 1848, 38, (.08, .08, .1, a), True, 1)
    if to >= CARD:
        a = min(1, (to - CARD) / .25)
        end_card(ctx, a, EP, TITLE, LINE)
        text(ctx, NEXT, 540, 1040, 40, (1, 1, 1, .85 * a), True, 2)
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("wrote", OUT, "%.1f s" % END)
