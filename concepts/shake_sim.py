# exp_shake — WHAT LEVEL DROPS IT? Loose brick tower (courses of 3 bricks, crossed each course, gold capstone on top)
# on a steel shake table. Table = heavy body on 2 slide joints, position+velocity prescribed every step; LEVEL L = amplitude L*AMP mm at FREQ Hz, +1 level every LDUR s
# (schedule fixed before the run). Output: transforms per video frame + capstone fall time.
# usage: python3 shake_sim.py OUT.json   (env COURSES AMP FREQ LDUR LMAX SEED BUILD)
import mujoco, numpy as np, json, sys, os, math, random
OUT = sys.argv[1]; E = os.environ.get; FPS = 24
NC = int(E('COURSES', 14)); AMP = float(E('AMP', .0025)); FREQ = float(E('FREQ', 3.)); LDUR = float(E('LDUR', 1.5)); LMAX = int(E('LMAX', 8))
BL, BW, BH = .24, .08, .07; RHO = 1900.; rnd = random.Random(int(E('SEED', 1)))
TOPZ = .12   # table top height
B = []; bricks = []
z = TOPZ
BUILD = E('BUILD', 'brick')
def addbox(pos, half, kind, rho):
    bricks.append(dict(half=half, kind=kind))
    B.append('<body pos="%g %g %g"><freejoint/><geom type="box" size="%g %g %g" density="%g" friction=".55 .01 .001"/></body>' % (*pos, *half, rho))
if BUILD == 'timber':   # loose timber frame: per floor 4 posts at the corners, 2 beams along x on top, 3 deck planks along y on top
    NF_ = int(E('FLOORS', 3)); PH = float(E('PH', .30)); PS = .025; SP = float(E('SPAN', .20)); BMH = .03; WOOD = 600.
    for fl in range(NF_):
        for sx in (-1, 1):
            for sy in (-1, 1): addbox((sx * SP + rnd.uniform(-.002, .002), sy * SP + rnd.uniform(-.002, .002), z + PH / 2), (PS, PS, PH / 2), 'post', WOOD)
        z += PH
        for sy in (-1, 1): addbox((0, sy * SP, z + BMH), (SP + .06, .03, BMH), 'beam', WOOD)
        z += 2 * BMH
        for k in (-1, 0, 1): addbox((k * SP * .9, 0, z + .02), (.045, SP + .06, .02), 'plank', WOOD)
        z += .04
        if int(E('CRATES', 1)) and fl < NF_ - 1:   # one loose wooden crate per deck, near a different edge each floor
            ang = fl * 2.1 + rnd.uniform(-.3, .3); cr = .035
            addbox((math.cos(ang) * (SP - .01), math.sin(ang) * (SP - .01), z + cr), (cr, cr, cr), 'crate', 500.)
    NC = 0
for c in range(NC):
    for k in (-1, 0, 1):
        jit = rnd.uniform(-.002, .002)
        if c % 2 == 0: pos = (jit, k * (BW + .002), z + BH / 2); half = (BL / 2, BW / 2, BH / 2)
        else: pos = (k * (BW + .002), jit, z + BH / 2); half = (BW / 2, BL / 2, BH / 2)
        bricks.append(dict(half=half, kind='brick'))
        B.append('<body pos="%g %g %g"><freejoint/><geom type="box" size="%g %g %g" density="%g" friction=".65 .01 .001"/></body>' % (*pos, *half, RHO))
    z += BH
cap = .06
bricks.append(dict(half=(cap, cap, cap), kind='cap'))
B.append('<body pos="0 0 %g"><freejoint/><geom type="box" size="%g %g %g" density="8000" friction=".65 .01 .001"/></body>' % (z + cap, cap, cap, cap))
CAPZ0 = z + cap
xml = ('<mujoco><option timestep=".0005" gravity="0 0 -9.81" cone="elliptic" impratio="5"/><worldbody>'
       '<geom type="plane" size="50 50 .1" friction=".8 .01 .001"/>'
       '<body name="table" pos="0 0 %g"><joint name="tx" type="slide" axis="1 0 0"/><joint name="ty" type="slide" axis="0 1 0"/><geom type="box" size=".9 .9 %g" density="50000" friction=".7 .01 .001"/></body>%s</worldbody></mujoco>') % (TOPZ / 2, TOPZ / 2, ''.join(B))
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
NB = len(bricks); DUR = LDUR * LMAX + float(E('TAIL', 1.6))
W = 2 * math.pi * FREQ
def table_xy(t):
    L = min(LMAX, int(t / LDUR) + 1); A = L * AMP
    return A * math.sin(W * t), .35 * A * math.sin(W * .77 * t + 1.), L
def table_v(t):
    L = min(LMAX, int(t / LDUR) + 1); A = L * AMP
    return A * W * math.cos(W * t), .35 * A * W * .77 * math.cos(W * .77 * t + 1.)
# settle 0.4 s, table still
for _ in range(800): mujoco.mj_step(m, d)
frames = []; table = []; levels = []; spf = int(round(1 / FPS / m.opt.timestep)); t = 0.; capfall = None; fallen_t = [None] * NB
z0 = [float(d.xpos[i + 2][2]) for i in range(NB)]
for f in range(int(DUR * FPS)):
    x, y, L = table_xy(t)
    frames.append([[float(v) for v in (*d.xpos[i + 2], *d.xquat[i + 2])] for i in range(NB)]); table.append([x, y]); levels.append(L)
    for i in range(NB):
        if fallen_t[i] is None and d.xpos[i + 2][2] < z0[i] - .05: fallen_t[i] = t
    if capfall is None and d.xpos[NB + 1][2] < CAPZ0 - .15: capfall = t
    for _ in range(spf):
        x, y, L = table_xy(t); vx, vy = table_v(t); d.qpos[0], d.qpos[1], d.qvel[0], d.qvel[1] = x, y, vx, vy; mujoco.mj_step(m, d); t += m.opt.timestep
nf = sum(1 for v in fallen_t if v is not None)
print('cap fall t', capfall, 'level', None if capfall is None else min(LMAX, int(capfall / LDUR) + 1), 'bricks dropped', nf, '/', NB - 1)
print('drop times', sorted(round(v, 1) for v in fallen_t if v is not None))
json.dump(dict(bricks=bricks, frames=frames, table=table, levels=levels, capfall=capfall, fallen_t=fallen_t, topz=TOPZ,
               params=dict(COURSES=NC, AMP=AMP, FREQ=FREQ, LDUR=LDUR, LMAX=LMAX)), open(OUT, 'w'))
