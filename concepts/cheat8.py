"""exp_cheat reel 8 (2026-12-19 09:47 slot, D77): keeps Ep177's promise 'TOWER V3 vs THE HEAVY CART'. One full-frame lane (known-loser V1
lane dropped). TOWER V3 = STEPPED BASE (rows 1-4 are NCOL+4 wide, rows 5-8 NCOL+2 wide, rest NCOL) — upgrade fixed BEFORE any run.
Same cart CM 100 CV 800. Goal on screen: BEAT 4.2 s (V2's time in Ep177). Rule: down = top brick below 50% of height.
--- original header of cheat7 follows ---
exp_cheat reel 7 (2026-12-18 15:47 slot): keeps Ep176's promise 'NEXT: TOWER V2 vs THE WINNER (heavy cart)'. D76(2): the tower
becomes the hero, one visible upgrade per reel vs the reigning wrecker. TOP = TOWER V1 (the same 4x20 tower as Ep165-176),
BOTTOM = TOWER V2 = same tower + WIDE BASE (bottom WB rows are NCOL+2 bricks wide). Both hit by THE SAME heavy cart (CM 100 CV 800,
Ep176's winner) at the base, same distance from each tower's left face, same start time. Upgrade chosen BEFORE any run, no tuning.
Rule (fixed before the run): a tower is DOWN when its highest brick is below 50% of its height; V2 wins if it is down later than V1
or still up at contact+LIM. One plain run (SEED 1). usage: ROWS=20 NCOL=4 LIM=6 SLOW=.6 EP=N python3 -B cheat7.py OUT.mp4
"""
import math, os, sys
import numpy as np
import pymunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *

OUT = os.path.abspath(sys.argv[1]); EP = os.environ.get("EP", "")
SEED = int(os.environ.get("SEED", "1")); ROWS = int(os.environ.get("ROWS", "14"))
BWD, BHT, NCOL = 60.0, 36.0, int(os.environ.get("NCOL", "4"))                      # brick size, bricks per even row
TW = BWD * NCOL; TH = BHT * ROWS; TX = 0.0          # tower spans x -TW/2..TW/2, ground y = 0 (up = negative)
BALLM = float(os.environ.get("BALLM", "40")); ROPE = float(os.environ.get("ROPE", "620")); ANG0 = float(os.environ.get("ANG0", "70"))
RAMV = float(os.environ.get("RAMV", "700")); RAMIN = float(os.environ.get("RAMIN", "100"))  # ram speed, how deep it punches
THR = float(os.environ.get("THR", ".5")); LIM = float(os.environ.get("LIM", "12")); DT = 1 / 240
rng = np.random.default_rng(SEED)
JIT = [(float(rng.uniform(-.4, .4))) for _ in range(400)]  # same tiny placement jitter in BOTH towers (seeded)

WB = int(os.environ.get("WB", "4"))
def tower(sp, wide=False):
    bricks = []; j = 0
    for r in range(ROWS):
        y = -BHT * (r + .5)
        nc = (NCOL + 4 if r < WB else NCOL + 2 if r < 2 * WB else NCOL) if wide else NCOL; tw = BWD * nc
        if r % 2 == 0: xs = [(-tw / 2 + BWD * (i + .5), BWD) for i in range(nc)]
        else: xs = [(-tw / 2 + BWD / 4, BWD / 2)] + [(-tw / 2 + BWD * (i + 1), BWD) for i in range(nc - 1)] + [(tw / 2 - BWD / 4, BWD / 2)]
        for (x, w) in xs:
            m = w * BHT / 1000.0
            b = pymunk.Body(m, pymunk.moment_for_box(m, (w - 1, BHT - 1))); b.position = (TX + x + JIT[j], y); j += 1
            s = pymunk.Poly.create_box(b, (w - 1, BHT - 1), .5); s.friction = float(os.environ.get("FR", ".5")); s.elasticity = .05; sp.add(b, s)
            bricks.append((b, w, r))
    return bricks

def space():
    sp = pymunk.Space(); sp.gravity = (0, 900); sp.iterations = 40
    g = pymunk.Segment(sp.static_body, (-3000, 0), (3000, 0), 2); g.friction = .9; sp.add(g)
    return sp

def height(bricks):
    top = 0.0
    for (b, w, r) in bricks:
        bb = None
        for s in b.shapes: bb = s.bb
        top = min(top, bb.top if False else bb.bottom)   # pymunk y-down: smallest y = highest point
    return -top

CM = float(os.environ.get("CM", "100")); CV = float(os.environ.get("CV", "800")); CW_, CH_ = 170.0, 70.0; DIST = 300.0
TC = 0.6   # contact time (same for both: same distance, same speed, same start)
def run(wide):
    sp = space(); br = tower(sp, wide)
    for s_ in [sh for (b_, _, _) in br for sh in b_.shapes]: s_.collision_type = 8
    left = -TW / 2 - (2 * BWD if wide else 0)
    bb_ = pymunk.Body(CM, pymunk.moment_for_box(CM, (CW_, CH_))); bbs = pymunk.Poly.create_box(bb_, (CW_, CH_), 2); bbs.friction = .02; bbs.elasticity = .1; bbs.collision_type = 7
    bx0 = left - CW_ / 2 - 1 - DIST; bb_.position = (bx0, -CH_ / 2 - 14)
    TS = TC - DIST / CV; added = False; hit = [None]; t = [0.0]
    def _h(arb, s2, d):
        if hit[0] is None: hit[0] = t[0]
        return True
    try: sp.on_collision(7, 8, begin=_h)
    except AttributeError:
        hb = sp.add_collision_handler(7, 8); hb.begin = _h
    F = []
    while t[0] < TC + LIM + 1.5:
        for _ in range(8):
            if not added and t[0] >= TS:
                bb_.velocity = (CV, 0); sp.add(bb_, bbs); added = True
            sp.step(DT); t[0] += DT
        F.append((t[0], [(tuple(b.position), b.angle) for (b, _, _) in br], (tuple(bb_.position) if added else (bx0, -CH_ / 2 - 14), bb_.angle), height(br)))
    print("contact", wide, hit[0] and round(hit[0], 3))
    return F, br
FB, brB = run(True); FA, brA = FB, brB
H0 = FB[0][3]
RW, RH = 0, 0

def flat_time(F):
    for (t, _, _, h) in F:
        if t > TC and h < THR * H0: return t - TC
    return None
fA, fB = flat_time(FA), flat_time(FB)
endA = FA[min(len(FA) - 1, int((TC + LIM) * 30))][3]; endB = FB[min(len(FB) - 1, int((TC + LIM) * 30))][3]
GOAL = 4.2
WIN = "CHEAT" if (fB is None or fB > GOAL) else "NORMAL"
# CHEAT = V2 wins (down later or still up), NORMAL = V2 does no better than V1
print("H0", round(H0), "contact", round(TC, 2), "flatA", fA and round(fA, 2), "flatB", fB and round(fB, 2),
      "endA%", round(100 * endA / H0), "endB%", round(100 * endB / H0), "WIN", WIN, flush=True)
if os.environ.get("DRY"): sys.exit()

# ---------------------------------------------------------------- render
SL = float(os.environ.get("SLOW", "1"))   # playback speed (0.6 = slow-mo, labelled on screen; sim unchanged)
OFF = TC - float(os.environ.get("LEAD", "0"))          # clip opens with both already moving, just before contact
fin = [x for x in (fA, fB) if x is not None]
OEND = (TC + (max(fin) + 1.0 if len(fin) == 2 else LIM) - OFF) / SL
END = OEND + float(os.environ.get("CARD", "2.6"))
syn = Synth(END + 1); syn.pad(0, [43, 50, 55, 62], END, .05)
syn.kick(max(0, (TC - OFF) / SL), .9); syn.kick(max(0, (TC - OFF) / SL) + .03, .7)
prevA = prevB = H0
for i in range(0, min(len(FA), len(FB))):
    t = (FA[i][0] - OFF) / SL
    if t < 0 or t > OEND: continue
    if prevA - FA[i][3] > 40: syn.mallet(t, 50 + int(8 * FA[i][3] / H0), .35, -.4); prevA = FA[i][3]
    if prevB - FB[i][3] > 40: syn.mallet(t, 55 + int(8 * FB[i][3] / H0), .35, .4); prevB = FB[i][3]
for f, pan in ((fA, -.3), (fB, .3)):
    if f is not None and (f + TC - OFF) / SL < OEND: syn.bell((f + TC - OFF) / SL, 76, .55, pan)
syn.bell(OEND + .2, 69, .5); syn.bell(OEND + .5, 76, .5)
WAV = OUT[:-4] + "_a.wav"; syn.write(WAV, .15)
VID = OUT[:-4] + "_v.mp4"; vid = Video(VID)
COLA = [(.93, .42, .25), (.85, .33, .2), (.97, .55, .3)]; COLB = [(.25, .55, .95), (.2, .45, .85), (.35, .65, 1)]
Z = float(os.environ.get("Z", "1.5"))
PANELS = [(240, 1900, "TOWER V3", "UPGRADE: STEPPED BASE", FB, brB, fB, COLB)]

for f in range(int(END * FPS)):
    to = f / FPS; t = min(to, OEND); ts = t * SL + OFF
    ctx = vid.ctx()
    ctx.set_source_rgb(.56, .8, 1); ctx.paint()
    text(ctx, "CAN IT STAND LONGER THAN 4.2 s?", 540, 120, 56, (.08, .08, .12, 1), True, 1)
    text(ctx, "same heavy cart · last tower fell at 4.2 s" + (f" · SLOW-MO {SL:g}x" if SL != 1 else ""), 540, 195, 38, (.08, .08, .12, .75))
    for (y0, y1, lab, sub, F, br, fl, cols) in PANELS:
        i = min(len(F) - 1, max(0, int(ts * 30) - 1)); _, poses, extra, h = F[i]
        ctx.save(); ctx.rectangle(0, y0, 1080, y1 - y0); ctx.clip()
        ctx.set_source_rgb(.62, .84, 1); ctx.paint()
        ctx.save(); ctx.translate(540 + 60, y1 - 70); ctx.scale(Z, Z)
        ctx.set_source_rgb(.38, .7, .32); ctx.rectangle(-1000, 0, 2000, 400); ctx.fill()
        ctx.set_source_rgba(.1, .1, .1, .25); ctx.set_line_width(3); ctx.move_to(-1000, -THR * H0); ctx.line_to(1000, -THR * H0)
        ctx.set_dash([14, 10]); ctx.stroke(); ctx.set_dash([])
        for k, ((pos, ang), (b, w, r)) in enumerate(zip(poses, br)):
            ctx.save(); ctx.translate(*pos); ctx.rotate(ang)
            ctx.set_source_rgb(*cols[(k * 7) % 3]); ctx.rectangle(-w / 2 + .5, -BHT / 2 + .5, w - 1, BHT - 1); ctx.fill()
            ctx.set_source_rgba(.1, .08, .08, .55); ctx.set_line_width(2); ctx.rectangle(-w / 2 + .5, -BHT / 2 + .5, w - 1, BHT - 1); ctx.stroke()
            ctx.restore()
        if True:
            ctx.save(); ctx.translate(*extra[0]); ctx.rotate(extra[1])
            ctx.set_source_rgb(.85, .2, .2); ctx.rectangle(-CW_ / 2, -CH_ / 2, CW_, CH_); ctx.fill()
            ctx.set_source_rgba(.25, .05, .05, .9); ctx.set_line_width(4); ctx.rectangle(-CW_ / 2, -CH_ / 2, CW_, CH_); ctx.stroke()
            ctx.set_source_rgb(.95, .8, .2); ctx.rectangle(-CW_ / 2 + 10, -CH_ / 2 + 10, 40, 22); ctx.fill()
            for wx in (-CW_ / 2 + 32, CW_ / 2 - 32):
                ctx.new_path(); ctx.set_source_rgb(.12, .12, .14); ctx.arc(wx, CH_ / 2 + 2, 15, 0, 6.3); ctx.fill()
            ctx.restore()
        ctx.restore()
        ctx.set_source_rgba(.08, .08, .12, .82); ctx.rectangle(0, y0, 1080, 92); ctx.fill()
        text(ctx, lab, 260, y0 + 62, 52, cols[0] + (1,), True, 2)
        text(ctx, sub, 760, y0 + 60, 40, (1, 1, 1, 1), True, 1)
        el = max(0.0, ts - TC); shown = el if (fl is None or el < fl) else fl
        done = fl is not None and el >= fl
        beat = (not done) and el > GOAL
        text(ctx, f"{shown:4.1f} s", 880, y0 + 200, 110, (.1, .55, .15, 1) if beat else (.08, .08, .12, .9), True, 2)
        text(ctx, "GOAL 4.2 s" if not beat else "4.2 s BEATEN!", 880, y0 + 270, 44, (.1, .55, .15, 1) if beat else (.75, .15, .1, 1), True, 1)
        if done:
            d = (el - fl) / SL; a = min(1, d / .15)
            ctx.set_source_rgba(.08, .08, .12, .75 * a); ctx.rectangle(0, (y0 + y1) / 2 - 80, 1080, 130); ctx.fill()
            text(ctx, f"DOWN IN {fl:.1f} s", 540, (y0 + y1) / 2 + 12, 90, cols[2] + (a,), True, 3)
        if fl is None and t >= OEND - .6:
            ctx.set_source_rgba(.08, .08, .12, .75); ctx.rectangle(0, (y0 + y1) / 2 - 80, 1080, 130); ctx.fill()
            text(ctx, f"STILL STANDING ({round(100 * h / H0)}%)", 540, (y0 + y1) / 2 + 12, 72, (.4, 1, .45, 1), True, 2)
        ctx.restore()
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        wc = COLA[2] if WIN == "NORMAL" else COLB[2]
        text(ctx, ("THE CART WINS AGAIN" if WIN == "NORMAL" else ("TOWER V3 BEAT 4.2 s" if fB is not None else "TOWER V3 SURVIVED")), 540, 700, 76, wc + (a,), True, 2)
        text(ctx, ("the stepped base was not enough" if WIN == "NORMAL" else "stepped base: down later, but still down" if fB is not None else "first tower the heavy cart could not drop"), 540, 770, 50, wc + (a,), True, 2)
        def fmt(x): return f"{x:.1f} s" if x is not None else "still up"
        text(ctx, f"V2 down 4.2 s  ·  V3 {('down ' + fmt(fB)) if fB is not None else f'still up ({round(100 * FB[-1][3] / H0)}%)'}", 540, 830, 40, (1, 1, 1, .85 * a))
        text(ctx, "same cart · one plain physics run", 540, 885, 34, (1, 1, 1, .65 * a))
        text(ctx, os.environ.get("NEXT", "NEXT: THE WINNER vs A NEW WAY"), 540, 1000, 44, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1090, 58, (1, .76, .2, a), True, 3)
        text(ctx, "to see the next upgrade vs the next wrecker", 540, 1150, 34, (1, 1, 1, .75 * a))
        text(ctx, "GOT A WAY TO BEAT IT? COMMENT IT", 540, 1260, 40, (1, 1, 1, .9 * a), True, 1)
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "WIN", WIN)
