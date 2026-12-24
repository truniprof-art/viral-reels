# exp_race — WHICH SHAPE WINS THE SLOPE? (Blender rigid bodies, ONE plain run, nothing pushed, nothing scripted).
# 4 lanes on one tilted wooden track. Same mass for every shape, same friction, released at rest at frame 1.
# Shapes: 1 BALL (sphere), 2 WHEEL (cylinder on its side), 3 HEX (6-sided prism), 4 BOX (cube, can only slide).
# Rule fixed before the run: a shape finishes when its centre crosses the finish line (local v < FINV).
# Scene runs at 48 fps; the composer plays it at 24 fps = honest 0.5x slow motion (labelled on screen).
# usage: MODE=sim|render SEED=41 python3 race3d.py OUTDIR   (env RX RY SAMPLES TILT NF LOOK=pro F0 F1)
import bpy, math, sys, os, json, random
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/race/'
os.makedirs(OUT, exist_ok=True)
MODE = os.environ.get('MODE', 'sim'); SEED = int(os.environ.get('SEED', 41))
RX, RY = int(os.environ.get('RX', 396)), int(os.environ.get('RY', 704)); SAMPLES = int(os.environ.get('SAMPLES', 6))
TILT = math.radians(float(os.environ.get('TILT', 30)))
FPS = 48; NF = int(os.environ.get('NF', 190))
FR = float(os.environ.get('FRIC', .6))   # Bullet multiplies the two frictions: .6 x .6 = .36 effective
random.seed(SEED)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF
sc.render.image_settings.file_format = 'PNG'
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 20; rw.solver_iterations = 30
rw.point_cache.frame_start, rw.point_cache.frame_end = 1, NF

def mat(name, col, rough=.5, coat=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    try: b.inputs['Coat Weight'].default_value = coat
    except Exception: pass
    return m
wood = mat('deck', (.50, .30, .13), .5); rail = mat('rail', (.35, .36, .42), .3, metal=.6)
white = mat('line', (.95, .95, .95), .4); chk = mat('chk', (.02, .02, .02), .4)
cols = [(.95, .08, .05), (1.0, .55, .02), (.10, .75, .25), (.08, .35, .95)]
bm = [mat('shp%d' % i, tuple(c ** 2.2 for c in cc), .18, .9) for i, cc in enumerate(cols)]
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.10, .09, .16, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = .5
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40), math.radians(-25), math.radians(15)))
bpy.context.object.data.energy = 2.0; bpy.context.object.data.angle = math.radians(4)

ct, st = math.cos(TILT), math.sin(TILT)
def world(u, v, wn): return (u, v * ct - wn * st, v * st + wn * ct)
def rb(o, shape, passive, mass=5.0):
    bpy.ops.rigidbody.object_add(); r = o.rigid_body; r.collision_shape = shape; r.friction = FR
    r.collision_margin = .001; r.restitution = .05
    if passive: r.type = 'PASSIVE'
    else:
        r.mass = mass; r.linear_damping = 0.0; r.angular_damping = 0.0
        r.use_deactivation = False
def box(u, v, wn, su, sv, sw, m, passive=True, bevel=0, phys=True):
    bpy.ops.mesh.primitive_cube_add(location=world(u, v, wn)); o = bpy.context.object
    o.scale = (su / 2, sv / 2, sw / 2); o.rotation_euler = (TILT, 0, 0)
    if bevel:
        bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = bevel / (min(su, sv, sw) / 2); o.modifiers[-1].segments = 3
    o.data.materials.append(m)
    if phys: rb(o, 'BOX', passive)
    return o

LW = 1.1; NL = 4; WD = LW * NL; T = .3; TOPV, BOTV = 7.4, -7.6; FINV = float(os.environ.get('FINV', -5.0)); STARTV = 6.4
box(0, (TOPV + BOTV) / 2, -T / 2, WD, TOPV - BOTV, T, wood)                       # one deck for all lanes
LU = [-1.5 * LW, -.5 * LW, .5 * LW, 1.5 * LW]
for k in range(NL + 1):                                                            # lane rails
    box(-WD / 2 + k * LW, (TOPV + BOTV) / 2, .14, .08, TOPV - BOTV, .28, rail)
box(0, TOPV + .06, .3, WD + .1, .12, .6, rail)                                     # back wall
box(0, BOTV - .06, .7, WD + .1, .12, 1.4, rail)                                    # stop wall (v2: 0.6 m let the ball jump it)
box(0, FINV, .002, WD, .12, .004, white, phys=False)                               # finish line (no collision)
for i in range(16):                                                                # chequered strip under the line
    box(-WD / 2 + WD / 32 + i * WD / 16, FINV - .14, .003, WD / 16, .16, .004, chk if i % 2 else white, phys=False)
bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -5)); bpy.context.object.data.materials.append(mat('gr', (.05, .06, .09), .9))

R = .32; shapes = []; plan = []
SET = int(os.environ.get('SET', 1))
for k in range(NL):
    du = random.uniform(-.03, .03); u = LU[k] + du
    if SET == 3:   # SET 3 (Ep207): four SOLID balls — 1 TINY (r .18), 2 BIG (r .45), 3 HEAVY (mass 20, steel look), 4 LIGHT (mass 1)
        rr_ = {0: .18, 1: .45, 2: R, 3: R}[k]; ms_ = {0: 5.0, 1: 5.0, 2: 20.0, 3: 1.0}[k]
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rr_, segments=48, ring_count=24, location=world(u, STARTV, rr_ + .003))
        o = bpy.context.object; bpy.ops.object.shade_smooth()
        if k == 2: bm[k] = mat('steel', (.55, .56, .6), .18, metal=1.0)
        o.data.materials.append(bm[k]); rb(o, 'SPHERE', False, mass=ms_)
    elif SET == 1 and k == 0:   # BALL
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=48, ring_count=24, location=world(u, STARTV, R + .003))
        o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(bm[k]); rb(o, 'SPHERE', False)
    elif SET == 1 and k == 1:   # WHEEL: solid cylinder lying across its lane (axis = world X)
        bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=.55, vertices=48, location=world(u, STARTV, R + .003))
        o = bpy.context.object; o.rotation_euler = (0, math.radians(90), 0); bpy.ops.object.shade_smooth()
        o.data.materials.append(bm[k]); rb(o, 'CYLINDER', False)
    elif SET == 1 and k == 2:   # HEX prism, flat face down
        bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=.55, vertices=6, location=world(u, STARTV, R + .02))
        o = bpy.context.object; o.rotation_mode = 'YXZ'; o.rotation_euler = (TILT + math.radians(30), math.radians(90), 0)
        o.data.materials.append(bm[k]); rb(o, 'CONVEX_HULL', False)
    elif SET == 2:   # SET 2 (Ep206): 1 EGG, 2 OCTAGON, 3 PENTAGON, 4 TRIANGLE (prisms built flat face down)
        if k == 0:   # EGG: ellipsoid, long axis down the lane -> tumbles end over end
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=40, ring_count=20, location=world(u, STARTV, R + .01))
            o = bpy.context.object; o.scale = (R, 1.4 * R, R); o.rotation_euler = (TILT, 0, 0); bpy.ops.object.shade_smooth()
            bpy.ops.object.transform_apply(scale=True, rotation=False, location=False)
        else:
            import bmesh
            n = {1: 8, 2: 5, 3: 3}[k]; Rn = {8: .33, 5: .36, 3: .42}[n]; me = bpy.data.meshes.new('poly%d' % n); bm_ = bmesh.new()
            ring = []
            for xx in (-.275, .275):
                ring.append([bm_.verts.new((xx, Rn * math.cos(math.radians(-90 - 180 / n + j * 360 / n)), Rn * math.sin(math.radians(-90 - 180 / n + j * 360 / n)))) for j in range(n)])
            bm_.faces.new(ring[0][::-1]); bm_.faces.new(ring[1])
            for j in range(n): bm_.faces.new((ring[0][j], ring[0][(j + 1) % n], ring[1][(j + 1) % n], ring[1][j]))
            bm_.normal_update(); bm_.to_mesh(me); bm_.free()
            o = bpy.data.objects.new('poly%d' % n, me); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o
            o.location = world(u, STARTV, Rn * math.cos(math.pi / n) + .004); o.rotation_euler = (TILT, 0, 0)
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
            bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = .02; o.modifiers[-1].segments = 2
        o.data.materials.append(bm[k]); rb(o, 'CONVEX_HULL', False)
    elif SET == 4:   # SET 4 (Ep208): 1 CAPSULE (pill across the lane), 2 DICE (rounded cube), 3 CONE (on its side), 4 DONUT (lying flat)
        if k == 0:
            bpy.ops.mesh.primitive_cylinder_add(radius=.28, depth=.36, vertices=48, location=(0, 0, 0)); c1 = bpy.context.object
            parts = [c1]
            for zz in (-.18, .18):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=.28, segments=48, ring_count=24, location=(0, 0, zz)); parts.append(bpy.context.object)
            bpy.ops.object.select_all(action='DESELECT')
            for ob in parts: ob.select_set(True)
            bpy.context.view_layer.objects.active = c1; bpy.ops.object.join(); o = bpy.context.object
            o.location = world(u, STARTV, .28 + .003); o.rotation_euler = (0, math.radians(90), 0); bpy.ops.object.shade_smooth()
            o.data.materials.append(bm[k]); rb(o, 'CAPSULE', False)
        elif k == 1:
            s = .56
            bpy.ops.mesh.primitive_cube_add(location=world(u, STARTV, s / 2 + .003)); o = bpy.context.object
            o.scale = (s / 2,) * 3; o.rotation_euler = (TILT, 0, 0)
            bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = .11 / (s / 2); o.modifiers[-1].segments = 4
            bpy.ops.object.shade_smooth(); o.data.materials.append(bm[k]); rb(o, 'CONVEX_HULL', False); o.rigid_body.mesh_source = 'FINAL'
        elif k == 2:
            bpy.ops.mesh.primitive_cone_add(radius1=.32, radius2=0, depth=.72, vertices=48, location=world(u, STARTV, .34))
            o = bpy.context.object; o.rotation_euler = (0, math.radians(90), 0); bpy.ops.object.shade_smooth()
            o.data.materials.append(bm[k]); rb(o, 'CONE', False)
        else:
            bpy.ops.mesh.primitive_torus_add(major_radius=.30, minor_radius=.11, major_segments=48, minor_segments=16, location=world(u, STARTV, .11 + .004))
            o = bpy.context.object; o.rotation_euler = (TILT, 0, 0); bpy.ops.object.shade_smooth()
            o.data.materials.append(bm[k]); rb(o, 'CONVEX_HULL', False)
    elif SET == 5:   # SET 5 (Ep211): 1 LEMON (ellipsoid, long axis across the lane), 2 DOME (half ball, flat side down), 3 COIN (thin disc on its edge), 4 GEM (20-face icosahedron)
        if k == 0:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=40, ring_count=20, location=world(u, STARTV, .27 + .01))
            o = bpy.context.object; o.scale = (.42, .27, .27); bpy.ops.object.shade_smooth()
            bpy.ops.object.transform_apply(scale=True, rotation=False, location=False); o.rotation_euler = (TILT, 0, 0)
            o.data.materials.append(bm[k]); rb(o, 'CONVEX_HULL', False)
        elif k == 1:
            import bmesh
            me = bpy.data.meshes.new('dome'); bm_ = bmesh.new()
            bmesh.ops.create_uvsphere(bm_, u_segments=40, v_segments=20, radius=.38)
            bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if v.co.z < -1e-4], context='VERTS')
            bmesh.ops.contextual_create(bm_, geom=[e for e in bm_.edges if e.is_boundary])
            bm_.normal_update(); bm_.to_mesh(me); bm_.free()
            o = bpy.data.objects.new('dome', me); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
            bpy.ops.object.origin_set(type='ORIGIN_CENTER_OF_VOLUME')   # honest centre of mass (3/8 r above the flat face)
            o.location = world(u, STARTV, .38 * 3 / 8 + .004); o.rotation_euler = (TILT, 0, 0); bpy.ops.object.shade_smooth()
            o.data.materials.append(bm[k]); rb(o, 'CONVEX_HULL', False)
        elif k == 2:
            bpy.ops.mesh.primitive_cylinder_add(radius=.38, depth=.12, vertices=64, location=world(u, STARTV, .38 + .003))
            o = bpy.context.object; o.rotation_euler = (0, math.radians(90), 0); bpy.ops.object.shade_smooth()
            o.data.materials.append(bm[k]); rb(o, 'CYLINDER', False)
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.36, location=world(u, STARTV, .36 + .01))
            o = bpy.context.object; o.rotation_euler = (TILT, 0, 0)
            o.data.materials.append(bm[k]); rb(o, 'CONVEX_HULL', False)
    else:   # BOX
        s = .56
        bpy.ops.mesh.primitive_cube_add(location=world(u, STARTV, s / 2 + .003)); o = bpy.context.object
        o.scale = (s / 2,) * 3; o.rotation_euler = (TILT, 0, 0)
        bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = .04 / (s / 2); o.modifiers[-1].segments = 3
        o.data.materials.append(bm[k]); rb(o, 'BOX', False)
    shapes.append(o); plan.append(dict(u=round(u, 3)))

bpy.ops.object.camera_add(location=(0, -13.0, 1.3)); cam = bpy.context.object; sc.camera = cam; cam.data.lens = float(os.environ.get('LENS', 30))
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt); tgt.location = world(0, 1.2, 0)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'

if os.environ.get('LOOK') == 'pro':   # D85 recipe: AgX, wood grain, soft area lights, warm rail bulbs, DOF, motion blur
    import random as _r; RR = _r.Random(7)
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure = -.5; sc.cycles.max_bounces = 6; sc.cycles.use_adaptive_sampling = True
    sc.cycles.sample_clamp_indirect = 4; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
    def area(loc, e, size, col):
        bpy.ops.object.light_add(type='AREA', location=loc); a = bpy.context.object
        a.data.energy = e; a.data.size = size; a.data.color = col
        c2 = a.constraints.new('TRACK_TO'); c2.target = tgt; c2.track_axis = 'TRACK_NEGATIVE_Z'; c2.up_axis = 'UP_Y'
    area((-5.5, -6.0, 6.0), 1400, 4.0, (1, .86, .68)); area((6.0, -3.0, 4.0), 500, 3.0, (.62, .78, 1)); area((0, 9, 9), 900, 5, (1, .7, .5))
    wd = wood.node_tree; wv = wd.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 6; wv.inputs['Detail'].default_value = 6
    mpw = wd.nodes.new('ShaderNodeMapping'); mpw.inputs['Scale'].default_value = (9, .8, 9); tcx = wd.nodes.new('ShaderNodeTexCoord')
    rr = wd.nodes.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].position = .35; rr.color_ramp.elements[1].position = .65
    rr.color_ramp.elements[0].color = (.16, .065, .02, 1); rr.color_ramp.elements[1].color = (.45, .23, .09, 1)
    wd.links.new(tcx.outputs['Generated'], mpw.inputs[0]); wd.links.new(mpw.outputs[0], wv.inputs['Vector'])
    wd.links.new(wv.outputs[0], rr.inputs[0]); wd.links.new(rr.outputs[0], wd.nodes['Principled BSDF'].inputs['Base Color'])
    lm = []
    for cc in ((1, .62, .22), (1, .30, .16), (1, .80, .45)):
        q_ = mat('fl', cc); b = q_.node_tree.nodes['Principled BSDF']
        b.inputs['Emission Color'].default_value = (*cc, 1); b.inputs['Emission Strength'].default_value = 15; lm.append(q_)
    for su in (-WD / 2, WD / 2):
        vv = BOTV
        while vv < TOPV:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, segments=12, ring_count=8, location=world(su, vv, .33))
            bpy.context.object.data.materials.append(lm[RR.randrange(3)]); vv += .5
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 4.0

bpy.ops.ptcache.bake_all(bake=True)
# v2 camera: flies down the track in front of the pack (keyframed from the baked run; the run itself is untouched)
VS = []
for fr in range(1, NF + 1):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
    VS.append([o.evaluated_get(dg).matrix_world.translation.y * ct + o.evaluated_get(dg).matrix_world.translation.z * st for o in shapes])
cam.constraints.clear(); c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
cam.data.lens = float(os.environ.get('LENS', 22)); sm = None
for fr in range(1, NF + 1):
    vv = VS[fr - 1]; centre = .5 * (max(vv) + min(vv)); spread = max(vv) - min(vv)
    sm = centre if sm is None else sm + .25 * (centre - sm)
    dist = float(os.environ.get('CAMD', 5.2)) + .45 * spread
    cv = sm - dist; lift = max(0.0, (BOTV - .8) - cv); cv = max(cv, BOTV - .8)   # never behind the stop wall: rise instead
    cam.location = world(float(os.environ.get('CAMU', 1.6)), cv, float(os.environ.get('CAMH', 2.3)) + .15 * spread + .7 * lift); cam.keyframe_insert('location', frame=fr)
    tgt.location = world(0, sm - .4, .2); tgt.keyframe_insert('location', frame=fr)
if MODE == 'sim':
    from bpy_extras.object_utils import world_to_camera_view
    res = []; scr = []
    for fr in range(1, NF + 1):
        sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); row = []; srow = []
        for o in shapes:
            p = o.evaluated_get(dg).matrix_world.translation
            row.append([round(p.x, 3), round(p.y * ct + p.z * st, 3), round(-p.y * st + p.z * ct, 3)])
            q = world_to_camera_view(sc, cam, p); srow.append([round(q.x, 4), round(1 - q.y, 4)])
        res.append(row); scr.append(srow)
    fin = [next((f for f in range(NF) if res[f][k][1] < FINV), None) for k in range(NL)]
    json.dump(dict(pos=res, scr=scr, fin=fin, plan=plan, nf=NF, fps=FPS, seed=SEED, finv=FINV), open(OUT + 'sim.json', 'w'))
    print('FINISH FRAMES', fin, 'final', res[-1])
else:
    F0 = int(os.environ.get('F0', 1)); F1 = int(os.environ.get('F1', NF))
    RSK = int(os.environ.get('RSKIP', 0))   # skip odd frames below RSKIP (the composer plays every 2nd frame there)
    for f in range(F0, F1 + 1):
        if f < RSK and (f - 1) % 2: continue
        sc.frame_set(f); sc.render.filepath = OUT + 'f%04d.png' % f
        bpy.ops.render.render(write_still=True)
    print('RENDERDONE')
