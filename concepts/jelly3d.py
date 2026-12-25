# exp_jelly — JELLY SEASON (D87). Four named jelly blobs race down a staircase into ONE narrow gap.
# Physics: Blender rigid bodies (sphere colliders, bouncy), ONE plain run, seed + lineup fixed before, nothing pushed.
# Look: each visible blob follows its collider's position (not its spin, so the face stays to camera) and wobbles
# with a damped spring driven by the collider's real acceleration (squash on every landing) = an animation layer on
# top of the real run; it never changes who goes through the gap first.
# Rule fixed before the run: a blob finishes when its centre crosses the finish line just past the gap (y < FINY).
# usage: MODE=sim|render SEED=51 python3 jelly3d.py OUTDIR   (env RX RY SAMPLES NF F0 F1 RSKIP)
import bpy, math, sys, os, json, random
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/jelly/'
os.makedirs(OUT, exist_ok=True)
MODE = os.environ.get('MODE', 'sim'); SEED = int(os.environ.get('SEED', 51))
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 6))
FPS = 24; NF = int(os.environ.get('NF', 260)); GAP = float(os.environ.get("GAP", 1.0))
rnd = random.Random(SEED)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 6; sc.cycles.sample_clamp_indirect = 4
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = -.3
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF
sc.render.image_settings.file_format = 'PNG'
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 30; rw.solver_iterations = 30
rw.point_cache.frame_start, rw.point_cache.frame_end = 1, NF

def mat(name, col, rough=.5, coat=0.0, metal=0.0, sss=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in (('Coat Weight', coat), ('Subsurface Weight', sss)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    try: b.inputs['Subsurface Radius'].default_value = (.4, .25, .15)
    except Exception: pass
    if emit:
        b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
_SC = {'1': ((.92, .80, .62), (.85, .55, .62)), '2': ((.55, .88, .78), (.70, .55, .92)), '3': ((.98, .72, .55), (.50, .72, .98)), '4': ((.62, .80, .98), (.98, .62, .80)), '5': ((.75, .95, .62), (.98, .55, .45))}[os.environ.get('COURSE', '1')]
stepm = [mat('st0', _SC[0], .45), mat('st1', _SC[1], .45)]   # alternating cream / rose steps
wallm = mat('wall', (.20, .17, .32), .6); trim = mat('trim', (.95, .93, .90), .35)
gold = mat('gold', (.9, .62, .15), .25, metal=1.0)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.16, .12, .28, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .6

def rb(o, passive, shape='BOX', rest=.7, fric=.5, mass=1.0):
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.rigidbody.object_add(); r = o.rigid_body; r.collision_shape = shape; r.friction = fric
    r.restitution = rest; r.collision_margin = .002
    if passive: r.type = 'PASSIVE'
    else:
        r.mass = mass; r.linear_damping = .02; r.angular_damping = .1; r.use_deactivation = False
def box(c, s, m, rot=(0, 0, 0), phys=True, rest=.7):
    bpy.ops.mesh.primitive_cube_add(location=c); o = bpy.context.object
    o.scale = (s[0] / 2, s[1] / 2, s[2] / 2); o.rotation_euler = rot; o.data.materials.append(m)
    if phys: rb(o, True, rest=rest)
    bpy.ops.object.select_all(action='DESELECT')
    return o

WD = 4.0; NS = 8; TREAD = 1.0; RISE = .5; TT = math.radians(7)   # treads tip 7° toward the camera
Y0 = 7.0; ZTOP = 4.0
# chute (30°) feeding the stairs, already rolling at frame 0
CL = 3.4; CA = math.radians(28)
box((0, Y0 + CL / 2 * math.cos(CA), ZTOP + CL / 2 * math.sin(CA) - .15), (WD, CL, .3), stepm[1], rot=(CA, 0, 0))
COURSE = int(os.environ.get('COURSE', 1))
if COURSE == 1:
    for i in range(NS):
        yc = Y0 - (i + .5) * TREAD; zc = ZTOP - i * RISE
        box((0, yc, zc - .5), (WD, TREAD + .02, 1.0), stepm[i % 2], rot=(TT, 0, 0))
        box((0, yc - TREAD / 2 + .01, zc - .02), (WD, .05, .05), trim, rot=(TT, 0, 0), phys=False)   # white nosing
else:   # COURSE 2: one 26.6° ramp with staggered gold pins (pinball rows) instead of stairs
    RA = math.atan2(NS * RISE, NS * TREAD); RL = math.hypot(NS * RISE, NS * TREAD)
    box((0, Y0 - NS * TREAD / 2 + .3 * math.sin(RA), ZTOP - NS * RISE / 2 - .3 * math.cos(RA)), (WD, RL, .6), stepm[0], rot=(RA, 0, 0))
    def zr(y): return ZTOP - (Y0 - y) * math.tan(RA)
    rows = [(-.8, .8), (-1.1, 0, 1.1), (-.8, .8), (-1.1, 0, 1.1)] if COURSE == 2 else []
    if COURSE == 3:   # COURSE 3: ZIGZAG — 3 slanted deflector walls, alternating sides, a 1.4 m opening each time
        DL = float(os.environ.get('DL', 2.9)); DYAW = math.radians(float(os.environ.get('DYAW', 22)))
        for j in range(3):
            sx = 1 if j % 2 == 0 else -1; y = Y0 - 1.6 - j * 2.2
            xc = sx * (WD / 2 - DL * math.cos(DYAW) / 2)
            box((xc, y, zr(y) + .1), (DL, .22, 1.3), gold if j % 2 == 0 else stepm[1], rot=(0, 0, sx * DYAW), rest=.8)
    if COURSE == 4:   # COURSE 4: JUMPS — 3 round humps across the whole ramp (half-buried logs) that launch the jellies
        HR = float(os.environ.get('HR', .32)); HB = float(os.environ.get('HB', .12))
        for j in range(3):
            y = Y0 - 1.6 - j * 2.3
            bpy.ops.mesh.primitive_cylinder_add(radius=HR, depth=WD, vertices=40, location=(0, y, zr(y) + HB), rotation=(0, math.pi / 2, 0))
            o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(gold if j % 2 == 0 else stepm[1]); rb(o, True, shape='CYLINDER', rest=.8)
            bpy.ops.object.select_all(action='DESELECT')
    if COURSE == 5:   # COURSE 5: BUMPERS — 3 rows of big rubber domes (half balls) that bounce the jellies sideways
        BR = float(os.environ.get('BR', .5)); BREST = float(os.environ.get('BREST', .95))
        for j, xs_b in enumerate([(-1.0, 1.0), (0.0,), (-1.15, 1.15)]):
            y = Y0 - 1.8 - j * 2.2
            for x in xs_b:
                bpy.ops.mesh.primitive_uv_sphere_add(radius=BR, segments=40, ring_count=20, location=(x, y, zr(y) - .05))
                o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(gold if j % 2 == 0 else stepm[1]); rb(o, True, shape='SPHERE', rest=BREST)
                bpy.ops.object.select_all(action='DESELECT')
    for j, xs_ in enumerate(rows):
        y = Y0 - 1.4 - j * 1.6
        for x in xs_:
            bpy.ops.mesh.primitive_cylinder_add(radius=.18, depth=1.0, vertices=24, location=(x, y, zr(y) + .45))
            o = bpy.context.object; o.data.materials.append(gold if j % 2 == 0 else stepm[1]); rb(o, True, shape='CYLINDER', rest=.8)
            bpy.ops.object.select_all(action='DESELECT')
FL = ZTOP - NS * RISE   # floor height after the last step
FA = math.radians(float(os.environ.get("FA", 9))); FY0 = Y0 - NS * TREAD; FY1 = FY0 - 7.5
def zfl(y): return FL - (FY0 - y) * math.tan(FA)
box((0, (FY0 + FY1) / 2, zfl((FY0 + FY1) / 2) - .3), (WD + 6, FY0 - FY1, .6), stepm[0], rot=(FA, 0, 0))
# side walls along chute + stairs + floor
for sx in (-1, 1):
    box((sx * (WD / 2 + .1), (Y0 + CL + FY0 - 2.5) / 2, ZTOP - .6 if COURSE == 1 else ZTOP - 1.8), (.2, Y0 + CL - FY0 + 2.5, 5.6 if COURSE == 1 else 8.0), wallm)   # course 2: walls reach below the floor (no gap under them)
# funnel to ONE gap (width GAP) — only one blob fits through at a time
GY0, GY1 = FY0 - 2.0, FY0 - 4.2
for sx in (-1, 1):
    x0, x1 = sx * WD / 2, sx * GAP / 2
    L = math.hypot(x0 - x1, GY0 - GY1); ang = math.atan2(x0 - x1, GY0 - GY1)
    box(((x0 + x1) / 2 + sx * .1, (GY0 + GY1) / 2, zfl((GY0 + GY1) / 2) + .5), (.2, L, 1.0), wallm, rot=(0, 0, -ang))
    box((sx * (GAP / 2 + .35), GY1 - .2, zfl(GY1) + .55), (.7, .4, 1.1), gold)   # gold gate posts
FINY = GY1 - .6
box((0, FINY, zfl(FINY) + .01), (GAP + .8, .12, .02), trim, rot=(FA, 0, 0), phys=False)   # finish line
box((0, FY1 + .2, zfl(FY1) + .3), (WD + 6, .3, .6), wallm)   # low stop wall far behind the gate
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, FL - 3)); bpy.context.object.data.materials.append(mat('gr', (.08, .06, .14), .9))

NAMES = ['BLOOP', 'WOBBLES', 'JIGGY', 'SQUISH']
COLS = [(1.0, .12, .18), (1.0, .62, .05), (.25, .90, .30), (.20, .55, 1.0)]
R = .34; cols_, vis = [], []
order0 = list(range(4)); rnd.shuffle(order0)   # start spots decided by the seed
xs = [-1.35, -.45, .45, 1.35]
for slot, k in enumerate(order0):
    x = xs[slot] + rnd.uniform(-.08, .08); yy = Y0 + CL * .85 - rnd.uniform(0, .5)
    z = ZTOP + (yy - Y0) * math.tan(CA) + R + .05
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=16, ring_count=8, location=(x, yy, z)); c = bpy.context.object
    c.name = 'col_%s' % NAMES[k]; c.hide_render = True; c.display_type = 'WIRE'
    rb(c, False, shape='SPHERE', rest=.75, fric=.35, mass=1.0); bpy.ops.object.select_all(action='DESELECT')
    cols_.append((k, c))
cols_.sort(key=lambda t: t[0]); cols_ = [c for _, c in cols_]
eyew = mat('eyew', (.98, .98, .98), .2, coat=.5); eyeb = mat('eyeb', (.01, .01, .01), .1, coat=1)
for k in range(4):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=48, ring_count=24, location=(0, 0, 0)); v = bpy.context.object
    bpy.ops.object.shade_smooth(); v.name = 'blob_%s' % NAMES[k]
    v.data.materials.append(mat('jel%d' % k, tuple(c ** 2.2 for c in COLS[k]), .06, coat=1.0, sss=.35, emit=.15))
    for sx in (-1, 1):   # eyes looking at the camera (-Y)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.085, segments=20, ring_count=10, location=(sx * .12, -R * .86, .1))
        e = bpy.context.object; bpy.ops.object.shade_smooth(); e.data.materials.append(eyew); e.parent = v
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.045, segments=16, ring_count=8, location=(sx * .12, -R * .86 - .06, .09))
        p = bpy.context.object; bpy.ops.object.shade_smooth(); p.data.materials.append(eyeb); p.parent = v
    vis.append(v)

# lights + camera (low, behind the gate, looking up the stairs)
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt); tgt.location = (0, 1.5, 1.6)
def area(loc, e, size, col):
    bpy.ops.object.light_add(type='AREA', location=loc); a = bpy.context.object
    a.data.energy = e; a.data.size = size; a.data.color = col
    c2 = a.constraints.new('TRACK_TO'); c2.target = tgt; c2.track_axis = 'TRACK_NEGATIVE_Z'; c2.up_axis = 'UP_Y'
area((-6, -6, 9), 2200, 5, (1, .86, .70)); area((6, -4, 5), 900, 4, (.65, .78, 1)); area((0, 12, 10), 1200, 6, (1, .65, .8))
bpy.ops.object.camera_add(location=(float(os.environ.get('CAMX', 1.4)), FY1 + 1.0, float(os.environ.get('CAMZ', 3.4))))
cam = bpy.context.object; sc.camera = cam; cam.data.lens = float(os.environ.get('LENS', 26))
cc = cam.constraints.new('TRACK_TO'); cc.target = tgt; cc.track_axis = 'TRACK_NEGATIVE_Z'; cc.up_axis = 'UP_Y'
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 5.6
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .35

bpy.ops.ptcache.bake_all(bake=True)
PS = []
for fr in range(1, NF + 1):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
    PS.append([tuple(c.evaluated_get(dg).matrix_world.translation) for c in cols_])
# jelly wobble: damped spring d'' = -K d - C d' + G * (vertical acceleration), squash/stretch volume-preserving
K, C, G = 520.0, 9.0, .010; dt = 1.0 / FPS; SUB = 10
for k in range(4):
    d = 0.0; dv = 0.0; ph = rnd.uniform(0, 6.28)
    for f in range(NF):
        p = PS[f]; a0 = PS[max(f - 1, 0)][k]; a2 = PS[min(f + 1, NF - 1)][k]
        az = (a2[2] - 2 * p[k][2] + a0[2]) / dt ** 2 + 9.81   # >0 when the floor pushes up (landing)
        az = max(-30.0, min(az, 220.0))
        for _ in range(SUB):
            acc = -K * d - C * dv - G * az; dv += acc * dt / SUB; d += dv * dt / SUB
        d = max(-.42, min(d, .35))
        idle = .03 * math.sin(f * .55 + ph)   # a constant small jiggle so they always look alive
        sz = 1 + d + idle; sxy = 1 / math.sqrt(sz)
        v = vis[k]; v.location = (p[k][0], p[k][1], p[k][2] - R * (1 - sz)); v.scale = (sxy, sxy, sz)
        v.keyframe_insert('location', frame=f + 1); v.keyframe_insert('scale', frame=f + 1)
# follow camera: keyframed after the run from the baked positions (physics untouched)
sm = None
OX, OY, OZ = float(os.environ.get('OX', .5)), float(os.environ.get('OY', -4.6)), float(os.environ.get('OZ', 2.9))
for fr in range(1, NF + 1):
    pts = PS[fr - 1]
    if COURSE != 1:   # course 2: follow only the jellies still racing (finished ones may fly off past the stop wall)
        live = [p for p in pts if p[1] > FINY - .2]
        pts = live if live else (prev_pts if 'prev_pts' in dir() else pts)
        prev_pts = pts
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts); cz = sum(p[2] for p in pts) / len(pts)
    cy = max(cy, FINY - .3)
    c = (cx * .4, cy, cz)
    sm = c if sm is None else tuple(a + .18 * (b - a) for a, b in zip(sm, c))
    tgt.location = (sm[0], sm[1] - .4, sm[2]); tgt.keyframe_insert('location', frame=fr)
    cam.location = (sm[0] + OX, sm[1] + OY, sm[2] + OZ); cam.keyframe_insert('location', frame=fr)
if MODE == 'sim':
    from bpy_extras.object_utils import world_to_camera_view
    scr = []
    for fr in range(1, NF + 1):
        sc.frame_set(fr); scr.append([[round(q.x, 4), round(1 - q.y, 4)] for q in (world_to_camera_view(sc, cam, bpy.context.evaluated_depsgraph_get() and vis[k].matrix_world.translation) for k in range(4))])
    fin = [next((f for f in range(NF) if PS[f][k][1] < FINY), None) for k in range(4)]
    pos = [[[round(c, 3) for c in PS[f][k]] for k in range(4)] for f in range(NF)]
    json.dump(dict(pos=pos, scr=scr, fin=fin, names=NAMES, start=order0, nf=NF, fps=FPS, seed=SEED, finy=FINY), open(OUT + 'sim.json', 'w'))
    print('FINISH FRAMES', dict(zip(NAMES, fin)), 'start', order0, 'final', pos[-1])
else:
    F0 = int(os.environ.get('F0', 1)); F1 = int(os.environ.get('F1', NF)); STEP = int(os.environ.get('STEP', 1))
    for f in range(F0, F1 + 1, STEP):
        sc.frame_set(f); sc.render.filepath = OUT + 'f%04d.png' % f
        bpy.ops.render.render(write_still=True)
    print('RENDERDONE')
