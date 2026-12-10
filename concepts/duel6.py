"""WEAPON DUEL v8 — THE CHAMPION DEFENDS AGAIN (exp_duel reel 5, 2026-12-10 09:47). Keeps the Ep129 end-card promise
'GREEN DEFENDS THE CROWN against a new challenger': GREEN (won Ep128 + Ep129 with the HAMMER) vs a new challenger, ORANGE,
with a new weapon, the AXE (one-sided crescent blade on a long handle, heavy and slow, +BITE per hit). 1v1, real gravity, restitution < 1, weapon drops
and swaps (duel3/duel4 rules). Lead-change banner. Last ball standing is the champion.
usage: EP=N python3 -B duel5.py OUT.mp4
Plain simulation: the seed is picked BEFORE rendering for length / pacing / a lead change / at least one swap —
never for who wins; the result is shown as is. Own look, own synth sound, no firearms."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
START = ["hammer", "axe"]
NB = 2
X0, X1, Y0, Y1 = 40.0, 1040.0, 330.0, 1590.0
BR = 44.0; HP0 = int(os.environ.get("HP", "7"))
G = 1500.0; EW = 0.93; EB = 0.9; VHOP = float(os.environ.get("VHOP", "1550")); KB = 700.0
DT = 1 / 400
DROPS = [4.0, 9.5, 15.0]
POOL = ["spear", "dagger", "flail", "scythe", "hammer", "twin", "axe"]
COL = {0: (.36, .9, .45), 1: (1.0, .55, .16)}
CN = {0: "GREEN", 1: "ORANGE"}
REC_ = {0: "champion · 2 wins (Ep128, Ep129)", 1: "new challenger"}
CHAMP0 = {0}
NAME = {"spear": "SPEAR", "dagger": "DAGGER", "flail": "FLAIL", "scythe": "SCYTHE", "hammer": "HAMMER", "twin": "TWIN BLADES", "axe": "AXE"}
UPG = {"spear": "+REACH", "dagger": "+SPEED", "flail": "+WEIGHT", "scythe": "+EDGE", "hammer": "+HEAD", "twin": "+SPIN", "axe": "+BITE"}
def spin_rate(kind, lvl):
    return {"spear": 3.4, "dagger": 5.2 + .7 * lvl, "flail": 3.0, "scythe": 2.0 + .1 * lvl, "hammer": 2.6 + .15 * lvl, "twin": 3.6 + .35 * lvl, "axe": 2.4 + .2 * lvl}[kind]


def geom(kind, pos, ang, lvl, fl):
    """(damage capsules [(p0,p1,r)], handle (p0,p1) or None). fl = flail head position."""
    d = np.array([math.cos(ang), math.sin(ang)])
    if kind == "spear":
        L = 175 + 14 * lvl
        return [(pos + d * (BR + L - 44), pos + d * (BR + L + 10), 9)], (pos + d * BR, pos + d * (BR + L - 40))
    if kind == "dagger":
        return [(pos + d * (BR + 14), pos + d * (BR + 74), 10)], (pos + d * (BR - 2), pos + d * (BR + 14))
    if kind == "twin":
        L = 62 + 4 * lvl
        return [(pos + d * (BR + 12), pos + d * (BR + L), 10), (pos - d * (BR + 12), pos - d * (BR + L), 10)], (pos - d * (BR + 12), pos + d * (BR + 12))
    if kind == "flail":
        return [(fl, fl, 20 + 3 * lvl)], (pos + d * BR, fl)
    if kind == "axe":
        hc = pos + d * (BR + 115); nrm = np.array([-d[1], d[0]]); L = 34 + 4 * lvl
        return [(hc - d * L * .6 + nrm * 14, hc + d * L * .6 + nrm * 14, 22)], (pos + d * BR, hc + d * 10)
    if kind == "hammer":
        hc = pos + d * (BR + 100); nrm = np.array([-d[1], d[0]]); L = 30 + 3 * lvl
        return [(hc - nrm * L, hc + nrm * L, 17)], (pos + d * BR, hc)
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
    kinds = list(START)
    base = [np.array([260.0, 760.0]), np.array([820.0, 760.0])]
    pos = [b + rng.normal(0, 40, 2) for b in base]
    vel = [np.array([rng.uniform(-600, 600), rng.uniform(-600, 0)]) for _ in range(NB)]
    ang = [rng.uniform(0, 2 * math.pi) for _ in range(NB)]
    fl = [pos[i] + np.array([math.cos(ang[i]), math.sin(ang[i])]) * (BR + 110) for i in range(NB)]
    flv = [np.zeros(2) for _ in range(NB)]
    sdir = [1, -1]; lvl = [0] * NB; hp = [HP0] * NB; cool = [0.0] * NB; clcool = 0.0
    items = []; drops = list(DROPS); pk_cool = [0.0] * NB
    t = 0.0; ev = []; rec = []; nko = 0; tfin = None
    while t < tend:
        while drops and t >= drops[0]:
            drops.pop(0)
            k = POOL[rng.integers(len(POOL))]
            items.append(dict(kind=k, pos=np.array([rng.uniform(X0 + 120, X1 - 120), Y0 + 40.0]), vel=np.zeros(2), block=-1, until=0.0, alive=True))
            ev.append((t, "drop", -1, items[-1]["pos"].copy(), k))
        for it in items:
            if not it["alive"]: continue
            it["vel"][1] += G * DT; it["pos"] = it["pos"] + it["vel"] * DT
            if it["pos"][1] > Y1 - 28: it["pos"][1] = Y1 - 28; it["vel"][1] *= -.35; it["vel"][0] *= .8
            if not X0 + 28 <= it["pos"][0] <= X1 - 28: it["pos"][0] = min(X1 - 28, max(X0 + 28, it["pos"][0])); it["vel"][0] *= -.5
        alive = [i for i in range(NB) if hp[i] > 0]
        for i in alive:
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
            if pk_cool[i] <= 0:
                for it in items:
                    if not it["alive"] or (it["block"] == i and t < it["until"]): continue
                    if np.linalg.norm(it["pos"] - pos[i]) < BR + 34:
                        old = kinds[i]; kinds[i] = it["kind"]; lvl[i] = 0; it["alive"] = False; pk_cool[i] = 1.2
                        fl[i] = pos[i] + np.array([math.cos(ang[i]), math.sin(ang[i])]) * (BR + 110); flv[i] = np.zeros(2)
                        items.append(dict(kind=old, pos=pos[i].copy(), vel=np.array([rng.uniform(-250, 250), -500.0]), block=i, until=t + 2.5, alive=True))
                        ev.append((t, "pick", i, pos[i].copy(), it["kind"], old)); break
        if len(alive) > 1:
            for x in range(len(alive)):
                for y in range(x + 1, len(alive)):
                    i, j = alive[x], alive[y]
                    dd = pos[j] - pos[i]; dn = np.linalg.norm(dd)
                    if dn < 2 * BR:
                        n = dd / dn; rv = (vel[j] - vel[i]) @ n
                        if rv < 0: vel[i] = vel[i] + (1 + EB) / 2 * rv * n; vel[j] = vel[j] - (1 + EB) / 2 * rv * n
                        ov = 2 * BR - dn; pos[i] = pos[i] - n * ov / 2; pos[j] = pos[j] + n * ov / 2
            sa = {i: geom(kinds[i], pos[i], ang[i], lvl[i], fl[i])[0] for i in alive}
            if clcool <= 0:
                done = False
                for x in range(len(alive)):
                    for y in range(x + 1, len(alive)):
                        i, j = alive[x], alive[y]
                        for a0, a1, ra in sa[i]:
                            for b0, b1, rb in sa[j]:
                                if seg_seg(a0, a1, b0, b1) < ra + rb:
                                    sdir[i] = -sdir[i]; sdir[j] = -sdir[j]; clcool = .3
                                    ev.append((t, "clang", -1, (a1 + b1) / 2)); done = True; break
                            if done: break
                        if done: break
                    if done: break
            for i in alive:
                if cool[i] > 0 or hp[i] <= 0: continue
                hit = False
                for j in alive:
                    if j == i or hp[j] <= 0: continue
                    for a0, a1, ra in sa[i]:
                        if seg_dist(pos[j], a0, a1) < BR + ra:
                            hp[j] -= 1; lvl[i] += 1; cool[i] = .45
                            n = pos[j] - pos[i]; n = n / (np.linalg.norm(n) + 1e-9)
                            vel[j] = vel[j] * .3 + n * KB; vel[i] = vel[i] * .6 - n * KB * .4
                            ev.append((t, "hit", i, pos[j].copy(), j, kinds[i]))
                            if hp[j] <= 0:
                                nko += 1; ev.append((t, "ko", j, pos[j].copy(), i, nko))
                                items.append(dict(kind=kinds[j], pos=pos[j].copy(), vel=np.array([0.0, -400.0]), block=-1, until=0.0, alive=True))
                                if nko == NB - 1: tfin = t
                            hit = True; break
                    if hit: break
        cool = [max(0, c - DT) for c in cool]; pk_cool = [max(0, c - DT) for c in pk_cool]; clcool -= DT
        if record:
            rec.append(([p.copy() for p in pos], list(ang), list(lvl), list(hp), [f.copy() for f in fl], list(kinds),
                        [(it["kind"], it["pos"].copy()) for it in items if it["alive"]]))
        t += DT
        if not record and (tfin is not None or t > 27.5): break
    return tfin, ev, rec


def lead_changes(ev):
    hp = [HP0] * NB; lead = None; n = 0; times = []
    for e in ev:
        if e[1] != "hit": continue
        hp[e[4]] -= 1
        if hp[0] == hp[1]: continue
        L = 0 if hp[0] > hp[1] else 1
        if lead is not None and L != lead: n += 1; times.append((e[0], L))
        lead = L
    return n, times


def score(seed):
    tfin, ev, _ = sim(seed)
    if tfin is None or not (float(os.environ.get("TMIN", "19")) < tfin < float(os.environ.get("TMAX", "27"))): return None
    hits = [e for e in ev if e[1] == "hit"]; picks = [e for e in ev if e[1] == "pick"]
    if hits[0][0] > 1.2 or sum(h[0] < 4 for h in hits) < 2: return None
    if len(picks) < 1: return None
    if max(np.diff([0] + [h[0] for h in hits])) > 4.0: return None
    nl, _ = lead_changes(ev)
    if nl < 1: return None
    win = [i for i in range(NB) if not any(e[1] == "ko" and e[2] == i for e in ev)][0]
    hpw = HP0 - sum(1 for h in hits if h[4] == win)
    if hpw > 4: return None
    return tfin, nl, len(hits), len(picks), hpw


SEED = None
for s in range(int(os.environ.get("SEED0", "1")), 4000):
    r = score(s)
    if r:
        SEED = s; print("seed", s, "fin/leadchg/hits/picks/winhp", r, flush=True); break
assert SEED is not None
if os.environ.get("DRY"): sys.exit(0)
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
    if kind == "twin":
        for a0, a1, r in caps:
            g, d, n = steel(ctx, a0, a1, 14); w = 14
            ctx.move_to(*(a0 + n * w * .5)); ctx.line_to(*(a1 - d * 14 + n * w)); ctx.line_to(*(a1 + d * 4))
            ctx.line_to(*(a1 - d * 14 - n * w)); ctx.line_to(*(a0 - n * w * .5)); ctx.close_path()
            ctx.set_source(g); ctx.fill_preserve(); ctx.set_source_rgba(.08, .08, .12, 1); ctx.set_line_width(2.5); ctx.stroke()
            ctx.move_to(*(a0 + n * 18)); ctx.line_to(*(a0 - n * 18)); ctx.set_line_width(7); ctx.set_source_rgba(*col, 1); ctx.stroke()
    elif kind in ("spear", "dagger"):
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
    elif kind == "hammer":
        a0, a1, r = caps[0]; g, d, n = steel(ctx, a0, a1, 18)
        ctx.move_to(*a0); ctx.line_to(*a1); ctx.set_line_cap(1); ctx.set_line_width(2 * r + 4)
        ctx.set_source_rgba(.08, .08, .12, 1); ctx.stroke()
        ctx.move_to(*a0); ctx.line_to(*a1); ctx.set_line_width(2 * r - 2); ctx.set_source(g); ctx.stroke(); ctx.set_line_cap(0)
        m = (a0 + a1) / 2; ctx.arc(*m, 7, 0, 2 * math.pi); ctx.set_source_rgba(*col, 1); ctx.fill()
    elif kind == "axe":
        a0, a1, r = caps[0]; g, d, n = steel(ctx, a0, a1, 22)
        m = (a0 + a1) / 2; base = m - n * 12; L = np.linalg.norm(a1 - a0) / 2 + 10
        ctx.move_to(*(base - d * L * .55)); ctx.curve_to(*(base - d * L * 1.1 + n * 30), *(m - d * L * 1.2 + n * 46), *(m - d * L + n * 40))
        ctx.curve_to(*(m - d * L * .3 + n * 56), *(m + d * L * .3 + n * 56), *(m + d * L + n * 40))
        ctx.curve_to(*(m + d * L * 1.2 + n * 46), *(base + d * L * 1.1 + n * 30), *(base + d * L * .55)); ctx.close_path()
        ctx.set_source(g); ctx.fill_preserve(); ctx.set_source_rgba(.08, .08, .12, 1); ctx.set_line_width(3); ctx.stroke()
        ctx.arc(*base, 8, 0, 2 * math.pi); ctx.set_source_rgba(*col, 1); ctx.fill()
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
    o = -d * {"spear": 150, "dagger": 85, "flail": 105, "scythe": 120, "hammer": 110, "twin": 0, "axe": 120}[kind]
    draw_tool(ctx, kind, o, a, 0, o + d * (BR + 110), (1, .82, .3))
    ctx.restore()
    text(ctx, NAME[kind], p[0], p[1] - 52, 24, (1, .85, .35, 1), True, 2)


TFIN0 = score(SEED)[0]
SLO_A, SLO_S, SLOW = TFIN0 - .6, .75, .25
EXTRA = SLO_S / SLOW - SLO_S
END_S = TFIN0 + 5.0; END = END_S + EXTRA
TFIN, EV, REC = sim(SEED, record=True, tend=END_S + .1)
TKO = TFIN
HITS = [e for e in EV if e[1] == "hit"]; KOS = [e for e in EV if e[1] == "ko"]; PICKS = [e for e in EV if e[1] == "pick" and e[0] <= TFIN]
DROPEV = [e for e in EV if e[1] == "drop"]
OUTT = {e[2]: e[0] for e in KOS}
WIN = [i for i in range(NB) if i not in OUTT][0]
WK = REC[int(TFIN / DT)][5][WIN]; START_K = START[WIN]
NLC, LCT = lead_changes(EV)
print("winner", CN[WIN], "start", START_K, "won with", WK, "leadchg", NLC, "fin", round(TFIN, 2), "hits", len(HITS), "picks", len(PICKS), "video", round(END, 1))


def v2s(v):
    if v < SLO_A: return v
    if v < SLO_A + SLO_S / SLOW: return SLO_A + (v - SLO_A) * SLOW
    return v - EXTRA


def s2v(s):
    if s < SLO_A: return s
    if s < SLO_A + SLO_S: return SLO_A + (s - SLO_A) / SLOW
    return s + EXTRA


syn = Synth(END)
PENT = [0, 3, 5, 7, 10]
for k, e in enumerate(EV):
    t, kind, i, p = e[0], e[1], e[2], e[3]; tv = s2v(t)
    if tv >= END - .05: continue
    pan = float((p[0] - 540) / 500) * .7
    if kind == "hit":
        syn.kick(tv, .85); syn.pluck(tv, (55, 50, 52)[i] + PENT[k % 5] + 12, .6, pan, .5)
    elif kind == "clang":
        syn.bell(tv, 90, .4, pan, .5); syn.bell(tv, 97, .22, pan, .3)
    elif kind == "wall":
        syn.mallet(tv, 43 + PENT[k % 5], .08, pan, .22)
    elif kind == "drop":
        for m, dt in [(76, 0), (79, .07), (83, .14)]: syn.bell(tv + dt, m, .3, pan, .6)
    elif kind == "pick":
        for m, dt in [(67, 0), (74, .06), (79, .12)]: syn.pluck(tv + dt, m, .5, pan, .4)
    elif kind == "ko":
        syn.kick(tv, 1.0); syn.kick(tv + .12, .7)
        ch = [(45, .9), (52, .7), (57, .6), (60, .5), (64, .5), (69, .35)] if e[5] == NB - 1 else [(50, .7), (57, .5), (62, .4)]
        for m, vv in ch: syn.bell(tv + .05, m, vv, 0, 3.2 if e[5] == NB - 1 else 1.4)
syn.pad(0, [45, 52, 57], s2v(TFIN), .035)
syn.pad(s2v(SLO_A), [33, 40], SLO_S / SLOW, .06)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .25)

rng = np.random.default_rng(3)
PART = []; SCAR = []
for e in EV:
    t, kind, i, p = e[0], e[1], e[2], e[3]
    if kind in ("hit", "ko"):
        col = COL[e[4]] if kind == "hit" else COL[i]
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


def crown(ctx, x, y, s, a=1.0):
    ctx.move_to(x - 26 * s, y); ctx.line_to(x - 30 * s, y - 26 * s); ctx.line_to(x - 13 * s, y - 12 * s); ctx.line_to(x, y - 32 * s)
    ctx.line_to(x + 13 * s, y - 12 * s); ctx.line_to(x + 30 * s, y - 26 * s); ctx.line_to(x + 26 * s, y); ctx.close_path()
    ctx.set_source_rgba(1, .82, .25, a); ctx.fill_preserve(); ctx.set_source_rgba(.25, .15, .02, a); ctx.set_line_width(3); ctx.stroke()


def hp3(ctx, i, hp, kd, t, out):
    cx = (290, 790)[i]; col = COL[i]; w, g = 36, 6; x = cx - (HP0 * (w + g) - g) / 2; y = 250
    a = .35 if out else 1
    pulse = (0 < hp <= 2) and (math.sin(t * 12) > 0)
    for k in range(HP0):
        ctx.rectangle(x + k * (w + g), y, w, 22)
        if k < hp: ctx.set_source_rgba(*((1, 1, 1) if pulse else col), a); ctx.fill()
        else: ctx.set_source_rgba(1, 1, 1, .1); ctx.fill()
    text(ctx, CN[i], cx, y - 52, 36, (*col, a), True, 3)
    text(ctx, "OUT" if out else NAME[kd], cx, y - 14, 26, (1, 1, 1, .85 * a), True, 2)
    if i in CHAMP0: crown(ctx, cx + 78, y - 60, .6, a)
    text(ctx, REC_[i], cx, y + 56, 22, (1, 1, 1, .5 * a))


NREC = len(REC)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
for f in range(int(END * FPS)):
    v = f / FPS; t = v2s(v); k = min(NREC - 1, int(round(t / DT)))
    pos, ang, lvl, hp, fl, kd, its = REC[k]
    ctx = vid.ctx()
    shake = 0.0
    for e in HITS:
        if 0 <= t - e[0] < .18: shake += 14 * (1 - (t - e[0]) / .18) * math.sin(t * 110)
    for e in KOS:
        if 0 <= t - e[0] < .4: shake += 24 * (1 - (t - e[0]) / .4) * math.sin(t * 90)
    ctx.translate(shake, 0)
    rrect(ctx, X0, Y0, X1, Y1, 34)
    g = cairo.RadialGradient(540, 960, 80, 540, 960, 800)
    g.add_color_stop_rgb(0, .13, .135, .17); g.add_color_stop_rgb(1, .065, .07, .09)
    ctx.set_source(g); ctx.fill()
    ctx.save(); rrect(ctx, X0, Y0, X1, Y1, 34); ctx.clip()
    for gx in np.arange(X0, X1, 100): ctx.move_to(gx, Y0); ctx.line_to(gx, Y1)
    for gy in np.arange(Y0, Y1, 100): ctx.move_to(X0, gy); ctx.line_to(X1, gy)
    ctx.set_source_rgba(1, 1, 1, .03); ctx.set_line_width(2); ctx.stroke()
    for ts, q, r, col in SCAR:
        if t >= ts: ctx.arc(*q, r, 0, 2 * math.pi); ctx.set_source_rgba(*col, .22); ctx.fill()
    for kind, q in its: draw_item(ctx, kind, q, t)
    live = [i for i in range(NB) if not (i in OUTT and t > OUTT[i])]
    for i in live:
        draw_tool(ctx, kd[i], pos[i], ang[i], lvl[i], fl[i], COL[i], shadow=True)
        ctx.arc(pos[i][0] + 9, pos[i][1] + 13, BR, 0, 2 * math.pi); ctx.set_source_rgba(0, 0, 0, .35); ctx.fill()
    for i in live:
        for back, al in [(.06, .10), (.04, .14), (.02, .2)]:
            kk = max(0, k - int(back / DT)); q = REC[kk][0][i]
            ctx.arc(*q, BR * (1 - back * 2), 0, 2 * math.pi); ctx.set_source_rgba(*COL[i], al); ctx.fill()
    for tp, pp, vv, col, life in PART:
        dt = t - tp
        if 0 <= dt < life:
            q = pp + vv * dt * (1 - dt / (2 * life))
            ctx.arc(*q, 7 * (1 - dt / life) + 2, 0, 2 * math.pi); ctx.set_source_rgba(*col, 1 - dt / life); ctx.fill()
    for i in live:
        col = COL[i]
        draw_tool(ctx, kd[i], pos[i], ang[i], lvl[i], fl[i], col)
        flsh = any(0 <= t - e[0] < .10 and e[4] == i for e in HITS)
        hurt = any(0 <= t - e[0] < .25 and e[4] == i for e in HITS)
        if hp[i] <= 2:
            pr = BR + 10 + 8 * (.5 + .5 * math.sin(t * 12))
            ctx.arc(*pos[i], pr, 0, 2 * math.pi); ctx.set_source_rgba(1, .25, .25, .45); ctx.set_line_width(4); ctx.stroke()
        gg = cairo.RadialGradient(pos[i][0] - 14, pos[i][1] - 18, 4, pos[i][0], pos[i][1], BR)
        c2 = (1, 1, 1) if flsh else col
        gg.add_color_stop_rgb(0, min(1, c2[0] + .35), min(1, c2[1] + .35), min(1, c2[2] + .35)); gg.add_color_stop_rgb(1, c2[0] * .75, c2[1] * .75, c2[2] * .75)
        ctx.arc(*pos[i], BR, 0, 2 * math.pi); ctx.set_source(gg); ctx.fill_preserve()
        ctx.set_source_rgba(.06, .06, .1, 1); ctx.set_line_width(4); ctx.stroke()
        others = [j for j in live if j != i]
        if others:
            j = min(others, key=lambda j: np.linalg.norm(pos[j] - pos[i])); o = pos[j] - pos[i]; o = o / (np.linalg.norm(o) + 1e-9)
        else: o = np.zeros(2)
        draw_face(ctx, pos[i], hp[i] + 1, hurt, o)
        if i in CHAMP0 or (t > TFIN and i == WIN): crown(ctx, pos[i][0], pos[i][1] - BR - 4, .75)
    for e in HITS:
        dt = t - e[0]
        if 0 <= dt < .35:
            ctx.arc(*e[3], BR + 200 * dt, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .8 * (1 - dt / .35)); ctx.set_line_width(9 * (1 - dt / .35) + 1); ctx.stroke()
        if 0 <= dt < .8:
            text(ctx, "-1", e[3][0] + 60, e[3][1] - 70 - 110 * dt, 56, (*COL[e[4]], 1 - dt / .8), True)
            ap = pos[e[2]]
            text(ctx, UPG[e[5]], ap[0], ap[1] - BR - 40 - 60 * dt, 30, (1, .85, .3, 1 - dt / .8), True, 2)
    ctx.restore()
    rrect(ctx, X0, Y0, X1, Y1, 34); ctx.set_source_rgba(1, 1, 1, .75); ctx.set_line_width(5); ctx.stroke()
    ctx.identity_matrix()
    text(ctx, "CAN THE CHAMPION MAKE IT 3?", 540, 70, 44, (1, 1, 1, 1), True, 3)
    text(ctx, "GREEN (2 wins) vs NEW CHALLENGER ORANGE (AXE)", 540, 118, 30, (1, .8, .3, 1), True, 3)
    for i in range(NB): hp3(ctx, i, hp[i], kd[i], t, i in OUTT and t > OUTT[i])
    text(ctx, "weapons drop mid-fight · grab one to swap", 540, 1680, 28, (1, 1, 1, .6))
    banners = [(e[0], "WEAPON DROP!", (1, .85, .3)) for e in DROPEV] + \
              [(e[0], f"{CN[e[2]]} GRABS THE {NAME[e[4]]}!", COL[e[2]]) for e in PICKS] + \
              [(tl + .02, f"LEAD CHANGE: {CN[L]} AHEAD!", COL[L]) for tl, L in LCT]
    last = [b for b in banners if 0 <= t - b[0] < 1.1 and t < TFIN]
    ko1 = KOS[0]
    if NB > 2 and 0 <= t - ko1[0] < 2.2:
        dt = t - ko1[0]; a = min(1, dt / .12, (2.2 - dt) / .3); sc = 1 + .25 * max(0, 1 - dt / .15)
        text(ctx, f"{CN[ko1[2]]} IS OUT!", 540, 520, int(96 * sc), (*COL[ko1[2]], a), True, 4)
        text(ctx, "1 OUT · 2 LEFT", 540, 600, 54, (1, 1, 1, a), True, 3)
    elif last:
        tb, s, c = max(last, key=lambda b: b[0]); dt = t - tb
        a = min(1, dt / .12, (1.1 - dt) / .25); sc = 1 + .25 * max(0, 1 - dt / .15)
        text(ctx, s, 540, 520, int((84 if len(s) < 16 else 62) * sc), (*c, a), True, 4)
    if SLO_A <= t < TFIN:
        text(ctx, "FINAL BLOW…", 540, 1520, 44, (1, 1, 1, .8), True, 4)
    if TFIN + .15 <= t < TFIN + 2.1:
        text(ctx, f"{CN[WIN]} WINS!", 540, 960, 110, (*COL[WIN], min(1, (t - TFIN - .15) / .2)), True, 4)
    if t >= TFIN + 2.1:
        a = min(1, (t - TFIN - 2.1) / .4)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .96 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 470, 32, (1, 1, 1, .6 * a), False, 6)
        crown(ctx, 540, 610, 2.0, a)
        text(ctx, f"{CN[WIN]} IS CHAMPION", 540, 720, 92, (*COL[WIN], a), True, 3)
        streak = {0: "3 wins in a row (Ep128, Ep129, Ep130)", 1: "the challenger ends GREEN's 2-win streak"}[WIN]
        text(ctx, streak, 540, 800, 36, (1, .85, .35, a), True, 2)
        wp = sum(1 for e in PICKS if e[2] == WIN)
        sub = f"started with the {NAME[START_K]}" + (f", won with the {NAME[WK]}" if WK != START_K else (f", swapped {wp}x, won with the {NAME[WK]} again" if wp else ", kept it to the end"))
        text(ctx, sub, 540, 860, 32, (1, 1, 1, .85 * a))
        text(ctx, f"{hp[WIN]} HP left · {len(HITS)} hits · {len(PICKS)} weapon swaps", 540, 908, 30, (1, 1, 1, .7 * a))
        text(ctx, f"NEXT DUEL: {CN[WIN]} DEFENDS THE CROWN", 540, 1040, 46, (1, .8, .3, a), True, 2)
        text(ctx, "against a new challenger", 540, 1094, 32, (1, 1, 1, .8 * a))
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1220, 54, (1, .8, .3, a), True, 3)
        text(ctx, "to see if the champion holds", 540, 1280, 32, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "winner", CN[WIN], WK, "fin", round(TFIN, 2), "video", round(END, 1))
