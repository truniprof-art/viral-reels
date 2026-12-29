# exp_pull renderer: plays pull_sim.py transforms in Blender Cycles (house look): sky, hard sun, giant pine blocks, gold block on top,
# steel ram on a yellow arm, concrete yard, low camera slowly orbiting. (built from shake_render.py)
# usage: python3 pull_render.py SIM.json OUTDIR  (env RX RY SAMPLES F0 F1)
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Quaternion, noise
SIM, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); E = os.environ.get
S = json.load(open(SIM)); FR = S['frames']; BR = S['blocks']; NB = len(BR); NF = len(FR); RAM = S['ram']; rnd = random.Random(3)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col0 = sc.collection
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = int(E('SAMPLES', 6)); c.use_denoising = True
c.use_adaptive_sampling = True; c.adaptive_threshold = .06; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2
sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = int(E('RX', 360)), int(E('RY', 640)); sc.render.fps = 24
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
def mat(name, col, rough=.5, metal=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; return m
def noisy(name, c1, c2, scale=3., rough=.85, bump=.3):
    m = mat(name, c1, rough); nt = m.node_tree; Nn = nt.nodes; L = nt.links; b = Nn['Principled BSDF']
    tc = Nn.new('ShaderNodeTexCoord'); nz = Nn.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    cr = Nn.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[1].position = .7
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1); bp = Nn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    L.new(tc.outputs['Object'], nz.inputs['Vector']); L.new(nz.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], b.inputs['Base Color']); L.new(nz.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m
bricks = [noisy('brick%d' % k, (.36 + .06 * k, .09 + .015 * k, .05), (.55 + .04 * k, .22, .12), 14, .9, .5) for k in range(4)]
woods = [noisy('wood%d' % k, (.42 + .05 * k, .24 + .03 * k, .10), (.70 + .04 * k, .48 + .03 * k, .24), 6, .6, .25) for k in range(3)]
crate = noisy('crate', (.30, .20, .10), (.45, .32, .17), 30, .8, .4)
gold = mat('gold', (1., .58, .1), .22, 1.); steel = noisy('steel', (.42, .44, .46), (.55, .57, .6), 40, .35, .05)
for nd in steel.node_tree.nodes:
    if nd.type == 'BSDF_PRINCIPLED': nd.inputs['Metallic'].default_value = .9
yel = mat('yel', (.95, .7, .02), .45); blk = mat('blk', (.02, .02, .02), .5); ground = noisy('concrete', (.40, .38, .35), (.55, .52, .48), 1.4, .9, .25)
def link(me, name, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); col0.objects.link(o); o.location = loc; o.rotation_euler = rot
    if m: me.materials.append(m)
    if parent: o.parent = parent
    return o
def box(half, m, parent=None, loc=(0, 0, 0), b=0., rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.scale(bm, vec=half, verts=bm.verts)
    if b: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=2, affect='EDGES', profile=.6, clamp_overlap=True)
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); o = link(me, 'b', m, parent, loc, rot)
    for p in me.polygons: p.use_smooth = True
    return o
def fcurves(o):
    act = o.animation_data.action
    try: return act.fcurves
    except Exception: return act.layers[0].strips[0].channelbags[0].fcurves
def lin(o):
    for fc in fcurves(o):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
for i, b in enumerate(BR):
    o = bpy.data.objects.new('k%d' % i, None); col0.objects.link(o); o.rotation_mode = 'QUATERNION'
    h = b['half']
    kd = b['kind']
    box(h, gold if kd == 'cap' else woods[rnd.randrange(3)], o, b=.02)
    prev = None
    for f in range(NF):
        v = FR[f][i]; q = Quaternion(v[3:])
        if prev is not None and prev.dot(q) < 0: q.negate()
        prev = q; o.location = v[:3]; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f + 1); o.keyframe_insert('rotation_quaternion', frame=f + 1)
    lin(o)
ram = bpy.data.objects.new('ram', None); col0.objects.link(ram)
box((.14, .14, .1), steel, ram, b=.015); box((.05, .05, 2.5), yel, ram, (0, 0, 2.6), b=.01)
for f in range(NF):
    ram.location = RAM[f] if RAM[f][0] < 19 else (0, 30, -20); ram.keyframe_insert('location', frame=f + 1)
lin(ram)
box((40, 40, .2), ground, None, (0, 0, -.2))
for k in range(-12, 13): box((.006, 40, .004), mat('j%d' % (k % 2), (.25, .24, .22), .9), None, (k * 1.6, 0, .001))
for x, y, hh in ((-4.6, 3.2, .7), (3.8, 4.9, .7), (-5.2, -2.6, .7)):   # traffic cones for scale
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=.18, radius2=.03, depth=hh); me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free()
    link(me, 'cone', mat('cone', (.95, .28, .02), .5), None, (x, y, hh / 2))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
SE, SR = math.radians(32), math.radians(float(E('SUNR', 140)))
for ty in ('MULTIPLE_SCATTERING', 'NISHITA'):
    try: sky.sky_type = ty; break
    except Exception: pass
try: sky.sun_elevation = SE; sky.sun_rotation = SR; sky.sun_disc = False
except Exception as e: print('sky', e)
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .25
sd = Vector((math.sin(SR) * math.cos(SE), math.cos(SR) * math.cos(SE), math.sin(SE)))
sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = 5.; sl.angle = math.radians(1.5); sl.color = (1, .88, .72)
so = bpy.data.objects.new('sun', sl); col0.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = sd.to_track_quat('Z', 'Y')
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); col0.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.clip_end = 500; cd.lens = float(E('LENS', 24))
cd.dof.use_dof = True; cd.dof.aperture_fstop = 4
F0, F1 = int(E('F0', 0)), int(E('F1', NF - 1))
FL = [int(x) for x in open(E('FLIST')).read().split()] if E('FLIST') else range(F0, F1 + 1)
for f in FL:
    sc.frame_set(f + 1); u = f / max(1, NF - 1)
    a = math.radians(-58 + 22 * u); R = float(E('CAMR', 5.6)) - .4 * u
    cz, tz = float(E('CAMZ', .8)), float(E('TGZ', 2.2))
    if E('TGF0'):   # optional camera move (e.g. pull back + tilt down to follow a collapse): ramp between frames TGF0..TGF1
        k = min(1., max(0., (f - int(E('TGF0'))) / max(1, int(E('TGF1')) - int(E('TGF0'))))); k = k * k * (3 - 2 * k)
        cz += k * (float(E('CAMZ2', cz)) - cz); tz += k * (float(E('TGZ2', tz)) - tz); R += k * (float(E('CAMR2', R)) - R)
    p = Vector((R * math.cos(a), R * math.sin(a), cz)); t = Vector((0, 0, tz))
    cam.location = p; cam.rotation_quaternion = (t - p).to_track_quat('-Z', 'Y'); cd.dof.focus_distance = (t - p).length
    sc.render.filepath = '%s/f%04d.jpg' % (OUT, f); bpy.ops.render.render(write_still=True)
