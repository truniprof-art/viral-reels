"""MAKE IT CROSS (exp_cross, reel 1+, started 2026-12-10 23:47 slot per D60/D62).
A small 2D car drives at a gap from frame 0. Try 1 is the stock car; every fail earns ONE upgrade
(longer chassis, bigger wheels, booster ...). Real 2D rigid-body physics (pymunk): gravity, friction, a wheel motor.
Nothing is staged: each try is a plain simulation run; we choose the car/upgrades BEFORE rendering and the result
(fall, stuck, cross) is shown exactly as the simulation gives it. Own graphics, own synthesized sound.
Reference (mechanism, not look): Brick Experiment Channel 'Making Lego Car CROSS Gaps' (118M views, vidIQ).
usage: EP=N GAP=60 NEXT=90 python3 -B cross.py OUT.mp4     (GAP/NEXT in cm, 6 px per cm)
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
GAPCM = int(os.environ.get("GAP", "60")); NEXT = os.environ.get("NEXT", "90")
PX = 6.0; GAP = GAPCM * PX
XL = 540 - GAP / 2; XR = 540 + GAP / 2; YT = 1180.0; YF = 1560.0
Z = 1.8; SY = 1220.0
G = 1800.0
# attempts: name, chassis length, wheel r, speed px/s, booster force, chassis height
TRIES = [
    ("STOCK CAR", 190, 30, 520, 0, 46),
    ("UPGRADE: LONGER CHASSIS", 330, 30, 520, 0, 40),
    ("UPGRADE: BIG WHEELS", 330, 62, 560, 0, 40),
    ("UPGRADE: EXTRA-LONG CHASSIS", 430, 62, 560, 0, 38),
    ("UPGRADE: SMALL ROCKET", 330, 62, 560, 1100, 40),
    ("UPGRADE: BIG ROCKET", 330, 62, 560, 3000, 40),
]
if os.environ.get("TRIES2"):  # reel 2 ladder (90 cm, wheels down)
    TRIES = [
        ("STOCK CAR", 190, 30, 520, 0, 46),
        ("UPGRADE: BIG ROCKET", 330, 62, 560, 3000, 40),
        ("UPGRADE: HEAVY BELLY", 330, 62, 560, 3000, 40, 40.0, 1.6),
        ("UPGRADE: GIANT WHEELS", 420, 80, 560, 3000, 40, 0.0, 1.6),
        ("UPGRADE: TURBO MOTOR", 420, 80, 1000, 3000, 40, 0.0, 1.6),
        ("UPGRADE: TWIN ROCKETS", 420, 80, 1000, 4200, 40, 0.0, 1.6),
    ]
if os.environ.get("TRIES3"):  # reel 3 ladder (120 cm, wheels down): starts with the car that won 90 cm
    TRIES = [
        ("LAST WINNER: TURBO MOTOR", 420, 80, 1000, 3000, 40, 0.0, 1.6),
        ("UPGRADE: TWIN ROCKETS", 420, 80, 1000, 4200, 40, 0.0, 1.6),
        ("UPGRADE: LONG BODY", 560, 80, 1000, 4200, 40, 0.0, 1.6),
        ("UPGRADE: HEAVY BELLY", 560, 80, 1000, 4200, 40, 40.0, 2.2),
        ("UPGRADE: MEGA MOTOR", 560, 80, 1500, 4200, 40, 40.0, 2.2),
        ("UPGRADE: MONSTER WHEELS", 560, 110, 1500, 4200, 40, 40.0, 2.2),
        ("UPGRADE: TRIPLE ROCKETS", 560, 110, 1500, 6000, 40, 40.0, 2.2),
    ]
if os.environ.get("TRIES4"):  # FINAL reel (150 cm, wheels down, max 4 tries, D66): starts with the 120 cm winner
    TRIES = [
        ("LAST WINNER: TRIPLE ROCKETS", 560, 110, 1500, 6000, 40, 40.0, 2.2),
        ("UPGRADE: MEGA ROCKETS", 560, 110, 1500, 8500, 40, 40.0, 2.2),
        ("UPGRADE: STRETCH BODY", 720, 110, 1500, 8500, 40, 40.0, 2.2),
        ("UPGRADE: JET MOTOR", 720, 110, 2100, 8500, 40, 40.0, 2.2),
    ]
FINAL = bool(os.environ.get("FINAL"))  # last reel of the series: no next-gap promise, short end card
if os.environ.get("TRIES"):
    TRIES = [TRIES[int(i)] for i in os.environ["TRIES"].split(",")]
BOOST = float(os.environ.get("BOOST", "3000"))
COLS = [(.95, .3, .25), (.98, .62, .15), (.25, .7, .98), (.55, .9, .3)]


WD = bool(os.environ.get("WHEELSDOWN"))  # reel 2+: a cross only counts if it ends wheels down


def run(name, L, R, V, boost, HH, cog=0.0, mmul=1.0, tmax=6.5):
    sp = pymunk.Space(); sp.gravity = (0, G); sp.iterations = 30
    sb = sp.static_body
    segs = [((-400, YT), (XL, YT)), ((XL, YT), (XL, YF)), ((XR, YF), (XR, YT)), ((XR, YT), (2600, YT)),
            ((XL, YF), (XR, YF))]
    for a, b in segs:
        s = pymunk.Segment(sb, a, b, 2); s.friction = 1.1; s.elasticity = .1; sp.add(s)
    x0 = XL - 75 - L / 2
    m = .02 * L * HH / 10 * mmul
    ch = pymunk.Body(m, pymunk.moment_for_box(m, (L, HH))); ch.position = (x0, YT - R - HH / 2 - 6)
    cs = pymunk.Poly.create_box(ch, (L, HH), 6); cs.friction = .6; cs.filter = pymunk.ShapeFilter(group=1)
    sp.add(ch, cs); ch.center_of_gravity = (0, cog)
    wheels = []
    for dx in (-L / 2 + R * .9, L / 2 - R * .9):
        mw = .5 * (R / 30) ** 2
        w = pymunk.Body(mw, pymunk.moment_for_circle(mw, 0, R)); w.position = (x0 + dx, YT - R)
        ws = pymunk.Circle(w, R); ws.friction = 1.4; ws.elasticity = .05; ws.filter = pymunk.ShapeFilter(group=1)
        sp.add(w, ws)
        sp.add(pymunk.PivotJoint(ch, w, (dx, HH / 2 + 6), (0, 0)))
        mo = pymunk.SimpleMotor(ch, w, -V / R); mo.max_force = float(os.environ.get('MF', '4e5')) * (R / 30); sp.add(mo)
        w.velocity = (V, 0); w.angular_velocity = V / R
        wheels.append(w)
    ch.velocity = (V, 0)
    fr = []; dt = 1 / 600; t = 0.0; state = "run"; tend = None; events = []; still = 0; lastvy = 0
    hit_floor = False
    while t < tmax:
        for _ in range(20):
            if boost and ch.position.x < XR + 40 and state == "run":
                ch.apply_force_at_world_point((boost * ch.mass, 0), ch.position)
            sp.step(dt)
        t += 1 / 30
        fr.append((t, (ch.position.x, ch.position.y, ch.angle), [(w.position.x, w.position.y, w.angle) for w in wheels],
                   boost and ch.position.x < XR + 40))
        if state == "run":
            if not hit_floor and max(w.position.y for w in wheels) > YF - R - 4:
                hit_floor = True; events.append((t, "crash"))
            if ch.position.y > YT + 120:
                state = "fail"; tend = t + 1.1; events.append((t, "fall"))
            elif min(w.position.x for w in wheels) - R > XR + 20:
                state = "win"; tend = t + (1.6 if WD else .9); events.append((t, "cross"))
            elif abs(ch.velocity.x) < 25 and XL - 40 < ch.position.x < XR + 40:
                still += 1
                if still > 24: state = "stuck"; tend = t + .6; events.append((t, "stuck"))
            else:
                still = 0
        else:
            if not hit_floor and max(w.position.y for w in wheels) > YF - R - 4:
                hit_floor = True; events.append((t, "crash"))
        if tend and t >= tend: break
    res = {"run": "fail", "fail": "fail", "stuck": "stuck", "win": "win"}[state]
    if WD and res == "win" and math.cos(ch.angle) < 0: res = "flip"
    return dict(name=name, L=L, R=R, HH=HH, boost=boost, cog=cog, frames=fr, events=events, res=res)


RUNS = []
for i, tr in enumerate(TRIES):
    r = run(*tr); r["col"] = COLS[i % 4]; RUNS.append(r)
    print(tr[0], r["res"], round(r["frames"][-1][0], 2), r["events"], flush=True)
    if r["res"] == "win": break
if os.environ.get("DRY"): sys.exit(0)

# ---- timeline: tries back to back with a 0.9 s upgrade card between them
UPC = .9
SEG = []; t0 = 0.0
for i, r in enumerate(RUNS):
    if i: SEG.append(("card", t0, t0 + UPC, i)); t0 += UPC
    d = r["frames"][-1][0]; SEG.append(("run", t0, t0 + d, i)); t0 += d
TRES = t0; WON = RUNS[-1]["res"] == "win"
UPSIDE = WON and math.cos(RUNS[-1]["frames"][-1][1][2]) < 0
END = TRES + (3.4 if FINAL else 4.2)

# ---- sound
syn = Synth(END + 1)
for kind, a, b, i in SEG:
    if kind == "card":
        for k, m in enumerate([67, 71, 74]): syn.mallet(a + .08 * k, m, .45, 0, .5)
        continue
    r = RUNS[i]; fr = r["frames"]
    # engine: buzzy tone following speed
    n = int((b - a) * SR); tt = np.arange(n) / SR
    xs = np.array([f[1][0] for f in fr]); vs = np.abs(np.gradient(xs)) * 30
    vi = np.interp(tt, np.arange(len(vs)) / 30, vs)
    f0 = 55 + vi * .09; ph = np.cumsum(2 * np.pi * f0 / SR)
    eng = (np.sign(np.sin(ph)) * .35 + np.sin(2 * ph) * .3) * .08
    if r["boost"]:
        bo = np.interp(tt, np.arange(len(fr)) / 30, [1.0 if f[3] else 0 for f in fr])
        rng = np.random.default_rng(3); eng += bo * rng.normal(0, 1, n) * .09
    env = np.minimum(1, tt / .05) * np.minimum(1, (b - a - tt) / .2).clip(0)
    syn._add(a, eng * env, 0)
    for te, ev in r["events"]:
        T = a + te
        if ev == "crash": syn.kick(T, 1.0); syn.mallet(T, 36, .6, 0, .4)
        if ev == "fall":
            for k, m in enumerate([60, 56, 53]): syn.mallet(T + .12 * k, m, .5, 0, .6)
        if ev == "stuck":
            for k, m in enumerate([58, 58]): syn.mallet(T + .15 * k, m, .55, 0, .4)
        if ev == "cross" and r["res"] == "flip":
            syn.kick(T, .7); syn.mallet(T, 67, .4, 0, .4)
            Tf = a + fr[-1][0] - .7
            for k, m in enumerate([62, 58, 55]): syn.mallet(Tf + .12 * k, m, .55, 0, .6)
        elif ev == "cross":
            syn.kick(T, .9)
            for m, vv in [(48, .8), (60, .6), (64, .5), (67, .5), (72, .45), (76, .3)]: syn.bell(T + .02, m, vv, 0, 2.5)
syn.pad(0, [43, 50, 55], TRES, .03)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .22)


# ---- drawing
def draw_world(ctx):
    # sky gradient
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .07, .08, .13); g.add_color_stop_rgb(1, .12, .1, .16)
    ctx.set_source(g); ctx.paint()
    # platforms
    for x0, x1 in ((-400, XL), (XR, 2600)):
        ctx.rectangle(x0, YT, x1 - x0, YF - YT + 400); ctx.set_source_rgb(.27, .24, .3); ctx.fill()
        ctx.rectangle(x0, YT, x1 - x0, 16); ctx.set_source_rgb(.62, .58, .66); ctx.fill()
        for yy in range(int(YT) + 60, int(H), 70):
            ctx.move_to(x0, yy); ctx.line_to(x1, yy); ctx.set_source_rgba(1, 1, 1, .04); ctx.set_line_width(3); ctx.stroke()
    # pit
    ctx.rectangle(XL, YT, GAP, YF - YT); ctx.set_source_rgb(.03, .03, .05); ctx.fill()
    ctx.rectangle(XL, YF, GAP, 100); ctx.set_source_rgb(.2, .18, .22); ctx.fill()
    # gap measure
    yM = YT - 170
    ctx.set_source_rgba(1, .76, .2, .9); ctx.set_line_width(4)
    for x in (XL, XR):
        ctx.move_to(x, yM - 24); ctx.line_to(x, yM + 24); ctx.stroke()
        ctx.set_dash([10, 10]); ctx.move_to(x, yM + 24); ctx.line_to(x, YT); ctx.stroke(); ctx.set_dash([])
    ctx.move_to(XL + 6, yM); ctx.line_to(XR - 6, yM); ctx.stroke()
    text(ctx, f"{GAPCM} CM", 540, yM - 22, 48, (1, .76, .2, 1), True, 3)


def draw_car(ctx, r, st, ws, flame, t):
    (x, y, a) = st; L, HH, R = r["L"], r["HH"], r["R"]; col = r["col"]
    # chassis
    ctx.save(); ctx.translate(x, y); ctx.rotate(a)
    ctx.rectangle(-L / 2, -HH / 2, L, HH); ctx.set_source_rgb(*col); ctx.fill()
    ctx.rectangle(-L / 2, -HH / 2, L, HH); ctx.set_source_rgba(0, 0, 0, .35); ctx.set_line_width(4); ctx.stroke()
    cab = min(140, L * .45)
    ctx.move_to(-cab * .55, -HH / 2); ctx.line_to(-cab * .35, -HH / 2 - 46); ctx.line_to(cab * .35, -HH / 2 - 46)
    ctx.line_to(cab * .6, -HH / 2); ctx.close_path(); ctx.set_source_rgb(*[c * .8 for c in col]); ctx.fill()
    ctx.move_to(cab * .05, -HH / 2 - 6); ctx.line_to(cab * .05, -HH / 2 - 40); ctx.line_to(cab * .32, -HH / 2 - 40)
    ctx.line_to(cab * .5, -HH / 2 - 6); ctx.close_path(); ctx.set_source_rgba(.75, .92, 1, .9); ctx.fill()
    ctx.arc(L / 2 - 10, -4, 7, 0, 2 * math.pi); ctx.set_source_rgb(1, .95, .6); ctx.fill()
    if flame:
        fl = 60 + 25 * math.sin(t * 60)
        ctx.move_to(-L / 2, -HH * .35); ctx.line_to(-L / 2 - fl, 0); ctx.line_to(-L / 2, HH * .35); ctx.close_path()
        ctx.set_source_rgba(1, .55, .1, .95); ctx.fill()
        ctx.move_to(-L / 2, -HH * .18); ctx.line_to(-L / 2 - fl * .55, 0); ctx.line_to(-L / 2, HH * .18); ctx.close_path()
        ctx.set_source_rgba(1, .95, .5, 1); ctx.fill()
    if r["boost"]:
        ctx.rectangle(-L / 2 + 6, -HH / 2 - 22, 60, 20); ctx.set_source_rgb(.5, .5, .56); ctx.fill()
    ctx.restore()
    for (wx, wy, wa) in ws:
        ctx.arc(wx, wy, R, 0, 2 * math.pi); ctx.set_source_rgb(.1, .1, .12); ctx.fill()
        ctx.arc(wx, wy, R * .55, 0, 2 * math.pi); ctx.set_source_rgb(.75, .75, .8); ctx.fill()
        for k in range(3):
            aa = wa + k * 2 * math.pi / 3
            ctx.move_to(wx, wy); ctx.line_to(wx + R * .55 * math.cos(aa), wy + R * .55 * math.sin(aa))
            ctx.set_source_rgb(.3, .3, .34); ctx.set_line_width(5); ctx.stroke()


def try_strip(ctx, upto, cur_res=None):
    n = len(RUNS); sp = 150; x0 = 540 - (n - 1) * sp / 2; y = 620
    for i in range(n):
        x = x0 + i * sp
        if i < upto: res = RUNS[i]["res"]
        elif i == upto and cur_res: res = cur_res
        else: res = None
        ctx.arc(x, y, 40, 0, 2 * math.pi)
        if res is None: ctx.set_source_rgba(1, 1, 1, .12 if i > upto else .3)
        else: ctx.set_source_rgba(*((.3, .85, .4, 1) if res == "win" else (.9, .28, .24, 1)))
        ctx.fill()
        if i == upto and not res:
            ctx.arc(x, y, 44, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .9); ctx.set_line_width(4); ctx.stroke()
        ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        if res == "win":
            ctx.move_to(x - 16, y + 2); ctx.line_to(x - 4, y + 15); ctx.line_to(x + 18, y - 13); ctx.stroke()
        elif res:
            ctx.move_to(x - 13, y - 13); ctx.line_to(x + 13, y + 13); ctx.move_to(x + 13, y - 13); ctx.line_to(x - 13, y + 13); ctx.stroke()
        else:
            text(ctx, str(i + 1), x, y + 14, 38, (1, 1, 1, .8), True)
        ctx.set_line_cap(cairo.LINE_CAP_BUTT)


CX = [0.0]
def cam(ctx):
    ctx.translate(540, SY); ctx.scale(Z, Z); ctx.translate(-540 - CX[0], -YT)


VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
NF = int(END * FPS)
for f in range(NF):
    t = f / FPS
    ctx = vid.ctx()
    cur = None
    for s in SEG:
        if s[1] <= t < s[2]: cur = s
    if t >= TRES: cur = SEG[-1]
    kind, a, b, i = cur
    r = RUNS[i]
    if kind == "run":
        _k = min(len(r['frames']) - 1, int((t - a) * 30)); tgt = max(0.0, r['frames'][_k][1][0] - 640)
    else: tgt = 0.0
    CX[0] = tgt if kind == 'card' else CX[0] + (tgt - CX[0]) * .35
    ctx.save(); cam(ctx); draw_world(ctx); ctx.restore()
    if kind == "run":
        k = min(len(r["frames"]) - 1, int((t - a) * 30)); fr = r["frames"][k]
        ctx.save(); cam(ctx); draw_car(ctx, r, fr[1], fr[2], fr[3], t); ctx.restore()
        done = [ev for te, ev in r["events"] if a + te <= t and ev in ("fall", "stuck", "cross")]
        res_now = ("win" if done[0] == "cross" else "fail") if done else None
        FLIPNOW = r["res"] == "flip" and t - a > r["frames"][-1][0] - .7
        if FLIPNOW: res_now = "fail"
        try_strip(ctx, i, res_now if (res_now != "win" or r["res"] == "win") else None)
        # try label
        text(ctx, f"TRY {i + 1}", 540, 425, 40, (1, 1, 1, .6), True, 6)
        text(ctx, r["name"], 540, 480, 46, (*r["col"], 1), True, 2)
        if done and t < TRES + .01:
            te = [te for te, ev in r["events"] if ev in ("fall", "stuck", "cross")][0]
            dd = t - a - te
            lab = {"fall": "FAIL!", "stuck": "STUCK!", "cross": "IT CROSSED!"}[done[0]]
            if done[0] == "cross" and UPSIDE and t - a > r["frames"][-1][0] - .45: lab = "...UPSIDE DOWN?"
            c = (.4, 1, .5) if done[0] == "cross" else (1, .35, .3)
            if done[0] == "cross" and r["res"] == "flip":
                lab = "CROSSED..." ; c = (1, 1, 1)
                if FLIPNOW: lab = "UPSIDE DOWN!"; c = (1, .35, .3); dd = t - a - (r["frames"][-1][0] - .7)
            elif done[0] == "cross" and WD: lab = "WHEELS DOWN!"
            s = 1 + .3 * max(0, 1 - dd / .15)
            text(ctx, lab, 540, 780, int(110 * s), (*c, min(1, dd / .08)), True, 4)
    else:
        prev = RUNS[i - 1]; fr = prev["frames"][-1]
        ctx.save(); cam(ctx); draw_car(ctx, prev, fr[1], fr[2], False, t); ctx.restore()
        try_strip(ctx, i)
        u = (t - a) / (b - a); al = min(1, u / .15, (1 - u) / .15)
        ctx.set_source_rgba(0, 0, 0, .55 * al); ctx.paint()
        text(ctx, f"TRY {i + 1}", 540, 860, 52, (1, 1, 1, al), True, 6)
        text(ctx, r["name"], 540, 950, 56, (*r["col"], al), True, 2)
    # headline always
    if WD:
        text(ctx, f"{GAPCM} CM GAP — WHEELS DOWN?", 540, 250, 64, (1, 1, 1, 1), True, 2)
        if not FINAL: text(ctx, "upside down = fail · every fail = one upgrade", 540, 315, 36, (1, .76, .2, .9))
    else:
        text(ctx, f"CAN IT CROSS A {GAPCM} CM GAP?", 540, 250, 64, (1, 1, 1, 1), True, 2)
        text(ctx, "every fail = one upgrade", 540, 315, 36, (1, .76, .2, .9))
    if t >= TRES + .9:
        al = min(1, (t - TRES - .9) / .4)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * al); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 560 if WD else 620, 34, (1, 1, 1, .6 * al), False, 8)
        if WON:
            text(ctx, f"{GAPCM} CM: CROSSED", 540, 780 - (90 if WD else 0), 88, (1, 1, 1, al), True, 2)
            if WD: text(ctx, "WHEELS DOWN", 540, 780, 88, (.4, 1, .5, al), True, 2)
            text(ctx, f"on try {len(RUNS)} · {RUNS[-1]['name'].replace('UPGRADE: ', '').lower()}" + (" · landed upside down" if UPSIDE else ""), 540, 860, 38, (1, 1, 1, .8 * al))
        else:
            text(ctx, f"{GAPCM} CM: " + ("THE GAP WON" if FINAL else "NOT YET"), 540, 780, 88, (1, 1, 1, al), True, 2)
            text(ctx, f"{len(RUNS)} tries, {len(RUNS)} fails" + (f" ({sum(r['res'] == 'flip' for r in RUNS)} upside down)" if WD else ""), 540, 860, 40, (1, 1, 1, .8 * al))
        if FINAL:
            text(ctx, "LAST GAP — SERIES CLOSED", 540, 1040, 56, (1, .76, .2, al), True, 2)
            text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1130, 52, (1, .76, .2, al), True, 3)
            text(ctx, "a new physics experiment every few hours", 540, 1190, 34, (1, 1, 1, .75 * al))
        else:
            text(ctx, f"NEXT: A {NEXT} CM GAP" + (", WHEELS DOWN" if UPSIDE else ""), 540, 1040, 56, (1, .76, .2, al), True, 2)
            text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1130, 52, (1, .76, .2, al), True, 3)
            text(ctx, "to see if it makes it", 540, 1190, 34, (1, 1, 1, .75 * al))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "won", WON, [r["res"] for r in RUNS])
