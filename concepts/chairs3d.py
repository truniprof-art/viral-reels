# exp_chairs — MUSICAL CHAIRS 3D (Blender rigid bodies, ONE plain run, seed fixed before the run).
# A tilted wooden deck, 5 coloured blocks at the top, 4 square holes at the bottom (one block per hole),
# a stop wall behind the holes. All 5 are released at frame 1. Whoever is NOT in a hole at the end is OUT.
# Rule fixed before the run: a block is IN if its centre ends below the deck surface (local w < -0.15 m).
# usage: MODE=sim|render SEED=31 python3 chairs3d.py OUTDIR   (env RX RY SAMPLES TILT)
import bpy, math, sys, os, json, random
from mathutils import Vector
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/chairs/'
os.makedirs(OUT, exist_ok=True)
MODE = os.environ.get('MODE', 'sim'); SEED = int(os.environ.get('SEED', 31))
RX, RY = int(os.environ.get('RX', 396)), int(os.environ.get('RY', 704)); SAMPLES = int(os.environ.get('SAMPLES', 6))
TILT = math.radians(float(os.environ.get('TILT', 22)))
FPS = 24; NF = int(os.environ.get('NF', 150))
C = .50; HOLE = .90; DEPTH = .70   # v2 geometry: 62 cm blocks in 72 cm holes all stuck on the strips in the first sim
random.seed(SEED)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF
sc.render.image_settings.file_format = 'PNG'
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 40; rw.solver_iterations = 40
rw.point_cache.frame_start, rw.point_cache.frame_end = 1, NF

def mat(name, col, rough=.5, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    try: b.inputs['Coat Weight'].default_value = coat
    except Exception: pass
    return m
wood = mat('deck', (.50, .30, .13), .5); dark = mat('pit', (.05, .04, .03), .8); rail = mat('rail', (.85, .85, .9), .3)
cols = [(.95, .08, .05), (1.0, .45, .02), (.98, .80, .05), (.10, .75, .25), (.08, .35, .95)]
bm = [mat('blk%d' % i, c, .2, .8) for i, c in enumerate(cols)]
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.92, .55, .62, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .7
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(35), math.radians(-20), math.radians(20)))
bpy.context.object.data.energy = 4.0; bpy.context.object.data.angle = math.radians(3)

ct, st = math.cos(TILT), math.sin(TILT)
def world(u, v, wn): return (u, v * ct - wn * st, v * st + wn * ct)
def box(u, v, wn, su, sv, sw, m, passive=True, bevel=0, rz=0.0):
    bpy.ops.mesh.primitive_cube_add(location=world(u, v, wn)); o = bpy.context.object
    o.scale = (su / 2, sv / 2, sw / 2); o.rotation_euler = (TILT, 0, rz)
    if bevel:
        bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = bevel / (sw / 2); o.modifiers[-1].segments = 3
    o.data.materials.append(m)
    bpy.ops.rigidbody.object_add(); r = o.rigid_body; r.collision_shape = 'BOX'; r.friction = .12
    r.collision_margin = .001; r.restitution = .15
    if passive: r.type = 'PASSIVE'
    else: r.mass = 200
    return o

T = .3; WD = 4.5; HU = [-1.65, -.55, .55, 1.65]; HV0, HV1 = -2.96, -2.06; TOPV = 4.2; BOTV = -3.12
# deck: big top slab, hole row strips, bottom strip
box(0, (HV1 + TOPV) / 2, -T / 2, WD, TOPV - HV1, T, wood)
box(0, (BOTV + HV0) / 2, -T / 2, WD, HV0 - BOTV, T, wood)
edges = [-WD / 2] + sum([[u - HOLE / 2, u + HOLE / 2] for u in HU], []) + [WD / 2]
for a, b in zip(edges[0::2], edges[1::2]):
    box((a + b) / 2, (HV0 + HV1) / 2, -T / 2, b - a, HV1 - HV0, T, wood)
for u in HU:   # pits
    box(u, (HV0 + HV1) / 2, -DEPTH - .05, HOLE, HOLE, .1, dark)
    box(u - HOLE / 2 - .02, (HV0 + HV1) / 2, -T - (DEPTH - T) / 2, .04, HOLE, DEPTH - T, dark)
    box(u + HOLE / 2 + .02, (HV0 + HV1) / 2, -T - (DEPTH - T) / 2, .04, HOLE, DEPTH - T, dark)
    box(u, HV0 - .02, -T - (DEPTH - T) / 2, HOLE, .04, DEPTH - T, dark)
    box(u, HV1 + .02, -T - (DEPTH - T) / 2, HOLE, .04, DEPTH - T, dark)
# rails: sides + stop wall
box(-WD / 2 - .08, (BOTV + TOPV) / 2, .25, .16, TOPV - BOTV, .5, rail)
box(WD / 2 + .08, (BOTV + TOPV) / 2, .25, .16, TOPV - BOTV, .5, rail)
box(0, BOTV - .08, .25, WD + .32, .16, .5, rail)
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -3.2)); bpy.context.object.data.materials.append(mat('gr', (.55, .30, .40), .9))

blocks = []; plan = []
for k, u0 in enumerate([-1.8, -.9, 0, .9, 1.8]):
    du, dv = random.uniform(-.12, .12), random.uniform(-.35, .35); rz = random.uniform(-8, 8)
    plan.append(dict(u=round(u0 + du, 3), v=round(3.4 + dv, 3), rz=round(rz, 1)))
    blocks.append(box(u0 + du, 3.4 + dv, C / 2 + .002, C, C, C, bm[k], passive=False, bevel=.03, rz=math.radians(rz)))

# camera: below the stop wall, looking up the slope (blocks race toward the lens)
bpy.ops.object.camera_add(location=(0, -7.6, 4.4)); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 34
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt); tgt.location = world(0, -.3, 0)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'

bpy.ops.ptcache.bake_all(bake=True)
if MODE == 'sim':
    res = []
    for fr in range(1, NF + 1):
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); row = []
        for o in blocks:
            p = o.evaluated_get(dg).matrix_world.translation
            u, v, wn = p.x, p.y * ct + p.z * st, -p.y * st + p.z * ct
            row.append([round(u, 3), round(v, 3), round(wn, 3)])
        res.append(row)
    fin = res[-1]; inside = [r[2] < -.15 for r in fin]
    # screen positions (normalized 0..1, top-left origin) for labels
    from bpy_extras.object_utils import world_to_camera_view
    scr = []
    for fr in range(1, NF + 1):
        sc.frame_set(fr); row = []
        for o in blocks:
            q = world_to_camera_view(sc, cam, o.matrix_world.translation); row.append([round(q.x, 4), round(1 - q.y, 4)])
        scr.append(row)
    json.dump(dict(pos=res, scr=scr, inside=inside, plan=plan, nf=NF, seed=SEED), open(OUT + 'sim.json', 'w'))
    print('INSIDE', inside, 'final', fin)
else:
    F0 = int(os.environ.get('F0', 1)); F1 = int(os.environ.get('F1', NF))
    for f in range(F0, F1 + 1):
        sc.frame_set(f); sc.render.filepath = OUT + 'f%04d.png' % f
        bpy.ops.render.render(write_still=True)
    print('RENDERDONE')
