# exp_shake #6+ — CHAMPION ON THE TABLE (D91): the record build (loose brick tower, 14 courses x 3 crossed bricks + gold block)
# and a challenger (loose brick wall with a doorway + gold block) side by side on ONE steel shake table, one run.
# Same schedule as Ep223: LEVEL L = ±L*AMP at FREQ Hz (+0.35x on y at 0.77 f), +1 level every LDUR s. Last gold block standing = champion.
# Loose smooth pebbles on both tops/ledges (μ CMU) so something moves in the first second.
# usage: python3 duel_sim.py OUT.json  (env AMP FREQ LDUR LMAX SEED CMU TX WX)
import mujoco, numpy as np, json, sys, os, math, random
OUT = sys.argv[1]; E = os.environ.get; FPS = 24
AMP = float(E('AMP', .0045)); FREQ = float(E('FREQ', 3.)); LDUR = float(E('LDUR', 1.)); LMAX = int(E('LMAX', 10)); CMU = float(E('CMU', .12))
BL, BW, BH = .24, .08, .07; RHO = 1900.; rnd = random.Random(int(E('SEED', 1))); TOPZ = .12
TX = float(E('TX', -.42)); WX = float(E('WX', .22))   # tower centre x, wall centre x
B = []; parts = []
def add(pos, half, kind, rho=RHO, mu=.65, owner=''):
    parts.append(dict(half=half, kind=kind, owner=owner))
    pr = ' priority="1"' if kind == 'cobble' else ''
    B.append('<body pos="%g %g %g"><freejoint/><geom type="box" size="%g %g %g" density="%g" friction="%g .01 .001"%s/></body>' % (*pos, *half, rho, mu, pr))
J = lambda: rnd.uniform(-.002, .002)
def pyramid(CX, owner):   # loose stepped BRICK pyramid, same bricks; steps 72/48/24 cm square, 2 crossed courses per step, centred
    z = TOPZ; g = .002; ledge = None
    for m_ in (3, 2, 1):
        for c in range(2):
            if c % 2 == 0:
                for ix in range(m_):
                    for iy in range(3 * m_):
                        add((CX + (ix - (m_ - 1) / 2) * .24 + J() * .5, (iy - (3 * m_ - 1) / 2) * BW + J() * .5, z + BH / 2), (BL / 2 - g / 2, BW / 2 - g / 2, BH / 2), 'brick', owner=owner)
            else:
                for ix in range(3 * m_):
                    for iy in range(m_):
                        add((CX + (ix - (3 * m_ - 1) / 2) * BW + J() * .5, (iy - (m_ - 1) / 2) * .24 + J() * .5, z + BH / 2), (BW / 2 - g / 2, BL / 2 - g / 2, BH / 2), 'brick', owner=owner)
            z += BH
        if m_ == 3: ledge = z
    return z, ledge
CHAMPB = E('CHAMPB', 'tower')
if CHAMPB == 'pyramid':   # champion since Ep243: the brick pyramid
    TTOP, TLEDGE = pyramid(TX, 'T'); TCAPZ = TTOP + .06; THALF = .12
else:
    # champion: brick tower (as Ep223)
    z = TOPZ
    for c in range(int(E('COURSES', 14))):
        for k in (-1, 0, 1):
            if c % 2 == 0: add((TX + J(), k * (BW + .002), z + BH / 2), (BL / 2, BW / 2, BH / 2), 'brick', owner='T')
            else: add((TX + k * (BW + .002), J(), z + BH / 2), (BW / 2, BL / 2, BH / 2), 'brick', owner='T')
        z += BH
    TCAPZ = z + .06; TTOP = z; THALF = .12
CHAL = E('CHAL', 'wall')
if CHAL == 'green':   # challenger (Ep255): the GREEN tower that won PICK YOUR COLOUR (Ep251) — 12 courses x 3 crossed painted bricks + painted steel top
    z = TOPZ
    for c in range(int(E('GCOUR', 12))):
        for k in (-1, 0, 1):
            if c % 2 == 0: add((WX + J(), k * (BW + .002), z + BH / 2), (BL / 2, BW / 2, BH / 2), 'cbrick', owner='W'); parts[-1]['team'] = 2
            else: add((WX + k * (BW + .002), J(), z + BH / 2), (BW / 2, BL / 2, BH / 2), 'cbrick', owner='W'); parts[-1]['team'] = 2
        z += BH
    WCAPZ = z + .06; WTOP = z; WHALF = .12
elif CHAL == 'cabin':   # challenger: loose hewn-log cabin (square timber logs crossed at the corners, no notches, no nails) + plank deck
    LS = float(E('LOGS', .075)); LL = float(E('LOGL', .68)); SP = float(E('CABS', .30)); z = TOPZ; WRHO = float(E('WRHO', 600))
    for c in range(int(E('CCOUR', 12))):
        for s_ in (-1, 1):
            if c % 2 == 0: add((WX + J(), s_ * SP, z + LS / 2), (LL / 2, LS / 2, LS / 2), 'beam', rho=WRHO, owner='W')
            else: add((WX + s_ * SP, J(), z + LS / 2), (LS / 2, LL / 2, LS / 2), 'beam', rho=WRHO, owner='W')
        z += LS
    for k in range(5): add((WX + (k - 2) * .14 + J(), J(), z + .0125), (.065, LL / 2, .0125), 'plank', rho=WRHO, owner='W')
    z += .025
    WCAPZ = z + .06; WTOP = z; WHALF = .30
elif CHAL == 'pyramid':   # challenger: loose stepped BRICK pyramid, same bricks; steps 72/48/24 cm square, 2 crossed courses per step, centred
    z = TOPZ; g = .002
    for m_ in (3, 2, 1):
        side = .24 * m_
        for c in range(2):
            if c % 2 == 0:   # bricks along x: m_ columns x 3*m_ rows
                for ix in range(m_):
                    for iy in range(3 * m_):
                        add((WX + (ix - (m_ - 1) / 2) * .24 + J() * .5, (iy - (3 * m_ - 1) / 2) * BW + J() * .5, z + BH / 2), (BL / 2 - g / 2, BW / 2 - g / 2, BH / 2), 'brick', owner='W')
            else:
                for ix in range(3 * m_):
                    for iy in range(m_):
                        add((WX + (ix - (3 * m_ - 1) / 2) * BW + J() * .5, (iy - (m_ - 1) / 2) * .24 + J() * .5, z + BH / 2), (BW / 2 - g / 2, BL / 2 - g / 2, BH / 2), 'brick', owner='W')
            z += BH
        if m_ == 3: LEDGEZ = z   # top of the lowest step
    WCAPZ = z + .06; WTOP = z; WHALF = .12
else:
    # challenger: brick wall along x (faces the camera), 72 cm long, doorway 24 cm wide x 6 courses, lintel, 4 courses above
    z = TOPZ; DOORC = int(E('DOORC', 6)); UPC = int(E('UPC', 4)); g = .002
    def brick_x(cx, length):
        global z
        add((WX + cx + J() * .5, J() * .5, z + BH / 2), (length / 2 - g / 2, BW / 2, BH / 2), 'brick', owner='W')
    for c in range(DOORC):
        if c % 2 == 0:
            for s in (-1, 1): brick_x(s * .24, .24)
        else:
            for s in (-1, 1): brick_x(s * .30, .12); brick_x(s * .18, .12)
        z += BH
    add((WX, 0, z + BH / 2), (.20, BW / 2, BH / 2), 'lintel', rho=2400, owner='W'); z += BH
    for c in range(UPC):
        if c % 2 == 0:
            for cx in (-.24, 0, .24): brick_x(cx, .24)
        else:
            for cx, L in ((-.30, .12), (-.12, .24), (.12, .24), (.30, .12)): brick_x(cx, L)
        z += BH
    WCAPZ = z + .06; WTOP = z

    WHALF = .36
# pebbles (smooth, μ CMU): 2 on the wall top near the ends, 2 on the lintel-level? no — 2 on the tower top corners
PH = .022
PIN = float(E('PIN', .008))   # pebble centre this far inside the edge
for s in (-1, 1): add((WX + s * (WHALF - PIN), s * .005, WTOP + PH), (PH, PH, PH), 'cobble', rho=2600, mu=CMU, owner='W')
if CHAL == 'pyramid':   # 4 pebbles on the lowest step's ledge, one per side, PIN inside the outer edge
    for (px, py) in ((.36 - PIN, rnd.uniform(-.1, .1)), (-.36 + PIN, rnd.uniform(-.1, .1)), (rnd.uniform(-.1, .1), .36 - PIN), (rnd.uniform(-.1, .1), -.36 + PIN)):
        add((WX + px, py, LEDGEZ + PH), (PH, PH, PH), 'cobble', rho=2600, mu=CMU, owner='W')
if CHAMPB == 'pyramid':
    for (px, py) in ((.36 - PIN, rnd.uniform(-.1, .1)), (-.36 + PIN, rnd.uniform(-.1, .1)), (rnd.uniform(-.1, .1), .36 - PIN), (rnd.uniform(-.1, .1), -.36 + PIN)):
        add((TX + px, py, TLEDGE + PH), (PH, PH, PH), 'cobble', rho=2600, mu=CMU, owner='T')
for s in (-1, 1): add((TX + s * (THALF - PIN), s * .03, TTOP + PH), (PH, PH, PH), 'cobble', rho=2600, mu=CMU, owner='T')
# gold blocks last: tower cap, wall cap
cap = .06
add((TX, 0, TCAPZ), (cap, cap, cap), 'cap', rho=8000, owner='T'); add((WX, 0, WCAPZ), (cap, cap if CHAL in ('pyramid', 'cabin', 'green') else .04, cap), 'tcap' if CHAL == 'green' else 'cap', rho=8000, owner='W')
if CHAL == 'green': parts[-1]['team'] = 2
xml = ('<mujoco><option timestep=".0005" gravity="0 0 -9.81" cone="elliptic" impratio="5"/><worldbody>'
       '<geom type="plane" size="50 50 .1" friction=".8 .01 .001"/>'
       '<body name="table" pos="0 0 %g"><joint name="tx" type="slide" axis="1 0 0"/><joint name="ty" type="slide" axis="0 1 0"/><geom type="box" size=".9 .9 %g" density="50000" friction=".7 .01 .001"/></body>%s</worldbody></mujoco>') % (TOPZ / 2, TOPZ / 2, ''.join(B))
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
LSTART = int(E('LSTART', 1))
NB = len(parts); DUR = LDUR * (LMAX - LSTART + 1) + float(E('TAIL', 1.6)); W = 2 * math.pi * FREQ
def lev(t): return min(LMAX, int(t / LDUR) + LSTART)
def table_xy(t):
    A = lev(t) * AMP; return A * math.sin(W * t), .35 * A * math.sin(W * .77 * t + 1.)
def table_v(t):
    A = lev(t) * AMP; return A * W * math.cos(W * t), .35 * A * W * .77 * math.cos(W * .77 * t + 1.)
for _ in range(800): mujoco.mj_step(m, d)
CI = {'T': NB - 2, 'W': NB - 1}; capz0 = {k: float(d.xpos[i + 2][2]) for k, i in CI.items()}; capfall = {'T': None, 'W': None}
frames = []; table = []; levels = []; spf = int(round(1 / FPS / m.opt.timestep)); t = 0.; fallen_t = [None] * NB
z0 = [float(d.xpos[i + 2][2]) for i in range(NB)]
for f in range(int(DUR * FPS)):
    x, y = table_xy(t)
    frames.append([[float(v) for v in (*d.xpos[i + 2], *d.xquat[i + 2])] for i in range(NB)]); table.append([x, y]); levels.append(lev(t))
    for i in range(NB):
        if fallen_t[i] is None and d.xpos[i + 2][2] < z0[i] - .05: fallen_t[i] = t
    for k, i in CI.items():
        if capfall[k] is None and d.xpos[i + 2][2] < capz0[k] - .15: capfall[k] = t
    for _ in range(spf):
        x, y = table_xy(t); vx, vy = table_v(t); d.qpos[0], d.qpos[1], d.qvel[0], d.qvel[1] = x, y, vx, vy; mujoco.mj_step(m, d); t += m.opt.timestep
for k in 'TW':
    c = capfall[k]; print(k, 'gold fall t', None if c is None else round(c, 2), 'level', None if c is None else lev(c),
                         'pieces down', sum(1 for i, p in enumerate(parts) if p['owner'] == k and p['kind'] != 'cap' and fallen_t[i] is not None), '/', sum(1 for p in parts if p['owner'] == k and p['kind'] != 'cap'))
print('first falls', sorted(round(v, 2) for v in fallen_t if v is not None)[:6])
json.dump(dict(bricks=parts, frames=frames, table=table, levels=levels, capfall=capfall, fallen_t=fallen_t, topz=TOPZ,
               params=dict(LSTART=LSTART, AMP=AMP, FREQ=FREQ, LDUR=LDUR, LMAX=LMAX, CMU=CMU, SEED=int(E('SEED', 1)))), open(OUT, 'w'))
