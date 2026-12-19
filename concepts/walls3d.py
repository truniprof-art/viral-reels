# exp_walls #1 (D80: more action, no replay, 3D house look): a 3-tonne steel ball rolls off a ramp into 6 brick walls,
# each one brick thicker (1..6 deep). HOW MANY WALLS BEFORE IT STOPS? Params FIXED BEFORE THE RUN, one plain run.
# usage: python3 walls3d.py sim|still|render OUTDIR   (render reads OUTDIR/sim.json for the follow camera)
import bpy, math, sys, os, json
MODE = sys.argv[1] if len(sys.argv) > 1 else 'sim'
OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/w3d/'
os.makedirs(OUT, exist_ok=True)
RX, RY = int(os.environ.get('RX', 432)), int(os.environ.get('RY', 768))
SAMPLES = int(os.environ.get('SAMPLES', 8))
FPS = 24; SIMF = 360
BM, BR, RAMPH = 3000.0, 1.0, 6.0          # ball mass kg, radius m, ramp drop m  (fixed before the run)
BW, BD, BH, BMASS = 0.6, 0.3, 0.25, 5.0   # brick
NWALL, WROWS, WWIDE, GAP, X0 = 6, 9, 7, 4.5, 4.0

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = -0.6
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, SIMF
sc.render.image_settings.file_format = 'PNG'
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 20; rw.solver_iterations = 30
rw.point_cache.frame_start, rw.point_cache.frame_end = 1, SIMF

def mat(name, col, rough=.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; return m
def apply_scale(): bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

bricks_m = [mat('b%d' % i, c, .7) for i, c in enumerate([(.62, .16, .07), (.55, .12, .05), (.7, .22, .09), (.5, .15, .08)])]
cap_m = mat('cap', (.95, .75, .1), .5)
steel = mat('steel', (.05, .05, .06), .22, 1)
ground = mat('ground', (.35, .36, .38), .85)
yel = mat('yel', (.95, .65, .05), .45)

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(25); sky.sun_rotation = math.radians(200)
except Exception: pass
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0])
nt.nodes['Background'].inputs[1].default_value = .35
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(-35)))
bpy.context.object.data.energy = 3.5; bpy.context.object.data.angle = math.radians(3)

bpy.ops.mesh.primitive_plane_add(size=200, location=(20, 0, 0)); g = bpy.context.object; g.data.materials.append(ground)
bpy.ops.rigidbody.object_add(); g.rigid_body.type = 'PASSIVE'; g.rigid_body.friction = .8
# ramp: 30 degree yellow slab ending at x = 0
RA = math.radians(30); RL = RAMPH / math.sin(RA)
bpy.ops.mesh.primitive_cube_add(location=(-RL * math.cos(RA) / 2, 0, RAMPH / 2 - .1), rotation=(0, RA, 0))
ramp = bpy.context.object; ramp.scale = (RL / 2 + .3, 1.6, .1); apply_scale(); ramp.data.materials.append(yel)
bpy.ops.rigidbody.object_add(); ramp.rigid_body.type = 'PASSIVE'; ramp.rigid_body.friction = .9

bricks, walls = [], []
for wi in range(NWALL):
    depth = wi + 1; xw = X0 + wi * GAP
    walls.append((xw, depth))
    for k in range(WROWS):
        off = BW / 2 if k % 2 else 0.0
        n_here = WWIDE - (1 if off else 0)
        for i in range(n_here):
            for j in range(depth):
                y = (i - (n_here - 1) / 2) * BW
                x = xw + (j + .5) * BD
                z = BH / 2 + k * BH
                bpy.ops.mesh.primitive_cube_add(location=(x, y, z))
                b = bpy.context.object; b.scale = (BD / 2 * .98, BW / 2 * .985, BH / 2 * .99); apply_scale()
                b.data.materials.append(cap_m if k == WROWS - 1 else bricks_m[(k * 7 + i * 3 + j + wi) % 4])
                bpy.ops.object.modifier_add(type='BEVEL'); b.modifiers[-1].width = .015
                bpy.ops.rigidbody.object_add(); r = b.rigid_body
                r.mass = BMASS; r.friction = .7; r.collision_margin = .002
                r.use_deactivation = True; r.use_start_deactivated = True
                r.deactivate_linear_velocity = .1; r.deactivate_angular_velocity = .1
                bricks.append(b)

# ball starts at the top of the ramp, resting on the slab
sx = -RL * math.cos(RA) + .3; sz = RAMPH + BR / math.cos(RA) - .1
bpy.ops.mesh.primitive_uv_sphere_add(radius=BR, location=(sx, 0, sz), segments=48, ring_count=24)
ball = bpy.context.object; ball.data.materials.append(steel); bpy.ops.object.shade_smooth()
bpy.ops.rigidbody.object_add(); ball.rigid_body.mass = BM; ball.rigid_body.collision_shape = 'SPHERE'
ball.rigid_body.friction = .6; ball.rigid_body.restitution = .05

bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 24
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
c = cam.constraints.new('TRACK_TO'); c.target = tgt

if MODE != 'sim':
    sim = json.load(open(OUT + 'sim.json'))
    xs = [s[2] for s in sim['f']]
    # smoothed follow: camera runs alongside, slightly ahead, low 3/4
    for fr in range(1, SIMF + 1, 3):
        win = xs[max(0, fr - 7):fr + 6]; bx = sum(win) / len(win)
        cam.location = (bx - 4.8, -4.2, 2.3); cam.keyframe_insert('location', frame=fr)
        tgt.location = (bx + 3.0, 0.3, 0.9); tgt.keyframe_insert('location', frame=fr)

bpy.ops.ptcache.bake_all(bake=True)
if MODE == 'sim':
    res = []
    for fr in range(1, SIMF + 1):
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
        p = ball.evaluated_get(dg).matrix_world.translation
        res.append((fr, 0, round(p.x, 3), round(p.z, 3)))
    json.dump({'f': res, 'walls': walls}, open(OUT + 'sim.json', 'w'))
    print('SIMDONE')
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
