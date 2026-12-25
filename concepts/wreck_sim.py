# exp_wreck — HOW MUCH OF THE TRUCK IS LEFT? One pickup, one straight test track, 14 bolt-on parts.
# Physics: MuJoCo (full 3D rigid bodies, suspension, wheel motors, contacts both ways). Every part is welded to the
# chassis; a weld lets go when the force through it passes that part's limit. All limits are fixed in PARTS below.
# Driver = cruise control + lane keeping only (no knowledge of the obstacles). Output: transforms per video frame.
# usage: python3 wreck_sim.py OUT.json   (env SEED)
import mujoco, numpy as np, json, sys, os, math
OUT = sys.argv[1]; SEED = int(os.environ.get('SEED', 1)); rng = np.random.default_rng(SEED)
FPS = 24; DUR = float(os.environ.get('DUR', 17)); V0 = float(os.environ.get('V0', 14.0)); DT = .001; LIM = float(os.environ.get('LIM', 1.6))
# part: centre (x,y,z) relative to the chassis origin, half sizes, mass kg, weld limit N
PARTS = {
 'bumper_f': ((2.42, 0, -.18), (.14, .98, .16), 28, 11000), 'bumper_r': ((-2.45, 0, -.15), (.12, .95, .14), 24, 7500),
 'hood': ((1.55, 0, .47), (.68, .80, .05), 22, 9500), 'door_l': ((.10, .97, .22), (.52, .05, .40), 26, 7500),
 'door_r': ((.10, -.97, .22), (.52, .05, .40), 26, 7500), 'lightbar': ((.05, 0, 1.33), (.10, .72, .09), 10, 2400),
 'tailgate': ((-2.33, 0, .30), (.05, .82, .24), 20, 4600), 'fender_fl': ((1.55, 1.02, .28), (.62, .16, .10), 9, 4600),
 'fender_fr': ((1.55, -1.02, .28), (.62, .16, .10), 9, 4600), 'fender_rl': ((-1.55, 1.02, .28), (.62, .16, .10), 9, 3600),
 'fender_rr': ((-1.55, -1.02, .28), (.62, .16, .10), 9, 3600), 'spare': ((-1.35, 0, .52), (.42, .42, .14), 30, 6000),
 'stack_l': ((-.72, .72, .92), (.07, .07, .62), 8, 3300), 'stack_r': ((-.72, -.72, .92), (.07, .07, .62), 8, 3300)}
WX, WY, WR = 1.55, 1.05, .62
Z0 = 1.05
B = []; props = []   # world bodies xml, render list
def prop(name, kind, pos, half, mass, euler=(0, 0, 0), shape='box', fr='.7 .02 .002'):
    size = '%g %g %g' % tuple(half) if shape == 'box' else '%g %g' % (half[0], half[2])
    B.append('<body name="%s" pos="%g %g %g" euler="%g %g %g"><freejoint/><geom type="%s" size="%s" mass="%g" friction="%s" contype="8" conaffinity="47"/></body>'
             % (name, *pos, *euler, shape, size, mass, fr)); props.append(dict(name=name, kind=kind, half=list(half), shape=shape))
statics = []
def static(kind, pos, half, euler=(0, 0, 0), shape='box'):
    size = '%g %g %g' % tuple(half) if shape == 'box' else '%g %g' % (half[0], half[2])
    B.append('<geom type="%s" pos="%g %g %g" euler="%g %g %g" size="%s" friction="1 .02 .002"/>' % (shape, *pos, *euler, size))
    statics.append(dict(kind=kind, pos=list(pos), half=list(half), euler=list(euler), shape=shape))
GAP0, GAP1 = 168.0, 181.0   # canyon
static('ground', (GAP0 / 2 - 30, 0, -.5), (GAP0 / 2 + 30, 40, .5)); static('ground', (GAP1 + 60, 0, -.5), (60, 40, .5))
static('pit', ((GAP0 + GAP1) / 2, 0, -7.5), (30, 40, .5))
def ramp(x0, L, h, w=2.0, kind='ramp'):
    a = math.atan2(h, L); hl = math.hypot(L, h) / 2; t = .08
    static(kind, (x0 + L / 2 + math.sin(a) * t, 0, h / 2 - math.cos(a) * t), (hl, w, t), (0, -math.degrees(a), 0))
j = lambda s: rng.uniform(-s, s)
# 1 wooden barricade: boards nailed to a frame (they let go when the truck's nose arrives)
nailed = []   # (name, x) -> weld to the world, released at contact
for r in range(int(os.environ.get('ROWS', 7))):
    for c in range(2):
        n = 'plank%d_%d' % (r, c); prop(n, 'plank', (10 + (.04 if c else 0), (c - .5) * 2.1, .14 + r * .20), (.02, 1.04, .09), 2.2, (0, 0, 0)); nailed.append((n, 10))
# 2 three kerbs
for i in range(3): static('kerb', (24 + i * 4.2, 0, .0), (.45, 2.2, .15))
# 3 ramp over parked cars
ramp(41, 6, 1.7)
for i in range(3):
    x = 50.2 + i * 2.3; n = 'car%d' % i
    B.append('<body name="%s" pos="%g 0 .62" euler="0 0 90"><freejoint/><geom type="box" size="2.05 .86 .36" mass="800"/><geom type="box" pos="-.15 0 .60" size="1.0 .74 .26" mass="150"/></body>' % (n, x))
    props.append(dict(name=n, kind='car', half=[2.05, .86, .62], shape='box'))
# 4 barrel pyramid
k = 0
for r in range(4):
    for c in range(6 - r): prop('drum%d' % k, 'drum', (77 + j(.02), (c - (5 - r) / 2) * .64, .46 + r * .925), (.30, .30, .45), 9, shape='cylinder'); k += 1
# 5 glass wall: panes cut into tiles (safety glass), fixed in a frame until the nose arrives
for r in range(8):
    for c in range(11):
        n = 'glass%d_%d' % (r, c); prop(n, 'glass', (94, (c - 5) * .40, .22 + r * .40), (.012, .19, .19), 1.5); nailed.append((n, 94))
# 6 swinging battering logs
for i, (x, s) in enumerate([(108, 1), (116, -1)]):
    static('gantry', (x, 0, 7.6), (.18, 7.2, .18)); static('gantry', (x, 7.0, 3.7), (.18, .18, 3.7)); static('gantry', (x, -7.0, 3.7), (.18, .18, 3.7))
    B.append('<body name="ram%d" pos="%g 0 7.4"><joint name="ramj%d" type="hinge" axis="1 0 0" damping="20"/><geom type="capsule" fromto="0 0 0 0 0 -5.0" size=".05" mass="20" contype="0" conaffinity="0"/><geom type="cylinder" pos="0 0 -5.6" euler="90 0 0" size=".42 1.3" mass="420"/></body>' % (i, x, i))
    props.append(dict(name='ram%d' % i, kind='ram', half=[.42, .42, 1.3], shape='ram'))
# 7 low beam
static('beam', (131, 0, 2.55), (.16, 3.6, .16)); static('gantry', (131, 3.5, 1.2), (.16, .16, 1.2)); static('gantry', (131, -3.5, 1.2), (.16, .16, 1.2))
# 8 half-buried logs
for i in range(5): static('log', (141 + i * 2.6 + j(.2), 0, -.05), (.34, .34, 2.6), (90, 0, j(12)), 'cylinder')
# 9 ramp over the canyon, finish arch behind it
ramp(GAP0 - 9, 9, 2.0, 2.4)
FIN = GAP1 + 14.0
parts = ''.join('<body name="%s" pos="%g %g %g"><freejoint/><geom name="g_%s" type="box" size="%g %g %g" mass="%g" contype="2" conaffinity="9" friction=".5 .01 .001"/></body>'
                % (n, p[0], p[1], p[2] + Z0, n, *h, m) for n, (p, h, m, F) in PARTS.items())
wh = ''
for n, x, y in (('fl', WX, WY), ('fr', WX, -WY), ('rl', -WX, WY), ('rr', -WX, -WY)):
    steer = '<joint name="st_%s" type="hinge" axis="0 0 1" range="-20 20" limited="true" damping="60" armature="2"/>' % n if n[0] == 'f' else ''
    wh += '''<body name="hub_%s" pos="%g %g -.42"><joint name="su_%s" type="slide" axis="0 0 1" stiffness="38000" damping="4200" range="-.34 .32" limited="true" springref="-.11"/>%s
      <geom type="sphere" size=".08" mass="18" contype="0" conaffinity="0"/>
      <body name="wh_%s"><joint name="ro_%s" type="hinge" axis="0 1 0" armature=".6" damping="1"/><geom name="w_%s" type="cylinder" euler="90 0 0" size="%g .24" mass="42" contype="16" conaffinity="1" friction="1.3 .02 .002"/></body></body>''' % (n, x, y, n, steer, n, n, n, WR)
act = ''.join('<motor name="m_%s" joint="ro_%s" ctrlrange="-2600 2600" ctrllimited="true"/>' % (n, n) for n in ('fl', 'fr', 'rl', 'rr'))
act += ''.join('<position name="s_%s" joint="st_%s" kp="4000"/>' % (n, n) for n in ('fl', 'fr'))
eq = ''.join('<weld name="n_%s" body1="%s"/>' % (n, n) for n, x in nailed) + ''.join('<weld name="e_%s" body1="chassis" body2="%s" solref=".006 1"/>' % (n, n) for n in PARTS)
xml = '''<mujoco><compiler angle="degree" autolimits="false"/><option timestep="%g" integrator="implicitfast" cone="elliptic"/><size memory="400M"/>
<default><geom contype="1" conaffinity="3" solref=".015 1"/></default><worldbody>%s
<body name="chassis" pos="0 0 %g"><freejoint/>
 <geom name="tub" type="box" size="2.25 .86 .24" pos="0 0 .02" mass="1250" contype="4" conaffinity="9" friction=".4 .01 .001"/>
 <geom name="cab" type="box" size=".62 .80 .42" pos=".02 0 .80" mass="150" contype="4" conaffinity="9" friction=".4 .01 .001"/>
 <geom name="plow" type="box" size=".12 1.30 .42" pos="2.40 0 -.33" mass="1" contype="32" conaffinity="8" friction=".2 .01 .001"/>
 %s</body>%s</worldbody><equality>%s</equality><actuator>%s</actuator></mujoco>''' % (DT, ''.join(B), Z0, wh, parts, eq, act)
xml = xml.replace('<geom contype="1" conaffinity="3" solref', '<geom contype="1" conaffinity="31" solref')
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
ch = bid('chassis')
for i, (A, D) in enumerate(((55, os.environ.get('RD0', 105)), (-55, os.environ.get('RD1', 75)))):   # logs already swinging: amplitude + phase
    A, D = math.radians(A), math.radians(float(D)); d.qpos[m.jnt_qposadr[jid('ramj%d' % i)]] = A * math.cos(D); d.qvel[m.jnt_dofadr[jid('ramj%d' % i)]] = -A * math.sin(D) * 2 * math.pi / 4.85
for n in ['chassis'] + list(PARTS): d.qvel[m.body_dofadr[bid(n)]] = V0
for n in ('fl', 'fr', 'rl', 'rr'): d.qvel[m.jnt_dofadr[jid('ro_' + n)]] = V0 / WR
eqid = {n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_EQUALITY, 'e_' + n) for n in PARTS}
nail = [[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_EQUALITY, 'n_' + n), x, 1] for n, x in nailed]
names = ['chassis'] + ['wh_' + n for n in ('fl', 'fr', 'rl', 'rr')] + list(PARTS) + [p['name'] for p in props]
ids = [bid(n) for n in names]
mujoco.mj_forward(m, d); ncf = np.zeros(6); frames = []; lost = []; hits = []; impf = 0.0; fin = None
N = int(DUR * FPS); sub = 1 / FPS / DT; step = 0
over = {n: 0 for n in PARTS}
for f in range(N):
    frames.append([[round(float(v), 4) for v in d.xpos[i]] + [round(float(v), 4) for v in d.xquat[i]] for i in ids])
    impf = 0.0
    while step < (f + 1) * sub:
        t = d.time; R = d.xmat[ch].reshape(3, 3); vx = d.cvel[ch][3]
        yaw = math.atan2(R[1, 0], R[0, 0]); up = R[2, 2]; y = d.xpos[ch][1]
        st = float(np.clip(-1.4 * yaw - .10 * y, -.3, .3))
        for i, n in enumerate(('fl', 'fr', 'rl', 'rr')):
            w = d.qvel[m.jnt_dofadr[jid('ro_' + n)]]
            d.ctrl[i] = np.clip(700 * (V0 / WR - w), -1500, 2600) if up > .3 else 0
        d.ctrl[4] = d.ctrl[5] = st
        mujoco.mj_step(m, d); step += 1
        nose = d.xpos[ch][0] + 2.56 * R[0, 0]
        for q in nail:
            if q[2] and nose > q[1] - .03: d.eq_active[q[0]] = 0; q[2] = 0
        if t > .15:
            ne = d.ne
            for n in PARTS:
                e = eqid[n]
                if not d.eq_active[e]: continue
                rows = np.where(d.efc_id[:ne] == e)[0]
                F = float(np.linalg.norm(d.efc_force[rows][:3])) if len(rows) else 0
                over[n] = over[n] + 1 if F > LIM * PARTS[n][3] else 0
                if over[n] >= int(os.environ.get('HOLD', 6)): d.eq_active[e] = 0; lost.append([round(t, 3), n, round(F)])
        for c in range(d.ncon):
            con = d.contact[c]; b1, b2 = m.geom_bodyid[con.geom1], m.geom_bodyid[con.geom2]
            r1, r2 = m.body_rootid[b1], m.body_rootid[b2]
            if (r1 == ch) != (r2 == ch) and step % 4 == 0:
                g = con.geom1 if r1 == ch else con.geom2
                mujoco.mj_contactForce(m, d, c, ncf)
                isw = (m.geom(g).name or '').startswith('w_')
                impf = max(impf, abs(ncf[0]) * (.35 if isw else 1))
    hits.append(round(impf)); 
    if fin is None and d.xpos[ch][0] > FIN: fin = round(d.time, 2)
P = np.array([fr[0][:3] for fr in frames]); ups = [1 - 2 * (fr[0][4] ** 2 + fr[0][5] ** 2) for fr in frames]
json.dump(dict(fps=FPS, names=names, frames=frames, lost=lost, hits=hits, props=props, statics=statics, parts={k: dict(pos=v[0], half=v[1]) for k, v in PARTS.items()},
               fin=fin, finx=FIN, gap=[GAP0, GAP1], wr=WR, wx=WX, wy=WY, seed=SEED), open(OUT, 'w'))
print('fin', fin, 'lost', len(lost), lost)
for f in range(0, N, 12): print('%.1f x%.1f y%.1f z%.2f up%.2f' % (f / FPS, *P[f], ups[f]), end=' | ')
print()
for i, x in enumerate((108, 116)):
    f = int(np.argmax(P[:, 0] > x - 1)); q = frames[f][names.index('ram%d' % i)]; a = 2 * math.atan2(q[4], q[3]); print('ram%d t%.2f y %.1f ang %.0f truck y %.1f' % (i, f / FPS, 5.6 * math.sin(a), math.degrees(a), P[f][1]))
