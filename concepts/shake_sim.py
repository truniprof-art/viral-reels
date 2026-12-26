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
def Quaternion_axis(a):   # rotate about world y so the box's +z points along the radial direction at angle a (x-z plane)
    th = -(a - math.pi / 2); return '%g 0 %g 0' % (math.cos(th / 2), math.sin(th / 2))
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
ASSET = []
if BUILD == 'arch':   # loose stone arch: 2 piers of stacked blocks, NV wedge voussoirs (convex meshes), loose cobbles resting on the extrados
    NV = int(E('NV', 9)); RI = float(E('RI', .30)); TH = float(E('TH', .08)); DP = .16; ST = 2400.; PC = RI + TH / 2
    PH = .11; NP = int(E('NPIER', 4))
    for sx in (-1, 1):
        zz = z
        for k in range(NP):
            addbox((sx * PC + rnd.uniform(-.002, .002), rnd.uniform(-.002, .002), zz + PH / 2), (TH / 2 + .02, DP / 2 + .01, PH / 2), 'stone', ST); zz += PH
    zs = z + NP * PH
    for k in range(NV):
        a0, a1 = math.pi * k / NV, math.pi * (k + 1) / NV
        V = [(r * math.cos(a), y, zs + r * math.sin(a)) for a in (a0, a1) for r in (RI, RI + TH) for y in (-DP / 2, DP / 2)]
        cx = sum(v[0] for v in V) / 8; cy = 0; cz = sum(v[2] for v in V) / 8
        L_ = [(v[0] - cx, v[1] - cy, v[2] - cz) for v in V]
        ASSET.append('<mesh name="v%d" vertex="%s"/>' % (k, ' '.join('%g' % q for v in L_ for q in v)))
        bricks.append(dict(half=(TH / 2, DP / 2, TH / 2), kind='vous', verts=L_))
        B.append('<body pos="%g %g %g"><freejoint/><geom type="mesh" mesh="v%d" density="%g" friction=".6 .01 .001"/></body>' % (cx, cy, cz, k, ST))
    # loose cobbles (fixed before the run): 2 on each haunch face (k=NV//2-1 and NV//2+1, tilted ~20 deg = slide first), 2 beside the gold block on the flat keystone
    RO = RI + TH; cr = .018; kh = NV // 2 - 1; amid = math.pi * (kh + .5) / NV; dpl = RO * math.cos(math.pi / NV / 2)
    cob = []
    for side in (1, -1):
        an = amid if side == 1 else math.pi - amid
        nx, nz = math.cos(an), math.sin(an); tx, tz = -nz, nx
        for off, yy in ((-.03, -.035), (.02, .04)):
            cob.append(((dpl + cr + .001) * nx + off * tx, yy, zs + (dpl + cr + .001) * nz + off * tz, Quaternion_axis(an)))
    for yy in (-.064, .064): cob.append((0, yy, zs + dpl + cr + .001, '1 0 0 0'))
    for (x_, y_, z_, q) in cob:
        bricks.append(dict(half=(cr, cr, cr), kind='cobble'))
        B.append('<body pos="%g %g %g" quat="%s"><freejoint/><geom priority="1" type="box" size="%g %g %g" density="%g" friction="%s .01 .001"/></body>' % (x_, y_, z_, q, cr, cr, cr, ST, E("CMU", ".55")))
    z = zs + dpl; NC = 0
if BUILD == 'pyramid':   # loose stepped stone pyramid: layers NL x NL ... 1 x 1 of stone blocks (each layer centred, so every upper block sits on the
    # cross of 4 below), loose pebbles on the exposed step ledges (lower friction, fixed before the run), gold block on top
    NL = int(E('NL', 5)); S_ = float(E('PS', .045)); H_ = float(E('PHH', .05)); G_ = .002; ST = 2400.
    for li, n in enumerate(range(NL, 0, -1)):
        for ix in range(n):
            for iy in range(n):
                x_ = (ix - (n - 1) / 2) * (2 * S_ + G_) + rnd.uniform(-.002, .002); y_ = (iy - (n - 1) / 2) * (2 * S_ + G_) + rnd.uniform(-.002, .002)
                addbox((x_, y_, z + H_), (S_, S_, H_), 'stone', ST)
        if n > 1 and li < int(E('PEBL', 3)):   # pebbles on this layer's ledge (outside the next layer's footprint), one per side
            cr = .015; e_ = (n / 2) * (2 * S_ + G_) - S_ * .55
            for (px, py) in ((e_, rnd.uniform(-.05, .05)), (-e_, rnd.uniform(-.05, .05)), (rnd.uniform(-.05, .05), e_), (rnd.uniform(-.05, .05), -e_)):
                bricks.append(dict(half=(cr, cr, cr), kind='cobble'))
                B.append('<body pos="%g %g %g"><freejoint/><geom priority="1" type="box" size="%g %g %g" density="%g" friction="%s .01 .001"/></body>' % (px, py, z + 2 * H_ + cr + .001, cr, cr, cr, ST, E('CMU', '.45')))
        z += 2 * H_
    NC = 0
if BUILD == 'column':   # loose tall stone column: 2-step plinth, ND square stone drums stacked dry, capital slab, pebbles on the plinth ledge and beside the gold
    ND = int(E('ND', 9)); DR = float(E('DR', .055)); DH = float(E('DH', .07)); ST = 2400.
    addbox((rnd.uniform(-.001, .001), 0, z + .035), (.20, .20, .035), 'stone', ST); z += .07
    addbox((rnd.uniform(-.001, .001), 0, z + .03), (.12, .12, .03), 'stone', ST); z += .06
    cr = .015
    for (px, py) in ((.181, rnd.uniform(-.06, .06)), (-.181, rnd.uniform(-.06, .06)), (rnd.uniform(-.06, .06), .181), (rnd.uniform(-.06, .06), -.181)):
        bricks.append(dict(half=(cr, cr, cr), kind='cobble'))
        B.append('<body pos="%g %g %g"><freejoint/><geom priority="1" type="box" size="%g %g %g" density="%g" friction="%s .01 .001"/></body>' % (px, py, z - .06 + cr + .001, cr, cr, cr, ST, E('CMU', '.35')))
    for k in range(ND):
        addbox((rnd.uniform(-.0015, .0015), rnd.uniform(-.0015, .0015), z + DH), (DR, DR, DH), 'stone', ST); z += 2 * DH
    addbox((0, 0, z + .025), (.085, .085, .025), 'stone', ST); z += .05
    cr = .012
    for yy in (-.064, .064):
        bricks.append(dict(half=(cr, cr, cr), kind='cobble'))
        B.append('<body pos="%g %g %g"><freejoint/><geom priority="1" type="box" size="%g %g %g" density="%g" friction="%s .01 .001"/></body>' % (rnd.uniform(-.02, .02), yy, z + cr + .001, cr, cr, cr, ST, E('CMU', '.35')))
    NC = 0
for c in range(NC):
    for k in (-1, 0, 1):
        jit = rnd.uniform(-.002, .002)
        if c % 2 == 0: pos = (jit, k * (BW + .002), z + BH / 2); half = (BL / 2, BW / 2, BH / 2)
        else: pos = (k * (BW + .002), jit, z + BH / 2); half = (BW / 2, BL / 2, BH / 2)
        bricks.append(dict(half=half, kind='brick'))
        B.append('<body pos="%g %g %g"><freejoint/><geom type="box" size="%g %g %g" density="%g" friction=".65 .01 .001"/></body>' % (*pos, *half, RHO))
    z += BH
cap = .045 if BUILD in ('arch', 'pyramid', 'column') else .06
bricks.append(dict(half=(cap, cap, cap), kind='cap'))
B.append('<body pos="0 0 %g"><freejoint/><geom type="box" size="%g %g %g" density="8000" friction=".65 .01 .001"/></body>' % (z + cap, cap, cap, cap))
CAPZ0 = z + cap
xml = ('<mujoco><asset>' + ''.join(ASSET) + '</asset><option timestep=".0005" gravity="0 0 -9.81" cone="elliptic" impratio="5"/><worldbody>'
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
