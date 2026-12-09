"""WEAPON DUEL v5 (exp_duel reel 2, 2026-12-09 night) -- Kolya's notes on v4: weapons DROP onto the map during the
fight, balls pick them up and SWAP weapons (the dropped old weapon stays on the floor for anyone); bounces must look
real: no steering 'magnet', no speed renormalisation -- plain gravity, restitution < 1 on walls and between balls,
and a fixed hop impulse off the floor (each ball 'jumps' when it lands, like the genre's living balls).
usage: EP=N A=flail B=scythe NEXT="..." python3 -B duel3.py OUT.mp4
Plain simulation: the seed is picked BEFORE rendering for length / close fight / at least one swap -- never for who
wins; the result is shown as is. Own look, own synth sound, no firearms."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
TA, TB = os.environ.get("A", "flail"), os.environ.get("B", "scythe")
NEXT = os.environ.get("NEXT", "")
X0, X1, Y0, Y1 = 40.0, 1040.0, 300.0, 1590.0
BR = 46.0; HP0 = int(os.environ.get("HP", "7"))
G = 1500.0; EW = 0.93; EB = 0.9; VHOP = float(os.environ.get("VHOP", "1550")); KB = 700.0
DT = 1 / 480; TMIN, TMAX = 17.0, 26.5
DROPS = [3.2, 8.0, 13.0, 18.0]
POOL = ["spear", "dagger", "flail", "scythe"]
COL = {0: (1.0, .36, .30), 1: (.28, .66, 1.0)}
CN = {0: "RED", 1: "BLUE"}
NAME = {"spear": "SPEAR", "dagger": "DAGGER", "flail": "FLAIL", "scythe": "SCYTHE"}
UPG = {"spear": "+REACH", "dagger": "+SPEED", "flail": "+WEIGHT", "scythe": "+EDGE"}
def spin_rate(kind, lvl):
    return {"spear": 3.4, "dagger": 5.2 + .7 * lvl, "flail": 3.0, "scythe": 2.0 + .1 * lvl}[kind]


def geom(kind, pos, ang, lvl, fl):
    """(damage capsules [(p0,p1,r)], handle (p0,p1) or None). fl = flail head position."""
    d = np.array([math.cos(ang), math.sin(ang)])
    if kind == "spear":
        L = 175 + 14 * lvl
        return [(pos + d * (BR + L - 44), pos + d * (BR + L + 10), 9)], (pos + d * BR, pos + d * (BR + L - 40))
    if kind == "dagger":
        return [(pos + d * (BR + 14), pos + d * (BR + 74), 10)], (pos + d * (BR - 2), pos + d * (BR + 14))
    if kind == "flail":
        return [(fl, fl, 20 + 3 * lvl)], (pos + d * BR, fl)
    if kind == "scythe":
        hb = pos + d * (BR + 120); nrm = np.array([-d[1], d[0]]); L = 70 + 6 * lvl
        pts = [hb + nrm * L * math.sin(u) * 1.0 - d * L * (1 - math.cos(u)) * .5 for u in np.linspace(0, 1.3, 4)]
        return [(pts[k], pts[k + 1], 8) for k in range(3)], (pos + d * BR, hb)


def seg_dist(p, a, b):
    ab = b - a; L2 = ab @ ab
    u = 0 if L2 == 0 else max(0, min(1, (p - a) @ ab / L2))
    return np.linalg.norm(p - (a + u * ab))


def seg_seg(a0, a1, b0, b1):
    return min(seg_dist(a0, b0, b1), seg_dist(a1, b0, b1), seg_dist(b0, a0, a1), seg_dist(b1, a0, a1))



def sim(seed, record=False, tend=40.0):
    rng = np.random.default_rng(seed)
    kinds = [TA, TB]
    pos = [np.array([300.0, 700.0]) + rng.normal(0, 40, 2), np.array([780.0, 760.0]) + rng.normal(0, 40, 2)]
    vel = [np.array([rng.uniform(300, 600), rng.uniform(-500, 0)]), np.array([-rng.uniform(300, 600), rng.uniform(-500, 0)])]
    ang = [rng.uniform(0, 2 * math.pi) for _ in range(2)]
    fl = [pos[i] + np.array([math.cos(ang[i]), math.sin(ang[i])]) * (BR + 110) for i in range(2)]
    flv = [np.zeros(2), np.zeros(2)]
    sdir = [1, -1]; lvl = [0, 0]; hp = [HP0, HP0]; cool = [0.0, 0.0]; clcool = 0.0
    items = []          # dict(kind, pos, vel, born, owner_block(ball idx), block_until, alive)
    drops = list(DROPS); pk_cool = [0.0, 0.0]
    t = 0.0; ev = []; rec = []
    while t < tend:
        while drops and t >= drops[0]:
            drops.pop(0)
            k = POOL[rng.integers(len(POOL))]
            items.append(dict(kind=k, pos=np.array([rng.uniform(X0 + 120, X1 - 120), Y0 + 40.0]), vel=np.array([0.0, 0.0]),
                              born=t, block=-1, until=0.0, alive=True))
            ev.append((t, "drop", -1, items[-1]["pos"].copy(), k))
        for it in items:
            if not it["alive"]: continue
            it["vel"][1] += G * DT; it["pos"] = it["pos"] + it["vel"] * DT
            if it["pos"][1] > Y1 - 28:
                it["pos"][1] = Y1 - 28; it["vel"][1] *= -.35; it["vel"][0] *= .8
            for ax, lo, hi in ((0, X0 + 28, X1 - 28),):
                if not lo <= it["pos"][0] <= hi: it["pos"][0] = min(hi, max(lo, it["pos"][0])); it["vel"][0] *= -.5
        for i in range(2):
            if hp[i] <= 0: continue
            vel[i][1] += G * DT
            pos[i] = pos[i] + vel[i] * DT
            if pos[i][0] < X0 + BR or pos[i][0] > X1 - BR:
                pos[i][0] = min(X1 - BR, max(X0 + BR, pos[i][0])); vel[i][0] *= -EW; ev.append((t, "wall", i, pos[i].copy()))
            if pos[i][1] < Y0 + BR:
                pos[i][1] = Y0 + BR; vel[i][1] = abs(vel[i][1]) * EW; ev.append((t, "wall", i, pos[i].copy()))
            if pos[i][1] > Y1 - BR:
                pos[i][1] = Y1 - BR; vel[i][1] = -max(abs(vel[i][1]) * EW, VHOP * rng.uniform(.85, 1.1))
                vel[i][0] = vel[i][0] * .97 + rng.uniform(-60, 60); ev.append((t, "wall", i, pos[i].copy()))
            ang[i] += sdir[i] * spin_rate(kinds[i], lvl[i]) * DT
            if kinds[i] == "flail":
                L = BR + 110; tgt = pos[i] + np.array([math.cos(ang[i]), math.sin(ang[i])]) * L
                flv[i] = flv[i] + ((tgt - fl[i]) * 60 - flv[i] * 4) * DT; fl[i] = fl[i] + flv[i] * DT
                r = fl[i] - pos[i]; rn = np.linalg.norm(r)
                if rn > L: fl[i] = pos[i] + r / rn * L
            # pickups
            if pk_cool[i] <= 0:
                for it in items:
                    if not it["alive"] or (it["block"] == i and t < it["until"]): continue
                    if np.linalg.norm(it["pos"] - pos[i]) < BR + 34:
                        old = kinds[i]; kinds[i] = it["kind"]; lvl[i] = 0; it["alive"] = False; pk_cool[i] = 1.2
                        fl[i] = pos[i] + np.array([math.cos(ang[i]), math.sin(ang[i])]) * (BR + 110); flv[i] = np.zeros(2)
                        items.append(dict(kind=old, pos=pos[i].copy(), vel=np.array([rng.uniform(-250, 250), -500.0]),
                                          born=t, block=i, until=t + 2.5, alive=True))
                        ev.append((t, "pick", i, pos[i].copy(), it["kind"], old)); break
        if hp[0] > 0 and hp[1] > 0:
            dd = pos[1] - pos[0]; dn = np.linalg.norm(dd)
            if dn < 2 * BR:
                n = dd / dn; rv = (vel[1] - vel[0]) @ n
                if rv < 0: vel[0] = vel[0] + (1 + EB) / 2 * rv * n; vel[1] = vel[1] - (1 + EB) / 2 * rv * n
                ov = 2 * BR - dn; pos[0] -= n * ov / 2; pos[1] += n * ov / 2
            sa = [geom(kinds[i], pos[i], ang[i], lvl[i], fl[i])[0] for i in range(2)]
            if clcool <= 0:
                done = False
                for a0, a1, ra in sa[0]:
                    for b0, b1, rb in sa[1]:
                        if seg_seg(a0, a1, b0, b1) < ra + rb:
                            sdir = [-sdir[0], -sdir[1]]; clcool = .3
                            ev.append((t, "clang", -1, (a1 + b1) / 2)); done = True; break
                    if done: break
            for i in range(2):
                j = 1 - i
                if cool[i] > 0 or hp[j] <= 0: continue
                for a0, a1, ra in sa[i]:
                    if seg_dist(pos[j], a0, a1) < BR + ra:
                        hp[j] -= 1; lvl[i] += 1; cool[i] = .45
                        n = pos[j] - pos[i]; n = n / (np.linalg.norm(n) + 1e-9)
                        vel[j] = vel[j] * .3 + n * KB; vel[i] = vel[i] * .6 - n * KB * .4
                        ev.append((t, "hit", i, pos[j].copy(), hp[0] - hp[1], kinds[i]))
                        if hp[j] <= 0: ev.append((t, "ko", j, pos[j].copy()))
                        break
        cool = [max(0, c - DT) for c in cool]; pk_cool = [max(0, c - DT) for c in pk_cool]; clcool -= DT
        if record:
            rec.append((pos[0].copy(), pos[1].copy(), ang[0], ang[1], lvl[0], lvl[1], hp[0], hp[1], fl[0].copy(), fl[1].copy(),
                        kinds[0], kinds[1], [(it["kind"], it["pos"].copy()) for it in items if it["alive"]]))
        t += DT
        if not record and (min(hp) <= 0 or t > TMAX): break
        if record and min(hp) <= 0 and t > tend: break
    ko = [e for e in ev if e[1] == "ko"]
    return (ko[0][0] if ko else None), ev, rec


def score(seed):
    tko, ev, _ = sim(seed)
    if tko is None or not (TMIN < tko < TMAX): return None
    hits = [e for e in ev if e[1] == "hit"]; picks = [e for e in ev if e[1] == "pick"]
    if hits[0][0] > 1.6 or sum(h[0] < 5 for h in hits) < 2: return None
    if len(picks) < 2 or not any(p[2] == 0 for p in picks) or not any(p[2] == 1 for p in picks): return None
    # a picked-up weapon must land at least one hit (the swap matters)
    if not any(h[5] not in (TA, TB) or any(p[0] < h[0] and p[2] == h[2] for p in picks) for h in hits): return None
    sg = [np.sign(h[4]) for h in hits if h[4] != 0]
    flips = sum(1 for a, b in zip(sg, sg[1:]) if a != b)
    if flips < 1: return None
    if abs(hits[-1][4]) > 3: return None
    if max(np.diff([0] + [h[0] for h in hits])) > 4.5: return None
    return tko, flips, abs(hits[-1][4]), len(picks)


SEED = None
for s in range(int(os.environ.get("SEED0", "1")), 3000):
    r = score(s)
    if r:
        SEED = s; print("seed", s, "ko/flips/winner_hp/picks", r, flush=True); break
assert SEED is not None
if os.environ.get("DRY"): sys.exit(0)
TKO0 = score(SEED)[0]
SLO_A, SLO_S, SLOW = TKO0 - .6, .75, .25
EXTRA = SLO_S / SLOW - SLO_S
END_S = TKO0 + 4.6; END = END_S + EXTRA
TKO, EV, REC = sim(SEED, record=True, tend=END_S + .1)
HITS = [e for e in EV if e[1] == "hit"]; KO = [e for e in EV if e[1] == "ko"][0]; PICKS = [e for e in EV if e[1] == "pick"]
DROPEV = [e for e in EV if e[1] == "drop"]
WIN = 1 - KO[2]; WK = REC[int(TKO / DT)][10 + WIN]; START_K = [TA, TB][WIN]
print("winner", CN[WIN], "start", START_K, "won with", WK, "ko", round(TKO, 2), "hits", len(HITS), "picks", len(PICKS), "video", round(END, 1))


def v2s(v):
    if v < SLO_A: return v
    if v < SLO_A + SLO_S / SLOW: return SLO_A + (v - SLO_A) * SLOW
    return v - EXTRA


def s2v(s):
    if s < SLO_A: return s
    if s < SLO_A + SLO_S: return SLO_A + (s - SLO_A) / SLOW
    return s + EXTRA


LEADCH = []; prev = 0; deficit = 0
for h in HITS:
    l = h[4]
    if l != 0 and prev != 0 and np.sign(l) != np.sign(prev): LEADCH.append(h[0])
    if l != 0: prev = l
    deficit = max(deficit, -l if WIN == 0 else l)

syn = Synth(END)
PENT = [0, 3, 5, 7, 10]
for k, e in enumerate(EV):
    t, kind, i, p = e[0], e[1], e[2], e[3]; tv = s2v(t)
    if tv >= END - .05: continue
    pan = float((p[0] - 540) / 500) * .7
    if kind == "hit":
        syn.kick(tv, .85); syn.pluck(tv, (55 if i == 0 else 50) + PENT[k % 5] + 12, .6, pan, .5)
    elif kind == "clang":
        syn.bell(tv, 90, .4, pan, .5); syn.bell(tv, 97, .22, pan, .3)
    elif kind == "wall":
        syn.mallet(tv, 43 + PENT[k % 5], .10, pan, .22)
    elif kind == "drop":
        for m, dt in [(76, 0), (79, .07), (83, .14)]: syn.bell(tv + dt, m, .3, pan, .6)
    elif kind == "pick":
        for m, dt in [(67, 0), (74, .06), (79, .12)]: syn.pluck(tv + dt, m, .5, pan, .4)
    elif kind == "ko":
        syn.kick(tv, 1.0); syn.kick(tv + .12, .7)
        for m, vv in [(45, .9), (52, .7), (57, .6), (60, .5), (64, .5), (69, .35)]: syn.bell(tv + .05, m, vv, 0, 3.2)
for tl in LEADCH:
    for m, dt in [(64, 0), (67, .08), (72, .16)]: syn.bell(s2v(tl) + dt, m, .35, 0, .8)
syn.pad(0, [45, 52, 57], s2v(TKO), .035)
syn.pad(s2v(SLO_A), [33, 40], SLO_S / SLOW, .06)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .25)

rng = np.random.default_rng(3)
PART = []; SCAR = []
for e in EV:
    t, kind, i, p = e[0], e[1], e[2], e[3]
    if kind in ("hit", "ko"):
        col = COL[1 - i] if kind == "hit" else COL[i]
        nn = 40 if kind == "hit" else 170
        for _ in range(nn):
            a = rng.uniform(0, 2 * math.pi); v = rng.uniform(150, 620 if kind == "hit" else 900)
            PART.append((t, p.copy(), np.array([math.cos(a), math.sin(a)]) * v, col, .7 if kind == "hit" else 1.1))
        for _ in range(7 if kind == "hit" else 20):
            a = rng.uniform(0, 2 * math.pi); r = rng.uniform(10, 70 if kind == "hit" else 120)
            SCAR.append((t, p + np.array([math.cos(a), math.sin(a)]) * r, rng.uniform(3, 10), col))
    if kind in ("clang", "pick"):
        for _ in range(16 if kind == "clang" else 30):
            a = rng.uniform(0, 2 * math.pi); v = rng.uniform(250, 700)
            PART.append((t, np.array(p, float), np.array([math.cos(a), math.sin(a)]) * v, (1, .88, .45), .35 if kind == "clang" else .6))

def rrect(ctx, x0, y0, x1, y1, r):
    ctx.new_sub_path()
    ctx.arc(x1 - r, y0 + r, r, -math.pi / 2, 0); ctx.arc(x1 - r, y1 - r, r, 0, math.pi / 2)
    ctx.arc(x0 + r, y1 - r, r, math.pi / 2, math.pi); ctx.arc(x0 + r, y0 + r, r, math.pi, 3 * math.pi / 2); ctx.close_path()


def steel(ctx, a, b, w):
    d = (b - a) / (np.linalg.norm(b - a) + 1e-9); n = np.array([-d[1], d[0]])
    g = cairo.LinearGradient(*(a + n * w), *(a - n * w))
    g.add_color_stop_rgb(0, .98, .99, 1); g.add_color_stop_rgb(.5, .78, .82, .9); g.add_color_stop_rgb(1, .5, .55, .66)
    return g, d, n


def draw_tool(ctx, kind, pos, ang, lvl, fl, col, shadow=False):
    caps, hd = geom(kind, pos, ang, lvl, fl)
    sh = np.array([9.0, 13.0]) if shadow else np.zeros(2)
    ink = (0, 0, 0, .35) if shadow else None
    if hd is not None:
        a, b = hd[0] + sh, hd[1] + sh
        if kind == "flail":   # chain links
            n = 9
            for k in range(n + 1):
                q = a + (b - a) * k / n
                ctx.arc(*q, 5, 0, 2 * math.pi); ctx.set_source_rgba(*(ink or (.72, .74, .8, 1))); ctx.fill()
        else:
            ctx.move_to(*a); ctx.line_to(*b); ctx.set_line_cap(1); ctx.set_line_width(11)
            ctx.set_source_rgba(*(ink or (.45, .29, .16, 1))); ctx.stroke(); ctx.set_line_cap(0)
    if shadow:
        for a0, a1, r in caps:
            ctx.move_to(*(a0 + sh)); ctx.line_to(*(a1 + sh)); ctx.set_line_cap(1); ctx.set_line_width(2 * r + 6)
            ctx.set_source_rgba(0, 0, 0, .35); ctx.stroke(); ctx.set_line_cap(0)
        return
    for a0, a1, r in caps:   # glow in owner colour
        ctx.move_to(*a0); ctx.line_to(*a1); ctx.set_line_cap(1)
        for gw, ga in [(2 * r + 30, .10), (2 * r + 14, .18)]:
            ctx.move_to(*a0); ctx.line_to(*a1); ctx.set_line_width(gw); ctx.set_source_rgba(*col, ga); ctx.stroke()
        ctx.set_line_cap(0)
    if kind in ("spear", "dagger"):
        a0, a1, r = caps[0]; g, d, n = steel(ctx, a0, a1, 14)
        w = 13 if kind == "spear" else 15
        ctx.move_to(*(a0 + n * w * .5)); ctx.line_to(*(a1 - d * 16 + n * w)); ctx.line_to(*(a1 + d * 4))
        ctx.line_to(*(a1 - d * 16 - n * w)); ctx.line_to(*(a0 - n * w * .5)); ctx.close_path()
        ctx.set_source(g); ctx.fill_preserve(); ctx.set_source_rgba(.08, .08, .12, 1); ctx.set_line_width(2.5); ctx.stroke()
        if kind == "dagger":
            ctx.move_to(*(a0 + n * 22)); ctx.line_to(*(a0 - n * 22)); ctx.set_line_width(9); ctx.set_source_rgba(.95, .75, .25, 1); ctx.stroke()
        else:
            ctx.move_to(*(a0 + n * 9 - d * 4)); ctx.line_to(*(a0 - n * 9 - d * 4)); ctx.set_line_width(6); ctx.set_source_rgba(*col, 1); ctx.stroke()
    elif kind == "flail":
        a0, _, r = caps[0]
        ctx.arc(*a0, r, 0, 2 * math.pi); ctx.set_source_rgba(.5, .53, .6, 1); ctx.fill()
        for k in range(8):
            a = ang * 2 + k * math.pi / 4
            ctx.move_to(a0[0] + r * .8 * math.cos(a - .25), a0[1] + r * .8 * math.sin(a - .25))
            ctx.line_to(a0[0] + (r + 13) * math.cos(a), a0[1] + (r + 13) * math.sin(a))
            ctx.line_to(a0[0] + r * .8 * math.cos(a + .25), a0[1] + r * .8 * math.sin(a + .25))
        ctx.set_source_rgba(.85, .87, .93, 1); ctx.fill()
        ctx.arc(*a0, r * .45, 0, 2 * math.pi); ctx.set_source_rgba(*col, .9); ctx.fill()
    elif kind == "scythe":
        pts = [caps[0][0]] + [c[1] for c in caps]
        ctx.move_to(*pts[0])
        for q in pts[1:]: ctx.line_to(*q)
        ctx.set_line_cap(1); ctx.set_line_width(16); ctx.set_source_rgba(.85, .88, .95, 1); ctx.stroke(); ctx.set_line_cap(0)


def draw_face(ctx, p, hp, hurt, toward):
    s = BR / 80; lx = toward * 7 * s
    for sx in (-1, 1):
        ex, ey = p[0] + sx * 27 * s, p[1] - 12 * s
        if hurt:
            for dd in (1, -1):
                ctx.move_to(ex - 9 * s, ey - 9 * s * dd); ctx.line_to(ex + 9 * s, ey + 9 * s * dd)
            ctx.set_source_rgba(.06, .06, .1, 1); ctx.set_line_width(4); ctx.stroke()
        else:
            ctx.arc(ex, ey, 16 * s, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
            ctx.arc(ex + lx[0], ey + lx[1], 7 * s, 0, 2 * math.pi); ctx.set_source_rgba(.06, .06, .1, 1); ctx.fill()
            tilt = 9 if hp > 3 else -9
            ctx.move_to(ex - 15 * s * sx, ey - 23 * s - tilt * .5 * s); ctx.line_to(ex + 13 * s * sx, ey - 23 * s + tilt * .5 * s)
            ctx.set_source_rgba(.06, .06, .1, 1); ctx.set_line_width(4); ctx.stroke()
    # mouth: grin when leading, gritted when low
    my = p[1] + 18 * s
    if hp <= 3:
        ctx.move_to(p[0] - 14 * s, my + 6 * s); ctx.curve_to(p[0] - 5 * s, my - 4 * s, p[0] + 5 * s, my - 4 * s, p[0] + 14 * s, my + 6 * s)
    else:
        ctx.move_to(p[0] - 14 * s, my); ctx.curve_to(p[0] - 5 * s, my + 9 * s, p[0] + 5 * s, my + 9 * s, p[0] + 14 * s, my)
    ctx.set_source_rgba(.06, .06, .1, 1); ctx.set_line_width(4); ctx.stroke()



def hp_bar(ctx, y, hp, col, label, top, t):
    w = int(600 / HP0) - 6; g = 6; x = 540 - (HP0 * (w + g) - g) / 2
    pulse = (hp <= 3) and (math.sin(t * 12) > 0)
    for k in range(HP0):
        ctx.rectangle(x + k * (w + g), y, w, 24)
        if k < hp: ctx.set_source_rgba(*((1, 1, 1) if pulse else col), 1); ctx.fill()
        else: ctx.set_source_rgba(1, 1, 1, .1); ctx.fill()
    ty = y - 22 if top else y + 62
    text(ctx, label, 540, ty, 40, (*col, 1), True, 3)


def draw_item(ctx, kind, p, t):
    pul = .5 + .5 * math.sin(t * 8)
    ctx.arc(*p, 40 + 6 * pul, 0, 2 * math.pi); ctx.set_source_rgba(1, .82, .3, .18 + .12 * pul); ctx.fill()
    ctx.arc(*p, 34, 0, 2 * math.pi); ctx.set_source_rgba(.12, .12, .16, .95); ctx.fill_preserve()
    ctx.set_source_rgba(1, .82, .3, 1); ctx.set_line_width(4); ctx.stroke()
    ctx.save(); ctx.translate(*p); ctx.scale(.27, .27)
    a = -math.pi / 4; d = np.array([math.cos(a), math.sin(a)])
    o = -d * {"spear": 150, "dagger": 85, "flail": 105, "scythe": 120}[kind]
    draw_tool(ctx, kind, o, a, 0, o + d * (BR + 110), (1, .82, .3))
    ctx.restore()
    text(ctx, NAME[kind], p[0], p[1] - 52, 24, (1, .85, .35, 1), True, 2)


NREC = len(REC)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
for f in range(int(END * FPS)):
    v = f / FPS; t = v2s(v); k = min(NREC - 1, int(round(t / DT)))
    p0, p1, a0, a1, l0, l1, h0, h1, f0, f1, k0, k1, its = REC[k]
    pos = [p0, p1]; ang = [a0, a1]; lvl = [l0, l1]; hp = [h0, h1]; fl = [f0, f1]; kd = [k0, k1]
    ctx = vid.ctx()
    shake = 0.0
    for e in HITS:
        if 0 <= t - e[0] < .18: shake += 14 * (1 - (t - e[0]) / .18) * math.sin(t * 110)
    if 0 <= t - TKO < .4: shake += 24 * (1 - (t - TKO) / .4) * math.sin(t * 90)
    ctx.translate(shake, 0)
    rrect(ctx, X0, Y0, X1, Y1, 34)
    g = cairo.RadialGradient(540, 945, 80, 540, 945, 800)
    g.add_color_stop_rgb(0, .13, .135, .17); g.add_color_stop_rgb(1, .065, .07, .09)
    ctx.set_source(g); ctx.fill()
    ctx.save(); rrect(ctx, X0, Y0, X1, Y1, 34); ctx.clip()
    for gx in np.arange(X0, X1, 100):
        ctx.move_to(gx, Y0); ctx.line_to(gx, Y1)
    for gy in np.arange(Y0, Y1, 100):
        ctx.move_to(X0, gy); ctx.line_to(X1, gy)
    ctx.set_source_rgba(1, 1, 1, .03); ctx.set_line_width(2); ctx.stroke()
    for ts, q, r, col in SCAR:
        if t >= ts:
            ctx.arc(*q, r, 0, 2 * math.pi); ctx.set_source_rgba(*col, .22); ctx.fill()
    for kind, q in its: draw_item(ctx, kind, q, t)
    for i in range(2):
        if hp[i] <= 0 and t > TKO: continue
        draw_tool(ctx, kd[i], pos[i], ang[i], lvl[i], fl[i], COL[i], shadow=True)
        ctx.arc(pos[i][0] + 9, pos[i][1] + 13, BR, 0, 2 * math.pi); ctx.set_source_rgba(0, 0, 0, .35); ctx.fill()
    for i in range(2):
        if hp[i] <= 0 and t > TKO: continue
        for back, al in [(.06, .10), (.04, .14), (.02, .2)]:
            kk = max(0, k - int(back / DT)); q = REC[kk][i]
            ctx.arc(*q, BR * (1 - back * 2), 0, 2 * math.pi); ctx.set_source_rgba(*COL[i], al); ctx.fill()
    for tp, pp, vv, col, life in PART:
        dt = t - tp
        if 0 <= dt < life:
            q = pp + vv * dt * (1 - dt / (2 * life))
            ctx.arc(*q, 7 * (1 - dt / life) + 2, 0, 2 * math.pi); ctx.set_source_rgba(*col, 1 - dt / life); ctx.fill()
    for i in range(2):
        if hp[i] <= 0 and t > TKO: continue
        col = COL[i]
        draw_tool(ctx, kd[i], pos[i], ang[i], lvl[i], fl[i], col)
        flsh = any(0 <= t - e[0] < .10 and e[2] == 1 - i for e in HITS)
        hurt = any(0 <= t - e[0] < .25 and e[2] == 1 - i for e in HITS)
        if hp[i] <= 3:
            pr = BR + 10 + 8 * (.5 + .5 * math.sin(t * 12))
            ctx.arc(*pos[i], pr, 0, 2 * math.pi); ctx.set_source_rgba(1, .25, .25, .45); ctx.set_line_width(4); ctx.stroke()
        gg = cairo.RadialGradient(pos[i][0] - 14, pos[i][1] - 18, 4, pos[i][0], pos[i][1], BR)
        c2 = (1, 1, 1) if flsh else col
        gg.add_color_stop_rgb(0, min(1, c2[0] + .35), min(1, c2[1] + .35), min(1, c2[2] + .35)); gg.add_color_stop_rgb(1, c2[0] * .75, c2[1] * .75, c2[2] * .75)
        ctx.arc(*pos[i], BR, 0, 2 * math.pi); ctx.set_source(gg); ctx.fill_preserve()
        ctx.set_source_rgba(.06, .06, .1, 1); ctx.set_line_width(4); ctx.stroke()
        o = pos[1 - i] - pos[i]; o = o / (np.linalg.norm(o) + 1e-9)
        draw_face(ctx, pos[i], hp[i], hurt, o)
    for e in HITS:
        dt = t - e[0]
        if 0 <= dt < .35:
            ctx.arc(*e[3], BR + 200 * dt, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .8 * (1 - dt / .35)); ctx.set_line_width(9 * (1 - dt / .35) + 1); ctx.stroke()
        if 0 <= dt < .8:
            vic = 1 - e[2]
            text(ctx, "-1", e[3][0] + 60, e[3][1] - 70 - 110 * dt, 56, (*COL[vic], 1 - dt / .8), True)
            ap = pos[e[2]]
            text(ctx, UPG[e[5]], ap[0], ap[1] - BR - 30 - 60 * dt, 30, (1, .85, .3, 1 - dt / .8), True, 2)
    ctx.restore()
    rrect(ctx, X0, Y0, X1, Y1, 34); ctx.set_source_rgba(1, 1, 1, .75); ctx.set_line_width(5); ctx.stroke()
    ctx.identity_matrix()
    text(ctx, f"{NAME[TA]} vs {NAME[TB]}", 540, 92, 58, (1, 1, 1, 1), True, 3)
    hp_bar(ctx, 228, hp[0], COL[0], f"RED · {NAME[kd[0]]}  {hp[0]}", True, t)
    hp_bar(ctx, 1640, hp[1], COL[1], f"BLUE · {NAME[kd[1]]}  {hp[1]}", False, t)
    text(ctx, "new weapons drop mid-fight", 540, 1750, 26, (1, 1, 1, .55))
    if not os.environ.get("MIDFOLLOW") or t < 12.5 or t > 15.5 or t > TKO - 1:   # D60: mid-reel follow line off by default (Ep126 avg viewer left at 13.4 s, right when the question was swapped for it)
        text(ctx, "WEAPONS DROP IN — WHO WINS?", 540, 140, 30, (1, .8, .3, 1), True, 3)
    else:
        a = min(1, (t - 12.5) / .3, (15.5 - t) / .3)
        text(ctx, "FOLLOW — A NEW WEAPON DUEL IN EVERY EPISODE", 540, 140, 26, (1, .8, .3, a), True, 2)
    banners = [(e[0], "WEAPON DROP!", (1, .85, .3)) for e in DROPEV] + \
              [(e[0], f"{CN[e[2]]} GRABS THE {NAME[e[4]]}!", COL[e[2]]) for e in PICKS] + \
              [(tl, "LEAD CHANGE!", (1, .85, .3)) for tl in LEADCH]
    last = [b for b in banners if 0 <= t - b[0] < 1.1 and t < TKO]
    if last:
        tb, s, c = max(last, key=lambda b: b[0]); dt = t - tb
        a = min(1, dt / .12, (1.1 - dt) / .25); sc = 1 + .25 * max(0, 1 - dt / .15)
        text(ctx, s, 540, 470, int((84 if len(s) < 16 else 62) * sc), (*c, a), True, 4)
    if SLO_A <= t < TKO:
        text(ctx, "FINAL BLOW…", 540, 1520, 44, (1, 1, 1, .8), True, 4)
    if TKO + .15 <= t < TKO + 1.9:
        text(ctx, f"{CN[WIN]} WINS!", 540, 960, 110, (*COL[WIN], min(1, (t - TKO - .15) / .2)), True, 4)
    if t >= TKO + 1.9:
        a = min(1, (t - TKO - 1.9) / .4)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .96 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 560, 32, (1, 1, 1, .6 * a), False, 6)
        text(ctx, f"{CN[WIN]} WINS", 540, 720, 104, (*COL[WIN], a), True, 3)
        sub = f"started with the {NAME[START_K]}" + (f", won with the {NAME[WK]}" if WK != START_K else ", kept it to the end")
        text(ctx, sub, 540, 800, 34, (1, 1, 1, .85 * a))
        text(ctx, f"{hp[WIN]} HP left · {len(HITS)} hits · {len(PICKS)} weapon swaps", 540, 852, 32, (1, 1, 1, .7 * a))
        if NEXT: text(ctx, NEXT, 540, 1010, 44, (1, .8, .3, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1120, 52, (1, .8, .3, a), True, 3)
        text(ctx, "to see who wins the next duel" if NEXT else "a new physics experiment every few hours", 540, 1180, 32, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "winner", CN[WIN], WK, "ko", round(TKO, 2), "video", round(END, 1))
