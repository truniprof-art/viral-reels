"""THREE SURPRISE ROOMS (exp_rooms, reel 1+, started 2026-12-11 21:47 slot; D64 pitch in the 12-11 09:47 push, silence = yes).
A ball is already falling through room 1 at frame 0. The rooms below are hidden behind '?' curtains; each one opens only when
the ball breaks through the trapdoor above it, and has its own physics rule (bumpers / slow-mo gravity / magnet ...).
Question from frame 0: can the ball reach the EXIT? Plain sim: rules, seed and strengths fixed before the render; if it gets
stuck, the video says so.
Reference (genre, not look): Ocean Drift 'Roller Coaster Through 3 Surprise Rooms' youtube.com/shorts/j9lW63fvkeM 12.4M (Playboard 12-07).
usage: EP=N SEED=1 ROOMS=bumpers,slowmo,magnet NEXT="3 NEW ROOMS" python3 -B rooms.py OUT.mp4
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
SEED = int(os.environ.get("SEED", "1")); rng = np.random.default_rng(SEED)
ROOMS = os.environ.get("ROOMS", "bumpers,spinner,magnet").split(",")
NEXT = os.environ.get("NEXT", "3 NEW SURPRISE ROOMS")
MAGK = float(os.environ.get("MAGK", "5.0e7"))
NAMES = {"bumpers": "BUMPERS", "slowmo": "SLOW-MO GRAVITY", "magnet": "GIANT MAGNET", "spinner": "SPINNING BLADE"}
COLS = {"bumpers": (.95, .35, .55), "slowmo": (.35, .7, 1), "magnet": (1, .3, .25), "spinner": (.5, 1, .55)}
RH = [950, 1050, 1300]; TOPS = [0, RH[0], RH[0] + RH[1]]; BOT = TOPS[-1] + RH[-1]
L, R, BR = 60, 1020, 66

sp = pymunk.Space(); sp.gravity = (0, 0); sp.iterations = 30
sb = sp.static_body; SEGS = []
def seg(a, b, el=.6, ct=2, r=8):
    s = pymunk.Segment(sb, a, b, r); s.elasticity = el; s.friction = .4; s.collision_type = ct; sp.add(s); SEGS.append((a, b, r)); return s
seg((L, -600), (L, BOT + 200)); seg((R, -600), (R, BOT + 200))
DOORS = []; HOLES = []
for i in range(3):
    y1 = TOPS[i] + RH[i]; hx = 540 if i < 2 else 860   # last room: exit on the right
    if i < 2:
        seg((L, y1 - 300), (hx - 80, y1 - 40), .15); seg((R, y1 - 300), (hx + 80, y1 - 40), .15)
    else:
        seg((L, y1 - 380), (hx - 80, y1 - 40), .15); seg((R, y1 - 120), (hx + 80, y1 - 40), .15)
    d = pymunk.Segment(sb, (hx - 80, y1 - 40), (hx + 80, y1 - 40), 10); d.elasticity = .3; d.friction = .5; d.collision_type = 3; d.room = i
    sp.add(d); DOORS.append(d); HOLES.append((hx, y1 - 40))
BUMP = []; SPIN = None
def room_items(i, kind):
    y0, h = TOPS[i], RH[i]
    if kind == "bumpers":
        for (fx, fy) in [(.7, .3), (.3, .5)]:
            c = pymunk.Circle(sb, 78, (L + fx * (R - L), y0 + fy * h)); c.elasticity = 1.0; c.collision_type = 4; sp.add(c)
            BUMP.append([c.offset[0], c.offset[1], 78, -9.0])
    if kind == "spinner":
        global SPIN
        kb = pymunk.Body(body_type=pymunk.Body.KINEMATIC); kb.position = (540, y0 + .48 * h); kb.angular_velocity = 2.6
        sg = pymunk.Segment(kb, (-300, 0), (300, 0), 16); sg.elasticity = .8; sg.friction = .6; sg.collision_type = 5; sp.add(kb, sg); SPIN = kb
    if kind == "slowmo":
        seg((L, y0 + .35 * h), (L + 430, y0 + .5 * h), .3); seg((R, y0 + .58 * h), (R - 430, y0 + .7 * h), .3)
MAG = None
for i, k in enumerate(ROOMS):
    room_items(i, k)
    if k == "magnet": MAG = (L + 40, TOPS[i] + .52 * RH[i])

ball = pymunk.Body(5, pymunk.moment_for_circle(5, 0, BR)); ball.position = (300, 60)
bs = pymunk.Circle(ball, BR); bs.elasticity = .75; bs.friction = .5; bs.collision_type = 1; sp.add(ball, bs)
ball.velocity = (float(rng.uniform(380, 520)), 900.0); ball.angular_velocity = 3

def room_of(y):
    for i in range(3):
        if y < TOPS[i] + RH[i]: return i
    return 3
ENTERED = {0: 0.0}; DAMPED = set()
def vfunc(body, g, damp, dt):
    i = room_of(body.position.y); k = ROOMS[i] if i < 3 else ""
    gy = 1500
    if k == "slowmo": gy = 400
    fx = fy = 0.0
    if k == "magnet":
        dx, dy = MAG[0] - body.position.x, MAG[1] - body.position.y; d = max(70, math.hypot(dx, dy))
        a = MAGK / d ** 2; fx, fy = a * dx / d, a * dy / d
    d_ = .998 if k == "slowmo" else 1.0
    pymunk.Body.update_velocity(body, (fx, gy + fy), d_, dt)
ball.velocity_func = vfunc

EV = []; T = [0.0]; OPEN = []
def hit(arb, space, data):
    imp = arb.total_impulse.length
    if imp > 900: EV.append((T[0], "wall", imp))
def bump(arb, space, data):
    EV.append((T[0], "bump", arb.total_impulse.length))
    p = arb.contact_point_set.points[0].point_a if arb.contact_point_set.points else ball.position
    for b in BUMP:
        if math.hypot(b[0] - ball.position.x, b[1] - ball.position.y) < 78 + BR + 15: b[3] = T[0]
def door(arb, space, data):
    s = arb.shapes[1] if arb.shapes[0] is bs else arb.shapes[0]
    if s not in OPEN: OPEN.append(s)
sp.on_collision(1, 2, post_solve=hit); sp.on_collision(1, 4, post_solve=bump); sp.on_collision(1, 3, begin=door)
def whack(arb, space, data):
    EV.append((T[0], "whack", arb.total_impulse.length))
sp.on_collision(1, 5, post_solve=whack)

FR = []; DT = 1 / 240; t = 0.0; slow = 0.0; RESULT = "TIMEOUT"; DOOR_T = {}; STUCK_ROOM = None
while t < 26:
    for _ in range(8):
        sp.step(DT); t += DT; T[0] = t
        for s in list(OPEN):
            if s in sp.shapes: sp.remove(s); DOOR_T[s.room] = t; EV.append((t, "door", s.room))
        OPEN.clear()
        i = room_of(ball.position.y)
        if i not in ENTERED: ENTERED[i] = t
        if ROOMS[min(i, 2)] == "slowmo" and i < 3 and i not in DAMPED:
            DAMPED.add(i); ball.velocity = ball.velocity * .35
    FR.append((t, tuple(ball.position), ball.angle, SPIN.angle if SPIN else 0))
    if ball.position.y > BOT + 80: RESULT = "EXIT"; break
    slow = slow + 1 / 30 if ball.velocity.length < 40 else 0
    if slow > 2.0: RESULT = "STUCK"; STUCK_ROOM = room_of(ball.position.y); break
TEND = FR[-1][0]
print("result", RESULT, "t", round(TEND, 2), "entered", {k: round(v, 2) for k, v in ENTERED.items()}, "stuck", STUCK_ROOM, flush=True)
if os.environ.get("DRY"):
    [print(round(f[0],1), [int(v) for v in f[1]]) for f in FR[::15]]; sys.exit()

END = TEND + 3.6
syn = Synth(END + 1); syn.pad(0, [45, 52, 57, 64], END, .06)
last_wall = -1
for (te, kind, v) in EV:
    if kind == "bump": syn.bell(te, 76 + int(rng.integers(0, 3)) * 2, .5); syn.kick(te, .35)
    elif kind == "whack" and v > 600 and te - last_wall > .15: syn.kick(te, .8); syn.pluck(te, 45, .6); last_wall = te
    elif kind == "door": syn.kick(te, 1.0); syn.bell(te + .03, 64, .5, dec=2); syn.mallet(te + .15, 71, .4); syn.mallet(te + .27, 76, .4)
    elif kind == "wall" and te - last_wall > .08: syn.kick(te, min(.7, .25 + v / 6000)); syn.mallet(te, 57, .15); last_wall = te
if RESULT == "EXIT":
    for j, m in enumerate([72, 76, 79, 84]): syn.bell(TEND + .1 + j * .12, m, .5)
else:
    syn.bell(TEND + .1, 52, .5, dec=2.5); syn.bell(TEND + .4, 48, .5, dec=2.5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
CAMY = [None]; Z = 1.12; SPA = [0]
YEL = (1, .82, .15)


def draw_world(ctx, t, bx, by, ang):
    cur = room_of(by)
    for i in range(3):
        y0 = TOPS[i]; c = COLS[ROOMS[i]]
        ctx.set_source_rgba(c[0] * .18, c[1] * .18, c[2] * .18 + .04, 1); ctx.rectangle(L, y0, R - L, RH[i]); ctx.fill()
        if ROOMS[i] == "slowmo":       # floating dust shows the slow gravity
            for j in range(26):
                px = L + (j * 137.3) % (R - L); py = y0 + ((j * 211.7 + t * 25) % RH[i])
                ctx.set_source_rgba(.5, .8, 1, .25); ctx.arc(px, py, 6, 0, 6.3); ctx.fill()
        if ROOMS[i] == "magnet" and MAG:
            for j in range(5):
                r = 120 + ((t * 160 + j * 110) % 550)
                ctx.set_source_rgba(1, .3, .25, .35 * (1 - r / 670)); ctx.set_line_width(6); ctx.arc(MAG[0], MAG[1], r, -1.4, 1.4); ctx.stroke()
            ctx.save(); ctx.translate(MAG[0] - 10, MAG[1]); ctx.set_source_rgb(.85, .15, .15); ctx.rectangle(-30, -110, 90, 90); ctx.fill()
            ctx.set_source_rgb(.85, .85, .9); ctx.rectangle(-30, 20, 90, 90); ctx.fill(); ctx.set_source_rgb(.3, .3, .35); ctx.rectangle(-30, -20, 60, 40); ctx.fill()
            ctx.restore()
        text(ctx, f"ROOM {i + 1}", L + 120, y0 + 70, 40, (1, 1, 1, .35), True, 4)
    if SPIN is not None:
        ctx.save(); ctx.translate(*SPIN.position); ctx.rotate(SPA[0]); ctx.set_source_rgb(.5, 1, .55); ctx.set_line_cap(1); ctx.set_line_width(36)
        ctx.move_to(-300, 0); ctx.line_to(300, 0); ctx.stroke(); ctx.set_source_rgb(.1, .1, .12); ctx.arc(0, 0, 22, 0, 6.3); ctx.fill(); ctx.restore()
    for b in BUMP:
        k = max(0, 1 - (t - b[3]) / .25) if t >= b[3] else 0
        ctx.set_source_rgb(.95, .35 + .5 * k, .55 + .4 * k); ctx.arc(b[0], b[1], b[2] * (1 + .15 * k), 0, 6.3); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, .8); ctx.set_line_width(8); ctx.arc(b[0], b[1], b[2] * .6, 0, 6.3); ctx.stroke()
    ctx.set_source_rgb(.75, .8, .9); ctx.set_line_cap(1)
    for (a, b, r) in SEGS:
        ctx.set_line_width(2 * r + 4); ctx.move_to(*a); ctx.line_to(*b); ctx.stroke()
    for d in DOORS:
        ot = DOOR_T.get(d.room)
        hx, hy = HOLES[d.room]
        if ot is None or t < ot:
            ctx.set_source_rgb(*YEL); ctx.rectangle(hx - 85, hy - 14, 170, 28); ctx.fill()
            text(ctx, "?" if d.room < 2 else "EXIT", hx, hy + 11, 30, (.1, .1, .1, 1), True)
        else:
            k = min(1, (t - ot) / .2)
            ctx.set_source_rgb(*YEL); ctx.save(); ctx.translate(hx - 85, hy); ctx.rotate(k * 1.5); ctx.rectangle(0, -14, 170 * .5, 28); ctx.fill(); ctx.restore()
            ctx.save(); ctx.translate(hx + 85, hy); ctx.rotate(-k * 1.5); ctx.rectangle(-85, -14, 85, 28); ctx.fill(); ctx.restore()
    if RESULT == "EXIT" or True:
        text(ctx, "EXIT", HOLES[2][0], BOT + 120, 60, (.4, 1, .5, .9), True, 4)
    # ball (faceless, striped so the spin shows)
    trail = [f for f in FR if t - .25 < f[0] <= t]
    for k_, f in enumerate(trail):
        ctx.set_source_rgba(1, .82, .15, .05 + .25 * k_ / max(1, len(trail))); ctx.arc(f[1][0], f[1][1], BR * .8, 0, 6.3); ctx.fill()
    ctx.save(); ctx.translate(bx, by); ctx.rotate(ang)
    ctx.set_source_rgb(1, .82, .15); ctx.arc(0, 0, BR, 0, 6.3); ctx.fill()
    ctx.set_source_rgb(.1, .1, .12); ctx.set_line_width(10); ctx.move_to(-BR, 0); ctx.line_to(BR, 0); ctx.stroke()
    ctx.restore()
    # curtains over rooms not entered yet
    for i in range(1, 3):
        et = ENTERED.get(i)
        a = 1.0 if et is None or t < et else max(0, 1 - (t - et) / .35)
        if a > 0:
            y0 = TOPS[i] - (0 if et is None or t < et else (t - et) / .35 * 300)
            ctx.set_source_rgba(.09, .09, .13, a); ctx.rectangle(L - 20, y0 + 30, R - L + 40, RH[i] - 30); ctx.fill()
            text(ctx, "?", 540, TOPS[i] + RH[i] * .5 + 80, 300, (1, .82, .15, .8 * a), True)
            text(ctx, f"ROOM {i + 1}: SURPRISE", 540, TOPS[i] + RH[i] * .5 + 190, 44, (1, 1, 1, .7 * a), True, 4)


for f in range(int(END * FPS)):
    to = f / FPS; t = min(to, TEND); ctx = vid.ctx()
    fi = min(len(FR) - 1, int(t * 30)); _, (bx, by), ang, SPA[0] = FR[fi]
    tgt = min(by + 60, BOT - 450) if to <= TEND else BOT - 450
    CAMY[0] = tgt if CAMY[0] is None else CAMY[0] + (tgt - CAMY[0]) * .18
    ctx.save(); ctx.translate(540, 1000); ctx.scale(Z, Z); ctx.translate(-540, -CAMY[0])
    draw_world(ctx, t, bx, by, ang)
    ctx.restore()
    cur = min(2, room_of(by))
    # HUD
    ctx.set_source_rgba(0, 0, 0, .55); ctx.rectangle(0, 120, 1080, 230); ctx.fill()
    text(ctx, "3 SURPRISE ROOMS", 540, 205, 78, (1, 1, 1, 1), True, 3)
    text(ctx, "can the ball reach the EXIT?", 540, 275, 46, (1, .82, .15, 1), True)
    passed = sum(1 for k_, v_ in ENTERED.items() if k_ > 0 and v_ <= t)
    text(ctx, f"ROOMS PASSED {passed}/3", 540, 430, 60, (1, 1, 1, .95), True, 3)
    # room chips
    for i in range(3 if t > 3 else 0):
        x = 270 + i * 270; en = ENTERED.get(i); on = en is not None and t >= en
        ctx.set_source_rgba(*(COLS[ROOMS[i]] if on else (.3, .3, .35)), 1); ctx.rectangle(x - 115, 1690, 230, 70); ctx.fill()
        text(ctx, NAMES[ROOMS[i]] if on else f"ROOM {i + 1} ?", x, 1737, 26 if on else 32, (.05, .05, .07, 1), True)
    # entry banner
    for i, et in ENTERED.items():
        if 0 < i < 3 and 0 <= t - et < 1.4 and to <= TEND:
            a = min(1, (t - et) / .12) * min(1, (1.6 - (t - et)) / .3)
            c = COLS[ROOMS[i]]
            ctx.set_source_rgba(c[0], c[1], c[2], .92 * a); ctx.rectangle(0, 470, 1080, 110); ctx.fill()
            text(ctx, f"ROOM {i + 1}: {NAMES[ROOMS[i]]}", 540, 545, 66, (.05, .05, .07, a), True, 2)
    if to >= TEND:
        a = min(1, (to - TEND) / .3)
        if a > 0 and to < TEND + .9:
            text(ctx, "IT MADE IT!" if RESULT == "EXIT" else f"STUCK IN ROOM {STUCK_ROOM + 1}!", 540, 760, 100, (.4, 1, .5, a) if RESULT == "EXIT" else (1, .35, .3, a), True, 2)
    if to >= TEND + .9:
        a = min(1, (to - TEND - .9) / .4)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        if RESULT == "EXIT":
            text(ctx, "IT MADE IT!", 540, 760, 100, (.4, 1, .5, a), True, 2)
            text(ctx, f"3 rooms in {TEND:.1f} s · plain physics", 540, 840, 40, (1, 1, 1, .8 * a))
        else:
            text(ctx, f"STUCK IN ROOM {STUCK_ROOM + 1}", 540, 760, 92, (1, .35, .3, a), True, 2)
            text(ctx, f"{NAMES[ROOMS[STUCK_ROOM]].lower()} won · plain physics", 540, 840, 40, (1, 1, 1, .8 * a))
        text(ctx, f"NEXT: {NEXT}", 540, 1000, 50, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1090, 52, (1, .76, .2, a), True, 3)
        text(ctx, "to see what's behind the next doors", 540, 1150, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), RESULT)
