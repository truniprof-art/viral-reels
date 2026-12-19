# Ep179 (keeps Ep178 promise 'TOWER V3 vs A HEAVIER WRECKER', closes exp_cheat) — first 3D reel (D78/D79).
# Blender bpy, Cycles CPU. Tower V3 = stepped base: rows 1-4 8 bricks wide, 5-8 6 wide, 9-20 4 wide, 2 deep (208 bricks).
# Wrecker: steel wrecking ball, mass + release angle FIXED BEFORE ANY RUN (BM 1500 kg, A0 70 deg). One plain run.
# Rule fixed before the run: DOWN = the highest brick is below half the original height (2.5 m).
# usage: python3 tower3d.py MODE OUTDIR   MODE = sim | still | render
import bpy, math, sys, os, json
MODE = sys.argv[1] if len(sys.argv) > 1 else 'sim'
OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/t3d/'
os.makedirs(OUT, exist_ok=True)
RX, RY = int(os.environ.get('RX', 432)), int(os.environ.get('RY', 768))
SAMPLES = int(os.environ.get('SAMPLES', 8))
FPS = 24; SIMF = 300          # 12.5 s of sim
BM, A0 = 1500.0, math.radians(70)
BW, BD, BH = 0.6, 0.3, 0.25   # brick size (m)
BMASS = 5.0
ROWS = [8] * 4 + [6] * 4 + [4] * 12
H0 = len(ROWS) * BH

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = -0.6
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, SIMF
sc.render.image_settings.file_format = 'PNG'
sc.cycles.max_bounces = 4
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 20; rw.solver_iterations = 30
rw.point_cache.frame_start, rw.point_cache.frame_end = 1, SIMF

def mat(name, col, rough=.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; return m

bricks_m = [mat('b%d' % i, c, .7) for i, c in enumerate([(.62, .16, .07), (.55, .12, .05), (.7, .22, .09), (.5, .15, .08)])]
top_m = mat('top', (.95, .75, .1), .5)
steel = mat('steel', (.05, .05, .06), .22, 1)
ground = mat('ground', (.35, .36, .38), .85)
rodm = mat('rod', (.7, .7, .72), .3, 1)
yel = mat('yel', (.95, .65, .05), .45)

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(25); sky.sun_rotation = math.radians(200)
except Exception: pass
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0])
nt.nodes['Background'].inputs[1].default_value = .35
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(-35)))
bpy.context.object.data.energy = 3.5; bpy.context.object.data.angle = math.radians(3)

bpy.ops.mesh.primitive_plane_add(size=80); g = bpy.context.object; g.data.materials.append(ground)
bpy.ops.rigidbody.object_add(); g.rigid_body.type = 'PASSIVE'; g.rigid_body.friction = .8

bricks = []
for k, n in enumerate(ROWS):
    off = (BW / 2) if (k % 2 and n == ROWS[k - 1]) else 0.0   # running bond inside each section
    n_here = n - (1 if off else 0)
    for i in range(n_here):
        for j in range(2):
            x = (i - (n_here - 1) / 2) * BW
            y = (j - .5) * BD
            z = BH / 2 + k * BH
            bpy.ops.mesh.primitive_cube_add(location=(x, y, z))
            b = bpy.context.object; b.scale = (BW / 2 * .985, BD / 2 * .98, BH / 2 * .99)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            b.data.materials.append(top_m if k == len(ROWS) - 1 else bricks_m[(k * 7 + i * 3 + j) % 4])
            bpy.ops.object.modifier_add(type='BEVEL'); b.modifiers[-1].width = .015
            bpy.ops.rigidbody.object_add(); r = b.rigid_body
            r.mass = BMASS; r.friction = .7; r.collision_margin = .002
            r.use_deactivation = True; r.use_start_deactivated = True
            r.deactivate_linear_velocity = .1; r.deactivate_angular_velocity = .1
            bricks.append(b)

# wrecking ball: pendulum, lowest point hits rows 2-3 of the wide base
PX, PZ, RL, BR = -0.2, 8.6, 7.7, 0.75
bx, bz = PX - RL * math.sin(A0), PZ - RL * math.cos(A0)
bpy.ops.mesh.primitive_uv_sphere_add(radius=BR, location=(bx, 0, bz), segments=48, ring_count=24)
ball = bpy.context.object; ball.data.materials.append(steel); bpy.ops.object.shade_smooth()
bpy.ops.rigidbody.object_add(); ball.rigid_body.mass = BM; ball.rigid_body.collision_shape = 'SPHERE'
ball.rigid_body.friction = .4; ball.rigid_body.restitution = .1
mx, mz = (PX + bx) / 2, (PZ + bz) / 2
bpy.ops.mesh.primitive_cylinder_add(radius=.04, depth=RL - BR, location=(mx, 0, mz), rotation=(0, A0, 0))
rod = bpy.context.object; rod.data.materials.append(rodm)
bpy.ops.rigidbody.object_add(); rod.rigid_body.mass = 5
rod.rigid_body.collision_collections = [i == 5 for i in range(20)]
bpy.ops.mesh.primitive_cube_add(size=.3, location=(PX, 0, PZ)); anc = bpy.context.object
anc.data.materials.append(yel)
bpy.ops.rigidbody.object_add(); anc.rigid_body.type = 'PASSIVE'
anc.rigid_body.collision_collections = [i == 6 for i in range(20)]
bpy.ops.object.empty_add(location=(PX, 0, PZ)); h = bpy.context.object
h.rotation_euler = (math.pi / 2, 0, 0)
bpy.ops.rigidbody.constraint_add(); h.rigid_body_constraint.type = 'HINGE'
h.rigid_body_constraint.object1 = anc; h.rigid_body_constraint.object2 = rod
bpy.ops.object.empty_add(location=(bx, 0, bz)); f = bpy.context.object
bpy.ops.rigidbody.constraint_add(); f.rigid_body_constraint.type = 'FIXED'
f.rigid_body_constraint.object1 = rod; f.rigid_body_constraint.object2 = ball
# crane arm (visual only)
bpy.ops.mesh.primitive_cube_add(location=(PX - 4, 0, PZ + .3)); cb = bpy.context.object
cb.scale = (4.5, .25, .2); cb.data.materials.append(yel)

bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 28
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
c = cam.constraints.new('TRACK_TO'); c.target = tgt
START = int(os.environ.get('START', 1))
for fr, loc, tl in [(START, (4.6, -8.6, 1.1), (-1.0, 0, 2.5)), (START + 40, (3.8, -7.4, 0.9), (-0.2, 0, 2.0)), (START + 120, (3.2, -6.6, 1.3), (0.8, 0, 1.2))]:
    cam.location = loc; cam.keyframe_insert('location', frame=fr)
    tgt.location = tl; tgt.keyframe_insert('location', frame=fr)

bpy.ops.ptcache.bake_all(bake=True)
if MODE == 'sim':
    res = []
    for fr in range(1, SIMF + 1):
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
        top = max(b.evaluated_get(dg).matrix_world.translation.z for b in bricks) + BH / 2
        bxw = ball.evaluated_get(dg).matrix_world.translation
        res.append((fr, round(top, 3), round(bxw.x, 3), round(bxw.z, 3)))
    dg = bpy.context.evaluated_depsgraph_get(); b = bricks[-1]
    print('DBG', tuple(b.location), tuple(b.matrix_world.translation), tuple(b.evaluated_get(dg).matrix_world.translation))
    json.dump(res, open(OUT + 'sim.json', 'w'))
    print('SIMDONE')
elif MODE == 'still':
    for fr in [int(x) for x in os.environ.get('FRAMES', '30').split(',')]:
        sc.frame_set(fr); sc.render.filepath = OUT + 's%03d.png' % fr
        bpy.ops.render.render(write_still=True)
    print('STILLDONE')
elif MODE == 'render':
    sc.frame_start = START; sc.frame_end = int(os.environ.get('END', SIMF))
    sc.render.filepath = OUT + 'f'
    bpy.ops.render.render(animation=True)
    print('RENDERDONE')
