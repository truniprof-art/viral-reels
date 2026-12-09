"""WEAPON DUEL v4 (exp_duel, rebuilt 2026-12-09 after Kolya's notes on v3: 'straight-line, no intrigue, flat, no soul;
the reference had different weapons, a bigger battlefield, smaller balls').
usage: EP=N A=spear B=dagger NEXT="NEXT DUEL: FLAIL vs SCYTHE" python3 -B duel2.py OUT.mp4
Changes vs duel.py: big rectangular arena (whole frame), small balls (BR 46), weapons with OPPOSITE strengths
(SPEAR = reach, grows longer per hit; DAGGER = short but spins faster per hit; FLAIL = swinging head on a chain, grows
heavier; SCYTHE = curved wide blade, slow), real lead changes, floor scars that stay, trails, shadows, LEAD CHANGE
banner, low-HP heartbeat, slow-motion on the final blow. Plain simulation: the seed is picked BEFORE rendering for
length and for a close fight (lead changes, winner low on HP) -- never for which weapon wins; the result is shown as is.
Own look, own synth sound, no firearms. Genre reference: weapon-ball battles (Earclacks, 2025)."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
TA, TB = os.environ.get("A", "spear"), os.environ.get("B", "dagger")
NEXT = os.environ.get("NEXT", "")
X0, X1, Y0, Y1 = 40.0, 1040.0, 300.0, 1590.0
BR = 46.0; SPD = 640.0; HP0 = int(os.environ.get("HP", "7"))
KB = float(os.environ.get("KB", "0.8")); STEER = float(os.environ.get("STEER", "1600")); GRAVY = float(os.environ.get("GRAVY", "1400"))
DT = 1 / 600; TMIN, TMAX = 15.5, 25.5
COL = {0: (1.0, .36, .30), 1: (.28, .66, 1.0)}
NAME = {"spear": "SPEAR", "dagger": "DAGGER", "flail": "FLAIL", "scythe": "SCYTHE"}
RULE = {"spear": "long reach · +longer every hit", "dagger": "short · spins FASTER every hit",
        "flail": "swinging head · +heavier every hit", "scythe": "wide curved blade · slow"}
UPG = {"spear": "+REACH", "dagger": "+SPEED", "flail": "+WEIGHT", "scythe": "+EDGE"}
SUB = {("spear", "dagger"): "REACH vs SPEED — WHO WINS?"}.get((TA, TB), "WHO WINS?")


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
    pos = [np.array([540.0 - 150, 900.0]) + rng.normal(0, 30, 2), np.array([540.0 + 150, 980.0]) + rng.normal(0, 30, 2)]
    vel = []
    for i in range(2):
        a = rng.uniform(0, 2 * math.pi); vel.append(np.array([math.cos(a), math.sin(a)]) * SPD)
    ang = [rng.uniform(0, 2 * math.pi) for _ in range(2)]
    fl = [pos[i] + np.array([math.cos(ang[i]), math.sin(ang[i])]) * (BR + 110) for i in range(2)]
    flv = [np.zeros(2), np.zeros(2)]
    sdir = [1, -1]; lvl = [0, 0]; hp = [HP0, HP0]; cool = [0.0, 0.0]; clcool = 0.0
    t = 0.0; ev = []; rec = []
    while t < tend:
        for i in range(2):
            if hp[i] <= 0: continue
            pos[i] = pos[i] + vel[i] * DT
            for ax, lo, hi in ((0, X0 + BR, X1 - BR), (1, Y0 + BR, Y1 - BR)):
                if pos[i][ax] < lo or pos[i][ax] > hi:
                    pos[i][ax] = min(hi, max(lo, pos[i][ax]))
                    if (pos[i][ax] - (lo + hi) / 2) * vel[i][ax] > 0:
                        vel[i][ax] *= -1; ev.append((t, "wall", i, pos[i].copy()))
            ang[i] += sdir[i] * spin_rate(kinds[i], lvl[i]) * DT
            if kinds[i] == "flail":   # head on a spring-chain, dragged by a spinning anchor
                L = BR + 110; tgt = pos[i] + np.array([math.cos(ang[i]), math.sin(ang[i])]) * L
                flv[i] = flv[i] + ((tgt - fl[i]) * 60 - flv[i] * 4) * DT; fl[i] = fl[i] + flv[i] * DT
                r = fl[i] - pos[i]; rn = np.linalg.norm(r)
                if rn > L: fl[i] = pos[i] + r / rn * L
        if hp[0] > 0 and hp[1] > 0:
            dd = pos[1] - pos[0]; dn = np.linalg.norm(dd)
            if dn < 2 * BR:
                n = dd / dn; rv = (vel[1] - vel[0]) @ n
                if rv < 0: vel[0] = vel[0] + rv * n; vel[1] = vel[1] - rv * n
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
                        vel[j] = n * SPD * KB; vel[i] = -n * SPD * KB
                        ev.append((t, "hit", i, pos[j].copy(), hp[0] - hp[1]))
                        if hp[j] <= 0: ev.append((t, "ko", j, pos[j].copy()))
                        break
            for i in range(2):   # each ball hunts the other (steering), speed kept ~constant
                dd = pos[1 - i] - pos[i]; vel[i] = vel[i] + dd / (np.linalg.norm(dd) + 1e-9) * STEER * DT + np.array([0, GRAVY * DT])
                s = np.linalg.norm(vel[i]); vel[i] = vel[i] / s * max(SPD, s * .996)
        cool = [max(0, c - DT) for c in cool]; clcool -= DT
        if record: rec.append((pos[0].copy(), pos[1].copy(), ang[0], ang[1], lvl[0], lvl[1], hp[0], hp[1], fl[0].copy(), fl[1].copy()))
        t += DT
        if min(hp) <= 0 and not record: break
        if not record and t > TMAX: break
        if record and min(hp) <= 0 and t > tend: break
    ko = [e for e in ev if e[1] == "ko"]
    return (ko[0][0] if ko else None), ev, rec


def score(seed):
    tko, ev, _ = sim(seed)
    if tko is None or not (TMIN < tko < TMAX): return None
    hits = [e for e in ev if e[1] == "hit"]
    if hits[0][0] > 1.0 or sum(h[0] < 4 for h in hits) < 2: return None
    sg = [np.sign(h[4]) for h in hits if h[4] != 0]
    flips = sum(1 for a, b in zip(sg, sg[1:]) if a != b)
    if flips < 2: return None
    hpw = abs(hits[-1][4])
    if hpw > 3: return None
    if max(np.diff([0] + [h[0] for h in hits])) > 4.0: return None
    return tko, flips, hpw


SEED = None
for s in range(int(os.environ.get("SEED0", "1")), 4000):
    r = score(s)
    if r:
        SEED = s; print("seed", s, "ko/flips/winner_hp", r, flush=True); break
assert SEED is not None
TKO0 = score(SEED)[0]
SLO_A, SLO_S, SLOW = TKO0 - .6, .75, .25          # sim interval [A, A+S] is played at 0.25x
EXTRA = SLO_S / SLOW - SLO_S
END_S = TKO0 + 4.6; END = END_S + EXTRA
TKO, EV, REC = sim(SEED, record=True, tend=END_S + .1)
HITS = [e for e in EV if e[1] == "hit"]; KO = [e for e in EV if e[1] == "ko"][0]
WIN = 1 - KO[2]; WK = [TA, TB][WIN]
print("winner", WK, "ko", round(TKO, 2), "hits", len(HITS), "clangs", sum(e[1] == "clang" for e in EV), "video", round(END, 1))


def v2s(v):
    if v < SLO_A: return v
    if v < SLO_A + SLO_S / SLOW: return SLO_A + (v - SLO_A) * SLOW
    return v - EXTRA


def s2v(s):
    if s < SLO_A: return s
    if s < SLO_A + SLO_S: return SLO_A + (s - SLO_A) / SLOW
    return s + EXTRA


# lead changes (for banners) and max deficit of the winner
LEADCH = []; prev = 0; deficit = 0
for h in HITS:
    l = h[4]
    if l != 0 and prev != 0 and np.sign(l) != np.sign(prev): LEADCH.append(h[0])
    if l != 0: prev = l
    deficit = max(deficit, -l if WIN == 0 else l)

# ---- audio (own synth), timed on the VIDEO clock
syn = Synth(END)
PENT = [0, 3, 5, 7, 10]
for k, e in enumerate(EV):
    t, kind, i, p = e[0], e[1], e[2], e[3]; tv = s2v(t)
    pan = float((p[0] - 540) / 500) * .7
    if kind == "hit":
        syn.kick(tv, .85); syn.pluck(tv, (55 if i == 0 else 50) + PENT[k % 5] + 12, .6, pan, .5)
    elif kind == "clang":
        syn.bell(tv, 90, .4, pan, .5); syn.bell(tv, 97, .22, pan, .3)
    elif kind == "wall":
        syn.mallet(tv, 43 + PENT[k % 5], .12, pan, .25)
    elif kind == "ko":
        syn.kick(tv, 1.0); syn.kick(tv + .12, .7)
        for m, vv in [(45, .9), (52, .7), (57, .6), (60, .5), (64, .5), (69, .35)]: syn.bell(tv + .05, m, vv, 0, 3.2)
for tl in LEADCH:
    for m, dt in [(64, 0), (67, .08), (72, .16)]: syn.bell(s2v(tl) + dt, m, .35, 0, .8)
# heartbeat while someone is on <=3 HP (until KO)
low_t = next((h[0] for h in HITS if min(HP0 - sum(1 for x in HITS if x[0] <= h[0] and x[2] == 1),
                                         HP0 - sum(1 for x in HITS if x[0] <= h[0] and x[2] == 0)) <= 3), None)
if low_t:
    tv = s2v(low_t) + .3
    while tv < s2v(TKO) - .1:
        syn.kick(tv, .35); syn.kick(tv + .16, .22); tv += .62
syn.pad(0, [45, 52, 57], s2v(TKO), .035)
syn.pad(s2v(SLO_A), [33, 40], SLO_S / SLOW, .06)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .25)

# ---- particles + floor scars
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
    if kind == "clang":
        for _ in range(16):
            a = rng.uniform(0, 2 * math.pi); v = rng.uniform(250, 700)
            PART.append((t, np.array(p, float), np.array([math.cos(a), math.sin(a)]) * v, (1, .88, .45), .35))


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


def hp_bar(ctx, y, hp, col, name, rule, top, t):
    w = int(600 / HP0) - 6; g = 6; x = 540 - (HP0 * (w + g) - g) / 2
    pulse = (hp <= 3) and (math.sin(t * 12) > 0)
    for k in range(HP0):
        ctx.rectangle(x + k * (w + g), y, w, 24)
        if k < hp: ctx.set_source_rgba(*((1, 1, 1) if pulse else col), 1); ctx.fill()
        else: ctx.set_source_rgba(1, 1, 1, .1); ctx.fill()
    ty = y - 22 if top else y + 62
    text(ctx, f"{name}  {hp}", 540, ty, 40, (*col, 1), True, 3)
    text(ctx, rule, 540, ty + (34 if not top else -40) * (1 if not top else 1), 22, (1, 1, 1, .55))


NREC = len(REC); TR = np.arange(NREC) * DT
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
for f in range(int(END * FPS)):
    v = f / FPS; t = v2s(v); k = min(NREC - 1, int(round(t / DT)))
    p0, p1, a0, a1, l0, l1, h0, h1, f0, f1 = REC[k]
    pos = [p0, p1]; ang = [a0, a1]; lvl = [l0, l1]; hp = [h0, h1]; fl = [f0, f1]
    ctx = vid.ctx()
    shake = 0.0
    for e in HITS:
        if 0 <= t - e[0] < .18: shake += 14 * (1 - (t - e[0]) / .18) * math.sin(t * 110)
    if 0 <= t - TKO < .4: shake += 24 * (1 - (t - TKO) / .4) * math.sin(t * 90)
    ctx.translate(shake, 0)
    # arena floor: vignette + tiles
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
    ctx.arc(540, 945, 140, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .04); ctx.set_line_width(4); ctx.stroke()
    for ts, q, r, col in SCAR:
        if t >= ts:
            ctx.arc(*q, r, 0, 2 * math.pi); ctx.set_source_rgba(*col, .22); ctx.fill()
    # shadows
    for i in range(2):
        if hp[i] <= 0 and t > TKO: continue
        draw_tool(ctx, [TA, TB][i], pos[i], ang[i], lvl[i], fl[i], COL[i], shadow=True)
        ctx.arc(pos[i][0] + 9, pos[i][1] + 13, BR, 0, 2 * math.pi); ctx.set_source_rgba(0, 0, 0, .35); ctx.fill()
    # trails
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
        draw_tool(ctx, [TA, TB][i], pos[i], ang[i], lvl[i], fl[i], col)
        flsh = any(0 <= t - e[0] < .10 and e[2] == 1 - i for e in HITS)
        hurt = any(0 <= t - e[0] < .25 and e[2] == 1 - i for e in HITS)
        if hp[i] <= 3:
            pr = BR + 10 + 8 * (.5 + .5 * math.sin(t * 12))
            ctx.arc(*pos[i], pr, 0, 2 * math.pi); ctx.set_source_rgba(1, .25, .25, .45); ctx.set_line_width(4); ctx.stroke()
        g = cairo.RadialGradient(pos[i][0] - 14, pos[i][1] - 18, 4, pos[i][0], pos[i][1], BR)
        c2 = (1, 1, 1) if flsh else col
        g.add_color_stop_rgb(0, min(1, c2[0] + .35), min(1, c2[1] + .35), min(1, c2[2] + .35)); g.add_color_stop_rgb(1, c2[0] * .75, c2[1] * .75, c2[2] * .75)
        ctx.arc(*pos[i], BR, 0, 2 * math.pi); ctx.set_source(g); ctx.fill_preserve()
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
            text(ctx, UPG[[TA, TB][e[2]]], ap[0], ap[1] - BR - 30 - 60 * dt, 30, (1, .85, .3, 1 - dt / .8), True, 2)
    ctx.restore()
    rrect(ctx, X0, Y0, X1, Y1, 34); ctx.set_source_rgba(1, 1, 1, .75); ctx.set_line_width(5); ctx.stroke()
    ctx.identity_matrix()
    # HUD
    text(ctx, f"{NAME[TA]} vs {NAME[TB]}", 540, 92, 58, (1, 1, 1, 1), True, 3)
    hp_bar(ctx, 228, hp[0], COL[0], NAME[TA], RULE[TA], True, t)
    hp_bar(ctx, 1640, hp[1], COL[1], NAME[TB], RULE[TB], False, t)
    if t < 12.5 or t > 15.5 or t > TKO - 1:
        text(ctx, SUB, 540, 140, 30, (1, .8, .3, 1), True, 3)
    else:
        a = min(1, (t - 12.5) / .3, (15.5 - t) / .3)
        text(ctx, "FOLLOW — A NEW WEAPON DUEL IN EVERY EPISODE", 540, 140, 26, (1, .8, .3, a), True, 2)
    for tl in LEADCH:
        dt = t - tl
        if 0 <= dt < 1.1 and t < TKO:
            a = min(1, dt / .12, (1.1 - dt) / .25); sc = 1 + .25 * max(0, 1 - dt / .15)
            text(ctx, "LEAD CHANGE!", 540, 520, int(84 * sc), (1, .85, .3, a), True, 4)
    if SLO_A <= t < TKO:
        text(ctx, "FINAL BLOW…", 540, 1520, 44, (1, 1, 1, .8), True, 4)
    if TKO + .15 <= t < TKO + 1.9:
        text(ctx, f"{NAME[WK]} WINS!", 540, 960, 104, (*COL[WIN], min(1, (t - TKO - .15) / .2)), True, 4)
    if t >= TKO + 1.9:
        a = min(1, (t - TKO - 1.9) / .4)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .96 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 32, (1, 1, 1, .6 * a), False, 6)
        text(ctx, f"{NAME[WK]} WINS", 540, 760, 100, (*COL[WIN], a), True, 3)
        line = f"{hp[WIN]} HP left · {len(HITS)} hits · {len(LEADCH)} lead changes"
        text(ctx, line, 540, 840, 34, (1, 1, 1, .8 * a))
        if deficit >= 2: text(ctx, f"came back from {deficit} HP down", 540, 895, 34, (1, .85, .3, .9 * a), True)
        if NEXT: text(ctx, NEXT, 540, 1040, 46, (1, .8, .3, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1140, 52, (1, .8, .3, a), True, 3)
        text(ctx, "to see who wins the next duel" if NEXT else "a new physics experiment every few hours", 540, 1200, 32, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "winner", WK, "ko", round(TKO, 2), "video", round(END, 1))
