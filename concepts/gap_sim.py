# exp_fixit — JUST FIX IT. The exp_edge ore cart must cross a gap between two cliff ledges (far ledge DROP m lower).
# Each reel = 3 attempts, each a plain physics run with ONE visible fix set before it runs (no tuning after seeing a result).
# Physics in a track frame: track flat, gravity tilted by SLOPE degrees (downhill). Cart = box on 4 low-friction wheel spheres,
# joints: slide along, slide up/down, pitch. Optional kicker ramp (KL m long, KA degrees) ending at the lip.
# usage: python3 gap_sim.py OUT.json  (env SLOPE V0 XE GAP DROP CM KL KA X0 DUR)
import mujoco, json, sys, os, math
OUT = sys.argv[1]; E = os.environ.get; FPS = 24; g = 9.81
SL = math.radians(float(E('SLOPE', 3))); V0 = float(E('V0', 9)); XE = float(E('XE', 12)); GAP = float(E('GAP', 6)); DROP = float(E('DROP', 1))
CM = float(E('CM', 4000)); KL = float(E('KL', 0)); KA = math.radians(float(E('KA', 0))); MUW = float(E('MUW', .02))
CL = 1.1; CW = .6; CH = .5; WR = float(E('WR', .16)); X0 = float(E('X0', XE - 4.5))
cart = ('<body name="cart" pos="%g 0 %g"><joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 0 1"/><joint type="hinge" axis="0 1 0"/>'
        '<geom type="box" size="%g %g %g" mass="%g" friction=".5 .01 .001"/>' % (X0, WR * 2 + CH, CL, CW, CH, CM) +
        ''.join('<geom type="sphere" size="%g" pos="%g %g %g" mass="40" friction="%g 0 0" priority="1"/>' % (WR, sx * .75, sy * .45, -CH - WR + .02, MUW)
                for sx in (-1, 1) for sy in (-1, 1)) + '</body>')
near = '<geom type="box" size="%g 6 6" pos="%g 0 -6" friction=".6 .01 .001"/>' % ((XE + 40) / 2, (XE - 40) / 2)
far = '<geom type="box" size="30 6 6" pos="%g 0 %g" friction=".7 .01 .001"/>' % (XE + GAP + 30, -DROP - 6)
floor = '<geom type="box" size="60 30 .5" pos="%g 0 -25.5"/>' % (XE + 20)
kick = ''
if KL > 0:   # wedge = box rotated by KA, its top surface rising to height KL*sin(KA) exactly at the lip
    hz = KL * math.sin(KA); cx = XE - KL * math.cos(KA) / 2; th = .15
    kick = '<geom type="box" size="%g 1 %g" pos="%g 0 %g" euler="0 %g 0" friction=".6 .01 .001"/>' % (
        KL / 2, th, cx + th * math.sin(KA), hz / 2 - th * math.cos(KA), -math.degrees(KA))
xml = ('<mujoco><option timestep=".001" gravity="%g 0 %g" cone="elliptic"/><worldbody>%s%s%s%s%s</worldbody></mujoco>'
       % (g * math.sin(SL), -g * math.cos(SL), near, far, floor, kick, cart))
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
for _ in range(200): mujoco.mj_step(m, d)
d.qpos[0] = 0; d.qvel[0] = V0; mujoco.mj_forward(m, d)
carts = []; t = 0.; spf = int(round(1 / FPS / m.opt.timestep)); DUR = float(E('DUR', 6)); res = None; tres = None; endt = None; tlip = None
while t < DUR:
    x, z = float(d.xpos[1][0]), float(d.xpos[1][2])
    carts.append([float(v) for v in (*d.xpos[1], *d.xquat[1])] + [float(d.qvel[0])])
    if tlip is None and x + CL > XE: tlip = t
    if res is None and z < -DROP - 1.8: res = 'FAIL'; tres = t; endt = t + 1.2
    if res is None and x - CL > XE + GAP + .3 and z > -DROP - .2 and abs(d.qvel[1]) < 1.5: res = 'MADE IT'; tres = t; endt = t + 1.2
    if endt is not None and t > endt: break
    for _ in range(spf): mujoco.mj_step(m, d); t += m.opt.timestep
print('result', res, 'at %.2f' % (tres or -1), 'lip %.2f' % (tlip or -1), 'frames', len(carts), 'max x %.2f' % max(c[0] for c in carts))
json.dump(dict(cart=carts, result=res, tres=tres, tlip=tlip,
               params=dict(SLOPE=float(E('SLOPE', 3)), V0=V0, XE=XE, GAP=GAP, DROP=DROP, CM=CM, KL=KL, KA=math.degrees(KA), CL=CL, CW=CW, CH=CH, WR=WR, X0=X0, ORE=CM > 2500)), open(OUT, 'w'))
