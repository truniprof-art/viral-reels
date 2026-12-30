# exp_edge — STOP BEFORE THE EDGE? A loaded steel ore cart (2 t) already rolling downhill at frame 0 smashes through rows of loose
# barriers (hay bales, water barrels, wooden crates) on a track that ends at a quarry edge. Physics is computed in a track frame with
# the track flat and gravity tilted by SLOPE degrees (identical physics to a tilted track; the renderer tilts the scene back).
# Cart = box on 4 low-friction wheel spheres (wheel friction MUW stands in for rolling resistance); it rides the rails: joints = slide along, slide up/down, pitch (no yaw/side drift).
# Barrier rows, materials, masses and the seed (sub-cm placement jitter) are fixed before the counted run.
# usage: python3 edge_sim.py OUT.json  (env SLOPE V0 XE ROWS GAPX MUW SEED DUR)
import mujoco, numpy as np, json, sys, os, math, random
OUT = sys.argv[1]; E = os.environ.get; FPS = 24
SL = math.radians(float(E('SLOPE', 4))); V0 = float(E('V0', 9)); XE = float(E('XE', 36)); MUW = float(E('MUW', .02))
ROWS = [r for r in E('ROWS', 'hay,barrel,crate,hay,barrel,crate,hay,barrel').split(',') if r]; GX = float(E('GAPX', 4)); X1 = float(E('X1', 4))
rnd = random.Random(int(E('SEED', 1))); g = 9.81
B = []; items = []
def add(kind, pos, size, dens, fr):
    j = [rnd.uniform(-.01, .01) for _ in range(2)]; p = (pos[0] + j[0], pos[1] + j[1], pos[2]); yaw = rnd.uniform(-2, 2)
    if kind == 'barrel': gx = '<geom type="cylinder" size="%g %g" density="%g" friction="%g .01 .001"/>' % (size[0], size[1], dens, fr)
    else: gx = '<geom type="box" size="%g %g %g" density="%g" friction="%g .01 .001"/>' % (*size, dens, fr)
    B.append('<body pos="%g %g %g" euler="0 0 %g"><freejoint/>%s</body>' % (*p, yaw, gx)); items.append(dict(kind=kind, size=list(size), x0=pos[0]))
for r, kind in enumerate(ROWS):
    x = X1 + r * GX
    if kind == 'hay':     # 2 big round-cornered square bales across, 2 high? -> 2 across x 2 high, ~200 kg each
        for y in (-.4, .4):
            for z in (.35, 1.05): add('hay', (x, y, z), (.35, .38, .34), 190 / (.7 * .76 * .68), .7)
    elif kind == 'barrel': # 3 water-filled plastic barrels (~200 kg)
        for y in (-.5, 0, .5): add('barrel', (x, y, .45), (.24, .44), 200 / (math.pi * .24 ** 2 * .88), .6)
    elif kind == 'concrete': # 3 precast concrete blocks across (0.5 x 0.48 x 0.8 m, ~460 kg each) — the heavy barrier
        for y in (-.5, 0, .5): add('concrete', (x, y, .4), (.25, .24, .4), 2400, .7)
    elif kind == 'crate':  # 3 across x 2 high wooden crates of stones (~120 kg)
        for y in (-.5, 0, .5):
            for z in (.26, .79): add('crate', (x, y, z), (.24, .24, .25), 120 / (.48 * .48 * .5), .6)
CL = 1.1; CW = .6; CH = .5; WR = .16; CM = float(E('CM', 2000))
cart = ('<body name="cart" pos="0 0 %g"><joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 0 1"/><joint type="hinge" axis="0 1 0"/><geom type="box" size="%g %g %g" mass="%g" friction=".4 .01 .001"/>' % (WR * 2 + CH, CL, CW, CH, CM) +
        ''.join('<geom type="sphere" size="%g" pos="%g %g %g" mass="40" friction="%g .0 .0" priority="1"/>' % (WR, sx * .75, sy * .45, -CH - WR + .02, MUW) for sx in (-1, 1) for sy in (-1, 1)) + '</body>')
S0 = E('SAND0'); MUS = float(E('MUS', .3))
def seg(a, b, extra=''): return '<geom type="box" size="%g 6 .5" pos="%g 0 -.5" %s/>' % ((b - a) / 2, (a + b) / 2, extra or 'friction=".6 .01 .001"')
if S0: s0, s1 = float(S0), float(E('SAND1', XE)); BED = seg(-20, s0) + seg(s0, s1, 'friction="%g .01 .001" priority="2"' % MUS) + (seg(s1, XE) if s1 < XE else '')
else: BED = seg(-20, XE)
R0 = E('RAMP0')   # BARRIER V2: uphill gravel escape ramp from RAMP0 to the lip, rising RAMPA deg relative to the track, friction MUR on the wheels
if R0:
    r0 = float(R0); ra = math.radians(float(E('RAMPA', 14))); MUR = float(E('MUR', .2)); Lr = (XE - r0) / math.cos(ra); TH2 = .5
    cxr = r0 + (Lr / 2) * math.cos(ra) + TH2 * math.sin(ra); czr = (Lr / 2) * math.sin(ra) - TH2 * math.cos(ra)
    BED = seg(-20, r0) + '<geom type="box" size="%g 6 %g" pos="%g 0 %g" euler="0 %g 0" friction="%g .01 .001" priority="2"/>' % (Lr / 2, TH2, cxr, czr, -math.degrees(ra), MUR) + seg(r0, XE)
xml = ('<mujoco><option timestep=".001" gravity="%g 0 %g" cone="elliptic" impratio="2"/><worldbody>'
       '%s'          # plateau / track bed, ends at x = XE (BARRIER V1: optional sand arrester bed SAND0..SAND1, friction MUS on the wheels)
       '<geom type="box" size="40 30 .5" pos="%g 0 -14.5" friction=".6 .01 .001"/>'        # quarry floor 14 m below
              '%s%s</worldbody></mujoco>') % (g * math.sin(SL), -g * math.cos(SL), BED, XE + 40, cart, ''.join(B))
m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
NI = len(items)
for _ in range(300): mujoco.mj_step(m, d)   # let barriers settle (cart starts at rest here)
d.qvel[0] = V0   # cart already rolling at frame 0
frames = []; carts = []; t = 0.; spf = int(round(1 / FPS / m.opt.timestep)); DUR = float(E('DUR', 14)); hits = []; over = None; stop = None
hit_rows = set(); endt = None
while t < DUR:
    cx = float(d.xpos[1][0]); vx = float(d.qvel[0])
    frames.append([[float(v) for v in (*d.xpos[i + 2], *d.xquat[i + 2])] for i in range(NI)])
    carts.append([float(v) for v in (*d.xpos[1], *d.xquat[1])] + [vx])
    for r in range(len(ROWS)):
        if r not in hit_rows and cx + CL >= X1 + r * GX - .4: hit_rows.add(r); hits.append(dict(t=round(t, 3), row=r, kind=ROWS[r], v=round(vx, 2)))
    if over is None and d.xpos[1][2] < -.6 and cx > XE - 1: over = t; endt = t + 1.6
    if over is None and stop is None and t > .5 and abs(vx) < .03: stop = t; endt = t + 1.2
    if endt is not None and t > endt: break
    for _ in range(spf): mujoco.mj_step(m, d); t += m.opt.timestep
front = max(c[0] for c in carts[:len(carts)]) + CL
print('rows hit', len(hits), 'over', over, 'stop', stop, 'max front x %.2f (edge %.1f) gap %.2f' % (front, XE, XE - front), 'frames', len(frames))
for h in hits: print(h)
json.dump(dict(items=items, frames=frames, cart=carts, hits=hits, over=over, stop=stop,
               params=dict(RAMP0=float(R0) if R0 else None, RAMPA=float(E('RAMPA', 14)), MUR=float(E('MUR', .2)), SAND0=float(S0) if S0 else None, SAND1=float(E('SAND1', XE)) if S0 else None, MUS=MUS, SLOPE=float(E('SLOPE', 4)), V0=V0, XE=XE, ROWS=ROWS, GAPX=GX, X1=X1, MUW=MUW, CM=CM, CL=CL, CW=CW, CH=CH, WR=WR, SEED=int(E('SEED', 1)))), open(OUT, 'w'))
