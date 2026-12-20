# exp_gravity #1 — GRAVITY FLIP ROOM (D81). 3D cutaway room, 40 objects + 1 gold cube, gravity jumps to a new
# direction every 1.5 s (sequence from SEED, fixed before the run). One window (1.1 m) in the right wall.
# Question: does the gold cube fall out of the window before the end? One plain run, nothing tuned.
# usage: python3 gravity3d.py MODE OUTDIR   MODE = sim | still | render
import bpy, math, sys, os, json, random
MODE = sys.argv[1] if len(sys.argv) > 1 else 'sim'
OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/g3d/'
os.makedirs(OUT, exist_ok=True)
RX, RY = int(os.environ.get('RX', 432)), int(os.environ.get('RY', 768))
SAMPLES = int(os.environ.get('SAMPLES', 8))
FPS = 24; FLIP = 36; NFLIP = 8; SIMF = FLIP * (NFLIP + 1) + 12
SEED = 7
R = 2.0          # room half size (x, z from 0..4), depth y -1..1
WIN = 0.55       # half size of the window in the right wall, centred at z=2
G = 9.81
rnd = random.Random(SEED)
DIRS = {'DOWN': (0, -G), 'LEFT': (-G, 0), 'UP': (0, G), 'RIGHT': (G, 0)}
seq = ['DOWN']
for _ in range(NFLIP):
    seq.append(rnd.choice([d for d in DIRS if d != seq[-1]]))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = -0.7
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, SIMF
sc.render.image_settings.file_format = 'PNG'
sc.cycles.max_bounces = 4
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 20; rw.solver_iterations = 20
rw.point_cache.frame_start, rw.point_cache.frame_end = 1, SIMF
sc.use_gravity = True
for i, d in enumerate(seq):
    gx, gz = DIRS[d]
    for fr in (1 + i * FLIP, 1 + (i + 1) * FLIP - 1):
        sc.gravity = (gx, 0, gz); sc.keyframe_insert('gravity', frame=fr)
if sc.animation_data and sc.animation_data.action:
    try:
        for fc in sc.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    except Exception: pass

def mat(name, col, rough=.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
wallm = mat('wall', (.82, .80, .76), .8)
backm = mat('back', (.06, .10, .18), .7)
frame_m = mat('frame', (1.0, .78, .0), .4, 0, .8)
gold = mat('gold', (1.0, .55, .03), .15, 1.0, .6)
cols = [(.85, .12, .1), (.1, .45, .9), (.1, .7, .3), (.95, .95, .95), (.95, .45, .05), (.55, .2, .8)]
objm = [mat('o%d' % i, c, .35) for i, c in enumerate(cols)]

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(30); sky.sun_rotation = math.radians(200)
except Exception: pass
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0])
nt.nodes['Background'].inputs[1].default_value = .22
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(-25)))
bpy.context.object.data.energy = 3.5; bpy.context.object.data.angle = math.radians(3)
bpy.ops.object.light_add(type='AREA', location=(0, -3, 2)); a = bpy.context.object
a.data.energy = 300; a.data.size = 3; a.rotation_euler = (math.radians(90), 0, 0)

def box(cx, cy, cz, sx, sy, sz, m, render=True):
    bpy.ops.mesh.primitive_cube_add(location=(cx, cy, cz)); o = bpy.context.object
    o.scale = (sx / 2, sy / 2, sz / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if m: o.data.materials.append(m)
    bpy.ops.rigidbody.object_add(); o.rigid_body.type = 'PASSIVE'; o.rigid_body.friction = .6
    o.rigid_body.collision_margin = .01
    if not render: o.hide_render = True; o.display_type = 'WIRE'
    return o
T = 0.25
box(0, 0, -T / 2, 2 * R + 2 * T, 2.0, T, wallm)               # floor
box(0, 0, 2 * R + T / 2, 2 * R + 2 * T, 2.0, T, wallm)        # ceiling
box(-R - T / 2, 0, R, T, 2.0, 2 * R, wallm)                    # left wall
lo = R - WIN; hi = R + WIN                                     # right wall with a window
box(R + T / 2, 0, lo / 2, T, 2.0, lo, wallm)
box(R + T / 2, 0, (hi + 2 * R) / 2, T, 2.0, 2 * R - hi, wallm)
box(0, 1.0 + T / 2, R, 2 * R + 2 * T, T, 2 * R + 2 * T, backm)  # back wall
box(0, -1.0 - .05, R, 2 * R + 2 * T, .1, 2 * R + 2 * T, None, render=False)  # invisible front glass (collision only)
# black window frame (visual)
for dz in (lo, hi):
    bpy.ops.mesh.primitive_cube_add(location=(R + T / 2, -1.02, dz)); o = bpy.context.object
    o.scale = (T / 2 + .06, .05, .07); o.data.materials.append(frame_m)

objs = []; gcube = None
pos = []
for i in range(41):
    while True:
        p = (rnd.uniform(-R + .45, R - .45), rnd.uniform(-.55, .55), rnd.uniform(.6, 2 * R - .45))
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 > .55 ** 2 for q in pos): break
    pos.append(p)
    kind = 'gold' if i == 0 else rnd.choice(['cube', 'cube', 'ball', 'cyl'])
    s = .5 if kind == 'gold' else rnd.uniform(.32, .55)
    rot = (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))
    if kind in ('cube', 'gold'):
        bpy.ops.mesh.primitive_cube_add(location=p, rotation=rot); o = bpy.context.object; o.scale = (s / 2,) * 3
    elif kind == 'ball':
        bpy.ops.mesh.primitive_uv_sphere_add(radius=s / 2, location=p, segments=32, ring_count=16); o = bpy.context.object
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.mesh.primitive_cylinder_add(radius=s / 2.4, depth=s, location=p, rotation=rot); o = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(gold if kind == 'gold' else objm[i % len(objm)])
    if kind in ('cube', 'gold', 'cyl'):
        bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = .03; o.modifiers[-1].segments = 2
    bpy.ops.rigidbody.object_add(); r = o.rigid_body
    r.mass = 1.0; r.friction = .5; r.restitution = .25; r.use_deactivation = False
    r.collision_shape = 'SPHERE' if kind == 'ball' else ('CYLINDER' if kind == 'cyl' else 'BOX')
    r.collision_margin = .005
    objs.append(o)
    if kind == 'gold': gcube = o

bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 26
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
c = cam.constraints.new('TRACK_TO'); c.target = tgt
for fr, loc, tl in [(1, (1.2, -7.4, 1.5), (0.45, 0, 2.0)), (SIMF // 2, (0.5, -7.1, 2.3), (0.45, 0, 2.0)), (SIMF, (1.4, -6.9, 2.7), (0.5, 0, 2.0))]:
    cam.location = loc; cam.keyframe_insert('location', frame=fr)
    tgt.location = tl; tgt.keyframe_insert('location', frame=fr)

bpy.ops.ptcache.bake_all(bake=True)
if MODE == 'sim':
    res = {'seq': seq, 'flip': FLIP, 'frames': []}
    for fr in range(1, SIMF + 1):
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
        P = [o.evaluated_get(dg).matrix_world.translation for o in objs]
        out = sum(1 for p in P if p.x > R + T or p.x < -R - T or p.z < -T or p.z > 2 * R + T)
        gp = P[0]
        res['frames'].append((fr, out, round(gp.x, 2), round(gp.z, 2), tuple(round(v, 2) for v in sc.gravity)))
    json.dump(res, open(OUT + 'sim.json', 'w'))
    print('SEQ', seq); print('SIMDONE')
elif MODE == 'still':
    for fr in [int(x) for x in os.environ.get('FRAMES', '30').split(',')]:
        sc.frame_set(fr); sc.render.filepath = OUT + 's%03d.png' % fr
        bpy.ops.render.render(write_still=True)
    print('STILLDONE')
elif MODE == 'render':
    sc.frame_start = int(os.environ.get('START', 1)); sc.frame_end = int(os.environ.get('END', SIMF))
    sc.render.filepath = OUT + 'f'
    bpy.ops.render.render(animation=True)
    print('RENDERDONE')
