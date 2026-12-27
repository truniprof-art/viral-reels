# exp_bell — DOES IT RING THE BELL? 3D chain machine (MuJoCo): steel ball already rolling down ramp 1 -> N growing dominoes on a deck
# -> last domino pushes a log off the deck -> log rolls down ramp 2 -> hits a hanging mallet (hinge) -> mallet swings up -> bell (hinge) or miss.
# Layout fixed by env before the run; ONE plain run is counted. Output: per-frame transforms + stage times + ring time.
# usage: python3 bell_sim.py OUT.json  (env ND H0 RATIO GAP LOGR LOGRHO A2 RUNL HEADRHO BELLA DUR V0)
import mujoco, numpy as np, json, sys, os, math, random
OUT = sys.argv[1]; E = os.environ.get; FPS = 24; f_ = lambda k, v: float(E(k, v))
DECKZ = .4; A1 = math.radians(f_('A1', 20)); R1L = 1.3; BR = .06
ND = int(E('ND', 8)); H0 = f_('H0', .18); RATIO = f_('RATIO', 1.12); GAP = f_('GAP', .55)
LOGR = f_('LOGR', .045); LOGL = .6; LOGRHO = f_('LOGRHO', 7800); A2 = math.radians(f_('A2', 12)); RUNL = f_('RUNL', .9)
HL = 1.06; HEADH = (.07, .12, .07); HEADRHO = f_('HEADRHO', 500); BELLA = math.radians(f_('BELLA', 25))
S = []; G = []   # S = static geoms for the renderer: (kind, pos, half, euler_deg)
def sbox(kind, pos, half, ey=0.):
    S.append(dict(kind=kind, pos=pos, half=half, ey=ey))
    G.append('<geom type="box" pos="%g %g %g" size="%g %g %g" euler="0 %g 0" friction=".7 .01 .001"/>' % (*pos, *half, ey))
# ramp 1: surface from (-R1L, DECKZ + R1L tan A1) to (0, DECKZ)
L1 = R1L / math.cos(A1); u1 = np.array([math.cos(A1), 0, -math.sin(A1)]); n1 = np.array([math.sin(A1), 0, math.cos(A1)])
top1 = np.array([-R1L, 0, DECKZ + R1L * math.tan(A1)]); mid1 = top1 + u1 * L1 / 2 - n1 * .03
sbox('ramp', mid1.tolist(), (L1 / 2, .12, .03), math.degrees(A1))
# deck
rj = random.Random(int(E('SEED', 1)))   # fresh seed per counted run: each domino set by hand is off by up to +-3 mm
dom = []; x = .32
for i in range(ND):
    h = H0 * RATIO ** i; t = .17 * h; w = .5 * h
    if i: x += dom[-1]['t'] / 2 + GAP * dom[-1]['h'] + t / 2
    dom.append(dict(h=h, t=t, w=w, x=x + rj.uniform(-.003, .003)))
last = dom[-1]; logx = last['x'] + last['t'] / 2 + f_('LOGGAP', .02) + LOGR; DECKE = logx + f_('EDGE', .15)
PH = f_('PH', .8) * last['h']   # tee (pedestal) height above the deck: ball 2 sits where the last domino hits it nearly side-on
sbox('tee', (logx, 0, DECKZ + (PH - LOGR) / 2), (.025, .025, (PH - LOGR) / 2))
sbox('deck', (DECKE / 2 - .05, 0, DECKZ / 2), (DECKE / 2 + .05, .38, DECKZ / 2))
# ramp 2 from deck edge down to the ground
R2X = DECKZ / math.tan(A2); L2 = R2X / math.cos(A2); u2 = np.array([math.cos(A2), 0, -math.sin(A2)]); n2 = np.array([math.sin(A2), 0, math.cos(A2)])
mid2 = np.array([DECKE, 0, DECKZ]) + u2 * L2 / 2 - n2 * .03
sbox('ramp', mid2.tolist(), (L2 / 2, .38, .03), math.degrees(A2))
B3N = int(E('B3', 0)); B3X = DECKE + R2X + f_('B3OFF', .25)   # optional ball 3 resting on the ground: ball 2 hits it and stops, ball 3 takes over
B4N = int(E('B4', 0)); B4X = B3X + f_('B4OFF', .25)   # optional ball 4 (lighter still) resting after ball 3: one more hand-off
B5N = int(E('B5', 0)); B5X = B4X + f_('B5OFF', .25)   # optional ball 5 (lighter again): the 8th stage
HX = (B5X if B5N else B4X if B4N else B3X if B3N else DECKE + R2X) + RUNL; HZ = HL + LOGR + .05   # mallet pivot; head centre hangs at log-centre height + .05
# (no curb: it blocked the mallet head)
# bell: hinge above; collision cylinder; its near side sits where the mallet head is at angle BELLA
hxA = HX + HL * math.sin(BELLA); hzA = HZ - HL * math.cos(BELLA)
BCX = hxA + HEADH[0] * math.cos(BELLA) + .13 + .005; BCZ = hzA; BHZ = BCZ + .26
B = []
ball0 = top1 + u1 * f_('S0', 1.15) + n1 * BR
B.append('<body name="ball" pos="%g 0 %g"><freejoint/><geom type="sphere" size="%g" density="7800" friction=".7 .01 .001"/></body>' % (ball0[0], ball0[2], BR))
for i, dd in enumerate(dom):
    B.append('<body name="d%d" pos="%g 0 %g"><freejoint/><geom type="box" size="%g %g %g" density="650" friction=".5 .01 .001"/></body>' % (i, dd['x'], DECKZ + dd['h'] / 2, dd['t'] / 2, dd['w'] / 2, dd['h'] / 2))
B.append('<body name="log" pos="%g 0 %g"><freejoint/><geom type="sphere" size="%g" density="%g" friction=".7 .01 .001"/></body>' % (logx, DECKZ + PH + .0005, LOGR, LOGRHO))
if B3N: B.append('<body name="b3" pos="%g 0 %g"><freejoint/><geom type="sphere" size="%g" density="%g" friction=".7 .01 .001"/></body>' % (B3X, LOGR + .0005, LOGR, f_('B3RHO', LOGRHO)))
if B5N: B.append('<body name="b5" pos="%g 0 %g"><freejoint/><geom type="sphere" size="%g" density="%g" friction=".7 .01 .001"/></body>' % (B5X, LOGR + .0005, LOGR, f_('B5RHO', 300)))
if B4N: B.append('<body name="b4" pos="%g 0 %g"><freejoint/><geom type="sphere" size="%g" density="%g" friction=".7 .01 .001"/></body>' % (B4X, LOGR + .0005, LOGR, f_('B4RHO', 600)))
B.append('<body name="mallet" pos="%g 0 %g"><joint name="mh" type="hinge" axis="0 1 0" damping=".05"/>'
         '<geom type="capsule" fromto="0 0 0 0 0 %g" size=".022" density="700" contype="0" conaffinity="0"/>'
         '<geom name="head" type="box" pos="0 0 %g" size="%g %g %g" density="%g" friction=".6 .01 .001"/></body>' % (HX, HZ, -HL + HEADH[2], -HL, *HEADH, HEADRHO))
B.append('<body name="bell" pos="%g 0 %g"><joint name="bh" type="hinge" axis="0 1 0" damping=".02"/>'
         '<geom name="bellg" type="cylinder" pos="0 0 %g" size=".13 .12" density="2500"/></body>' % (BCX, BHZ, BCZ - BHZ))
xml = ('<mujoco><option timestep=".0004" gravity="0 0 -9.81" integrator="implicitfast"/><worldbody>'
       '<geom type="plane" size="80 80 .1" friction=".8 .01 .001"/>%s%s</worldbody></mujoco>') % (''.join(G), ''.join(B))
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
V0 = f_('V0', 2.0) * (1 + rj.uniform(-.02, .02)); d.qvel[0:3] = u1 * V0; d.qvel[3:6] = np.cross(n1, u1) * V0 / BR
mujoco.mj_forward(m, d)
nb = m.nbody - 1; names = [m.body(i + 1).name for i in range(nb)]
gh = m.geom('head').id; gb = m.geom('bellg').id
def tilt(i):
    R = np.zeros(9); mujoco.mju_quat2Mat(R, d.xquat[i]); return math.degrees(math.acos(max(-1, min(1, R[8]))))
ev = {}; frames = []; spf = int(round(1 / FPS / m.opt.timestep)); t = 0.; DUR = f_('DUR', 12); ring = None; ringv = 0.
ib = m.body('ball').id; il = m.body('log').id; im = m.body('mallet').id; ibl = m.body('bell').id; id0 = m.body('d0').id; idl = m.body('d%d' % (ND - 1)).id
logx0 = float(d.xpos[il][0])
while t < DUR:
    frames.append([[float(v) for v in (*d.xpos[i + 1], *d.xquat[i + 1])] for i in range(nb)])
    for _ in range(spf):
        mujoco.mj_step(m, d); t += m.opt.timestep
        if 'd1' not in ev and tilt(id0) > 8: ev['d1'] = t
        if 'dl' not in ev and tilt(idl) > 8: ev['dl'] = t
        if 'log' not in ev and d.xpos[il][0] - logx0 > .03: ev['log'] = t
        if 'drop' not in ev and d.xpos[il][0] > DECKE: ev['drop'] = t
        if B3N and 'b3' not in ev and d.xpos[m.body('b3').id][0] - B3X > .02: ev['b3'] = t
        if B4N and 'b4' not in ev and d.xpos[m.body('b4').id][0] - B4X > .02: ev['b4'] = t
        if B5N and 'b5' not in ev and d.xpos[m.body('b5').id][0] - B5X > .02: ev['b5'] = t
        if 'mallet' not in ev and abs(d.qpos[m.joint('mh').qposadr[0]]) > .05: ev['mallet'] = t
        if ring is None:
            for c in d.contact[:d.ncon]:
                if {c.geom1, c.geom2} == {gh, gb}: ring = t; ringv = float(abs(d.qvel[m.joint('mh').dofadr[0]]) * HL); break
    ang = math.degrees(d.qpos[m.joint('mh').qposadr[0]])
    ev['maxang'] = max(ev.get('maxang', 0), abs(ang))
    if ring is not None and t > ring + 2.6: break
    if ring is None and 'mallet' in ev and t > ev['mallet'] + 3: break
print('events', {k: round(v, 3) for k, v in ev.items()}, 'ring', ring, 'ringv', round(ringv, 2), 'bell at deg', math.degrees(BELLA), 'frames', len(frames))
json.dump(dict(names=names, frames=frames, statics=S, ev=ev, ring=ring, ringv=ringv,
               geo=dict(BR=BR, dom=dom, LOGR=LOGR, LOGL=LOGL, HL=HL, HEADH=HEADH, HX=HX, HZ=HZ, BCX=BCX, BCZ=BCZ, BHZ=BHZ, DECKZ=DECKZ, DECKE=DECKE, B3=B3N, B4=B4N, B5=B5N),
               params={k: E(k) for k in ('ND', 'H0', 'RATIO', 'GAP', 'LOGR', 'LOGRHO', 'A2', 'RUNL', 'HEADRHO', 'BELLA', 'V0', 'S0', 'SEED', 'EDGE', 'B3', 'B3OFF', 'B3RHO', 'B4', 'B4OFF', 'B4RHO', 'B5', 'B5OFF', 'B5RHO')}), open(OUT, 'w'))
