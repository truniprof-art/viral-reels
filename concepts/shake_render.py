# exp_shake renderer: plays shake_sim.py transforms in Blender Cycles (house look): sky, hard sun, red clay bricks with mortar dust,
# gold capstone, steel shake table with hazard-striped edge on a concrete slab, low camera slowly orbiting.
# usage: python3 shake_render.py SIM.json OUTDIR  (env RX RY SAMPLES F0 F1)
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector, Quaternion, noise
SIM, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); E = os.environ.get
S = json.load(open(SIM)); FR = S['frames']; BR = S['bricks']; NB = len(BR); NF = len(FR); TB = S['table']; TOPZ = S['topz']; rnd = random.Random(3)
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
woods = [noisy('wood%d' % k, (.48 + .05 * k, .30 + .03 * k, .15), (.66 + .04 * k, .46 + .03 * k, .26), 22, .7, .25) for k in range(3)]
stones = [noisy('stone%d' % k, (.44 + .04 * k, .34 + .03 * k, .22), (.60 + .03 * k, .49 + .03 * k, .34), 9, .9, .45) for k in range(3)]
pebble = noisy('pebble', (.32, .33, .34), (.50, .50, .50), 25, .6, .2)
crate = noisy('crate', (.30, .20, .10), (.45, .32, .17), 30, .8, .4)
TEAMC = [(.62, .05, .04), (.04, .14, .62), (.05, .42, .09), (.88, .62, .02)]
tbr = [[noisy('tb%d%d' % (k, j), tuple(c * (.75 + .1 * j) for c in TEAMC[k]), tuple(min(1, c * (1.05 + .1 * j)) for c in TEAMC[k]), 14, .8, .4) for j in range(2)] for k in range(4)]
tcap = [mat('tc%d' % k, TEAMC[k], .25, .3, .6) for k in range(4)]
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
    if kd == 'vous':
        V = b['verts']; me = bpy.data.meshes.new('v'); bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
        bmesh.ops.convex_hull(bm, input=vs); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.004, segments=2, affect='EDGES', profile=.6, clamp_overlap=True)
        bm.to_mesh(me); bm.free(); link(me, 'v', stones[rnd.randrange(3)], o)
    elif kd == 'cbrick': box(h, tbr[b['team']][rnd.randrange(2)], o, b=.006)
    elif kd == 'tcap': box(h, tcap[b['team']], o, b=.004)
    else: box(h, gold if kd == 'cap' else stones[rnd.randrange(3)] if kd == 'stone' else pebble if kd == 'cobble' else (woods[rnd.randrange(3)] if kd in ('post', 'beam', 'plank') else crate if kd == 'crate' else steel if kd == 'lintel' else bricks[rnd.randrange(4)]), o, b=.004 if kd != 'brick' else .006)
    prev = None
    for f in range(NF):
        v = FR[f][i]; q = Quaternion(v[3:])
        if prev is not None and prev.dot(q) < 0: q.negate()
        prev = q; o.location = v[:3]; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f + 1); o.keyframe_insert('rotation_quaternion', frame=f + 1)
    lin(o)
tab = bpy.data.objects.new('table', None); col0.objects.link(tab)
box((.9, .9, TOPZ / 2 - .01), steel, tab, (0, 0, TOPZ / 2), b=.01)
for s in range(-9, 10):   # hazard stripes on the four edges
    for side in range(4):
        rot = (0, 0, side * math.pi / 2); d = Vector((.905, s * .095, TOPZ / 2)); d.rotate(Quaternion((0, 0, 1), side * math.pi / 2))
        box((.004, .04, TOPZ / 2 - .015), yel if s % 2 else blk, tab, tuple(d), rot=(0, 0, side * math.pi / 2 + .0), b=0)
for k in range(6): box((.012, .9, .003), blk, tab, (-.75 + k * .3, 0, TOPZ + .001))   # bolt rails
for f in range(NF):
    tab.location = (TB[f][0], TB[f][1], 0); tab.keyframe_insert('location', frame=f + 1)
lin(tab)
box((1.3, 1.3, .05), steel, None, (0, 0, -.04))   # fixed base frame
box((40, 40, .2), ground, None, (0, 0, -.29))
for k in range(-12, 13): box((.006, 40, .004), mat('j%d' % (k % 2), (.25, .24, .22), .9), None, (k * 1.6, 0, -.09))
for x, y, hh in ((-2.6, 2.2, .7), (2.8, 2.9, .7), (-3.2, -1.6, .7)):   # traffic cones for scale
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=.18, radius2=.03, depth=hh); me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free()
    link(me, 'cone', mat('cone', (.95, .28, .02), .5), None, (x, y, hh / 2 - .09))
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
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); col0.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.clip_end = 500; cd.lens = float(E('LENS', 26))
cd.dof.use_dof = True; cd.dof.aperture_fstop = 4
F0, F1 = int(E('F0', 0)), int(E('F1', NF - 1))
for f in range(F0, F1 + 1):
    sc.frame_set(f + 1); u = f / max(1, NF - 1)
    a = math.radians(float(E('CAMA', -62)) + float(E('CAMS', 30)) * u); R = float(E('CAMR', 1.55)) - .2 * u
    TGX = float(E('TGX', 0)); p = Vector((TGX + R * math.cos(a), R * math.sin(a), float(E('CAMZ', .42)) + .08 * u)); t = Vector((TGX, 0, float(E('TGZ', .68))))
    cam.location = p; cam.rotation_quaternion = (t - p).to_track_quat('-Z', 'Y'); cd.dof.focus_distance = (t - p).length
    sc.render.filepath = '%s/f%04d.jpg' % (OUT, f); bpy.ops.render.render(write_still=True)
