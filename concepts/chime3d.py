# exp_chime #1 — 3D CHIME RUN: one red marble zig-zags down 8 tilted metal chime plates (each plate = one note),
# knocks the walnut side walls, then flies off a lip at the bottom toward a gold cup.
# (a 10-deg test sim was too slow, 2.3 s per plate, so tilt/count changed BEFORE the counted run; cup rule unchanged)
# Everything fixed BEFORE the one plain run: plate tilt 18 deg, 6 plates, spacing 1.3 m, gap 0.5 m, lip 25 deg,
# cup placed 1.3 m past the lip end (back-of-envelope estimate, not tuned on a sim).
# usage: python3 chime3d.py sim|render OUTDIR
import bpy, math, sys, os, json
MODE = sys.argv[1] if len(sys.argv) > 1 else 'sim'
OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/ch3d/'
os.makedirs(OUT, exist_ok=True)
RX, RY = int(os.environ.get('RX', 432)), int(os.environ.get('RY', 768))
SAMPLES = int(os.environ.get('SAMPLES', 8))
FPS = 24; SIMF = int(os.environ.get('SIMF', 330))
NL = 6; TILT = math.radians(float(os.environ.get('TILTDEG', 18)))  # V3 (exp_chime #3): TILTDEG=22 (lip back to 25), the ONE change vs V1, fixed before its single run
D = 1.3; WX = 1.5; GAP = 0.5; T = 0.08; DEPTH = 0.7
MR = 0.18; Z7 = 0.9; Z0 = Z7 + (NL - 1) * D
LIP = math.radians(float(os.environ.get('LIPDEG', 25))); LIPL = 0.5; CUPD = 1.3; CUPR = 0.42; CUPH = 0.35  # V2 (exp_chime #2): LIPDEG=40, the ONE change, fixed before its single run

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = -0.4
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, SIMF
sc.render.image_settings.file_format = 'PNG'
sc.cycles.max_bounces = 4
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 30; rw.solver_iterations = 30
rw.point_cache.frame_start, rw.point_cache.frame_end = 1, SIMF

def mat(name, col, rough=.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    try: b.inputs['Coat Weight'].default_value = coat
    except Exception: pass
    return m

import colorsys
plate_m = [mat('p%d' % i, colorsys.hsv_to_rgb(i / NL * .85, .85, .9), .22, 1) for i in range(NL)]
wood = mat('wood', (.28, .14, .06), .55)
board = mat('board', (.16, .08, .035), .6)
red = mat('marble', (.85, .03, .02), .08, 0, 1)
gold = mat('gold', (1.0, .72, .2), .2, 1)
ground = mat('ground', (.35, .36, .38), .85)

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(25); sky.sun_rotation = math.radians(200)
except Exception: pass
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0])
nt.nodes['Background'].inputs[1].default_value = .35
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(-30)))
bpy.context.object.data.energy = 3.5; bpy.context.object.data.angle = math.radians(3)

def passive(o, fr=.4, rest=.5, shape='BOX'):
    bpy.ops.rigidbody.object_add(); r = o.rigid_body; r.type = 'PASSIVE'
    r.friction = fr; r.restitution = rest; r.collision_shape = shape; r.collision_margin = .002

def box(loc, size, rot_y, m, bevel=.01):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=(0, rot_y, 0))
    o = bpy.context.object; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(m)
    if bevel: bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = bevel
    return o

bpy.ops.mesh.primitive_plane_add(size=80); g = bpy.context.object; g.data.materials.append(ground); passive(g, .8, .3)

plates = []
L = 2 * WX - GAP
for i in range(NL):
    zc = Z0 - i * D
    if i % 2 == 0: cx, ang = -GAP / 2, TILT        # descends toward +x (rot_y + tilts +x end down)
    else: cx, ang = GAP / 2, -TILT
    if i == NL - 1:   # last plate: no gap on the low (-x) side, runs past the wall line, then a lip
        x_hi = WX; x_lo = -WX - 0.4; cx = (x_hi + x_lo) / 2; Lp = x_hi - x_lo
    else: Lp = L
    p = box((cx, 0, zc), (Lp / math.cos(TILT), DEPTH, T), ang, plate_m[i], .015); passive(p, .3, .55)
    plates.append(dict(z=zc, cx=cx, L=Lp, dir=1 if i % 2 == 0 else -1))
# lip at the low end of the last plate (heading -x, curving up)
p7 = plates[-1]; xe = p7['cx'] - p7['L'] / 2; ze = p7['z'] - (p7['L'] / 2) * math.tan(TILT)
lx = xe - LIPL / 2 * math.cos(LIP); lz = ze + LIPL / 2 * math.sin(LIP)
lip = box((lx - .01, 0, lz - .01), (LIPL, DEPTH, T), LIP, plate_m[-1], .015); passive(lip, .3, .3)
lip_end_x = xe - LIPL * math.cos(LIP)
# side walls (left wall stops above the last plate so the marble can leave), backboard
zt = Z0 + 0.8
box((WX + .06, 0, zt / 2 + .1), (.12, DEPTH, zt), 0, wood); passive(bpy.context.object, .4, .45)
zl0 = Z7 + .55
box((-WX - .06, 0, (zt + zl0) / 2), (.12, DEPTH, zt - zl0), 0, wood); passive(bpy.context.object, .4, .45)
box((0, DEPTH / 2 + .05, zt / 2), (2 * WX + .24, .1, zt), 0, board, 0); passive(bpy.context.object, .3, .3)
# gold cup (open cylinder ring + base), fixed position
cupx = lip_end_x - CUPD
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=CUPR, depth=CUPH, location=(cupx, 0, CUPH / 2))
cup = bpy.context.object
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
for f in cup.data.polygons: f.select = f.normal.z > .9
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.modifier_add(type='SOLIDIFY'); cup.modifiers[-1].thickness = .04
bpy.ops.object.modifier_apply(modifier=cup.modifiers[-1].name)
cup.data.materials.append(gold); passive(cup, .5, .2, 'MESH')

# marble: starts just above the high end of plate 0, already moving
x0 = -WX + .35; z0 = Z0 + (WX - .35 - GAP / 2) * math.tan(TILT) + T / 2 + MR + .35
bpy.ops.mesh.primitive_uv_sphere_add(radius=MR, location=(x0, 0, z0), segments=48, ring_count=24)
mb = bpy.context.object; bpy.ops.object.shade_smooth(); mb.data.materials.append(red)
bpy.ops.rigidbody.object_add(); r = mb.rigid_body; r.type = 'ACTIVE'; r.mass = .3; r.collision_shape = 'SPHERE'
r.friction = .3; r.restitution = .5; r.use_deactivation = False; r.collision_margin = .001
# initial velocity: animate kinematic for 2 frames, then hand over to the sim
r.kinematic = True
mb.keyframe_insert('location', frame=1)
mb.location = (x0 + 1.0 / FPS, 0, z0 - .02); mb.keyframe_insert('location', frame=2)
r.keyframe_insert('kinematic', frame=2); r.kinematic = False; r.keyframe_insert('kinematic', frame=3)

def bake():
    bpy.ops.ptcache.free_bake_all()
    with bpy.context.temp_override(scene=sc, point_cache=rw.point_cache):
        bpy.ops.ptcache.bake(bake=True)

if MODE == 'sim':
    bake(); pos = []
    for f in range(1, SIMF + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        m = mb.evaluated_get(dg).matrix_world.translation; pos.append([round(m.x, 4), round(m.y, 4), round(m.z, 4)])
    json.dump(dict(pos=pos, plates=plates, cupx=cupx, cupr=CUPR, cuph=CUPH, lip_end_x=lip_end_x, wx=WX), open(OUT + 'sim.json', 'w'))
    print('saved', OUT + 'sim.json')
    sys.exit(0)

# render: camera follows the marble path from sim.json (smoothed)
sim = json.load(open(OUT + 'sim.json')); P = sim['pos']
def smooth(k, i, n=6):
    a = [P[j][k] for j in range(max(0, i - n), min(len(P), i + n + 1))]; return sum(a) / len(a)
bpy.ops.object.empty_add(location=(0, 0, 0)); tgt = bpy.context.object
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 30
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
for f in range(1, SIMF + 1):
    i = f - 1; mx, mz = smooth(0, i), smooth(2, i)
    tgt.location = (mx * .85, 0, mz - .15); tgt.keyframe_insert('location', frame=f)
    cam.location = (mx * .8 - .3, -2.8, mz + .55); cam.keyframe_insert('location', frame=f)
if os.environ.get('CUPCAM'):   # still of the empty target cup for the opening inset (marble is at the top, not in view)
    cam.animation_data_clear(); tgt.animation_data_clear()
    tgt.location = (cupx, 0, .2); cam.location = (cupx + .9, -2.2, 1.3)
bake()
F0 = int(os.environ.get('F0', 1)); F1 = int(os.environ.get('F1', SIMF)); STEP = int(os.environ.get('STEP', 1))
FL = [int(x) for x in os.environ['FLIST'].split(',')] if os.environ.get('FLIST') else range(F0, F1 + 1, STEP)
for f in FL:
    sc.frame_set(f); sc.render.filepath = OUT + 'f%04d.png' % f
    bpy.ops.render.render(write_still=True)
print('rendered')
