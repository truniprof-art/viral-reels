# 3D preview (Blender bpy): Jenga-style tower vs swinging 500 kg wrecking ball. Draft for Kolya, not a post.
import bpy, math, sys, os
OUT = sys.argv[-1] if len(sys.argv) > 1 and sys.argv[-1].endswith('/') else '/tmp/t3d/'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 10
sc.view_settings.exposure = -1.2
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, 120
sc.render.image_settings.file_format = 'PNG'
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 20; rw.solver_iterations = 30
rw.point_cache.frame_end = 120

def mat(name, col, rough=.5, metal=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; return m

wood = [mat('w%d' % i, c, .55) for i, c in enumerate([(.8, .35, .08), (.65, .22, .05), (.9, .5, .12)])]
steel = mat('steel', (.15, .15, .17), .25, 1)
ground = mat('ground', (.12, .14, .17), .8)
rodm = mat('rod', (.6, .6, .6), .3, 1)

# world sky
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0])
nt.nodes['Background'].inputs[1].default_value = .25
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(-30)))
bpy.context.object.data.energy = 3

bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; g.data.materials.append(ground)
bpy.ops.rigidbody.object_add(); g.rigid_body.type = 'PASSIVE'; g.rigid_body.friction = .8

# Jenga tower: 3 bricks per layer, alternating, 14 layers
L, Wd, H = 1.5, .5, .3
for k in range(14):
    for i in range(3):
        off = (i - 1) * Wd
        if k % 2 == 0: loc, rot = (off, 0, H / 2 + k * H), (0, 0, math.pi / 2)
        else: loc, rot = (0, off, H / 2 + k * H), (0, 0, 0)
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
        b = bpy.context.object; b.scale = (L / 2 * .99, Wd / 2 * .98, H / 2 * .99)
        bpy.ops.object.transform_apply(scale=True)
        b.data.materials.append(wood[(k + i) % 3])
        bpy.ops.object.modifier_add(type='BEVEL'); b.modifiers[-1].width = .02
        bpy.ops.rigidbody.object_add(); r = b.rigid_body
        r.mass = 4; r.friction = .6; r.collision_margin = .002
        r.use_deactivation = True; r.use_start_deactivated = True; r.deactivate_linear_velocity = .1

# wrecking ball on a rod, hinged at a pivot, released from 70 degrees
PX, PZ, RL, A = -1.6, 8.0, 5.8, math.radians(72)
bx, bz = PX - RL * math.sin(A), PZ - RL * math.cos(A)
bpy.ops.object.empty_add(location=(PX, 0, PZ)); piv = bpy.context.object
bpy.ops.mesh.primitive_uv_sphere_add(radius=.85, location=(bx, 0, bz), segments=48, ring_count=24)
ball = bpy.context.object; ball.data.materials.append(steel); bpy.ops.object.shade_smooth()
bpy.ops.rigidbody.object_add(); ball.rigid_body.mass = 500; ball.rigid_body.collision_shape = 'SPHERE'
mx, mz = (PX + bx) / 2, (PZ + bz) / 2
bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=RL, location=(mx, 0, mz), rotation=(0, A, 0))
rod = bpy.context.object; rod.data.materials.append(rodm)
bpy.ops.rigidbody.object_add(); rod.rigid_body.mass = 5
rod.rigid_body.collision_collections = [i == 5 for i in range(20)]
# constraints
bpy.ops.object.empty_add(location=(PX, 0, PZ)); h = bpy.context.object
bpy.ops.rigidbody.constraint_add(); h.rigid_body_constraint.type = 'HINGE'
h.rotation_euler = (math.pi / 2, 0, 0)
bpy.ops.rigidbody.object_add() if False else None
# hinge needs a passive anchor body
bpy.ops.mesh.primitive_cube_add(size=.3, location=(PX, 0, PZ)); anc = bpy.context.object
anc.data.materials.append(rodm)
bpy.ops.rigidbody.object_add(); anc.rigid_body.type = 'PASSIVE'
anc.rigid_body.collision_collections = [i == 6 for i in range(20)]
h.rigid_body_constraint.object1 = anc; h.rigid_body_constraint.object2 = rod
bpy.ops.object.empty_add(location=(bx, 0, bz)); f = bpy.context.object
bpy.ops.rigidbody.constraint_add(); f.rigid_body_constraint.type = 'FIXED'
f.rigid_body_constraint.object1 = rod; f.rigid_body_constraint.object2 = ball
# crane beam (visual)
bpy.ops.mesh.primitive_cube_add(location=(PX, 0, PZ + .25)); cb = bpy.context.object
cb.scale = (.2, 2.5, .15); cb.data.materials.append(steel)

# camera: slow push-in
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 30
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt); tgt.location = (-1.8, 0, 3.2)
c = cam.constraints.new('TRACK_TO'); c.target = tgt
for fr, loc in [(1, (7.5, -13, 3.5)), (120, (5.5, -10, 2.6))]:
    cam.location = loc; cam.keyframe_insert('location', frame=fr)

sc.render.filepath = OUT + 'f'
bpy.ops.ptcache.bake_all(bake=True)
bpy.ops.render.render(animation=True)
print('DONE')
