# exp_giant — CAN A TINY DOMINO TOPPLE A GIANT? Domino amplification: each slab RATIO x bigger than the one before.
# MuJoCo rigid bodies, same density for all slabs; first slab gets a small push. Output: transforms per video frame.
# usage: python3 domino_sim.py OUT.json  (env N H0 RATIO GAP DUR)
import mujoco, numpy as np, json, sys, os, math
OUT = sys.argv[1]; E = os.environ.get
N = int(E('N', 13)); H0 = float(E('H0', .10)); RATIO = float(E('RATIO', 1.45)); GAP = float(E('GAP', .55)); DUR = float(E('DUR', 14)); FPS = 24
TK, WD = float(E('TK', .17)), float(E('WD', .5)); RHO = 700.
sl = []; x = 0.
for i in range(N):
    h = H0 * RATIO ** i; t = TK * h; w = WD * h
    if i: x += sl[-1]['t'] / 2 + GAP * sl[-1]['h'] + t / 2
    sl.append(dict(h=h, t=t, w=w, x=x))
B = []
for i, s in enumerate(sl):
    if i == 0:   # first slab starts tipped A0 degrees about its front-bottom edge (already falling at frame 0)
        a = math.radians(float(E('A0', 14))); cx = s['x'] + s['t'] / 2 - (s['t'] / 2) * math.cos(a) + (s['h'] / 2) * math.sin(a); cz = (s['t'] / 2) * math.sin(a) + (s['h'] / 2) * math.cos(a)
        B.append('<body name="d0" pos="%g 0 %g" euler="0 %g 0"><freejoint/><geom type="box" size="%g %g %g" density="%g" friction=".6 .01 .001"/></body>' % (cx, cz + .0005, math.degrees(a), s['t'] / 2, s['w'] / 2, s['h'] / 2, RHO)); continue
    B.append('<body name="d%d" pos="%g 0 %g"><freejoint/><geom type="box" size="%g %g %g" density="%g" friction=".6 .01 .001"/></body>'
             % (i, s['x'], s['h'] / 2, s['t'] / 2, s['w'] / 2, s['h'] / 2, RHO))
xml = '<mujoco><option timestep=".0002" gravity="0 0 -9.81" integrator="implicitfast"/><worldbody><geom type="plane" size="200 200 .1" friction=".8 .01 .001"/>%s</worldbody></mujoco>' % ''.join(B)
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
mujoco.mj_forward(m, d)
frames = []; fall = [None] * N; step_per = int(round(1 / FPS / m.opt.timestep)); nf = int(DUR * FPS)
for f in range(nf):
    fr = []
    for i in range(N):
        p = d.xpos[i + 1]; q = d.xquat[i + 1]; fr.append([float(v) for v in (*p, *q)])
        # tilt from vertical
        R = np.zeros(9); mujoco.mju_quat2Mat(R, q); tilt = math.degrees(math.acos(max(-1, min(1, R[8]))))
        if fall[i] is None and tilt > 12: fall[i] = f / FPS
    frames.append(fr)
    for _ in range(step_per): mujoco.mj_step(m, d)
down = []
for i in range(N):
    R = np.zeros(9); mujoco.mju_quat2Mat(R, d.xquat[i + 1]); down.append(math.degrees(math.acos(max(-1, min(1, R[8])))))
print('heights', ['%.2f' % s['h'] for s in sl]); print('start tip t', fall); print('final tilt', ['%.0f' % a for a in down])
json.dump(dict(slabs=sl, frames=frames, fall=fall, final_tilt=down, params=dict(N=N, H0=H0, RATIO=RATIO, GAP=GAP)), open(OUT, 'w'))
