# exp_pip — PIP TRIES AGAIN (D88). One small jelly character, PIP, tries to jump one gap. Each attempt changes ONE
# visible thing (run-up length, kicker angle, ...) and the result is ONE plain physics run (Blender rigid body sphere).
# Side view. Rule fixed before every run: PIP makes it if its collider ends the run on the landing platform
# (x > gap end, z above the platform top - 0.1). Otherwise it is in the pit = fail.
# The visible blob follows the collider's position (not its spin, so the face stays to camera) and wobbles with a
# damped spring driven by the collider's real vertical acceleration = an animation layer; it never changes the result.
# Scene runs at 48 fps (real time) so the composer can show real speed (every 2nd frame) and an honest 0.5x replay.
# usage: MODE=sim|render ATT=1 python3 pip3d.py OUTDIR   (env RUNL KICK GAPW RX RY SAMPLES NF F0 F1 STEP FRAMES)
import bpy, math, sys, os, json
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/pip/'
os.makedirs(OUT, exist_ok=True)
MODE = os.environ.get('MODE', 'sim')
RX, RY = int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)); SAMPLES = int(os.environ.get('SAMPLES', 6))
FPS = 48; NF = int(os.environ.get('NF', 170))
RUNL = float(os.environ.get('RUNL', 3.0))     # run-up ramp length (m) along a 30° slope
KICK = math.radians(float(os.environ.get('KICK', 25)))   # kicker angle
GAPW = float(os.environ.get('GAPW', 3.0))     # gap width (m)
RA = math.radians(30); ZT = 1.0; KL = .8      # platform top height, kicker horizontal length

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 6; sc.cycles.sample_clamp_indirect = 4
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = -.2
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF
sc.render.image_settings.file_format = 'PNG'
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world; rw.substeps_per_frame = 20; rw.solver_iterations = 30
rw.point_cache.frame_start, rw.point_cache.frame_end = 1, NF

def mat(name, col, rough=.5, coat=0.0, metal=0.0, sss=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in (('Coat Weight', coat), ('Subsurface Weight', sss)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    if emit:
        b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
wood = mat('wood', (.95, .78, .55), .45); wood2 = mat('wood2', (.98, .62, .45), .45)
plat = mat('plat', (.55, .85, .95), .4); pitm = mat('pit', (.62, .52, .80), .7); goo = mat('goo', (.95, .35, .55), .3, coat=.6)
gold = mat('gold', (.9, .62, .15), .25, metal=1.0); white = mat('white', (.97, .97, .95), .35)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .70, .95, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 1.3

def rb(o, passive, shape='BOX', rest=.3, fric=.6, mass=1.0):
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.rigidbody.object_add(); r = o.rigid_body; r.collision_shape = shape; r.friction = fric
    r.restitution = rest; r.collision_margin = .002
    if passive: r.type = 'PASSIVE'
    else:
        r.mass = mass; r.linear_damping = .01; r.angular_damping = .05; r.use_deactivation = False
def slab(p0, p1, m, t=.4, depth=2.0, phys=True, rest=.3):
    """box whose TOP surface runs from p0=(x,z) to p1=(x,z) in the XZ plane"""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); th = math.atan2(-(p1[1] - p0[1]), p1[0] - p0[0])   # rot about Y
    nx, nz = math.sin(th), math.cos(th)
    cx, cz = (p0[0] + p1[0]) / 2 - nx * t / 2, (p0[1] + p1[1]) / 2 - nz * t / 2
    bpy.ops.mesh.primitive_cube_add(location=(cx, 0, cz)); o = bpy.context.object
    o.scale = (L / 2, depth / 2, t / 2); o.rotation_euler = (0, th, 0); o.data.materials.append(m)
    if phys: rb(o, True, rest=rest)
    bpy.ops.object.select_all(action='DESELECT'); return o
def box(c, s, m, phys=True, rest=.3):
    bpy.ops.mesh.primitive_cube_add(location=c); o = bpy.context.object
    o.scale = (s[0] / 2, s[1] / 2, s[2] / 2); o.data.materials.append(m)
    if phys: rb(o, True, rest=rest)
    bpy.ops.object.select_all(action='DESELECT'); return o

# course: 30° run-up -> flat -> kicker -> GAP (pit) -> landing platform with a gold flag
X0 = -RUNL * math.cos(RA); ZS = ZT + RUNL * math.sin(RA)
slab((X0 - .3 * math.cos(RA), ZS + .3 * math.sin(RA)), (0.02, ZT - .01), wood, t=.6)
box((X0 - .5, 0, ZS / 2), (.6, 1.98, ZS + .6), wood2)                       # start tower
box((X0 / 2, 0, (ZT - .6) / 2 - .5), (abs(X0) + .4, 1.96, ZT + .4), wood2, phys=False)   # body under the ramp
slab((0, ZT), (1.2, ZT), wood2)
KX0 = 1.2; KX1 = KX0 + KL; KZ = ZT + KL * math.tan(KICK)
slab((KX0 - .02, ZT), (KX1, KZ), wood)
box(((KX0 + KX1) / 2, 0, (KZ - .4) / 2), (KL, 1.96, KZ + .2), wood2, phys=False)
box((KX0 / 2 - .5, 0, (ZT - .4) / 2), (KX0 + 1.4, 1.96, ZT), wood2, phys=False)
LX0 = KX1 + GAPW
slab((LX0, ZT), (LX0 + 7, ZT), plat)
box((LX0 + 3.5, 0, (ZT - .4) / 2 - .5), (7, 1.96, ZT + .5), plat, phys=False)
box((LX0 + 7.2, 0, ZT + .5), (.4, 2.0, 1.0), plat)                          # end stop
box((KX1 + GAPW / 2, 0, -1.25), (GAPW + .2, 1.9, .5), goo, rest=.15)        # pit floor (pink goo)
box((KX1 + GAPW / 2, .95, -.2), (GAPW + .4, .1, 2.6), pitm, phys=False)     # pit back wall (visual)
box((KX1 - .1, 0, -.1), (.2, 1.9, 2.3), pitm); box((LX0 + .1, 0, -.1), (.2, 1.9, 2.3), pitm)
for sx in (-1, 1): box((LX0 + .02, sx * .9, ZT + .03), (.06, .2, .06), white, phys=False)
# gold flag on the landing platform
bpy.ops.mesh.primitive_cylinder_add(radius=.04, depth=1.6, location=(LX0 + 2.6, .6, ZT + .8)); bpy.context.object.data.materials.append(white)
bpy.ops.mesh.primitive_cube_add(location=(LX0 + 2.95, .6, ZT + 1.35)); f = bpy.context.object; f.scale = (.35, .02, .22); f.data.materials.append(gold)
# back wall + far ground
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -1.5)); bpy.context.object.data.materials.append(mat('gr', (.35, .55, .35), .9))
bpy.ops.mesh.primitive_plane_add(size=60, location=(4, 6, 0), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(mat('bw', (.62, .78, 1.0), .9))

# PIP: collider (hidden) + visible jelly with eyes and a tiny antenna
R = .30
s0 = .45   # distance of the start spot from the top of the ramp
px, pz = X0 + s0 * math.cos(RA), ZS - s0 * math.sin(RA)
nx, nz = math.sin(RA), math.cos(RA)
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=16, ring_count=8, location=(px + nx * (R + .01), 0, pz + nz * (R + .01)))
col = bpy.context.object; col.hide_render = True; col.display_type = 'WIRE'
rb(col, False, shape='SPHERE', rest=.35, fric=.6, mass=1.0); bpy.ops.object.select_all(action='DESELECT')
eyew = mat('eyew', (.98, .98, .98), .2, coat=.5); eyeb = mat('eyeb', (.01, .01, .01), .1, coat=1)
bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=48, ring_count=24); v = bpy.context.object; bpy.ops.object.shade_smooth()
v.data.materials.append(mat('pipm', tuple(c ** 2.2 for c in (.70, .35, 1.0)), .06, coat=1.0, sss=.35, emit=.15))
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.08, segments=20, ring_count=10, location=(sx * .11 + .05, -R * .86, .08))
    e = bpy.context.object; bpy.ops.object.shade_smooth(); e.data.materials.append(eyew); e.parent = v
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.043, segments=16, ring_count=8, location=(sx * .11 + .08, -R * .86 - .055, .08))
    p = bpy.context.object; bpy.ops.object.shade_smooth(); p.data.materials.append(eyeb); p.parent = v
bpy.ops.mesh.primitive_cylinder_add(radius=.015, depth=.22, location=(0, 0, R + .09)); a1 = bpy.context.object; a1.data.materials.append(white); a1.parent = v
bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(0, 0, R + .21)); a2 = bpy.context.object; bpy.ops.object.shade_smooth(); a2.data.materials.append(gold); a2.parent = v

tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
def area(loc, e, size, col_):
    bpy.ops.object.light_add(type='AREA', location=loc); a = bpy.context.object
    a.data.energy = e; a.data.size = size; a.data.color = col_
    c2 = a.constraints.new('TRACK_TO'); c2.target = tgt; c2.track_axis = 'TRACK_NEGATIVE_Z'; c2.up_axis = 'UP_Y'
    return a
bpy.ops.object.light_add(type='SUN', location=(0, -5, 10)); sun = bpy.context.object; sun.data.energy = 3.0
sun.rotation_euler = (math.radians(40), math.radians(-25), math.radians(-20)); sun.data.color = (1, .93, .82)
area((0, -8, 4), 900, 8, (1, .95, .9)); sun.data.angle = math.radians(12)
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = float(os.environ.get('LENS', 22))
cc = cam.constraints.new('TRACK_TO'); cc.target = tgt; cc.track_axis = 'TRACK_NEGATIVE_Z'; cc.up_axis = 'UP_Y'
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .35

bpy.ops.ptcache.bake_all(bake=True)
PS = []
for fr in range(1, NF + 1):
    sc.frame_set(fr); PS.append(tuple(col.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation))
K, C, G = 520.0, 9.0, .010; dt = 1.0 / FPS; SUB = 6; d = dv = 0.0
for f in range(NF):
    p = PS[f]; a0 = PS[max(f - 1, 0)]; a2 = PS[min(f + 1, NF - 1)]
    az = max(-30.0, min((a2[2] - 2 * p[2] + a0[2]) / dt ** 2 + 9.81, 260.0))
    for _ in range(SUB):
        acc = -K * d - C * dv - G * az; dv += acc * dt / SUB; d += dv * dt / SUB
    d = max(-.45, min(d, .35)); sz = 1 + d + .03 * math.sin(f * .28); sxy = 1 / math.sqrt(sz)
    v.location = (p[0], p[1], p[2] - R * (1 - sz)); v.scale = (sxy, sxy, sz)
    v.keyframe_insert('location', frame=f + 1); v.keyframe_insert('scale', frame=f + 1)
# camera follows PIP sideways (keyframed after the run; physics untouched); framing holds the gap in view near the jump
sm = None
CD, CZ = float(os.environ.get('CD', 5.0)), float(os.environ.get('CZ', .9))
for fr in range(1, NF + 1):
    p = PS[fr - 1]; tx = min(max(p[0] + .9, X0 + 1.2), LX0 + 1.0); tz = max(min(p[2], ZS), -.2) * .5 + .4
    sm = (tx, tz) if sm is None else (sm[0] + .12 * (tx - sm[0]), sm[1] + .12 * (tz - sm[1]))
    tgt.location = (sm[0], 0, sm[1]); tgt.keyframe_insert('location', frame=fr)
    cam.location = (sm[0], -CD, sm[1] + CZ); cam.keyframe_insert('location', frame=fr)
if MODE == 'sim':
    from bpy_extras.object_utils import world_to_camera_view
    scr = []
    for fr in range(1, NF + 1):
        sc.frame_set(fr); q = world_to_camera_view(sc, cam, v.matrix_world.translation); scr.append([round(q.x, 4), round(1 - q.y, 4)])
    lip = next((f for f in range(NF) if PS[f][0] > KX1), None)
    end = PS[-1]; made = end[0] > LX0 and end[2] > ZT - .1
    land = None
    if lip is not None:
        land = next((f for f in range(lip + 2, NF) if (PS[f + 1][2] - 2 * PS[f][2] + PS[f - 1][2]) * FPS * FPS > 40), None) if lip + 3 < NF - 1 else None
    best_x = max(p[0] for p in PS[lip:]) if lip is not None else None
    json.dump(dict(pos=[[round(c, 3) for c in p] for p in PS], scr=scr, lip=lip, land=land, made=made, nf=NF, fps=FPS,
                   runl=RUNL, kick=math.degrees(KICK), gapw=GAPW, kx1=KX1, lx0=LX0, zt=ZT), open(OUT + 'sim.json', 'w'))
    print('LIP', lip, 'LAND', land, 'MADE', made, 'END', [round(c, 2) for c in end], 'landx', PS[land][0] if land else None, 'gap', KX1, LX0)
else:
    FR = os.environ.get('FRAMES')
    frames = [int(x) for x in FR.split(',')] if FR else list(range(int(os.environ.get('F0', 1)), int(os.environ.get('F1', NF)) + 1, int(os.environ.get('STEP', 1))))
    for f in frames:
        if os.path.exists(OUT + 'f%04d.png' % f): continue
        sc.frame_set(f); sc.render.filepath = OUT + 'f%04d.png' % f
        bpy.ops.render.render(write_still=True)
    print('RENDERDONE')
