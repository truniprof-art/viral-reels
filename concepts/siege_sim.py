# exp_siege — SAME WALL, EVERY REEL. Loose (dry, mortarless) stone-block castle wall between two fixed towers; granite balls
# fly in from a trebuchet behind the camera, one every PERIOD s (first already in flight at frame 0). Aim point per shot = random
# inside the wall face (seeded, rule fixed before the run). The wall's end state is SAVED to STATE and reloaded next reel.
# 'IN PLACE' block = moved < 12 cm from where it was BUILT (reel 1). BREACH = a 50 x 50 cm open hole in the original wall face
# (computed on a 10 cm grid from in-place blocks) whose bottom is below 1.6 m.
# usage: python3 siege_sim.py OUT.json  (env STATE (load if exists) SAVE SHOTS PERIOD V SEED R)
import mujoco, numpy as np, json, sys, os, math, random
OUT = sys.argv[1]; E = os.environ.get; FPS = 24
BL, BT, BH = .40, .25, .20; NX, NZ = 10, 12; WW = NX * BL; RHO = 2000.
NS = int(E('SHOTS', 7)); PER = float(E('PERIOD', 2.0)); V = float(E('V', 26.)); R = float(E('R', .16)); rnd = random.Random(int(E('SEED', 1)))
ST = E('STATE', ''); prev = json.load(open(ST)) if ST and os.path.exists(ST) else None
# built layout (always the same): running bond, half blocks at the ends of odd courses, merlons on top
home = []; half = []; kind = []
for c in range(NZ):
    z = c * BH + BH / 2
    if c % 2 == 0:
        for i in range(NX): home.append((-WW / 2 + BL / 2 + i * BL, 0, z)); half.append((BL / 2 - .002, BT / 2, BH / 2)); kind.append('block')
    else:
        home.append((-WW / 2 + BL / 4, 0, z)); half.append((BL / 4 - .002, BT / 2, BH / 2)); kind.append('block')
        for i in range(NX - 1): home.append((-WW / 2 + BL + i * BL, 0, z)); half.append((BL / 2 - .002, BT / 2, BH / 2)); kind.append('block')
        home.append((WW / 2 - BL / 4, 0, z)); half.append((BL / 4 - .002, BT / 2, BH / 2)); kind.append('block')
zt = NZ * BH
for i in range(0, NX, 2): home.append((-WW / 2 + BL / 2 + i * BL, 0, zt + BH / 2)); half.append((BL / 2 - .002, BT / 2, BH / 2)); kind.append('merlon')
home.append((0, 0, zt + BH * 1.5 if (NX // 2) % 2 == 0 else zt + BH / 2)); half.append((.06, .06, .06)); kind.append('gold')
home[-1] = (-WW / 2 + BL / 2 + 4 * BL, 0, zt + BH + .06)   # gold block on the middle merlon
NB = len(home)
start = prev['state'] if prev else [[*p, 1, 0, 0, 0] for p in home]
B = []
for i in range(NB):
    p = start[i]
    B.append('<body pos="%g %g %g" quat="%g %g %g %g"><freejoint/><geom type="box" size="%g %g %g" density="%g" friction=".6 .01 .001"/></body>'
             % (*p, *half[i], 8000 if kind[i] == 'gold' else RHO))
for k in range(NS):
    B.append('<body pos="%g -30 %g"><freejoint/><geom type="sphere" size="%g" density="2700" friction=".5 .01 .001"/></body>' % (k * 2 - 20, 5 + k, R))
TW = .9   # fixed towers at both ends
xml = ('<mujoco><option timestep=".0008" gravity="0 0 -9.81" cone="elliptic" impratio="3"/><worldbody>'
       '<geom type="plane" size="80 80 .1" friction=".8 .01 .001"/>'
       '<geom type="box" pos="%g 0 1.6" size="%g .9 1.6" friction=".8 .01 .001"/><geom type="box" pos="%g 0 1.6" size="%g .9 1.6" friction=".8 .01 .001"/>%s</worldbody></mujoco>'
       ) % (-WW / 2 - TW / 2 - .003, TW / 2, WW / 2 + TW / 2 + .003, TW / 2, ''.join(B))
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m); mujoco.mj_forward(m, d)
def sb(k): return NB + 1 + k   # body index of stone k
def qa(k): return 7 * (NB + k)
# stone k arrives at its aim point (wall face) at ta = .4 + k*PER with velocity (0, V, VZA); released LEAD s before (k=0: at t=0, 0.4 s before)
VZA = float(E('VZA', -3.)); LEAD = float(E('LEAD', .6))
aims = [(rnd.uniform(-WW / 2 + .5, WW / 2 - .5), rnd.uniform(.35, zt - .25)) for k in range(NS)]
def place(k, t):
    ta = .4 + k * PER; ax, az = aims[k]; u = t - ta; yh = -BT / 2 - R
    q = qa(k); d.qpos[q:q + 7] = [ax, yh + V * u, az + VZA * u - 4.905 * u * u, 1, 0, 0, 0]
    d.qvel[6 * (NB + k):6 * (NB + k) + 6] = [0, V, VZA - 9.81 * u, 0, 0, 0]
if not prev:
    for _ in range(600): mujoco.mj_step(m, d)   # settle 0.5 s
frames = []; stones = []; t = 0.; spf = int(round(1 / FPS / m.opt.timestep)); released = [False] * NS
hitt = [None] * NS; DUR = .4 + (NS - 1) * PER + float(E('TAIL', 2.2))
H0 = np.array(home)
def inplace():
    P = np.array([d.xpos[i + 1] for i in range(NB)]); return np.linalg.norm(P - H0, axis=1) < .12
def breach(ip):
    gx = np.arange(-WW / 2 + .05, WW / 2, .1); gz = np.arange(.05, zt, .1); occ = np.zeros((len(gz), len(gx)), bool)
    for i in range(NB):
        if not ip[i] or kind[i] != 'block': continue
        x0, z0 = home[i][0], home[i][2]; hx, hz = half[i][0] + .002, half[i][2]
        occ[np.ix_((gz > z0 - hz) & (gz < z0 + hz), (gx > x0 - hx) & (gx < x0 + hx))] = True
    for a in range(len(gz) - 4):
        if gz[a] > 1.6: break
        for b in range(len(gx) - 4):
            if not occ[a:a + 5, b:b + 5].any(): return True
    return False
pct = []; brt = None; goldt = None
for f in range(int(DUR * FPS)):
    for k in range(NS):
        if not released[k] and t >= .4 + k * PER - LEAD - 1e-9:
            if E('AIM') == 'blocks':   # reel 2+: aim = a random block still standing in the wall (seeded pick among in-place blocks)
                ipn = inplace(); cand = [i for i in range(NB - 1) if ipn[i]]
                if cand: j = rnd.choice(cand); aims[k] = (float(d.xpos[j + 1][0]), float(d.xpos[j + 1][2]))
            place(k, t); released[k] = True
    ip = inplace(); pc = 100. * ip[:NB - 1].sum() / (NB - 1)
    if brt is None and breach(ip): brt = t
    if goldt is None and np.linalg.norm(d.xpos[NB] - H0[-1]) > .3: goldt = t   # GOLD DOWN = gold block moved > 30 cm from its merlon
    pct.append(pc)
    frames.append([[float(v) for v in (*d.xpos[i + 1], *d.xquat[i + 1])] for i in range(NB)])
    stones.append([[float(v) for v in d.xpos[sb(k)]] if released[k] else None for k in range(NS)])
    for k in range(NS):
        if released[k] and hitt[k] is None and d.xpos[sb(k)][1] > -BT / 2 - R - .05 and t > .2: hitt[k] = t
    for _ in range(spf): mujoco.mj_step(m, d); t += m.opt.timestep
state = [[float(v) for v in (*d.xpos[i + 1], *d.xquat[i + 1])] for i in range(NB)]
ip = inplace()
print('shots', NS, 'hit t', [None if h is None else round(h, 2) for h in hitt], 'wall %', round(pct[0], 1), '->', round(pct[-1], 1), 'breach', brt, 'gold down t', goldt, 'gold in place', bool(ip[-1]))
json.dump(dict(half=half, kind=kind, frames=frames, stones=stones, R=R, hitt=hitt, pct=pct, breach=brt, goldt=goldt, aims=aims, WW=WW, TW=TW, ZT=zt,
               shot0=(prev['shots_total'] if prev else 0), params=dict(SHOTS=NS, PERIOD=PER, V=V, R=R, SEED=E('SEED', 1))), open(OUT, 'w'))
if E('SAVE'):
    json.dump(dict(state=state, shots_total=(prev['shots_total'] if prev else 0) + NS, pct=pct[-1], breach=brt if not prev or not prev.get('breach') else prev['breach']), open(E('SAVE'), 'w'))
