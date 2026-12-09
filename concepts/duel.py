"""TOOL DUEL (exp_duel, D58 experiment, 2026-12-09; Kolya's live reference: a weapon-ball battle reel).
usage: EP=N A=blade B=spikes ROUND="SEMI-FINAL 1" NEXT="..." python3 -B duel.py OUT.mp4
Two balls bounce in a round arena (no gravity, constant speed). Each carries one TOOL that spins around it.
Tool touches the other ball -> 1 damage (HP 10) and the tool UPGRADES (blade longer, +1 spike, bigger hammer head,
faster saw). Tool hits tool -> CLANG, both reverse spin. First to 0 loses. Plain simulation: we pick the seed BEFORE
rendering only so the fight lasts ~20-29 s (never by winner); the result is shown as it happens.
Genre reference: weapon-ball battles (Earclacks, TikTok, 2025; knowyourmeme.com/memes/weapon-ball-battles-earclacks).
Own look (flat geometric, no faces, no hearts), own tools (no firearms), own synth sound. Nothing copied."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
TA, TB = os.environ.get("A", "blade"), os.environ.get("B", "spikes")
ROUND = os.environ.get("ROUND", ""); NEXT = os.environ.get("NEXT", "")
C = np.array([540.0, 1040.0]); AR = 525.0; BR = 80.0; SPD = 720.0; K = 1.45; HP0 = int(os.environ.get("HP", "16"))
DT = 1 / 600; END = 33.0; TMIN, TMAX = float(os.environ.get("TMIN", "20")), float(os.environ.get("TMAX", "28.5"))
COL = {0: (1.0, .32, .30), 1: (.25, .62, 1.0)}
NAME = {"blade": "BLADE", "spikes": "SPIKES", "hammer": "HAMMER", "saw": "SAW"}
RULE = {"blade": "+ longer every hit", "spikes": "+1 spike every hit", "hammer": "+ bigger head every hit", "saw": "+ faster every hit"}


def tool_segments(kind, pos, ang, lvl):
    """list of (p0, p1, radius) capsules that deal damage."""
    segs = []
    if kind == "blade":
        L = K * (70 + 16 * lvl)
        d = np.array([math.cos(ang), math.sin(ang)])
        segs.append((pos + d * (BR + 4), pos + d * (BR + 4 + L), 9))
    elif kind == "spikes":
        n = 2 + lvl
        for i in range(n):
            a = ang + 2 * math.pi * i / n
            d = np.array([math.cos(a), math.sin(a)])
            segs.append((pos + d * BR, pos + d * (BR + 48), 8))
    elif kind == "hammer":
        d = np.array([math.cos(ang), math.sin(ang)])
        hr = K * (22 + 5 * lvl)
        h = pos + d * (BR + 90 + hr * .5)
        segs.append((h, h, hr))
    elif kind == "saw":
        d = np.array([math.cos(ang), math.sin(ang)])
        h = pos + d * (BR + 80)
        segs.append((h, h, 39))
    return segs


def handle(kind, pos, ang, lvl):  # non-damaging arm for hammer/saw (drawn only)
    d = np.array([math.cos(ang), math.sin(ang)])
    if kind == "hammer": return pos + d * BR, pos + d * (BR + 90)
    if kind == "saw": return pos + d * BR, pos + d * (BR + 80)
    return None


def seg_dist(p, a, b):
    ab = b - a; L2 = ab @ ab
    u = 0 if L2 == 0 else max(0, min(1, (p - a) @ ab / L2))
    return np.linalg.norm(p - (a + u * ab))


def seg_seg(a0, a1, b0, b1):
    return min(seg_dist(a0, b0, b1), seg_dist(a1, b0, b1), seg_dist(b0, a0, a1), seg_dist(b1, a0, a1))


def spin_rate(kind, lvl):
    base = {"blade": 4.2, "spikes": 3.2, "hammer": 3.6, "saw": 3.8}[kind]
    return base + (0.45 * lvl if kind == "saw" else 0)


def sim(seed, record=False):
    rng = np.random.default_rng(seed)
    kinds = [TA, TB]
    pos = [C + np.array([-95.0, -30.0]) + rng.normal(0, 15, 2), C + np.array([95.0, 30.0]) + rng.normal(0, 15, 2)]
    vel = []
    for i in range(2):
        a = rng.uniform(0, 2 * math.pi); vel.append(np.array([math.cos(a), math.sin(a)]) * SPD)
    ang = [rng.uniform(0, 2 * math.pi) for _ in range(2)]
    sdir = [1, -1]
    lvl = [0, 0]; hp = [HP0, HP0]; cool = [0.0, 0.0]; clcool = 0.0
    t = 0.0; ev = []; traj = []; fstep = int(round(1 / (FPS * DT))); step = 0
    lead = []
    while t < END:
        for i in range(2):
            if hp[i] <= 0: continue
            pos[i] = pos[i] + vel[i] * DT
            r = pos[i] - C; dn = np.linalg.norm(r)
            if dn > AR - BR:
                n = r / dn; pos[i] = C + n * (AR - BR)
                if vel[i] @ n > 0:
                    vel[i] = vel[i] - 2 * (vel[i] @ n) * n
                    ev.append((t, "wall", i, pos[i].copy()))
            ang[i] += sdir[i] * spin_rate(kinds[i], lvl[i]) * DT
        if hp[0] > 0 and hp[1] > 0:
            d = pos[1] - pos[0]; dn = np.linalg.norm(d)
            if dn < 2 * BR:  # ball-ball elastic (equal mass)
                n = d / dn; rv = (vel[1] - vel[0]) @ n
                if rv < 0:
                    vel[0] = vel[0] + rv * n; vel[1] = vel[1] - rv * n
                ov = 2 * BR - dn; pos[0] -= n * ov / 2; pos[1] += n * ov / 2
            sa = [tool_segments(kinds[i], pos[i], ang[i], lvl[i]) for i in range(2)]
            # tool vs tool clang
            if clcool <= 0:
                for a0, a1, ra in sa[0]:
                    hitc = False
                    for b0, b1, rb in sa[1]:
                        if seg_seg(a0, a1, b0, b1) < ra + rb:
                            hitc = True; break
                    if hitc:
                        sdir = [-sdir[0], -sdir[1]]; clcool = .25
                        ev.append((t, "clang", -1, (a1 + b1) / 2)); break
            # tool vs ball
            for i in range(2):
                j = 1 - i
                if cool[i] > 0: continue
                for a0, a1, ra in sa[i]:
                    if seg_dist(pos[j], a0, a1) < BR + ra:
                        hp[j] -= 1; lvl[i] += 1; cool[i] = .45
                        n = pos[j] - pos[i]; n = n / (np.linalg.norm(n) + 1e-9)
                        kb = 1.6 if kinds[i] == "hammer" else 1.0
                        vel[j] = n * SPD * kb; vel[i] = -n * SPD
                        ev.append((t, "hit", i, pos[j].copy()))
                        lead.append(hp[0] - hp[1])
                        if hp[j] <= 0: ev.append((t, "ko", j, pos[j].copy()))
                        break
            # keep speed constant-ish
            for i in range(2):
                s = np.linalg.norm(vel[i]); vel[i] = vel[i] / s * max(SPD, s * .995)
        cool = [max(0, c - DT) for c in cool]; clcool -= DT
        if record and step % fstep == 0:
            traj.append((t, [p.copy() for p in pos], list(ang), list(lvl), list(hp)))
        step += 1; t += DT
        if not record and min(hp) <= 0: return t, ev, lead
        if not record and t > TMAX: return None, ev, lead
    ko = [e for e in ev if e[1] == "ko"]
    return (ko[0][0] if ko else None), ev, traj


def score(seed):
    tko, ev, lead = sim(seed)
    if tko is None or not (TMIN < tko < TMAX): return None
    hits = [e for e in ev if e[1] == "hit"]
    if not hits or hits[0][0] > 0.4 or sum(h[0] < 3.0 for h in hits) < 3: return None          # first hit inside the first ~second (hook)
    if not (any(l > 0 for l in lead) and any(l < 0 for l in lead)): return None   # lead changes at least once
    gaps = np.diff([0] + [h[0] for h in hits])
    if gaps.max() > 5.0: return None
    return tko


SEED = None
for s in range(int(os.environ.get("SEED0", "1")), 3000):
    r = score(s)
    if r:
        SEED = s; print("seed", s, "ko", round(r, 2), flush=True); break
assert SEED is not None
TKO, EV, TRAJ = sim(SEED, record=True)
HITS = [e for e in EV if e[1] == "hit"]; KO = [e for e in EV if e[1] == "ko"][0]
WIN = 1 - KO[2]; WK = [TA, TB][WIN]
print("winner", WK, "ko", round(TKO, 2), "hits", len(HITS), "clangs", sum(e[1] == "clang" for e in EV))

# ---- audio (own synth)
syn = Synth(END)
PENT = [0, 3, 5, 7, 10]
for k, (t, kind, i, p) in enumerate(EV):
    pan = float((p[0] - 540) / AR) * .7
    if kind == "hit":
        syn.kick(t, .8); syn.pluck(t, (57 if i == 0 else 52) + PENT[k % 5] + 12, .55, pan, .5)
    elif kind == "clang":
        syn.bell(t, 88, .35, pan, .5); syn.bell(t, 95, .2, pan, .3)
    elif kind == "wall":
        syn.mallet(t, 45 + PENT[k % 5], .18, pan, .3)
    elif kind == "ko":
        syn.kick(t, 1.0)
        for m, vv in [(45, .9), (52, .7), (57, .6), (60, .5), (64, .5), (69, .35)]: syn.bell(t + .05, m, vv, 0, 3.0)
syn.pad(0, [45, 52, 57], TKO, .03)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)

# ---- particles
rng = np.random.default_rng(3)
PART = []
for t, kind, i, p in EV:
    if kind in ("hit", "ko"):
        col = COL[1 - i] if kind == "hit" else COL[i]
        nn = 45 if kind == "hit" else 160
        for _ in range(nn):
            a = rng.uniform(0, 2 * math.pi); v = rng.uniform(150, 650 if kind == "hit" else 900)
            PART.append((t, p.copy(), np.array([math.cos(a), math.sin(a)]) * v, col, 1.0 if kind == "ko" else .6))
    if kind == "clang":
        for _ in range(14):
            a = rng.uniform(0, 2 * math.pi); v = rng.uniform(200, 600)
            PART.append((t, np.array(p, float), np.array([math.cos(a), math.sin(a)]) * v, (1, .9, .5), .35))


def draw_tool(ctx, kind, pos, ang, lvl, col):
    h = handle(kind, pos, ang, lvl)
    if h is not None:
        ctx.move_to(*h[0]); ctx.line_to(*h[1]); ctx.set_line_cap(1); ctx.set_line_width(14); ctx.set_source_rgba(.35, .22, .12, 1); ctx.stroke()
        ctx.set_line_cap(0)
    segs = tool_segments(kind, pos, ang, lvl)
    if kind == "blade":
        a0, a1, r = segs[0]; d = (a1 - a0) / (np.linalg.norm(a1 - a0) + 1e-9); nrm = np.array([-d[1], d[0]])
        w = 17
        # glow
        for gw, ga in [(46, .10), (30, .18)]:
            ctx.move_to(*a0); ctx.line_to(*a1); ctx.set_line_width(gw); ctx.set_line_cap(1); ctx.set_source_rgba(*col, ga); ctx.stroke()
        ctx.set_line_cap(0)
        ctx.move_to(*(a0 + nrm * w)); ctx.line_to(*(a1 - d * 30 + nrm * w * .8)); ctx.line_to(*(a1 + d * 6))
        ctx.line_to(*(a1 - d * 30 - nrm * w * .8)); ctx.line_to(*(a0 - nrm * w)); ctx.close_path()
        g = cairo.LinearGradient(*(a0 + nrm * w), *(a0 - nrm * w))
        g.add_color_stop_rgb(0, .97, .98, 1); g.add_color_stop_rgb(.5, .78, .82, .9); g.add_color_stop_rgb(1, .55, .6, .7)
        ctx.set_source(g); ctx.fill_preserve(); ctx.set_source_rgba(.1, .1, .14, 1); ctx.set_line_width(3); ctx.stroke()
        # guard
        ctx.move_to(*(a0 + nrm * 30)); ctx.line_to(*(a0 - nrm * 30)); ctx.set_line_width(12); ctx.set_source_rgba(.95, .75, .25, 1); ctx.stroke()
    elif kind == "spikes":
        for a0, a1, r in segs:
            d = (a1 - a0) / (np.linalg.norm(a1 - a0) + 1e-9); nrm = np.array([-d[1], d[0]])
            ctx.move_to(*(a0 - d * 6 + nrm * 17)); ctx.line_to(*(a1 + d * 4)); ctx.line_to(*(a0 - d * 6 - nrm * 17)); ctx.close_path()
            g = cairo.LinearGradient(*(a0 + nrm * 17), *(a0 - nrm * 17))
            g.add_color_stop_rgb(0, .97, .98, 1); g.add_color_stop_rgb(1, .5, .55, .65)
            ctx.set_source(g); ctx.fill_preserve(); ctx.set_source_rgba(.1, .1, .14, 1); ctx.set_line_width(3); ctx.stroke()
    elif kind == "hammer":
        a0, a1, r = segs[0]
        ctx.arc(*a0, r, 0, 2 * math.pi); ctx.set_source_rgba(.55, .58, .65, 1); ctx.fill_preserve()
        ctx.set_source_rgba(.1, .1, .14, 1); ctx.set_line_width(4); ctx.stroke()
        ctx.arc(*a0, r * .6, 0, 2 * math.pi); ctx.set_source_rgba(*col, .9); ctx.fill()
    elif kind == "saw":
        a0, a1, r = segs[0]; n = 12
        for k in range(n):
            a = ang * 6 + 2 * math.pi * k / n
            ctx.move_to(a0[0] + r * .75 * math.cos(a), a0[1] + r * .75 * math.sin(a))
            ctx.line_to(a0[0] + r * 1.3 * math.cos(a + .2), a0[1] + r * 1.3 * math.sin(a + .2))
            ctx.line_to(a0[0] + r * .75 * math.cos(a + .5), a0[1] + r * .75 * math.sin(a + .5))
        ctx.set_source_rgba(.92, .94, 1, 1); ctx.fill()
        ctx.arc(*a0, r * .8, 0, 2 * math.pi); ctx.set_source_rgba(.7, .72, .8, 1); ctx.fill()
        ctx.arc(*a0, 9, 0, 2 * math.pi); ctx.set_source_rgba(*col, 1); ctx.fill()


def draw_face(ctx, p, hp, hurt, toward):
    """own simple face: brows + eyes looking at the opponent; X eyes for 0.2 s after a hit."""
    lx = toward * 7
    for sx in (-1, 1):
        ex, ey = p[0] + sx * 27, p[1] - 12
        if hurt:
            for dd in (1, -1):
                ctx.move_to(ex - 9, ey - 9 * dd); ctx.line_to(ex + 9, ey + 9 * dd)
            ctx.set_source_rgba(.06, .06, .1, 1); ctx.set_line_width(5); ctx.stroke()
        else:
            ctx.arc(ex, ey, 16, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
            ctx.arc(ex + lx[0], ey + lx[1], 6.5, 0, 2 * math.pi); ctx.set_source_rgba(.06, .06, .1, 1); ctx.fill()
            # brows: angry when healthy, worried when low
            tilt = 8 if hp > 4 else -8
            ctx.move_to(ex - 14 * sx, ey - 22 - tilt * .5); ctx.line_to(ex + 12 * sx, ey - 22 + tilt * .5)
            ctx.set_source_rgba(.06, .06, .1, 1); ctx.set_line_width(5); ctx.stroke()


def hp_bar(ctx, x, y, hp, col, name, rule, right):
    w = int(540 / HP0) - 6; g = 6
    for k in range(HP0):
        xx = (x - (k + 1) * (w + g) + g) if right else (x + k * (w + g))
        ctx.rectangle(xx, y, w, 26)
        if k < hp: ctx.set_source_rgba(*col, 1); ctx.fill()
        else: ctx.set_source_rgba(1, 1, 1, .12); ctx.fill()
    tx = x - (HP0 // 2) * (w + g) if right else x + (HP0 // 2) * (w + g)
    text(ctx, name, tx, y - 16, 44, (*col, 1), True, 3)
    text(ctx, rule, tx, y + 56, 24, (1, 1, 1, .6))


VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
for f, (t, pos, ang, lvl, hp) in enumerate(TRAJ[: int(END * FPS)]):
    ctx = vid.ctx()
    shake = 0.0
    for e in HITS:
        if 0 <= t - e[0] < .18: shake += 16 * (1 - (t - e[0]) / .18) * math.sin(t * 110)
    if 0 <= t - TKO < .4: shake += 22 * (1 - (t - TKO) / .4) * math.sin(t * 90)
    ctx.translate(shake, 0)
    # arena
    ctx.arc(*C, AR + 10, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .05); ctx.fill()
    ctx.arc(*C, AR, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .85); ctx.set_line_width(6); ctx.stroke()
    for k in range(-4, 5):
        ctx.move_to(C[0] + k * 95, C[1] - AR); ctx.line_to(C[0] + k * 95, C[1] + AR)
    ctx.set_source_rgba(1, 1, 1, .025); ctx.set_line_width(2); ctx.stroke()
    # particles
    for tp, p0, v, col, life in PART:
        dt = t - tp
        if 0 <= dt < life:
            q = p0 + v * dt * (1 - dt / (2 * life))
            ctx.arc(*q, 8 * (1 - dt / life) + 2, 0, 2 * math.pi); ctx.set_source_rgba(*col, 1 - dt / life); ctx.fill()
    ctx.save(); ctx.arc(*C, AR - 3, 0, 2 * math.pi); ctx.clip()
    for i in range(2):
        if hp[i] <= 0 and t > TKO: continue
        col = COL[i]
        draw_tool(ctx, [TA, TB][i], pos[i], ang[i], lvl[i], col)
        fl = any(0 <= t - e[0] < .10 and e[2] == 1 - i for e in HITS)
        hurt = any(0 <= t - e[0] < .25 and e[2] == 1 - i for e in HITS)
        g = cairo.RadialGradient(pos[i][0] - 20, pos[i][1] - 25, 5, pos[i][0], pos[i][1], BR)
        c2 = (1, 1, 1) if fl else col
        g.add_color_stop_rgb(0, min(1, c2[0] + .35), min(1, c2[1] + .35), min(1, c2[2] + .35)); g.add_color_stop_rgb(1, c2[0] * .8, c2[1] * .8, c2[2] * .8)
        ctx.arc(*pos[i], BR, 0, 2 * math.pi); ctx.set_source(g); ctx.fill_preserve()
        ctx.set_source_rgba(.06, .06, .1, 1); ctx.set_line_width(5); ctx.stroke()
        o = pos[1 - i] - pos[i]; o = o / (np.linalg.norm(o) + 1e-9)
        draw_face(ctx, pos[i], hp[i], hurt, o)
        text(ctx, str(hp[i]), pos[i][0], pos[i][1] + 52, 34, (.06, .06, .1, .9), True)
    ctx.restore()
    for e in HITS:
        dt = t - e[0]
        if 0 <= dt < .35:
            ctx.arc(*e[3], BR + 220 * dt, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .8 * (1 - dt / .35)); ctx.set_line_width(10 * (1 - dt / .35) + 1); ctx.stroke()
        if 0 <= dt < .8:
            text(ctx, "-1", e[3][0] + 70, e[3][1] - 80 - 120 * dt, 64, (*COL[1 - e[2]], 1 - dt / .8), True)
    ctx.identity_matrix()
    # header
    if ROUND: text(ctx, ROUND, 540, 150, 26, (1, .76, .2, .95), True, 6)
    text(ctx, f"{NAME[TA]} vs {NAME[TB]} — WHO WINS?", 540, 215, 52, (1, 1, 1, 1), True, 1)
    hp_bar(ctx, 270, 350, hp[0], COL[0], NAME[TA], RULE[TA], False)
    hp_bar(ctx, 810, 1640, hp[1], COL[1], NAME[TB], RULE[TB], True)
    if 12.5 < t < 15.5 and t < TKO - 1:
        a = min(1, (t - 12.5) / .3, (15.5 - t) / .3)
        text(ctx, "FOLLOW: THE WINNER GOES TO THE FINAL" if NEXT else "FOLLOW FOR THE NEXT DUEL", 540, 262, 26, (1, .76, .2, .9 * a), True, 3)
    if TKO + .15 <= t < TKO + 1.9:
        text(ctx, f"{NAME[WK]} WINS!", 540, 1090, 110, (*COL[WIN], min(1, (t - TKO - .15) / .2)), True, 4)
    if t >= TKO + 1.9:
        a = min(1, (t - TKO - 1.9) / .4)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}" + (f" · {ROUND}" if ROUND else ""), 540, 620, 32, (1, 1, 1, .6 * a), False, 6)
        text(ctx, f"{NAME[WK]} WINS", 540, 790, 96, (*COL[WIN], a), True, 3)
        text(ctx, f"{hp[WIN]} HP left · {len(HITS)} hits · {TKO:.1f} s", 540, 870, 38, (1, 1, 1, .8 * a))
        if NEXT: text(ctx, NEXT, 540, 1040, 44, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1130, 52, (1, .76, .2, a), True, 3)
        text(ctx, "to see the next duel" if NEXT else "a new physics experiment every few hours", 540, 1190, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "winner", WK, "ko", round(TKO, 2))
