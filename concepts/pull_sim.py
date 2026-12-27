# exp_pull — WHICH PULL DROPS THE TOWER? Giant loose wooden block tower (levels of 3 blocks, crossed each level, gold block on top).
# A steel ram (MuJoCo mocap body, kinematic) pushes ONE block out every PERIOD s. Rule fixed before the run: level chosen at random
# among levels below the top 2 that still have >=2 blocks, block chosen at random among that level's blocks; seed fixed before the run.
# usage: python3 pull_sim.py OUT.json  (env LEVELS PERIOD PUSHV SEED NPULL MAXLV = ram only hits levels 1..MAXLV; MINLV = 0-based lowest level the ram may hit)
import mujoco, numpy as np, json, sys, os, math, random
OUT = sys.argv[1]; E = os.environ.get; FPS = 24
NLV = int(E('LEVELS', 15)); PERIOD = float(E('PERIOD', 1.25)); PV = float(E('PUSHV', 2.2)); NPULL = int(E('NPULL', 30))
BL, BW, BH = 1.5, .5, .3; RHO = 600.; rnd = random.Random(int(E('SEED', 1)))
B = []; blocks = []; z = 0.
for c in range(NLV):
    for k in (-1, 0, 1):
        j = rnd.uniform(-.004, .004)
        if c % 2 == 0: pos = (j, k * (BW + .004), z + BH / 2); half = (BL / 2, BW / 2, BH / 2)
        else: pos = (k * (BW + .004), j, z + BH / 2); half = (BW / 2, BL / 2, BH / 2)
        blocks.append(dict(half=half, kind='wood', lv=c, k=k))
        B.append('<body pos="%g %g %g"><freejoint/><geom type="box" size="%g %g %g" density="%g" friction=".3 .005 .0005" solref=".004 1" solimp=".95 .99 .001"/></body>' % (*pos, *half, RHO))
    z += BH
cap = .25; blocks.append(dict(half=(cap, cap, cap), kind='cap', lv=NLV, k=0))
B.append('<body pos="0 0 %g"><freejoint/><geom type="box" size="%g %g %g" density="3000" friction=".5 .01 .001"/></body>' % (z + cap, cap, cap, cap))
CAPZ0 = z + cap
xml = ('<mujoco><option timestep=".001" gravity="0 0 -9.81" cone="elliptic" impratio="3" noslip_iterations="4"/><worldbody>'
       '<geom type="plane" size="80 80 .1" friction=".8 .01 .001"/>'
       '<body name="ram" mocap="true" pos="20 20 1"><geom type="box" size=".14 .14 .1" contype="1" conaffinity="1"/></body>%s</worldbody></mujoco>') % ''.join(B)
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
NB = len(blocks); OFF = 1   # body 0 world, 1 ram, blocks from 2
for _ in range(500): mujoco.mj_step(m, d)
home = [d.xpos[i + 2].copy() for i in range(NB)]
def bz(i): return float(d.xpos[i + 2][2])
def intact(i): return np.linalg.norm(d.xpos[i + 2] - home[i]) < float(E('INTACT', .12))
pulls = []; frames = []; ram = []; t = 0.; capfall = None; spf = int(round(1 / FPS / m.opt.timestep))
DUR = float(E('DUR', 40)); cur = None; nextp = .15; done = False; endt = None
while t < DUR:
    f = len(frames)
    frames.append([[float(v) for v in (*d.xpos[i + 2], *d.xquat[i + 2])] for i in range(NB)]); ram.append([float(v) for v in d.mocap_pos[0]])
    if capfall is None and bz(NB - 1) < CAPZ0 - 1.0: capfall = t; endt = t + 2.2
    if endt is not None and t > endt: break
    for _ in range(spf):
        if cur is None and capfall is None and t >= nextp and len(pulls) < NPULL:
            cand = [i for i in range(NB - 1) if int(E('MINLV', 0)) <= blocks[i]['lv'] < min(NLV - 2, int(E('MAXLV', 999))) and intact(i)]
            lvl = {}
            for i in cand: lvl.setdefault(blocks[i]['lv'], []).append(i)
            ok = [l for l, v in lvl.items() if len(v) >= 2]
            if ok:
                def legal(l, i):
                    rest = sorted(blocks[j]['k'] for j in lvl[l] if j != i); return (rest != [-1] and rest != [1]) or not int(E('RULE', 1))
                ok = [l for l in ok if any(legal(l, i) for i in lvl[l])]
            if ok:
                l = rnd.choice(sorted(ok)); i = rnd.choice(sorted(i for i in lvl[l] if legal(l, i))); ax = 0 if l % 2 == 0 else 1; sg = rnd.choice((-1, 1))
                p0 = d.xpos[i + 2].copy(); start = p0.copy(); start[ax] -= sg * (BL / 2 + .16)
                cur = dict(i=i, ax=ax, sg=sg, start=start, t0=t, dist=float(E('STROKE', .6))); print('pull at', round(t,2), 'moved so far', sum(1 for q in range(NB-1) if not intact(q))); pulls.append(dict(t=round(t, 3), i=i, lv=l, k=blocks[i]['k'], sg=sg))
                nextp = t + PERIOD
        if cur is not None:
            tt = t - cur['t0']; ramp = min(1., tt / .12); s = min(cur['dist'], PV * max(0., tt - .06) * ramp)
            p = cur['start'].copy(); p[cur['ax']] += cur['sg'] * s; d.mocap_pos[0] = p
            if s >= cur['dist']:   # lift the ram straight up and away (it is now clear of the tower on the far side? no: it is inside the gap) -> pull it back the way it came
                cur['back'] = cur.get('back', t); m.geom_contype[1] = 0; m.geom_conaffinity[1] = 0   # ghost on the way back (no hits on the way out)
                bt = t - cur['back']; p[cur['ax']] -= cur['sg'] * min(cur['dist'] + .3, 3. * bt); d.mocap_pos[0] = p
                if 3. * bt > cur['dist'] + .3: d.mocap_pos[0] = (20, 20, 1); cur = None; m.geom_contype[1] = 1; m.geom_conaffinity[1] = 1
        mujoco.mj_step(m, d); t += m.opt.timestep
fell = sum(1 for i in range(NB - 1) if not intact(i))
print('pulls', len(pulls), 'capfall', capfall, 'frames', len(frames), 'moved', fell)
for p in pulls: print(p)
json.dump(dict(blocks=blocks, frames=frames, ram=ram, pulls=pulls, capfall=capfall, params=dict(LEVELS=NLV, PERIOD=PERIOD, PUSHV=PV, SEED=int(E('SEED', 1)))), open(OUT, 'w'))
