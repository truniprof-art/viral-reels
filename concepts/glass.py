"""GLASS BRIDGE 50/50 (exp_glass, reel 1+, started 2026-12-16 12:47 slot; D73).
Top view: a bridge of L/R glass panel pairs over a soft foam pit. In every pair ONE panel is weak and breaks.
4 IDENTICAL faceless crash-test dummies (colour + number only) cross one after another. Each new dummy runs over the
panels already proven safe, then guesses. Weak-panel layout AND every pick come from one random seed fixed before
the run (stated on screen). No show look: our dummies, steel bridge, foam pit. Mechanic reference only:
Dolliedeath 'Squid game glass bridge' youtube.com/watch?v=CeAQWtTVg_E 3,456,071 views (vidIQ 12-15).
usage: EP=N SEED=1 ROWS=8 python3 -B glass.py OUT.mp4     (DRY=1 prints the run only)
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
SEED = int(os.environ.get("SEED", "1")); ROWS = int(os.environ.get("ROWS", "8"))
FIRST = os.environ.get("FIRST", "")          # name of the dummy that goes first (survivor of the last reel)
NEXT = os.environ.get("NEXT", "THE SURVIVOR GOES FIRST · BRIDGE +2 PANELS")
HEAD = os.environ.get("HEAD", "WHO MAKES IT ACROSS?")
COLS = [("RED", (.95, .27, .22)), ("BLUE", (.25, .55, 1)), ("YELLOW", (1, .82, .15)), ("GREEN", (.3, .85, .4))]
NAMES = [c[0] for c in COLS]
QUEUE = list(range(4))
if FIRST in NAMES: QUEUE.remove(NAMES.index(FIRST)); QUEUE.insert(0, NAMES.index(FIRST))

rng = np.random.default_rng(SEED)
WEAK = [int(rng.integers(2)) for _ in range(ROWS)]     # 0 = left breaks, 1 = right breaks
HOP, JUMP, FALL, RUN = .42, .62, 1.0, .2
EV = []                                                # (t0, t1, dummy, kind, (r0,c0), (r1,c1))
known = []                                             # safe column per row, proven so far
broken = set(); res = {}; t = 0.0
for d in QUEUE:
    pos = (0, -1)                                      # row 0 = start platform
    for r in range(len(known)):                        # run over proven panels
        EV.append((t, t + RUN, d, "run", pos, (r + 1, known[r]))); t += RUN; pos = (r + 1, known[r])
    if len(known): t += .25
    fell = False
    while pos[0] < ROWS:
        r = pos[0]; c = int(rng.integers(2))
        if c == WEAK[r]:
            EV.append((t, t + JUMP, d, "jump", pos, (r + 1, c))); t += JUMP
            EV.append((t, t + FALL, d, "fall", (r + 1, c), (r + 1, c))); broken.add((r, c))
            known.append(1 - c); res[d] = ("fell", r + 1, t); t += FALL + .15; fell = True; break
        EV.append((t, t + JUMP, d, "jump", pos, (r + 1, c))); t += JUMP; pos = (r + 1, c)
        if r == len(known): known.append(c)
    if not fell:
        EV.append((t, t + HOP + .1, d, "jump", pos, (ROWS + 1, -1))); t += HOP + .1; res[d] = ("across", ROWS + 1, t); t += .1
TEND = t
ACROSS = [d for d in QUEUE if res[d][0] == "across"]
print("seed", SEED, "weak", WEAK, "order", [NAMES[d] for d in QUEUE],
      "result", [(NAMES[d], res[d][0], res[d][1], round(res[d][2], 2)) for d in QUEUE], "end", round(TEND, 2), flush=True)
if os.environ.get("DRY"): sys.exit()

OFF = float(os.environ.get("OFF", "0.3"))              # clip opens mid-jump of dummy #1 (run unchanged)
OEND = TEND - OFF + .6; END = OEND + float(os.environ.get("CARD", "2.8"))
ROWH, PW, PH = 300, 360, 240; CX = [320, 760]
def wpos(rc):
    r, c = rc
    x = 540 if c < 0 else CX[c]
    return x, -r * ROWH

def state(tt):                                          # per dummy: (x, y, scale, rot, phase, mode)
    st = {}
    for d in QUEUE:
        s = None
        evs = [e for e in EV if e[2] == d]
        if tt < evs[0][0]:
            k = QUEUE.index(d); s = (540 + (k - QUEUE.index(QUEUE[0])) * 0, 160 + 150 * (k - len([q for q in QUEUE[:k] if res[q][2] < tt])), 1, 0, 0, "wait")
            # waiting dummies stand in a line on the start platform
            waiting = [q for q in QUEUE if [e for e in EV if e[2] == q][0][0] > tt]
            idx = waiting.index(d); s = (200 + 230 * idx if idx < 4 else 900, 150, .9, 0, 0, "wait")
        else:
            for e in evs:
                if e[0] <= tt < e[1]:
                    u = (tt - e[0]) / (e[1] - e[0]); (x0, y0), (x1, y1) = wpos(e[4]), wpos(e[5])
                    if e[3] == "fall":
                        s = (x0, y0, 1 - .72 * min(1, u * 1.0), u * 4.0, 0, "fall")
                    else:
                        ue = u * u * (3 - 2 * u)
                        s = (x0 + (x1 - x0) * ue, y0 + (y1 - y0) * ue, 1 + (.38 if e[3] == "jump" else .12) * math.sin(math.pi * u), 0, u, e[3])
                    break
            if s is None:
                last = [e for e in evs if e[1] <= tt][-1]; x, y = wpos(last[5])
                if res[d][0] == "fell": s = (x, y, .28, 4.0, 0, "pit")
                else: s = (x + (QUEUE.index(d) - 1.5) * 140 * 0 + ([q for q in ACROSS].index(d) - (len(ACROSS) - 1) / 2) * 190, y - 60, .9, 0, 0, "done")
        st[d] = s
    return st

def active(tt):
    for e in EV:
        if e[0] <= tt < e[1] + .15: return e[2]
    return QUEUE[-1]

# ---------- sound ----------
syn = Synth(END + 1); syn.pad(0, [50, 57, 62, 69], END, .05)
nrng = np.random.default_rng(7)
def shatter(t0, vel=.5):
    n = int(.5 * SR); tt = np.arange(n) / SR
    x = nrng.uniform(-1, 1, n) * np.exp(-tt * 9); x = np.diff(np.concatenate([[0], x]))   # bright noise
    syn._add(t0, vel * 1.6 * x, 0)
    for m in (96, 100, 103, 107): syn.bell(t0 + nrng.uniform(0, .12), m, .12, nrng.uniform(-.6, .6), .5)
for e in EV:
    te = e[0] - OFF
    if te < -0.05: continue
    if e[3] == "jump": syn.mallet(e[1] - OFF, 67 + 2 * min(e[5][0], 9), .4)
    if e[3] == "run": syn.kick(e[1] - OFF, .18)
    if e[3] == "fall": shatter(te, .55); syn.kick(e[1] - OFF - .1, .5)
for d in ACROSS: syn.bell(res[d][2] - OFF, 79, .5); syn.bell(res[d][2] - OFF + .15, 84, .45)
syn.bell(OEND + .2, 72, .4)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)

# ---------- picture ----------
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
BLK = (.07, .07, .09)
frng = np.random.default_rng(3)
FOAM = [(frng.uniform(-200, 1280), frng.uniform(-(ROWS + 6) * ROWH, 900), frng.uniform(40, 70), frng.choice(4)) for _ in range(450)]
FOAMC = [(.95, .55, .2), (.98, .75, .3), (.35, .6, .95), (.9, .35, .45)]
SHARDS = {}
for (r, c) in broken:
    rr = np.random.default_rng(r * 10 + c)
    SHARDS[(r, c)] = [(rr.uniform(-PW / 2, PW / 2), rr.uniform(-PH / 2, PH / 2), rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(24, 60), rr.uniform(0, 6)) for _ in range(26)]
BREAKT = {(e[4][0] - 1, e[4][1]): e[0] for e in EV if e[3] == "fall"}

def draw_dummy(ctx, col, num, x, y, sc, rot, phase, mode):
    ctx.save(); ctx.translate(x, y)
    if mode in ("jump", "run"):                       # shadow on the bridge while airborne
        ctx.save(); ctx.scale(1, .6); ctx.set_source_rgba(0, 0, 0, .25); ctx.arc(14 * (sc - 1) * 3, 30, 60, 0, 6.3); ctx.fill(); ctx.restore()
    ctx.rotate(rot); ctx.scale(sc, sc)
    sw = math.sin(phase * math.pi * 2) * 18 if mode in ("run", "jump") else 0
    for lx, off in ((-22, sw), (22, -sw)):           # legs (top view, stepping)
        ctx.set_source_rgb(*col); ctx.rectangle(lx - 13, 10 + off, 26, 58); ctx.fill()
        ctx.set_source_rgb(*BLK); ctx.set_line_width(4); ctx.rectangle(lx - 13, 10 + off, 26, 58); ctx.stroke()
    for ax, off in ((-62, -sw), (62, sw)):           # arms
        ctx.set_source_rgb(*col); ctx.rectangle(ax - 12, -28 + off, 24, 62); ctx.fill()
        ctx.set_source_rgb(*BLK); ctx.set_line_width(4); ctx.rectangle(ax - 12, -28 + off, 24, 62); ctx.stroke()
    ctx.set_source_rgb(*col); ctx.rectangle(-50, -34, 100, 64); ctx.fill()
    ctx.set_source_rgb(*BLK); ctx.set_line_width(5); ctx.rectangle(-50, -34, 100, 64); ctx.stroke()
    text(ctx, str(num), 0, 16, 46, (*BLK, 1), True)
    ctx.set_source_rgb(*col); ctx.arc(0, -40, 30, 0, 6.3); ctx.fill()
    ctx.set_source_rgb(*BLK); ctx.set_line_width(4); ctx.arc(0, -40, 30, 0, 6.3); ctx.stroke()
    ctx.move_to(0, -40); ctx.arc(0, -40, 30, 0, math.pi / 2); ctx.close_path(); ctx.fill()
    ctx.move_to(0, -40); ctx.arc(0, -40, 30, math.pi, math.pi * 1.5); ctx.close_path(); ctx.fill()
    ctx.restore()

CAM = [None]; ZM = float(os.environ.get('ZM', '1.2'))
NF = int(END * FPS)
for f in range(NF):
    to = f / FPS; tt = min(to, OEND) + OFF
    st = state(tt); a_d = active(tt)
    tx = st[a_d][1]; ty = tx
    CAM[0] = ty if CAM[0] is None else CAM[0] + (ty - CAM[0]) * .12
    ctx = vid.ctx()
    ctx.set_source_rgb(.13, .2, .32); ctx.paint()
    zz = 2.2 if to < 1.0 else (1.2 if to > 2.2 else 2.2 - (to - 1.0) / 1.2)
    wx_ = st[a_d][0] if st[a_d][5] != "pit" else 540
    cxw = 540 + (wx_ - 540) * (zz - 1.2) / 1.0
    ctx.save(); ctx.translate(540, 1080 + 100 * (2.2 - zz)); ctx.scale(zz, zz); ctx.translate(-cxw, -CAM[0])
    for (fx, fy, fs, fc) in FOAM:                      # foam pit far below (parallax 0.7)
        yy = fy + (CAM[0] - 0) * .3
        if -1400 + CAM[0] < yy < 900 + CAM[0]:
            ctx.set_source_rgba(*FOAMC[fc], .22); ctx.rectangle(fx, yy, fs, fs); ctx.fill()
    for (d, s) in st.items():                          # dummies already in the pit (under the bridge)
        if s[5] == "pit": draw_dummy(ctx, COLS[d][1], d + 1, s[0], s[1] + 40, s[2], s[3], 0, "pit")
    for (d, s) in st.items():
        if s[5] == "fall": draw_dummy(ctx, COLS[d][1], d + 1, s[0], s[1], s[2], s[3], 0, "fall")
    # bridge: two side beams + middle beam
    ytop, ybot = -(ROWS + 1) * ROWH - 160, 260
    ctx.set_source_rgb(.55, .58, .64)
    for bx in (CX[0] - PW / 2 - 26, CX[1] + PW / 2 + 6, 540 - 10):
        ctx.rectangle(bx, ytop, 20, ybot - ytop); ctx.fill()
    for r in range(ROWS):
        yy = -(r + 1) * ROWH
        for c in (0, 1):
            x = CX[c]
            if (r, c) in broken and tt >= BREAKT[(r, c)]:
                u = tt - BREAKT[(r, c)]
                ctx.set_source_rgb(.75, .78, .85); ctx.set_line_width(8); ctx.rectangle(x - PW / 2, yy - PH / 2, PW, PH); ctx.stroke()
                if u < 1.2:
                    for (sx, sy, vx, vy, sz, rot) in SHARDS[(r, c)]:
                        k = max(.05, 1 - u * .8); ctx.save(); ctx.translate(x + (sx + vx * 160 * u) * k, yy + (sy + vy * 160 * u) * k)
                        ctx.rotate(rot + u * 5); ctx.scale(k, k); ctx.set_source_rgba(.85, .97, 1, .95 * (1 - u / 1.2))
                        ctx.move_to(-sz, -sz * .4); ctx.line_to(sz, -sz * .6); ctx.line_to(0, sz); ctx.close_path(); ctx.fill(); ctx.restore()
                continue
            ctx.set_source_rgba(.72, .92, 1, .85); ctx.rectangle(x - PW / 2, yy - PH / 2, PW, PH); ctx.fill()
            ctx.set_source_rgba(1, 1, 1, .35); ctx.move_to(x - PW / 2 + 30, yy + PH / 2); ctx.line_to(x - PW / 2 + 110, yy + PH / 2)
            ctx.line_to(x - PW / 2 + 190, yy - PH / 2); ctx.line_to(x - PW / 2 + 110, yy - PH / 2); ctx.close_path(); ctx.fill()
            proven = any(e[3] in ("jump", "run") and e[5] == (r + 1, c) and e[1] <= tt for e in EV) and (r, c) not in broken
            ctx.set_source_rgb(*((.3, .9, .45) if proven else (.75, .78, .85))); ctx.set_line_width(10 if proven else 8)
            ctx.rectangle(x - PW / 2, yy - PH / 2, PW, PH); ctx.stroke()
        text(ctx, str(r + 1), 540, yy + 14, 40, (1, 1, 1, .8), True)
    # platforms
    ctx.set_source_rgb(.3, .32, .38); ctx.rectangle(40, 20, 1000, 260); ctx.fill()
    text(ctx, "START", 540, 260, 44, (1, 1, 1, .7), True, 6)
    yf = -(ROWS + 1) * ROWH
    ctx.set_source_rgb(.2, .55, .3); ctx.rectangle(40, yf - 200, 1000, 260); ctx.fill()
    text(ctx, "FINISH", 540, yf - 120, 60, (1, 1, 1, .95), True, 8)
    for (d, s) in sorted(st.items(), key=lambda z: z[1][2]):
        if s[5] not in ("pit", "fall"): draw_dummy(ctx, COLS[d][1], d + 1, s[0], s[1], s[2], s[3], s[4], s[5])
    ctx.restore()
    # HUD
    ctx.set_source_rgba(.04, .05, .08, .82); ctx.rectangle(0, 0, 1080, 390); ctx.fill()
    text(ctx, "1 PANEL IN EACH PAIR BREAKS", 540, 120, 44, (1, .8, .3, 1), True, 2)
    text(ctx, HEAD, 540, 210, 80, (1, 1, 1, 1), True, 2)
    for j, d in enumerate(QUEUE):
        x = 150 + j * 260; r_ = res[d]; done = r_[2] <= tt
        lab = ("FELL" if r_[0] == "fell" else "ACROSS") if done else NAMES[d]
        ctx.set_source_rgba(*COLS[d][1], .3 if (done and r_[0] == "fell") else 1); ctx.rectangle(x - 115, 270, 230, 80); ctx.fill()
        if d == a_d and not done: ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(6); ctx.rectangle(x - 115, 270, 230, 80); ctx.stroke()
        text(ctx, lab, x, 325, 38, (1, 1, 1, .6) if (done and r_[0] == "fell") else (*BLK, 1), True)
    left = sum(1 for d in QUEUE if not (res[d][0] == "fell" and res[d][2] <= tt))
    ctx.set_source_rgba(.04, .05, .08, .7); ctx.rectangle(0, 1700, 1080, 220); ctx.fill()
    text(ctx, f"{left} OF 4 STILL IN", 540, 1835, 110, (1, 1, 1, .95), True, 3)
    for d in QUEUE:                                    # banners
        u = tt - res[d][2]
        if 0 <= u < 1.3:
            a = min(1, u / .08) * (1 - u / 1.3)
            ctx.set_source_rgba(.04, .05, .08, .8 * a); ctx.rectangle(0, 1460, 1080, 150); ctx.fill()
            msg = f"{NAMES[d]} FELL AT JUMP {res[d][1]}!" if res[d][0] == "fell" else f"{NAMES[d]} MADE IT ACROSS!"
            text(ctx, msg, 540, 1565, 78, (*COLS[d][1], a), True, 3)
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 580, 34, (1, 1, 1, .6 * a), False, 8)
        if not ACROSS:
            text(ctx, "NOBODY MADE IT", 540, 740, 100, (1, 1, 1, a), True, 2)
        elif len(ACROSS) == 1:
            text(ctx, f"{NAMES[ACROSS[0]]} MADE IT", 540, 740, 100, (*COLS[ACROSS[0]][1], a), True, 2)
        else:
            text(ctx, " + ".join(NAMES[d] for d in ACROSS) + " MADE IT", 540, 740, 70, (1, .82, .15, a), True, 2)
        text(ctx, f"4 identical dummies · {ROWS} pairs · seed {SEED} · one plain run", 540, 850, 36, (1, 1, 1, .8 * a))
        text(ctx, f"NEXT: {NEXT}", 540, 960, 40, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1070, 58, (1, .76, .2, a), True, 3)
        text(ctx, "to see the next crossing", 540, 1135, 34, (1, 1, 1, .75 * a))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "across", [NAMES[d] for d in ACROSS])
