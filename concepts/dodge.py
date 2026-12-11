"""AI LEARNS TO DODGE (exp_dodge, reel 1+, started 2026-12-11 15:47 slot; D60/D64 pitch, D53 silence = yes).
A faceless soft blob at the bottom of the screen has to dodge falling blocks. Its brain is a tiny neural network
(13 inputs -> 12 tanh -> 1 speed) trained by plain neuro-evolution (no tricks): a population is simulated on
the same block rain, the best survive, mutate, repeat. Training runs first, numerically, with fixed seeds;
then we show the best blob of GEN 1, GEN MID and GEN LAST on ONE fresh test rain (TEST seed fixed before the render)
-- whatever happens is shown as is. Own graphics, own synthesized sound.
Reference (mechanism, not look): AI Warehouse 'AI Learns to Dodge' youtube.com/shorts/LXosuQEOLn0 ~11.8M (vidIQ).
usage: EP=N GENS=200 SPEED=1.0 NEXT="..." python3 -B dodge.py OUT.mp4
  LOAD=path.npz  continues training from a saved population (next reels: same AI keeps training)
"""
import math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
GENS = int(os.environ.get("GENS", "200")); SPEED = float(os.environ.get("SPEED", "1.0"))
NEXT = os.environ.get("NEXT", "NEXT: FASTER RAIN — SAME AI")
TEST = int(os.environ.get("TEST", "7")); MIDG = int(os.environ.get("MIDG", "25"))
SHOWMAX = float(os.environ.get("SHOWMAX", "11.0"))
POP, HID, NIN, NB = 128, 12, 13, 4
X0, X1, YTOP, YB = 70.0, 1010.0, 520.0, 1500.0   # field, blob centre y
BR, VMAX = 40.0, 1000.0
DT = 1 / 30
PRE = float(os.environ.get("PRE", "0"))  # rain pre-roll (s): blocks already falling at t=0


def rain(seed, T):
    """block stream: list of (t_spawn, x_centre, half_w, half_h, vy). Speeds/rates scale with SPEED and ramp up."""
    rng = np.random.default_rng(seed); out = []; t = -PRE
    while t < T:
        k = min(1.0, max(0.0, t) / 20)
        hw = rng.uniform(50, 100); x = rng.uniform(X0 + hw, X1 - hw)
        out.append((t, x, hw, 34.0, SPEED * (520 + 300 * k) * rng.uniform(.9, 1.15)))
        t += rng.uniform(.45, .75) * (1 - .3 * k) / SPEED
    return np.array(out)


def sim(Wt, seed, T=30.0, record=False):
    """simulate P agents (weights batch) on one rain. returns survival times (P,) and optional trace for agent 0."""
    W1, b1, W2, b2 = Wt; P = W1.shape[0]
    R = rain(seed, T); n = len(R)
    ax = np.full(P, 540.0); alive = np.ones(P, bool); tdead = np.full(P, T)
    trace = []; steps = int(T / DT)
    for s in range(steps):
        t = s * DT
        act = R[:, 0] <= t
        by = YTOP - 40 + (t - R[:, 0]) * R[:, 4]
        on = act & (by < YB + 120)
        # nearest NB blocks above/at blob level (same for every agent: blob y is fixed)
        idx = np.where(on & (by - R[:, 3] < YB + BR))[0]
        idx = idx[np.argsort(-by[idx])][:NB]
        feats = [ax[:, None] / 540 - 1]
        for j in range(NB):
            if j < len(idx):
                i = idx[j]
                feats += [((R[i, 1] - ax) / 540)[:, None], np.full((P, 1), (YB - by[i]) / R[i, 4]),
                          np.full((P, 1), R[i, 2] / 120)]
            else:
                feats += [np.zeros((P, 1)), np.full((P, 1), 1.2), np.zeros((P, 1))]
        Xn = np.hstack(feats)
        hdn = np.tanh(np.einsum("pi,pih->ph", Xn, W1) + b1)
        v = np.tanh(np.einsum("ph,ph->p", hdn, W2) + b2)
        ax = np.where(alive, np.clip(ax + v * VMAX * DT, X0 + BR, X1 - BR), ax)
        # collision: circle vs rect
        hit = np.zeros(P, bool)
        for i in idx:
            dx = np.maximum(np.abs(ax - R[i, 1]) - R[i, 2], 0); dy = max(abs(YB - by[i]) - R[i, 3], 0)
            hit |= dx * dx + dy * dy < BR * BR
        newd = alive & hit; tdead[newd] = t; alive &= ~hit
        if record:
            trace.append((t, float(ax[0]), bool(alive[0]), [(R[i, 1], by[i], R[i, 2], R[i, 3]) for i in np.where(on)[0]],
                          float(v[0]), ax.copy(), alive.copy(), v.copy()))
            if P == 1 and not alive[0] and t > tdead[0] + 1.2: break
        elif not alive.any():
            break
    return tdead, trace


def init(rng):
    return [rng.normal(0, .8, (POP, NIN, HID)), rng.normal(0, .3, (POP, HID)), rng.normal(0, .8, (POP, HID)), rng.normal(0, .3, POP)]


def take(Wt, i): return [w[i:i + 1].copy() for w in Wt]


rng = np.random.default_rng(int(os.environ.get("SEED", "11")))
Wt = [np.load(os.environ["LOAD"])[k] for k in ("W1", "b1", "W2", "b2")] if os.environ.get("LOAD") else init(rng)
G0 = int(os.environ.get("G0", "0"))
WFIRST = init(np.random.default_rng(int(os.environ["FIRSTSEED"]))) if os.environ.get("FIRSTSEED") else [w.copy() for w in Wt]
best = {}; hist = []; t0 = time.time()
for g in range(1, GENS + 1):
    seeds = [1000 + k for k in range(int(os.environ.get('NSEED', '8')))]
    fit = np.mean([sim(Wt, s, 30.0)[0] for s in seeds], 0)
    o = np.argsort(-fit); hist.append(float(fit[o[0]]))
    if (G0 + g) in (G0 + 1, G0 + MIDG, G0 + GENS): best[G0 + g] = take(Wt, o[0])
    el = o[:12]; ch = rng.choice(el, POP - 12)
    Wt = [np.concatenate([w[el], w[ch] + rng.normal(0, .25, w[ch].shape) * (rng.random(w[ch].shape) < .3)]) for w in Wt]
    if g % 10 == 0 or g == 1: print("gen", G0 + g, "best", round(hist[-1], 2), "t", round(time.time() - t0), flush=True)
Wt_last = [w.copy() for w in Wt]
np.savez(OUT[:-4] + "_pop.npz", W1=Wt[0], b1=Wt[1], W2=Wt[2], b2=Wt[3])
GS = sorted(best)
RUNS = []
for g in GS:
    td, tr = sim(best[g], TEST, SHOWMAX + 2, record=True)
    RUNS.append(dict(g=g, td=float(td[0]), tr=tr))
print("test survival", [(r["g"], round(r["td"], 2)) for r in RUNS], flush=True)
if os.environ.get("DRY"): sys.exit()
if os.environ.get("SPLIT"):
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dodge_split.py")).read()); sys.exit()

# ------------------------------------------------------------------ timeline
SEG = []; t = 0.0
for k, r in enumerate(RUNS):
    if k: SEG.append(("card", t, t + .7, k)); t += .7
    died = r["td"] < SHOWMAX
    L = (r["td"] + 1.0) if died else SHOWMAX
    SEG.append(("run", t, t + L, k)); t += L
TEND = t; END = TEND + 3.2
syn = Synth(END + 1)
syn.pad(0, [45, 52, 57, 64], END, .07)
for kind, a, b, k in SEG:
    if kind == "card": syn.bell(a, 76 + 2 * k, .5); continue
    r = RUNS[k]; lastn = 0
    for fr in r["tr"]:
        if a + fr[0] > b: break
        nb = len(fr[3])
        if nb > lastn and fr[2]: syn.mallet(a + fr[0], [64, 67, 69, 71, 74][nb % 5], .18, (fr[1] - 540) / 600)
        lastn = nb
    if r["td"] < SHOWMAX: syn.kick(a + r["td"], .9); syn.pluck(a + r["td"], 40, .5)
    else: syn.bell(b - .2, 81, .6)
syn.bell(TEND + .2, 69, .5); syn.bell(TEND + .5, 76, .45)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .2)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
GCOL = [(1, .35, .3), (1, .76, .2), (.4, 1, .5)]


def blob(ctx, x, y, alive, t, dt_dead, col, vx):
    if alive:
        sq = .08 * math.sin(t * 14); sx, sy = 1 + sq + .1 * abs(vx), 1 - sq - .05 * abs(vx)
    else:
        u = min(1, dt_dead / .12); sx, sy = 1 + 1.1 * u, 1 - .72 * u; y = y + BR * .72 * u
    ctx.save(); ctx.translate(x, y); ctx.scale(sx, sy)
    ctx.set_source_rgba(*col, .25); ctx.arc(0, 0, BR * 1.5, 0, 6.3); ctx.fill()
    ctx.set_source_rgba(*col, 1); ctx.arc(0, 0, BR, 0, 6.3); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, .35); ctx.arc(-BR * .35, -BR * .35, BR * .28, 0, 6.3); ctx.fill()
    ctx.restore()


def field(ctx):
    ctx.set_source_rgba(1, 1, 1, .05); ctx.rectangle(X0, YTOP - 60, X1 - X0, YB + BR + 20 - YTOP + 60); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, .25); ctx.set_line_width(4)
    ctx.move_to(X0, YB + BR + 2); ctx.line_to(X1, YB + BR + 2); ctx.stroke()


def gen_strip(ctx, upto):
    for k, r in enumerate(RUNS):
        x = 540 + (k - 1) * 300; on = k <= upto
        ctx.set_source_rgba(*GCOL[k], .9 if on else .2); ctx.rectangle(x - 130, 1640, 260, 120); ctx.fill()
        text(ctx, f"GEN {r['g']}", x, 1690, 40, (.05, .05, .08, 1 if on else .4), True, 2)
        if on and k < upto or (on and k == upto and done_now[0]):
            s = f"{r['td']:.1f} s" if r["td"] < SHOWMAX else f"{SHOWMAX:.0f} s+"
            text(ctx, s, x, 1740, 36, (.05, .05, .08, 1), True)


done_now = [False]
for f in range(int(END * FPS)):
    t = f / FPS; ctx = vid.ctx()
    cur = SEG[-1]
    for sg in SEG:
        if sg[1] <= t < sg[2]: cur = sg; break
    kind, a, b, k = cur; r = RUNS[k]
    field(ctx)
    if kind == "run" or t >= TEND:
        tt = min(t - a, b - a) if t < TEND else b - a
        fi = min(len(r["tr"]) - 1, int(tt * FPS)); fr = r["tr"][fi]
        ctx.save(); ctx.rectangle(X0, YTOP - 60, X1 - X0, YB + BR + 22 - YTOP + 60); ctx.clip()
        for (bx, by, hw, hh) in fr[3]:
            ctx.set_source_rgba(.85, .88, .95, .95); ctx.rectangle(bx - hw, by - hh, 2 * hw, 2 * hh); ctx.fill()
            ctx.set_source_rgba(.5, .55, .7, 1); ctx.rectangle(bx - hw, by + hh - 10, 2 * hw, 10); ctx.fill()
        ctx.restore()
        dead = r["td"] < SHOWMAX and tt >= r["td"]
        done_now[0] = dead or (r["td"] >= SHOWMAX and tt >= SHOWMAX - .3)
        blob(ctx, fr[1], YB, not dead, t, tt - r["td"], GCOL[k], fr[4])
        # live timer
        shown = min(tt, r["td"]) if r["td"] < SHOWMAX else tt
        text(ctx, f"GEN {r['g']}", 540, 430, 58, (*GCOL[k], 1), True, 4)
        text(ctx, f"ALIVE {shown:4.1f} s", 540, 500, 44, (1, 1, 1, .9), True, 2)
        if dead:
            dd = tt - r["td"]; s = 1 + .3 * max(0, 1 - dd / .15)
            text(ctx, "SQUASHED!", 540, 1000, int(120 * s), (1, .35, .3, min(1, dd / .08)), True, 4)
        elif r["td"] >= SHOWMAX and tt > SHOWMAX - 1.6:
            text(ctx, "STILL ALIVE", 540, 1000, 110, (.4, 1, .5, min(1, (tt - SHOWMAX + 1.6) / .2)), True, 4)
        gen_strip(ctx, k)
    else:
        prev = RUNS[k - 1]; fr = prev["tr"][-1]
        gen_strip(ctx, k - 1)
        u = (t - a) / (b - a); al = min(1, u / .15, (1 - u) / .15)
        ctx.set_source_rgba(0, 0, 0, .6 * al); ctx.paint()
        text(ctx, f"{r['g'] - RUNS[k - 1]['g']} GENERATIONS LATER", 540, 900, 52, (1, 1, 1, al), True, 3)
        text(ctx, f"GEN {r['g']}", 540, 1010, 96, (*GCOL[k], al), True, 4)
    text(ctx, "AI LEARNS TO DODGE", 540, 220, 76, (1, 1, 1, 1), True, 3)
    text(ctx, "same 8 rains for every generation", 540, 290, 38, (1, .76, .2, .9))
    if t >= TEND + .3:
        al = min(1, (t - TEND - .3) / .4)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * al); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * al), False, 8)
        text(ctx, "GEN " + " → ".join(str(x["g"]) for x in RUNS), 540, 740, 64, (1, 1, 1, al), True, 2)
        text(ctx, "  →  ".join((f"{x['td']:.1f} s" if x["td"] < SHOWMAX else f"{SHOWMAX:.0f} s+") for x in RUNS),
             540, 830, 54, (.4, 1, .5, al), True, 2)
        text(ctx, "a tiny neural net trained by evolution", 540, 900, 36, (1, 1, 1, .8 * al))
        text(ctx, NEXT, 540, 1040, 50, (1, .76, .2, al), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1130, 52, (1, .76, .2, al), True, 3)
        text(ctx, "to watch it keep learning", 540, 1190, 34, (1, 1, 1, .75 * al))
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), [(x["g"], round(x["td"], 2)) for x in RUNS])
