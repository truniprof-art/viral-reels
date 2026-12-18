"""exp_cheat reel 6 (2026-12-18 12:47 slot, after exp_run v3 GAP JUMPS failed the D52 gate twice → CLOSED): keeps Ep174's promise
'THE FALLING BEAM vs A NEW WAY'. WAY A = the same falling beam as Ep174 (BMM 200 BLEN 900 BGAP 500 W0 .35).
WAY B (new) = a HEAVY CART (box on drawn wheels, low friction) sliding into the base at CV px/s; CM = first mass that demolishes alone
(dry runs, D75 rule). Contact sync and win rule unchanged (first below 50%). Clip opens AT contact (D76).
Earlier notes (cheat5.py) follow.
exp_cheat reel 5 (2026-12-17 23:47 slot): keeps Ep172 promise 'THE BASE BALL vs A NEW WAY'. WAY B = the same base ball as Ep172
(BBM 120 BBV 900). WAY A (new) = a tall hinged wooden BEAM tipped over onto the tower (falls from upright, pivot at its foot BGAP px left).
exp_cheat reel 4 (2026-12-17 19:47 slot): keeps Ep170 promise 'THE HEAVY BLOCK vs A NEW WAY'. WAY A = the same heavy block as Ep170
(ANM 200 ANX 60 DROP 500). WAY B (new) = a slow PUSHER at the TOP of the tower (centre at PY of the height, kinematic, depth RAMIN).
Contact sync and win rule unchanged (first below 50%).
exp_cheat reel 3 (2026-12-17 12:47 slot, after exp_rumble v3 failed the gate twice → CLOSED): keeps Ep168's promise
'THE WINNER (bulldozer) vs A NEW WAY'. WAY B = the same bulldozer as Ep168 (RAMV 300 RAMIN 200). WAY A (new) = a HEAVY BLOCK
dropped onto the top of the tower, off-centre (ANX), from DROP px above. Contact sync and win rule unchanged.
exp_cheat reel 2 (2026-12-16 23:47 slot): keeps Ep165's promise '2 NEW WAYS vs A TALLER TOWER'.
Same engine as cheat.py; tower 4 wide x 20 rows (Ep165: 16). WAY A = CANNONBALL to the MIDDLE (dynamic ball fired
horizontally at 45% height; first tried at 80%: it only clips the top, never below 50%); WAY B = BULLDOZER blade pushing slowly through the bottom two rows. Ram start set so both
first contacts are simultaneous. Win rule unchanged (first tower whose highest brick is below 50% of the original height).
(reel 4: the top PUSHER idea was dropped in dry runs — at PY .9/.75/.6 it only slid rows off, the tower stayed at 80-95%; replaced by a heavy ball rolled into the base.)\nOriginal reel-1 notes follow.
NORMAL WAY vs CHEAT WAY (exp_cheat, reel 1, 2026-12-16 15:47 slot; idea bank D73 #4).
Two IDENTICAL brick towers (same bond pattern, same bricks, same friction), stacked top/bottom on screen.
TOP = NORMAL WAY: a heavy wrecking ball swings into the middle of the tower.
BOTTOM = CHEAT WAY: a short ram punches out only the bottom-left corner bricks and stops.
Both make first contact at the SAME moment (ram start time is set from the ball's measured contact time).
Win rule (fixed before the one run): first tower where no brick's top is above 25% of the original height = FLAT.
If neither is flat by contact + LIM s, the lower pile wins. Plain pymunk physics, one run per seed, no edits.
Reference (genre): YourEngineeringShorts 'Gen Z Welding Looks Almost Unfair' youtube.com/shorts/iKHPZ6F1VYM 8.63M (vidIQ, 11-24).
usage: EP=N SEED=1 python3 -B cheat.py OUT.mp4   (DRY=1 prints the result only)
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

def tower(sp):
    bricks = []; j = 0
    for r in range(ROWS):
        y = -BHT * (r + .5)
        if r % 2 == 0: xs = [(-TW / 2 + BWD * (i + .5), BWD) for i in range(NCOL)]
        else: xs = [(-TW / 2 + BWD / 4, BWD / 2)] + [(-TW / 2 + BWD * (i + 1), BWD) for i in range(NCOL - 1)] + [(TW / 2 - BWD / 4, BWD / 2)]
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

# ---- A: wrecking ball
spA = space(); brA = tower(spA)
BMM = float(os.environ.get("BMM", "200")); BLEN = float(os.environ.get("BLEN", "900")); BGAP = float(os.environ.get("BGAP", "500")); BWB = 46.0
AW, AH = BWB, BLEN
ball = pymunk.Body(BMM, pymunk.moment_for_box(BMM, (BWB, BLEN)))
PX = TX - TW / 2 - BGAP
ball.position = (PX, -BLEN / 2); ball.angular_velocity = float(os.environ.get("W0", "0.35"))
bs = pymunk.Poly.create_box(ball, (BWB, BLEN), 1); bs.friction = .5; bs.elasticity = .1; bs.collision_type = 7; spA.add(ball, bs)
pj = pymunk.PivotJoint(spA.static_body, ball, (PX, 0)); pj.collide_bodies = False; spA.add(pj)
PIV = (PX, 0)
for s in [sh for (b, _, _) in brA for sh in b.shapes]: s.collision_type = 8
hitA = [None]
def _hit(arb, sp_, data):
    if hitA[0] is None: hitA[0] = tA[0]
    return True
try:
    spA.on_collision(7, 8, begin=lambda arb, sp_, data: _hit(arb, sp_, data))
except AttributeError:
    h = spA.add_collision_handler(7, 8); h.begin = _hit
tA = [0.0]; FA = []; H0 = height(brA)
while tA[0] < 20:
    for _ in range(8): spA.step(DT); tA[0] += DT
    FA.append((tA[0], [(tuple(b.position), b.angle) for (b, _, _) in brA], (tuple(ball.position), ball.angle), height(brA)))
    if hitA[0] is not None and tA[0] > hitA[0] + LIM + 1: break
TC = hitA[0]

# ---- B (new in reel 6): HEAVY CART slid into the BASE, first contact at TC
spB = space(); brB = tower(spB)
CM = float(os.environ.get("CM", "100")); CV = float(os.environ.get("CV", "800")); CW_, CH_ = 170.0, 70.0; DIST = 300.0
BR_ = CH_ / 2
for s_ in [sh for (b_, _, _) in brB for sh in b_.shapes]: s_.collision_type = 8
bb_ = pymunk.Body(CM, pymunk.moment_for_box(CM, (CW_, CH_))); bbs = pymunk.Poly.create_box(bb_, (CW_, CH_), 2); bbs.friction = .02; bbs.elasticity = .1; bbs.collision_type = 7
bx0 = TX - TW / 2 - CW_ / 2 - 1 - DIST; bb_.position = (bx0, -CH_ / 2 - 14)
TS = TC - DIST / CV; added = False
hitB = [None]
def _hitb(arb, sp_, data):
    if hitB[0] is None: hitB[0] = tB_[0]
    return True
try:
    spB.on_collision(7, 8, begin=lambda arb, sp_, data: _hitb(arb, sp_, data))
except AttributeError:
    hb = spB.add_collision_handler(7, 8); hb.begin = _hitb
tB_ = [0.0]; FB = []
while tB_[0] < tA[0] - 1e-6:
    for _ in range(8):
        if not added and tB_[0] >= TS:
            bb_.velocity = (CV, 0); spB.add(bb_, bbs); added = True
        spB.step(DT); tB_[0] += DT
    FB.append((tB_[0], [(tuple(b.position), b.angle) for (b, _, _) in brB], (tuple(bb_.position) if added else (bx0, -CH_ / 2 - 14), bb_.angle), height(brB)))
print("contactB", hitB[0] and round(hitB[0], 3))
RW, RH = 0, 0

def flat_time(F):
    for (t, _, _, h) in F:
        if t > TC and h < THR * H0: return t - TC
    return None
fA, fB = flat_time(FA), flat_time(FB)
endA = FA[min(len(FA) - 1, int((TC + LIM) * 30))][3]; endB = FB[min(len(FB) - 1, int((TC + LIM) * 30))][3]
if fA is not None and (fB is None or fA < fB): WIN = "NORMAL"
elif fB is not None: WIN = "CHEAT"
else: WIN = "NORMAL" if endA < endB else "CHEAT"
print("H0", round(H0), "contact", round(TC, 2), "flatA", fA and round(fA, 2), "flatB", fB and round(fB, 2),
      "endA%", round(100 * endA / H0), "endB%", round(100 * endB / H0), "WIN", WIN, flush=True)
if os.environ.get("DRY"): sys.exit()

# ---------------------------------------------------------------- render
SL = float(os.environ.get("SLOW", "1"))   # playback speed (0.6 = slow-mo, labelled on screen; sim unchanged)
OFF = TC - float(os.environ.get("LEAD", "0"))          # clip opens with both already moving, just before contact
fin = [x for x in (fA, fB) if x is not None]
OEND = (TC + (max(fin) if len(fin) == 2 else LIM) + 1.0 - OFF) / SL
if len(fin) == 1: OEND = min(OEND, (TC + fin[0] + 2.5 - OFF) / SL)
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
Z = float(os.environ.get("Z", "1.18"))
PANELS = [(250, 1060, "WAY A", "FALLING BEAM (WINNER)", FA, brA, fA, COLA), (1080, 1890, "WAY B", "NEW: HEAVY CART", FB, brB, fB, COLB)]

for f in range(int(END * FPS)):
    to = f / FPS; t = min(to, OEND); ts = t * SL + OFF
    ctx = vid.ctx()
    ctx.set_source_rgb(.56, .8, 1); ctx.paint()
    text(ctx, "WHICH WAY KNOCKS IT DOWN FIRST?", 540, 120, 54, (.08, .08, .12, 1), True, 1)
    text(ctx, "same tower · same bricks · same start" + (f" · SLOW-MO {SL:g}x" if SL != 1 else ""), 540, 195, 38, (.08, .08, .12, .75))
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
        if F is FA:
            ctx.save(); ctx.translate(*extra[0]); ctx.rotate(extra[1])
            ctx.set_source_rgb(.45, .3, .17); ctx.rectangle(-AW / 2, -AH / 2, AW, AH); ctx.fill()
            ctx.set_source_rgba(.2, .12, .05, .8); ctx.set_line_width(4); ctx.rectangle(-AW / 2, -AH / 2, AW, AH); ctx.stroke()
            ctx.restore()
        else:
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
        text(ctx, f"{shown:4.1f} s", 930, y0 + 175, 70, (.08, .08, .12, .9) if not done else (.1, .55, .15, 1), True, 1)
        if done:
            d = (el - fl) / SL; a = min(1, d / .15)
            ctx.set_source_rgba(.08, .08, .12, .75 * a); ctx.rectangle(0, (y0 + y1) / 2 - 80, 1080, 130); ctx.fill()
            text(ctx, f"DOWN IN {fl:.1f} s", 540, (y0 + y1) / 2 + 12, 90, cols[2] + (a,), True, 3)
        ctx.restore()
    ctx.set_source_rgb(.08, .08, .12); ctx.rectangle(0, 1058, 1080, 24); ctx.fill()
    if to >= OEND + .1:
        a = min(1, (to - OEND - .1) / .3)
        ctx.set_source_rgba(BG[0], BG[1], BG[2], .97 * a); ctx.paint()
        if EP: text(ctx, f"EPISODE {EP}", 540, 600, 34, (1, 1, 1, .6 * a), False, 8)
        wc = COLA[2] if WIN == "NORMAL" else COLB[2]
        text(ctx, ("WAY A WINS" if WIN == "NORMAL" else "WAY B WINS"), 540, 700, 100, wc + (a,), True, 2)
        text(ctx, ("THE FALLING BEAM" if WIN == "NORMAL" else "THE HEAVY CART"), 540, 770, 50, wc + (a,), True, 2)
        def fmt(x): return f"{x:.1f} s" if x is not None else "still up"
        text(ctx, f"falling beam {fmt(fA)}  ·  heavy cart {fmt(fB)}", 540, 830, 40, (1, 1, 1, .85 * a))
        text(ctx, "identical towers · one plain physics run", 540, 885, 34, (1, 1, 1, .65 * a))
        text(ctx, os.environ.get("NEXT", "NEXT: THE WINNER vs A NEW WAY"), 540, 1000, 44, (1, .76, .2, a), True, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1090, 58, (1, .76, .2, a), True, 3)
        text(ctx, "to see which way wins next", 540, 1150, 34, (1, 1, 1, .75 * a))
        text(ctx, "GOT A WAY TO BEAT IT? COMMENT IT", 540, 1260, 40, (1, 1, 1, .9 * a), True, 1)
    vid.push()
vid.close()
mux(VID, WAV, OUT, END)
os.remove(VID); os.remove(WAV)
print("ok", OUT, "dur", round(END, 2), "WIN", WIN)
