# exp_shake #9 — PICK YOUR COLOUR (D94): 4 identical loose brick towers (painted red/blue/green/yellow, 12 courses x 3 crossed bricks,
# a painted steel block of the same colour on top, 2 smooth pebbles each) zig-zagged on ONE steel shake table, one run.
# Same schedule as Ep223/233/243/249: LEVEL L = ±L*AMP at FREQ Hz (+0.35x on y at 0.77 f), +1 level every LDUR s. Last top block standing wins.
# usage: python3 four_sim.py OUT.json  (env AMP FREQ LDUR LMAX SEED CMU COURSES)
import mujoco, json, sys, os, math, random
OUT = sys.argv[1]; E = os.environ.get; FPS = int(os.environ.get('SFPS', 24))
AMP = float(E('AMP', .0045)); FREQ = float(E('FREQ', 3.)); LDUR = float(E('LDUR', 1.)); LMAX = int(E('LMAX', 12)); CMU = float(E('CMU', .12))
BL, BW, BH = .24, .08, .07; RHO = 1900.; rnd = random.Random(int(E('SEED', 1))); TOPZ = .12
TEAMS = ['RED', 'BLUE', 'GREEN', 'YELLOW']; POS = [(-.55, -.22), (-.18, .22), (.18, -.22), (.55, .22)]
B = []; parts = []
def add(pos, half, kind, rho=RHO, mu=.65, team=-1):
    parts.append(dict(half=half, kind=kind, team=team))
    pr = ' priority="1"' if kind == 'cobble' else ''
    B.append('<body pos="%g %g %g"><freejoint/><geom type="box" size="%g %g %g" density="%g" friction="%g .01 .001"%s/></body>' % (*pos, *half, rho, mu, pr))
J = lambda: rnd.uniform(-.002, .002)
tops = []
for k, (TX, TY) in enumerate(POS):
    z = TOPZ
    for c in range(int(E('COURSES', 12))):
        for s in (-1, 0, 1):
            if c % 2 == 0: add((TX + J(), TY + s * (BW + .002), z + BH / 2), (BL / 2, BW / 2, BH / 2), 'cbrick', team=k)
            else: add((TX + s * (BW + .002), TY + J(), z + BH / 2), (BW / 2, BL / 2, BH / 2), 'cbrick', team=k)
        z += BH
    tops.append(z)
PH = .022; PIN = float(E('PIN', .008))
for k, (TX, TY) in enumerate(POS):
    for s in (-1, 1): add((TX + s * (.12 - PIN), TY + s * .03, tops[k] + PH), (PH, PH, PH), 'cobble', rho=2600, mu=CMU, team=k)
CAPI = []
for k, (TX, TY) in enumerate(POS):
    CAPI.append(len(parts)); add((TX, TY, tops[k] + .06), (.06, .06, .06), 'tcap', rho=8000, team=k)
xml = ('<mujoco><option timestep=".0005" gravity="0 0 -9.81" cone="elliptic" impratio="5"/><worldbody>'
       '<geom type="plane" size="50 50 .1" friction=".8 .01 .001"/>'
       '<body name="table" pos="0 0 %g"><joint name="tx" type="slide" axis="1 0 0"/><joint name="ty" type="slide" axis="0 1 0"/><geom type="box" size=".9 .9 %g" density="50000" friction=".7 .01 .001"/></body>%s</worldbody></mujoco>') % (TOPZ / 2, TOPZ / 2, ''.join(B))
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
NB = len(parts); DUR = LDUR * (LMAX - int(E('LSTART', 1)) + 1) + float(E('TAIL', 1.6)); W = 2 * math.pi * FREQ
LST = int(E('LSTART', 1))
def lev(t): return min(LMAX, int(t / LDUR) + LST)
def table_xy(t):
    A = lev(t) * AMP; return A * math.sin(W * t), .35 * A * math.sin(W * .77 * t + 1.)
def table_v(t):
    A = lev(t) * AMP; return A * W * math.cos(W * t), .35 * A * W * .77 * math.cos(W * .77 * t + 1.)
for _ in range(800): mujoco.mj_step(m, d)
capz0 = [float(d.xpos[i + 2][2]) for i in CAPI]; capfall = [None] * 4
frames = []; table = []; levels = []; spf = int(round(1 / FPS / m.opt.timestep)); t = 0.; fallen_t = [None] * NB
z0 = [float(d.xpos[i + 2][2]) for i in range(NB)]
for f in range(int(DUR * FPS)):
    x, y = table_xy(t)
    frames.append([[round(float(v), 5) for v in (*d.xpos[i + 2], *d.xquat[i + 2])] for i in range(NB)]); table.append([x, y]); levels.append(lev(t))
    for i in range(NB):
        if fallen_t[i] is None and d.xpos[i + 2][2] < z0[i] - .05: fallen_t[i] = t
    for k, i in enumerate(CAPI):
        if capfall[k] is None and d.xpos[i + 2][2] < capz0[k] - .15: capfall[k] = t
    for _ in range(spf):
        x, y = table_xy(t); vx, vy = table_v(t); d.qpos[0], d.qpos[1], d.qvel[0], d.qvel[1] = x, y, vx, vy; mujoco.mj_step(m, d); t += m.opt.timestep
for k in range(4): print(TEAMS[k], 'top fell', None if capfall[k] is None else (round(capfall[k], 2), 'L%d' % lev(capfall[k])))
print('first falls', sorted(round(v, 2) for v in fallen_t if v is not None)[:6])
json.dump(dict(bricks=parts, frames=frames, table=table, levels=levels, capfall=capfall, fallen_t=fallen_t, topz=TOPZ, teams=TEAMS, pos=POS,
               params=dict(SFPS=FPS, LSTART=LST, AMP=AMP, FREQ=FREQ, LDUR=LDUR, LMAX=LMAX, CMU=CMU, SEED=int(E('SEED', 1)))), open(OUT, 'w'))
