# exp_hole — WILL IT CLOSE THE HOLE? (3D, Blender rigid bodies, ONE plain run).
# A square hole in a wooden deck, 3x3 cells, 4 cells already filled. 5 coloured blocks drop one every 1.5 s
# (aim = the empty cells; offsets/rotations from a fixed SEED, set BEFORE the run). Real Bullet physics.
# Rule fixed before the run: CLOSED if, at the last frame, every block's top is <= deck top + 4 cm; else JAMMED.
# usage: MODE=sim|render SHAPE=square|plus SEED=21 python3 hole3d.py OUTDIR   (env RX RY SAMPLES)
import bpy, math, sys, os, json, random
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/hole/'
os.makedirs(OUT, exist_ok=True)
MODE = os.environ.get('MODE', 'sim'); SEED = int(os.environ.get('SEED', 21))
RX, RY = int(os.environ.get('RX', 396)), int(os.environ.get('RY', 704)); SAMPLES = int(os.environ.get('SAMPLES', 8))
FPS = 24; GAP = 36; REL = [1 + GAP * i for i in range(5)]; NF = REL[-1] + 72
C = .66; SLOT = .72; HOLE = 3 * SLOT; DEPTH = C   # cube 66 cm, slot 72 cm
random.seed(SEED)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0.0
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF
sc.render.image_settings.file_format = 'PNG'
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 30; rw.solver_iterations = 40
rw.point_cache.frame_start, rw.point_cache.frame_end = 1, NF

def mat(name, col, rough=.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    try: b.inputs['Coat Weight'].default_value = coat
    except Exception: pass
    return m
wood = mat('deck', (.42, .22, .09), .55); dark = mat('pit', (.06, .04, .03), .8)
pale = mat('pre', (.80, .68, .50), .5)
cols = [(.95, .08, .05), (1.0, .45, .02), (.98, .80, .05), (.10, .75, .25), (.08, .35, .95)]
bm = [mat('blk%d' % i, c, .2, 0, .8) for i, c in enumerate(cols)]

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .65, .85, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .6
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40), math.radians(15), math.radians(-30)))
bpy.context.object.data.energy = 4.0; bpy.context.object.data.angle = math.radians(3)

def box(loc, sx, sy, sz, m, passive=True, bevel=0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.scale = (sx / 2, sy / 2, sz / 2)
    # no transform_apply (in Blender 5.3 it moved origins to 0 -> wrong collision boxes); object scale is fine
    if bevel:
        bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = bevel / (sz / 2); o.modifiers[-1].segments = 3
    o.data.materials.append(m)
    bpy.ops.rigidbody.object_add(); r = o.rigid_body; r.collision_shape = 'BOX'; r.friction = .6
    r.collision_margin = .001; r.restitution = .05
    if passive: r.type = 'PASSIVE'
    else: r.mass = 280   # oak-ish block, 66 cm
    return o
# deck: 4 slabs around the hole + pit floor
D = 7.0; T = .3
side = (D - HOLE) / 2
box((0, HOLE / 2 + side / 2, -T / 2), D, side, T, wood)
box((0, -HOLE / 2 - side / 2, -T / 2), D, side, T, wood)
box((HOLE / 2 + side / 2, 0, -T / 2), side, HOLE, T, wood)
box((-HOLE / 2 - side / 2, 0, -T / 2), side, HOLE, T, wood)
# pit walls below deck (dark) + floor
for (x, y, sx, sy) in ((0, HOLE / 2 + .05, HOLE + .2, .1), (0, -HOLE / 2 - .05, HOLE + .2, .1),
                       (HOLE / 2 + .05, 0, .1, HOLE), (-HOLE / 2 - .05, 0, .1, HOLE)):
    box((x, y, -T - (DEPTH - T) / 2), sx, sy, DEPTH - T, dark)
box((0, 0, -DEPTH - .05), HOLE + .2, HOLE + .2, .1, dark)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -T - .001)); bpy.context.object.data.materials.append(mat('gr', (.2, .14, .08), .9))

def cell(i, j): return ((i - 1) * SLOT, (j - 1) * SLOT)
SHAPE = os.environ.get('SHAPE', 'square')
if SHAPE == 'plus':   # Ep187: plus-shaped hole (5 cells, none pre-filled); the 4 corner cells are solid wooden deck
    PRE = []; EMPTY = [(1, 1), (1, 0), (0, 1), (2, 1), (1, 2)]
    for (i, j) in ((0, 0), (2, 0), (0, 2), (2, 2)):
        x, y = cell(i, j); box((x, y, -DEPTH / 2), SLOT, SLOT, DEPTH, wood)
elif SHAPE == 'L':   # Ep189: L-shaped hole (5 cells along two edges, none pre-filled); the other 4 cells are solid deck
    PRE = []; EMPTY = [(0, 2), (0, 1), (0, 0), (1, 0), (2, 0)]
    for (i, j) in ((1, 1), (2, 1), (1, 2), (2, 2)):
        x, y = cell(i, j); box((x, y, -DEPTH / 2), SLOT, SLOT, DEPTH, wood)
else:
    PRE = [(0, 0), (2, 0), (1, 1), (0, 2)]
    EMPTY = [(1, 0), (0, 1), (2, 1), (1, 2), (2, 2)]
for (i, j) in PRE:
    x, y = cell(i, j); box((x, y, -DEPTH + C / 2 + .001), C, C, C, pale, passive=False, bevel=.03)
blocks = []; plan = []
for k, (i, j) in enumerate(EMPTY):
    x, y = cell(i, j)
    dx, dy = random.uniform(-.10, .10), random.uniform(-.10, .10)
    rz, rx, ry = [math.radians(random.uniform(-a, a)) for a in (7, 5, 5)]
    plan.append(dict(cell=[i, j], dx=round(dx, 3), dy=round(dy, 3), rz=round(math.degrees(rz), 1)))
    o = box((40 + 3 * k, 0, 5), C, C, C, bm[k], passive=False, bevel=.03)
    o.rotation_euler = (rx, ry, rz)
    o.rigid_body.kinematic = True
    hover_z = 1.25 if k == 0 else 2.2
    # parked far away -> appears hovering 10 frames before its release -> released (dynamic) at REL[k]
    f_show = max(1, REL[k] - 10)
    o.location = (40 + 3 * k, 0, 5); o.keyframe_insert('location', frame=max(1, f_show - 1) if k else 0)
    o.location = (x + dx, y + dy, hover_z); o.keyframe_insert('location', frame=f_show)
    o.keyframe_insert('location', frame=REL[k])
    o.rigid_body.kinematic = True; o.rigid_body.keyframe_insert('kinematic', frame=REL[k] - 1 if k else 0)
    o.rigid_body.kinematic = False; o.rigid_body.keyframe_insert('kinematic', frame=REL[k] + (1 if k == 0 else 0))
    if o.animation_data and o.animation_data.action:
        try:
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
        except Exception:
            for lay in o.animation_data.action.layers:
                for st in lay.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    blocks.append(o)

bpy.ops.object.camera_add(location=(1.3, -3.9, 4.3)); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 35
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt); tgt.location = (0.05, 0.15, 0.2)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
cam.keyframe_insert('location', frame=1); cam.location = (1.0, -3.3, 3.7); cam.keyframe_insert('location', frame=NF)

bpy.ops.ptcache.bake_all(bake=True)
if MODE == 'sim':
    res = []
    for fr in range(1, NF + 1):
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); row = []
        for o in blocks:
            e = o.evaluated_get(dg); top = max((e.matrix_world @ v.co).z for v in e.data.vertices)
            row.append(round(top, 4))
        res.append(row)
    final = res[-1]; out = max(final)
    verdict = 'CLOSED' if out <= .04 else 'JAMMED'
    json.dump(dict(tops=res, rel=REL, final=final, verdict=verdict, maxout_cm=round(out * 100, 1), plan=plan, nf=NF, seed=SEED),
              open(OUT + 'sim.json', 'w'))
    print('VERDICT', verdict, 'final tops', final, 'plan', plan)
else:
    F0 = int(os.environ.get('F0', 1)); F1 = int(os.environ.get('F1', NF))
    for f in range(F0, F1 + 1):
        sc.frame_set(f); sc.render.filepath = OUT + 'f%04d.png' % f
        bpy.ops.render.render(write_still=True)
    print('RENDERDONE')
